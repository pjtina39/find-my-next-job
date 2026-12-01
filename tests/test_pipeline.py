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
    from src import main as cli
    return cli, tmp_path


def run(cli, *args):
    cli.main(list(args))


def ingest(cli):
    run(cli, "ingest", JOB, "--jd", str(FIX / "jd.txt"), "--company", "Test Co", "--title", "Test Role")


def test_extract_sections_and_skills(env):
    from src.common import knowledge_base as kb
    from src.match_jd import match_jd
    reqs = match_jd.extract((FIX / "jd.txt").read_text(), kb.load(FIX / "kb"))
    types = {r["type"] for r in reqs}
    assert {"responsibility", "required", "preferred"} <= types
    assert not any("fictional" in r["text"] for r in reqs), "About Us must be ignored"
    r = next(r for r in reqs if "3+ years" in r["text"])
    assert r["years"] == 3
    assert any(r["is_education"] for r in reqs)


def test_unbulleted_short_lines_are_requirements_not_headings():
    from src.match_jd import match_jd
    jd = ("Required Qualifications, Capabilities, And Skills\n"
          "Strong analytical, problem-solving, and communication skills\n"
          "Preferred Qualifications:\n"
          "Advanced degree in a quantitative discipline\n"
          "Familiarity with cloud-based data and analytics platforms\n")
    reqs = match_jd.extract(jd)
    assert [(r["type"], r["text"].split()[0]) for r in reqs] == [
        ("required", "Strong"), ("preferred", "Advanced"), ("preferred", "Familiarity")]


def test_ingest_without_id_makes_company_role_uuid(env):
    cli, tmp = env
    run(cli, "ingest", "--jd", str(FIX / "jd.txt"), "--company", "Acme Corp", "--title", "Data & ML Scientist")
    (jd,) = (tmp / "data" / "scrape_jd" / "jd").iterdir()
    name, uid = jd.stem.split("=")
    company, role = name.split("_")
    assert (company, role) == ("acme-corp", "data-ml-scientist") and len(uid) == 36
    registry = json.loads((tmp / "data" / "scrape_jd" / "job.json").read_text())
    assert registry[jd.stem]["jd_file"] == f"jd/{jd.stem}.txt"


def test_match_needs_label_first(env):
    cli, _ = env
    ingest(cli)
    with pytest.raises(SystemExit):
        run(cli, "match", JOB, "--no-jev")


def test_model_code_never_reads_labels():
    """Search, scraping, extraction, matching, embedding and generation must not touch labels."""
    root = Path(__file__).parent.parent / "src"
    for step in ["search_jobs", "scrape_jd", "match_jd", "score_llm", "embed_jd_cv", "generate_cv_cl"]:
        for f in (root / step).glob("*.py"):
            src = f.read_text()
            assert "label_job import" not in src and "evaluate_match import" not in src and '"label_job"' not in src, f


