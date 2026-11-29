"""Tests run on a synthetic KB and JD only. No real career data here."""
import importlib
import json
from pathlib import Path

import pytest

FIX = Path(__file__).parent / "fixtures"
JOB = "test-job"


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("FMNJ_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("FMNJ_KB_DIR", str(FIX / "kb"))
    from src.common import data_store as store
    importlib.reload(store)
    from src import cli
    return cli, tmp_path


def run(cli, *args):
    cli.main(list(args))


def ingest(cli):
    run(cli, "ingest", JOB, "--jd", str(FIX / "jd.txt"), "--company", "Test Co", "--title", "Test Role")


def test_extract_sections_and_skills(env):
    from src.common import knowledge_base as kb
    from src.match import extract_requirements as requirements
    reqs = requirements.extract((FIX / "jd.txt").read_text(), kb.load(FIX / "kb"))
    types = {r["type"] for r in reqs}
    assert {"responsibility", "required", "preferred"} <= types
    assert not any("fictional" in r["text"] for r in reqs), "About Us must be ignored"
    r = next(r for r in reqs if "3+ years" in r["text"])
    assert r["years"] == 3
    assert any(r["is_education"] for r in reqs)


def test_unbulleted_short_lines_are_requirements_not_headings():
    from src.match import extract_requirements as requirements
    jd = ("Required Qualifications, Capabilities, And Skills\n"
          "Strong analytical, problem-solving, and communication skills\n"
          "Preferred Qualifications:\n"
          "Advanced degree in a quantitative discipline\n"
          "Familiarity with cloud-based data and analytics platforms\n")
    reqs = requirements.extract(jd)
    assert [(r["type"], r["text"].split()[0]) for r in reqs] == [
        ("required", "Strong"), ("preferred", "Advanced"), ("preferred", "Familiarity")]


def test_ingest_without_id_makes_company_role_uuid(env):
    cli, tmp = env
    run(cli, "ingest", "--jd", str(FIX / "jd.txt"), "--company", "Acme Corp", "--title", "Data & ML Scientist")
    (jd,) = (tmp / "data" / "scrape" / "jd").iterdir()
    name, uid = jd.stem.split("=")
    company, role = name.split("_")
    assert (company, role) == ("acme-corp", "data-ml-scientist") and len(uid) == 36
    registry = json.loads((tmp / "data" / "scrape" / "job.json").read_text())
    assert registry[jd.stem]["jd_file"] == f"jd/{jd.stem}.txt"


def test_match_needs_label_first(env):
    cli, _ = env
    ingest(cli)
    with pytest.raises(SystemExit):
        run(cli, "match", JOB, "--no-jev")


def test_model_code_never_reads_labels():
    """Search, scraping, extraction, matching, embedding and generation must not touch labels."""
    root = Path(__file__).parent.parent / "src"
    for step in ["search", "scrape", "match", "embedding", "generate"]:
        for f in (root / step).glob("*.py"):
            src = f.read_text()
            assert "label import" not in src and "evaluate import" not in src and '"label"' not in src, f


def test_full_pipeline(env):
    cli, tmp = env
    ingest(cli)
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "match", JOB, "--no-jev")
    data = tmp / "data"
    pred = json.loads(next((data / "match" / "predictions" / JOB).glob("*.json")).read_text())
    assert pred["recommendation"] in ("apply", "consider", "skip")
    assert "label" not in json.dumps(pred["requirements"]).lower()
    kube = next(r for r in pred["requirements"] if "Kubernetes" in r["text"])
    assert kube["status"] == "unsupported"
    cmp = json.loads(next((data / "evaluate" / JOB).glob("*.json")).read_text())
    assert cmp["label"] == "apply"

    with pytest.raises(SystemExit):  # no decision yet
        run(cli, "generate", JOB)
    run(cli, "decide", JOB, "apply", "--fit", "4", "--pref", "5")
    run(cli, "generate", JOB)
    gen_dir = next((data / "generate" / JOB).iterdir())
    meta = json.loads((gen_dir / "meta.json").read_text())
    cv = (gen_dir / "cv.md").read_text()
    assert "named client" not in cv, "sensitive evidence must be excluded by default"
    assert meta["excluded_sensitive_evidence"][0]["evidence_id"] == "test-secret-client"
    flags = meta["documents"]["cv"]["claim_flags"]
    assert not [f for f in flags if f["type"] in ("unsupported_number", "no_evidence")]

    gid = meta["generation_id"]
    ratings = "factual_accuracy=3,relevance=4,evidence_selection=4,impact=3,writing_style=3,overall=3"
    with pytest.raises(ValueError):  # factual error, no edit -> no approval
        run(cli, "review", JOB, gid, "--doc", "cv", "--ratings", ratings, "--error", "wrong date", "--approve")
    edited = tmp / "cv_edit.md"
    edited.write_text(cv.replace("Candidate", "Test Person"))
    run(cli, "review", JOB, gid, "--doc", "cv", "--ratings", ratings, "--error", "wrong date",
        "--edited", str(edited), "--approve")
    fb = json.loads(next((data / "review" / JOB).glob("*.json")).read_text())
    assert fb["approved"] and fb["preference_pair"]["chosen"].endswith(".edited.md")
    assert fb["kb_version"] and fb["evidence_ids"]

    # regenerating moves unreviewed drafts to _replaced/ but never a reviewed one
    gens_dir = data / "generate" / JOB
    run(cli, "generate", JOB)
    first = sorted(p.name for p in gens_dir.iterdir() if p.name != gid)[-1]
    run(cli, "generate", JOB)
    live = sorted(p.name for p in gens_dir.iterdir() if p.name != "_replaced")
    assert len(live) == 2 and gid in live
    assert [p.name for p in (gens_dir / "_replaced").iterdir()] == [first]
    newest = json.loads((gens_dir / live[-1] / "meta.json").read_text())
    assert newest["replaced"] == [first], "the moved drafts are recorded in meta.json"

    run(cli, "generate", JOB, "--keep-previous")
    assert len([p for p in gens_dir.iterdir() if p.name != "_replaced"]) == 3

    # a replaced draft can still be reviewed
    run(cli, "review", JOB, first, "--doc", "cv", "--ratings", ratings)


