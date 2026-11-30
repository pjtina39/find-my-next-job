"""Step: LLM scores. Whole-job shortlist scores from a model, beside the cosine fit.

  - Jev (TypeSafe, via OpenRouter): runs with every `match` unless --no-jev.
    Gets the JD, experience and skills; one yes/no question from
    prompts/jev_shortlist.json; returns the probability of yes.
  - LLM judge (optional, `match --judge-model`): any OpenRouter model that returns
    logprobs; p_yes = P(Yes) / (P(Yes) + P(No)) from the first answer token.

Both are saved inside the prediction and compared with the label in evaluate_match.
Neither changes the fit score or the recommendation. Only the JD and the
candidate's profile go in, never the label, decision or fit score.
Needs OPENROUTER_API_KEY.
"""
import json
import math
import os
import time
import urllib.request
from pathlib import Path

import httpx2
from langchain_core.utils import secret_from_env
from langchain_typesafe import Noul, TypeSafeClassifier
from langchain_typesafe.client import (
    TypeSafeAPIConnectionError,
    TypeSafeAPITimeoutError,
    parse_response,
)
from langchain_typesafe.types import ClassifierRequest, ClassifierResponse, NoulCriteria
from pydantic import Field, SecretStr


# ── Jev client: LangChain TypeSafe classifier routed through OpenRouter ────

class OpenRouterClassifierResponse(ClassifierResponse):
    """ClassifierResponse plus the per-request USD cost OpenRouter reports and the request latency."""

    cost: float | None = None
    latency_s: float | None = None


class OpenRouterJevClassifier(TypeSafeClassifier):
    """TypeSafeClassifier routed through OpenRouter's Jev decisions endpoint."""

    model: str = "~typesafe/jev-latest"
    base_url: str = "https://openrouter.ai/api"
    api_key: SecretStr | str = Field(
        default_factory=secret_from_env("OPENROUTER_API_KEY", default=""),
        exclude=True,
        repr=False,
    )

    @property
    def _endpoint(self) -> str:
        return f"{self.base_url.rstrip('/')}/alpha/decisions"

    def _payload(self, request: ClassifierRequest) -> dict:
        # OpenRouter's usage-accounting flag: ask it to include cost in the response.
        return {**super()._payload(request), "usage": {"include": True}}

    def _classify(self, request: ClassifierRequest) -> OpenRouterClassifierResponse:
        payload = self._payload(request)
        start = time.perf_counter()
        try:
            response = self.client.post(
                self._endpoint, json=payload, headers=self._request_headers
            )
        except httpx2.TimeoutException as error:
            raise TypeSafeAPITimeoutError(self.client.timeout) from error
        except httpx2.HTTPError as error:
            message = "Unable to connect to the TypeSafe API."
            raise TypeSafeAPIConnectionError(message) from error
        latency_s = time.perf_counter() - start
        base = parse_response(response)  # raises on non-2xx / malformed bodies
        usage = response.json().get("usage")
        cost = usage.get("cost") if isinstance(usage, dict) else None
        full = OpenRouterClassifierResponse(**base.model_dump(), cost=cost, latency_s=latency_s)
        return self._record_usage(full)

    # Note: the inherited validator's error message still says "TYPESAFE_API_KEY" if
    # this is unset -- that text is hardcoded upstream. The env var actually read here
    # is OPENROUTER_API_KEY.


# ── LLM judge (logprob yes/no) ────────────────────────────────────────────

JUDGE_QUESTION = ("Based only on the CV and the job description, should this candidate be "
            "shortlisted for an interview? Answer with one word: Yes or No.")
JUDGE_VERSION = "judge-v0.1"


def cv_from_kb(kb: dict) -> str:
    """Plain-text CV from roles and non-sensitive evidence."""
    lines = []
    for role in kb["experience"]:
        lines.append(f"{role['title']}, {role['org']} ({role['start']} to {role['end']})")
        for ev in kb["evidence"]:
            if ev["experience_id"] == role["id"] and not ev["sensitivity"]:
                lines.append(f"- {ev['claim']}")
    for p in kb["projects"]:
        evs = [ev for ev in kb["evidence"] if ev.get("project_id") == p["id"] and not ev["sensitivity"]]
        if evs:
            lines.append(f"Project: {p['name']}")
            lines += [f"- {ev['claim']}" for ev in evs]
    return "\n".join(lines)


def call_openrouter(body: dict) -> dict:
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def p_yes(top_logprobs: list[dict]) -> float | None:
    """Sum probability over Yes-like and No-like tokens, then normalise."""
    yes = no = 0.0
    for t in top_logprobs:
        word = t["token"].strip().lower()
        if word == "yes":
            yes += math.exp(t["logprob"])
        elif word == "no":
            no += math.exp(t["logprob"])
    return round(yes / (yes + no), 4) if yes + no > 0 else None


def judge(jd: str, cv: str, model: str, call=call_openrouter) -> dict:
    body = {
        "model": model,
        "messages": [{"role": "user",
                      "content": f"Job description:\n{jd}\n\nCV:\n{cv}\n\n{JUDGE_QUESTION}"}],
        "max_tokens": 1,
        "temperature": 0,
        "logprobs": True,
        "top_logprobs": 10,
    }
    out = call(body)
    choice = out["choices"][0]
    answer = choice["message"]["content"]
    lp = (choice.get("logprobs") or {}).get("content") or []
    result = {"version": JUDGE_VERSION, "model": model, "question": JUDGE_QUESTION, "answer": answer,
              "p_yes": None, "note": ""}
    if not lp:
        result["note"] = "Model returned no logprobs. Pick a model/provider that supports them."
        return result
    result["p_yes"] = p_yes(lp[0]["top_logprobs"])
    if result["p_yes"] is None:
        result["note"] = "No Yes/No token in the top logprobs."
    return result


# ── Jev shortlist score ───────────────────────────────────────────────────

JEV_VERSION = "jev-v0.1"
QUESTION_FILE = Path(__file__).parent / "prompts" / "jev_shortlist.json"


def load_question(path: Path = QUESTION_FILE) -> Noul:
    """Read the question (instructions + optional true/false criteria) from JSON."""
    config = json.loads(Path(path).read_text())
    criteria = config.get("criteria")
    return Noul(instructions=config["instructions"],
                criteria=NoulCriteria(**criteria) if criteria else None)


def profile_from_kb(kb: dict) -> tuple[str, str]:
    """Experience (roles + non-sensitive evidence) and skill names, as plain text."""
    return cv_from_kb(kb), ", ".join(s["name"] for s in kb["skills"])


def predict(jd: str, experience: str, skills: str, classifier=None) -> dict:
    """Ask Jev the shortlist question for one JD, experience and skills."""
    classifier = classifier or OpenRouterJevClassifier(timeout=60)
    question = load_question()
    response = classifier.invoke({
        "state": {"job_description": jd, "experience": experience, "skills": skills},
        "questions": {"shortlist": question},
    })
    usage = response.usage
    latency = getattr(response, "latency_s", None)
    return {
        "version": JEV_VERSION,
        "model": response.model,
        "question": question.instructions,
        "probability": round(response.nouls["shortlist"].noul, 4),
        "cost": getattr(response, "cost", None),
        "latency_s": round(latency, 2) if latency is not None else None,
        "input_tokens": usage.input_tokens if usage else None,
        "output_tokens": usage.output_tokens if usage else None,
    }