def test_full_pipeline(env):
    cli, tmp = env
    ingest(cli)
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "match", JOB, "--no-jev")
    data = tmp / "data"
    pred = json.loads(next((data / "match_jd" / "predictions" / JOB).glob("*.json")).read_text())
    assert pred["recommendation"] in ("apply", "consider", "skip")
    assert "label" not in json.dumps(pred["requirements"]).lower()
    kube = next(r for r in pred["requirements"] if "Kubernetes" in r["text"])
    assert kube["status"] == "unsupported"
    cmp = json.loads(next((data / "evaluate_match" / JOB).glob("*.json")).read_text())
    assert cmp["label"] == "apply"

    with pytest.raises(SystemExit):  # no decision yet
        run(cli, "generate", JOB)
    run(cli, "decide", JOB, "apply", "--fit", "4", "--pref", "5")
    run(cli, "generate", JOB)
    gen_dir = next((data / "generate_cv_cl" / JOB).iterdir())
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
    fb = json.loads(next((data / "review_cv_cl" / JOB).glob("*.json")).read_text())
    assert fb["approved"] and fb["preference_pair"]["chosen"].endswith(".edited.md")
    assert fb["kb_version"] and fb["evidence_ids"]

    # regenerating moves unreviewed drafts to _replaced/ but never a reviewed one
    gens_dir = data / "generate_cv_cl" / JOB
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
    from src.generate_cv_cl import generate_cv_cl as generate
    for job, gen in [("job-a", "gen-1"), ("job-a", "gen-2"), ("job-b", "gen-1")]:
        store.path("generate_cv_cl", job, gen, "meta.json").write_text("{}")
    assert generate.unreviewed_drafts("job-a", keep="gen-2", reviewed=set()) == ["gen-1"]
    assert generate.reviewed_generations("job-a") == set()
    generate.archive_drafts("job-a", ["gen-1"])
    assert (store.DATA_DIR / "generate_cv_cl" / "job-a" / "_replaced" / "gen-1").is_dir()
    assert (store.DATA_DIR / "generate_cv_cl" / "job-b" / "gen-1").is_dir(), "other jobs are untouched"
    store.path("review_cv_cl", "job-a", "fb-broken.json").write_text("{not json")
    assert generate.reviewed_generations("job-a") is None, "unreadable feedback means move nothing"


def test_claim_check_flags_inflated_number(env):
    from src.common import knowledge_base as kb
    from src.generate_cv_cl import generate_cv_cl as generate
    k = kb.load(FIX / "kb")
    doc = [{"text": "Raised benchmark agreement to 99%.", "evidence_ids": ["test-llm-eval"], "kind": "claim"},
           {"text": "Led a team of 12.", "evidence_ids": [], "kind": "claim"}]
    types = [f["type"] for f in generate.check_claims(doc, k)]
    assert "unsupported_number" in types and "no_evidence" in types


def test_claim_check_accepts_confirmed_narrative_only(env):
    from src.common import knowledge_base as kb
    from src.generate_cv_cl import generate_cv_cl as generate
    from src.review_cv_cl import review_cv_cl as review
    k = kb.load(FIX / "kb")
    assert [n["id"] for n in generate.confirmed_narrative(k)] == ["test-value-evaluation"]
    doc = [{"text": "I like finding out whether a model really works before anyone relies on it.",
            "evidence_ids": ["test-value-evaluation"], "kind": "claim"},
           {"text": "I want to work in finance.", "evidence_ids": ["test-motivation-guess"], "kind": "claim"}]
    flags = generate.check_claims(doc, k)
    assert [f["line"] for f in flags] == [1], "a confirmed value is grounded; an inferred one is not"
    assert flags[0]["type"] == "unconfirmed_narrative" and "unconfirmed_narrative" in review.BLOCKING_FLAGS


def test_kb_without_narrative_still_loads(tmp_path):
    import shutil
    from src.common import knowledge_base as kb
    shutil.copytree(FIX / "kb", tmp_path / "kb")
    (tmp_path / "kb" / "data" / "narrative.json").unlink()
    assert kb.load(tmp_path / "kb")["narrative"] == []


def test_missing_required_caps_apply_at_consider():
    from src.match_jd import match_jd as match
    ok = {"id": "r01", "type": "required", "status": "matched"}
    gap = {"id": "r02", "type": "required", "status": "unsupported"}
    nice = {"id": "r03", "type": "preferred", "status": "unsupported"}
    assert match.recommend(0.8, [ok, nice]) == ("apply", [])         # preferred gap: no cap
    assert match.recommend(0.8, [ok, gap]) == ("consider", ["r02"])  # required gap: capped
    assert match.recommend(0.3, [ok, gap]) == ("skip", ["r02"])      # cap never raises a score