def test_replace_leaves_other_jobs_and_stops_on_bad_feedback(env):
    from src.common import data_store as store
    from src.generate import generate_cv_cl as generate
    for job, gen in [("job-a", "gen-1"), ("job-a", "gen-2"), ("job-b", "gen-1")]:
        store.path("generate", job, gen, "meta.json").write_text("{}")
    assert generate.unreviewed_drafts("job-a", keep="gen-2", reviewed=set()) == ["gen-1"]
    assert generate.reviewed_generations("job-a") == set()
    generate.archive_drafts("job-a", ["gen-1"])
    assert (store.DATA_DIR / "generate" / "job-a" / "_replaced" / "gen-1").is_dir()
    assert (store.DATA_DIR / "generate" / "job-b" / "gen-1").is_dir(), "other jobs are untouched"
    store.path("review", "job-a", "fb-broken.json").write_text("{not json")
    assert generate.reviewed_generations("job-a") is None, "unreadable feedback means move nothing"


def test_claim_check_flags_inflated_number(env):
    from src.common import knowledge_base as kb
    from src.generate import generate_cv_cl as generate
    k = kb.load(FIX / "kb")
    doc = [{"text": "Raised benchmark agreement to 99%.", "evidence_ids": ["test-llm-eval"], "kind": "claim"},
           {"text": "Led a team of 12.", "evidence_ids": [], "kind": "claim"}]
    types = [f["type"] for f in generate.check_claims(doc, k)]
    assert "unsupported_number" in types and "no_evidence" in types


def test_missing_required_caps_apply_at_consider():
    from src.match import match_evidence as match
    ok = {"id": "r01", "type": "required", "status": "matched"}
    gap = {"id": "r02", "type": "required", "status": "unsupported"}
    nice = {"id": "r03", "type": "preferred", "status": "unsupported"}
    assert match.recommend(0.8, [ok, nice]) == ("apply", [])         # preferred gap: no cap
    assert match.recommend(0.8, [ok, gap]) == ("consider", ["r02"])  # required gap: capped
    assert match.recommend(0.3, [ok, gap]) == ("skip", ["r02"])      # cap never raises a score


def test_label_after_prediction_is_rejected(env):
    from src.evaluate import compare_with_label as evaluate
    from src.label import save_label as label
    label.save_label(JOB, "apply", "tester", "test")
    pred = {"job_id": JOB, "prediction_id": "p1", "recommendation": "apply",
            "created_at": "2000-01-01T00:00:00Z"}
    with pytest.raises(ValueError):
        evaluate.compare(pred)


def test_judge_reads_p_yes_from_logprobs():
    from src.match import llm_judge as judge
    import math
    fake = {"choices": [{"message": {"content": "Yes"}, "logprobs": {"content": [{"top_logprobs": [
        {"token": "Yes", "logprob": math.log(0.6)}, {"token": " yes", "logprob": math.log(0.1)},
        {"token": "No", "logprob": math.log(0.3)}]}]}}]}
    sent = {}
    r = judge.judge("JD text", "CV text", "some/model", call=lambda body: sent.update(body) or fake)
    assert r["p_yes"] == 0.7
    assert "label" not in sent["messages"][0]["content"].lower()
    no_lp = {"choices": [{"message": {"content": "Yes"}}]}
    assert judge.judge("JD", "CV", "m", call=lambda b: no_lp)["p_yes"] is None


class FakeJev:
    """Stands in for OpenRouterJevClassifier: records the request, returns a fixed answer."""
    def __init__(self, *args, **kwargs):
        self.sent = None

    def invoke(self, request):
        from langchain_typesafe.types import ClassifierResponse, NoulAnswer
        self.sent = request
        return ClassifierResponse(
            model="~typesafe/jev-latest",
            answers={"shortlist": NoulAnswer(type="noul", noul=0.73)},
            usage={"input_tokens": 900, "output_tokens": 1, "total_tokens": 901},
        )


def test_jev_reads_probability():
    from src.match import jev_predict_shortlist as jev_predict
    fake = FakeJev()
    r = jev_predict.predict("JD text", "Experience text", "Python, SQL", classifier=fake)
    assert r["probability"] == 0.73 and r["input_tokens"] == 900
    assert fake.sent["state"] == {"job_description": "JD text", "experience": "Experience text",
                                  "skills": "Python, SQL"}
    question = fake.sent["questions"]["shortlist"]
    assert "align" in question.instructions and question.criteria.true


def test_match_with_jev_compares_with_label(env, monkeypatch):
    from src.match import jev_predict_shortlist as jev_predict
    monkeypatch.setattr(jev_predict, "OpenRouterJevClassifier", FakeJev)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    cli, tmp = env
    ingest(cli)
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "match", JOB)  # Jev runs by default
    data = tmp / "data"
    pred = json.loads(next((data / "match" / "predictions" / JOB).glob("*.json")).read_text())
    assert pred["jev"]["probability"] == 0.73
    cmp = json.loads(next((data / "evaluate" / JOB).glob("*.json")).read_text())
    assert cmp["jev_probability"] == 0.73 and cmp["jev_agree"] is True