def test_label_after_prediction_is_rejected(env):
    from src.evaluate_match import evaluate_match as evaluate
    from src.label_job import label_job as label
    label.save_label(JOB, "apply", "tester", "test")
    pred = {"job_id": JOB, "prediction_id": "p1", "recommendation": "apply",
            "created_at": "2000-01-01T00:00:00Z"}
    with pytest.raises(ValueError):
        evaluate.compare(pred)


def test_judge_reads_p_yes_from_logprobs():
    from src.score_llm import score_llm as judge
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
    from src.score_llm import score_llm as jev_predict
    fake = FakeJev()
    r = jev_predict.predict("JD text", "Experience text", "Python, SQL", classifier=fake)
    assert r["probability"] == 0.73 and r["input_tokens"] == 900
    assert fake.sent["state"] == {"job_description": "JD text", "experience": "Experience text",
                                  "skills": "Python, SQL"}
    question = fake.sent["questions"]["shortlist"]
    assert "align" in question.instructions and question.criteria.true


def test_match_with_jev_compares_with_label(env, monkeypatch):
    from src.score_llm import score_llm as jev_predict
    monkeypatch.setattr(jev_predict, "OpenRouterJevClassifier", FakeJev)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    cli, tmp = env
    ingest(cli)
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "match", JOB)  # Jev runs by default
    data = tmp / "data"
    pred = json.loads(next((data / "match_jd" / "predictions" / JOB).glob("*.json")).read_text())
    assert pred["jev"]["probability"] == 0.73
    cmp = json.loads(next((data / "evaluate_match" / JOB).glob("*.json")).read_text())
    assert cmp["jev_probability"] == 0.73 and cmp["jev_agree"] is True


def test_run_matches_labelled_jobs_and_lists_human_steps(env, capsys):
    cli, tmp = env
    ingest(cli)
    run(cli, "ingest", "other-job", "--jd", str(FIX / "jd.txt"), "--company", "Other", "--title", "Role")
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "run", "--no-linkedin", "--no-jev")
    out = capsys.readouterr().out
    assert "1 labelled job(s)" in out and "label (1): label-page" in out and "other-job" in out and "decide (1)" in out
    assert cli.job_status(JOB) == "decide" and cli.job_status("other-job") == "label"
    run(cli, "run", "--no-linkedin", "--no-jev")
    assert "0 labelled job(s)" in capsys.readouterr().out, "a matched job isn't matched again"


def test_label_page_and_import(env):
    cli, tmp = env
    ingest(cli)
    run(cli, "ingest", "other-job", "--jd", str(FIX / "jd.txt"), "--company", "Other", "--title", "Role")
    run(cli, "ingest", "third-job", "--jd", str(FIX / "jd.txt"), "--company", "Third", "--title", "Role")
    run(cli, "label", "third-job", "skip", "--by", "tester", "--source", "test")
    from src.label_job import build_review_jd_html, label_job
    out, n = build_review_jd_html.build()
    page = open(out).read()
    assert n == 2 and JOB in page and "other-job" in page and "third-job" not in page, "labelled jobs are left out"
    assert "fit_score" not in page and "recommendation" not in page.lower(), "no model output on the page"

    answers = tmp / "labels.json"
    answers.write_text(json.dumps({"decided_by": "tester", "answers": [
        {"job_id": JOB, "label": "apply", "reason": "good fit", "fit": 4, "interest": 5},
        {"job_id": "other-job", "label": None},
        {"job_id": "third-job", "label": "apply"},
        {"job_id": "no-such-job", "label": "skip"}]}))
    r = label_job.import_answers(str(answers))
    assert r == {"saved": [JOB], "already_labelled": ["third-job"], "unknown_job": ["no-such-job"]}
    lbl = label_job.read(JOB)
    assert (lbl["value"], lbl["reason"], lbl["qualification_fit_rating"], lbl["interest_rating"]) == ("apply", "good fit", 4, 5)
    assert label_job.read("third-job")["value"] == "skip", "labels are never overwritten"
    assert not label_job.label_exists("other-job"), "undecided stays unlabelled"


def test_embeddings_dataset_unsure_and_submit(env):
    import numpy as np
    cli, tmp = env
    data = tmp / "data"
    ingest(cli)
    run(cli, "ingest", "maybe-job", "--jd", str(FIX / "jd.txt"), "--company", "Maybe", "--title", "Role")
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "label", "maybe-job", "unsure", "--by", "tester", "--source", "test")
    run(cli, "run", "--no-linkedin", "--no-jev")

    # embeddings are stored: requirement vectors per prediction, KB vectors once per KB version
    pred = json.loads(next((data / "match_jd" / "predictions" / JOB).glob("*.json")).read_text())
    req = np.load(data / pred["embedding_files"]["requirements"])
    assert req["vectors"].shape[0] == len(req["ids"]) > 0 and str(req["model"])
    assert len(list((data / "embed_jd_cv" / "_kb").glob("*.npz"))) == 1

    # an unsure label is compared with nothing
    cmp = json.loads(next((data / "evaluate_match" / "maybe-job").glob("*.json")).read_text())
    assert cmp["label"] == "unsure" and cmp["agree_strict"] is None and cmp["agree_lenient"] is None

    # one dataset row per labelled job, with features
    rows = [json.loads(l) for l in (data / "evaluate_match" / "dataset.jsonl").read_text().splitlines()]
    assert {r["label"] for r in rows} == {"apply", "unsure"} and all(r["fit_score"] is not None for r in rows)

    # submit is refused until the CV is approved, then recorded with the approved file
    from src import main
    run(cli, "decide", JOB, "apply")
    run(cli, "generate", JOB)
    with pytest.raises(SystemExit):
        run(cli, "submit", JOB, "--method", "referral", "--status", "sent-to-referrer")
    gid = next(p.name for p in (data / "generate_cv_cl" / JOB).iterdir() if p.name.startswith("gen-"))
    edited = tmp / "cv.md"
    edited.write_text("Test Person\n{email} | {phone} | {linkedin}\nEdited CV\n")
    run(cli, "review", JOB, gid, "--doc", "cv", "--ratings",
        "factual_accuracy=5,relevance=4,evidence_selection=4,impact=4,writing_style=4,overall=4",
        "--edited", str(edited), "--approve")
    assert main.job_status(JOB) == "submit"

    # prepare: refused while contact details are empty, then fills them only in the ready copy
    with pytest.raises(SystemExit):
        run(cli, "prepare", JOB)
    (data / "common" / "contact.json").write_text(json.dumps(
        {"email": "test@example.com", "phone": "+44 0000 000000", "linkedin": "linkedin.com/in/test"}))
    with pytest.raises(SystemExit) as e:  # nothing prepared yet
        run(cli, "submit", JOB, "--method", "referral", "--status", "sent-to-referrer")
    assert "prepare" in str(e.value)
    run(cli, "prepare", JOB)
    ready = (data / "submit_application" / JOB / "ready" / "cv.md").read_text()
    assert "test@example.com | +44 0000 000000 | linkedin.com/in/test" in ready and "{" not in ready
    approved = next((data / "generate_cv_cl" / JOB).glob("gen-*/cv.*.edited.md")).read_text()
    assert "{email}" in approved, "the reviewed draft keeps the placeholders"
    run(cli, "submit", JOB, "--method", "referral", "--status", "sent-to-referrer", "--confirmation", "sent 29 Nov")
    sub = json.loads(next((data / "submit_application" / JOB).glob("*.json")).read_text())
    assert sub["outcome"] == "pending" and sub["documents"]["cv"]["approved_file"].endswith(".edited.md")
    assert sub["documents"]["cv"]["sent_file"].endswith("_CV.pdf"), "the record names the file that was sent"
    assert main.job_status(JOB) == "done"


def test_writing_check_flags_ai_signs():
    from src.common.writing_check import check_text
    signs = {h["sign"] for h in check_text(
        "This pivotal role serves as a testament to growth, highlighting our robust journey.\n"
        "Not only fast, but also cheap — Additionally, I am thrilled to apply. TODO: fix.")}
    assert {"AI vocabulary", "'serves/stands as' instead of 'is'", "significance claim", "vague -ing tail",
            "negative parallelism", "em dash", "stock cover-letter line", "leftover placeholder"} <= signs
    assert check_text("Built an entity-resolution pipeline in Python that cut matching time from 6.5 days to minutes.") == []


def test_proofread_catches_basic_errors(env):
    from src.common.proofread import proofread
    bad = ("## Work\n"
           "- led a team  of four , and optimized the pipline\n"
           "- Cut costs by 94-97% from Jun 2025 - Now\n"
           "This is an long paragraph that has more than eight words and no stop\n")
    rules = {i["rule"] for i in proofread(bad)}
    assert {"bullet starts lower case", "bullet has no full stop", "double space", "space before punctuation",
            "American spelling (use British)", "spelling?", "hyphen in number range (use an en dash: 94–97%)",
            "hyphen in date range (use an en dash: Jun 2025 – Now)", "use 'a'", "sentence has no full stop"} <= rules
    us = [i for i in proofread("- Honorary research fellow in colorectal data.\n") if i["rule"].startswith("American")]
    assert us == [], "British words that start like US ones"
    assert {i["rule"] for i in proofread("- Built a color model to honor favorites.\n")} >= {"American spelling (use British)"}
    good = ("## Work\n- Optimised an LLM pipeline, cutting costs by 13% (Jun 2025 – Now).\n"
            "## Education\n- University College London, BSc Mathematics, 2011 – 2015\n")
    assert proofread(good) == []


def test_prepare_refuses_on_proofreading_errors(env):
    cli, tmp = env
    data = tmp / "data"
    ingest(cli)
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "match", JOB, "--no-jev")
    run(cli, "decide", JOB, "apply")
    run(cli, "generate", JOB)
    gid = next(p.name for p in (data / "generate_cv_cl" / JOB).iterdir() if p.name.startswith("gen-"))
    edited = tmp / "cv.md"
    edited.write_text("# Test Person\n## Work\n- optimized things without a full stop\n")
    run(cli, "review", JOB, gid, "--doc", "cv", "--ratings",
        "factual_accuracy=5,relevance=4,evidence_selection=4,impact=4,writing_style=4,overall=4",
        "--edited", str(edited), "--approve")
    with pytest.raises(SystemExit) as e:
        run(cli, "prepare", JOB)
    assert "Not ready to send" in str(e.value) and "American spelling" in str(e.value)
    assert not (data / "submit_application" / JOB / "ready").exists(), "nothing is written when checks fail"


def test_review_without_ratings(env):
    cli, tmp = env
    data = tmp / "data"
    ingest(cli)
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "match", JOB, "--no-jev")
    run(cli, "decide", JOB, "apply")
    run(cli, "generate", JOB)
    gid = next(p.name for p in (data / "generate_cv_cl" / JOB).iterdir() if p.name.startswith("gen-"))
    edited = tmp / "cv.md"
    edited.write_text("# Test Person\n- Edited.\n")
    run(cli, "review", JOB, gid, "--doc", "cv", "--edited", str(edited), "--approve")
    fb = json.loads(next((data / "review_cv_cl" / JOB).glob("*.json")).read_text())
    assert fb["approved"] and fb["ratings"] == {} and fb["preference_pair"]["chosen"].endswith(".edited.md")
    with pytest.raises(ValueError):  # some ratings but not all
        run(cli, "review", JOB, gid, "--doc", "cv", "--ratings", "overall=4")


def test_private_data_is_never_tracked():
    """CVs, cover letters, contact details and labels live in data/, which git must ignore."""
    import subprocess
    repo = Path(__file__).parent.parent
    ignored = lambda p: subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", p]).returncode == 0
    for p in ["data/generate_cv_cl/job/gen-1/cv_edited.md", "data/submit_application/job/ready/CV.pdf",
              "data/common/contact.json", "data/label_job/job.json", "private-data/generations/job/cv.md"]:
        assert ignored(p), f"{p} must be gitignored"
    tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "data", "private-data"],
                             capture_output=True, text=True).stdout.strip()
    assert tracked == "", f"private files are tracked: {tracked}"


def test_review_refuses_unedited_flagged_draft(env):
    cli, tmp = env
    data = tmp / "data"
    ingest(cli)
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "match", JOB, "--no-jev")
    run(cli, "decide", JOB, "apply")
    run(cli, "generate", JOB)
    gen = next(p for p in (data / "generate_cv_cl" / JOB).iterdir() if p.name.startswith("gen-"))
    meta = json.loads((gen / "meta.json").read_text())
    meta["documents"]["cv"]["claim_flags"] = [{"line": 3, "type": "unsupported_number", "value": "99%", "text": "x"}]
    (gen / "meta.json").write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="claim check flagged"):
        run(cli, "review", JOB, gen.name, "--doc", "cv", "--approve")
    edited = tmp / "cv.md"
    edited.write_text("# Test Person\n- Fixed.\n")
    run(cli, "review", JOB, gen.name, "--doc", "cv", "--edited", str(edited), "--approve")


def test_run_carries_on_when_one_job_fails(env, capsys, monkeypatch):
    cli, tmp = env
    ingest(cli)
    run(cli, "ingest", "other-job", "--jd", str(FIX / "jd.txt"), "--company", "Other", "--title", "Role")
    run(cli, "label", JOB, "apply", "--by", "tester", "--source", "test")
    run(cli, "label", "other-job", "skip", "--by", "tester", "--source", "test")
    real = cli.match_job

    def flaky(job_id, **kw):
        if job_id == JOB:
            raise TimeoutError("OpenRouter timed out")
        return real(job_id, **kw)
    monkeypatch.setattr(cli, "match_job", flaky)
    run(cli, "run", "--no-linkedin", "--no-jev")
    out = capsys.readouterr().out
    assert "FAILED TimeoutError" in out and "== dataset:" in out and "== waiting for you ==" in out
    assert cli.job_status("other-job") != "match", "the other job was matched"
    assert cli.job_status(JOB) == "match", "the failed job stays queued"


def test_kb_vectors_are_new_when_evidence_text_changes(env):
    import numpy as np
    from src.common import data_store as store
    from src.embed_jd_cv import embed_jd_cv as embed
    req = (np.zeros((1, 3)), ["r01"], ["req"])
    a = embed.save("job", "pred-1", "kb1", {"requirements": req, "evidence": (np.zeros((1, 3)), ["e1"], ["old claim"])})
    b = embed.save("job", "pred-2", "kb1", {"requirements": req, "evidence": (np.ones((1, 3)), ["e1"], ["edited claim"])})
    c = embed.save("job", "pred-3", "kb1", {"requirements": req, "evidence": (np.ones((1, 3)), ["e1"], ["edited claim"])})
    assert a["evidence"] != b["evidence"] and b["evidence"] == c["evidence"]
    assert np.load(store.DATA_DIR / b["evidence"])["vectors"].sum() == 3


def test_label_page_survives_placeholder_text_in_a_jd(env, tmp_path):
    cli, tmp = env
    jd = tmp_path / "jd.txt"
    jd.write_text((FIX / "jd.txt").read_text() + "\nOdd text: __TERMS__ and __BUILT__.\n")
    run(cli, "ingest", "odd-job", "--jd", str(jd), "--company", "Odd", "--title", "Role")
    from src.label_job import build_review_jd_html
    out, n = build_review_jd_html.build()
    page = open(out).read()
    assert n == 1 and "Odd text: __TERMS__ and __BUILT__." in page
    assert page.count('<script id="terms" type="application/json">__TERMS__') == 0
