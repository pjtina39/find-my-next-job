"""Runs the pipeline: one step per folder in src/, each with one script.

  search_jobs -> scrape_jd -> label_job (you) -> match_jd + score_llm -> evaluate_match
  -> decide_apply (you) -> generate_cv_cl -> review_cv_cl (you)

`python -m src run` does every automatic step that is ready, then lists what
waits for you. Each step also has its own command (`python -m src <command> -h`).
"""
import argparse
import json
import os
import sys
from pathlib import Path

from .common import data_store as store, knowledge_base as kbmod
from .decide_apply import decide_apply
from .embed_jd_cv import embed_jd_cv
from .evaluate_match import evaluate_match
from .generate_cv_cl import generate_cv_cl
from .label_job import build_review_jd_html, label_job
from .match_jd import match_jd
from .review_cv_cl import review_cv_cl
from .score_llm import score_llm
from .scrape_jd import scrape_jd
from .search_jobs import search_jobs
from .submit_application import submit_application


def cmd_linkedin_login(a):
    import asyncio
    from .common import linkedin_browser
    print(f"Session saved to {asyncio.run(linkedin_browser.login())}")


def cmd_search(a):
    rec = search_jobs.run(days=a.days, only=a.only)
    for r in rec["results"]:
        print(f"  {r['name']}: {r['found']} found, {len(r['new_urls'])} new")
    print(f"{len(rec['new_urls'])} new job URLs -> data/search_jobs/runs/{rec['run_id']}.json")
    if rec["new_urls"]:
        print("Next: uv run python -m src scrape")


def cmd_scrape(a):
    rec = scrape_jd.run(run_id=a.run, max_jobs=a.max)
    print(f"Saved {len(rec['saved'])} jobs, {len(rec['failed'])} failed, {rec['left_for_next_run']} left for next run")
    for job_id in rec["saved"]:
        print(f"  {job_id}")
    for f in rec["failed"]:
        print(f"  failed {f['url']}: {f['reason'][:80]}")
    if rec["stopped_early"]:
        print(f"Stopped early: {rec['stopped_early']}. Run linkedin-login again if LinkedIn asked you to sign in.")
    if rec["saved"]:
        print("Next: label each job (uv run python -m src label JOB_ID apply|skip ...) before matching")


def cmd_ingest(a):
    meta = {"company": a.company, "title": a.title, "source_url": a.url,
            "requisition_id": a.req_id, "location": a.location}
    job = scrape_jd.ingest(a.job_id, Path(a.jd).read_text(), meta)
    print(f"Saved job {job['job_id']} to {scrape_jd.jd_path(job['job_id'])}")


def cmd_label(a):
    label_job.save_label(a.job_id, a.value, a.by, a.source)
    print(f"Label saved for {a.job_id}: {a.value}")


def cmd_label_page(a):
    out, n = build_review_jd_html.build(open_browser=a.open)
    print(f"{n} unlabelled job(s) -> {out}")
    if n:
        print("Choose apply/skip, click 'Download answers', then: uv run python -m src label-import ~/Downloads/labels-<time>.json")


def cmd_label_import(a):
    r = label_job.import_answers(a.file)
    print(f"Saved {len(r['saved'])} label(s)")
    for j in r["saved"]:
        print(f"  {j}: {label_job.read(j)['value']}")
    if r["already_labelled"]:
        print(f"Already labelled, not changed: {r['already_labelled']}")
    if r["unknown_job"]:
        print(f"No such job, ignored: {r['unknown_job']}")


def cmd_prepare(a):
    files = submit_application.prepare(a.job_id, allow_issues=a.allow_issues)
    issues = files.pop("issues_allowed")
    print("Upload-ready files (contact details filled in, proofread):")
    for d, f in files.items():
        print(f"  {d}: {f}")
    if issues:
        print(f"Made despite {len(issues)} flagged issue(s) (--allow-issues):")
        for i in issues:
            print(f"  {i}")
    print("Send them, then: submit JOB_ID --method ... --status ...")


def cmd_submit(a):
    rec = submit_application.record(a.job_id, a.method, a.status, a.confirmation or "", a.note or "", a.by)
    print(f"Submission recorded: {rec['submission_id']} ({rec['method']}, {rec['status']}), outcome pending")
    for d, info in rec["documents"].items():
        print(f"  {d}: {info['sent_file']}")


def cmd_proofread(a):
    from .common import proofread
    total = 0
    for f in a.files:
        issues = proofread.proofread(Path(f).read_text())
        total += len(issues)
        print(f"{f}: {len(issues)} issue(s)")
        for i in issues:
            print(f"  line {i['line']}: {i['rule']}: {i['detail']}")
    if total:
        print("A false spelling alarm? Add the word to data/common/dictionary.txt (one per line).")


def cmd_pdf(a):
    out = a.out or str(Path(a.file).with_suffix(".pdf"))
    kind = "cover_letter" if "cover" in Path(a.file).name else "cv"
    print(submit_application.render_pdf(Path(a.file).read_text(), out, kind=kind))


def cmd_check_writing(a):
    from .common import writing_check
    total = 0
    for f in a.files:
        hits = writing_check.check_text(Path(f).read_text())
        total += len(hits)
        print(f"{f}: {len(hits)} sign(s) of AI writing")
        for h in hits:
            print(f"  line {h['line']}: {h['sign']}: {h['match']!r}")
    if total:
        print("Reread each one (skills/application-writing/humanize.md). Literal uses can stay.")


def cmd_export(a):
    path, n = evaluate_match.export_dataset()
    print(f"{n} labelled job(s) -> {path}")


def match_job(job_id, jev=True, judge_model=None, cv_file=None, kb=None):
    """match_jd + score_llm + evaluate_match for one labelled job. Returns (prediction, comparison, reqs, problems)."""
    if not label_job.label_exists(job_id):
        sys.exit("Save the human label first (fmnj label). Labels must exist before inference.")
    if jev and not os.environ.get("OPENROUTER_API_KEY"):
        sys.exit("Jev needs OPENROUTER_API_KEY. Set it, or pass --no-jev to skip the Jev score.")
    kb = kb or kbmod.load()
    job, jd = scrape_jd.load_job(job_id)
    reqs = match_jd.extract(jd, kb)
    problems = match_jd.validate(reqs)
    store.write_json(store.path("match_jd", "requirements", f"{job_id}.json"),
                     {"job_id": job_id, "extracted_at": store.now(), "method": "rules-v0.1",
                      "requirements": reqs, "problems": problems}, overwrite=True)

    vectors = {}
    pred = match_jd.predict(job, reqs, kb, vectors)
    pred["prediction_id"] = store.new_id("pred")
    pred["embedding_files"] = embed_jd_cv.save(job_id, pred["prediction_id"], kb["version"], vectors)
    pred["created_at"] = store.now()
    pred["code_version"] = store.git_rev(store.REPO_DIR)
    pred["inputs"] = ["data/scrape_jd/jd/<job_id>.txt", "career-knowledge-base"]  # labels are never inputs
    if jev:
        pred["jev"] = score_llm.predict(jd, *score_llm.profile_from_kb(kb))
    if judge_model:
        cv = Path(cv_file).read_text() if cv_file else score_llm.cv_from_kb(kb)
        pred["llm_judge"] = score_llm.judge(jd, cv, judge_model)
        pred["llm_judge"]["cv_source"] = cv_file or "built from KB (non-sensitive evidence)"
    store.write_json(store.path("match_jd", "predictions", job_id, f"{pred['prediction_id']}.json"), pred)

    cmp = evaluate_match.compare(pred)
    store.write_json(store.path("evaluate_match", job_id, f"{pred['prediction_id']}.json"), cmp)
    return pred, cmp, reqs, problems


def cmd_match(a):
    kb = kbmod.load()
    pred, cmp, reqs, problems = match_job(a.job_id, a.jev, a.judge_model, a.cv, kb)
    print(kbmod.summary(kb))
    print(f"{len(reqs)} requirements, {len(problems)} extraction warnings")
    print(f"Fit {pred['fit_score']} -> {pred['recommendation']}  counts={pred['counts']}")
    if pred["missing_required"]:
        print(f"Required items with no evidence (apply is capped at consider): {pred['missing_required']}")
    if "llm_judge" in pred:
        j = pred["llm_judge"]
        print(f"LLM judge ({j['model']}): answer={j['answer']!r} p_yes={j['p_yes']} {j['note']}")
    if "jev" in pred:
        j = pred["jev"]
        print(f"Jev ({j['model']}): p_shortlist={j['probability']} cost=${j['cost']} latency={j['latency_s']}s")
    print(f"Label {cmp['label']}: strict agree={cmp['agree_strict']}, lenient agree={cmp['agree_lenient']}")
    print(f"Prediction {pred['prediction_id']}")


def latest_prediction(job_id):
    p = store.latest(store.path("match_jd", "predictions", job_id, "x").parent)
    if not p:
        sys.exit("No prediction yet. Run fmnj match first.")
    return store.read_json(p)


def cmd_decide(a):
    pred = latest_prediction(a.job_id)
    rec = decide_apply.save_decision(a.job_id, pred["prediction_id"], a.value, a.reason, a.fit, a.pref)
    print(f"Decision saved: {rec['decision']} ({rec['decision_id']})")


def cmd_generate(a):
    d = decide_apply.latest_decision(a.job_id)
    if not d or d["decision"] != "apply":
        sys.exit("Documents are only generated after a human 'apply' decision (fmnj decide).")
    kb = kbmod.load()
    job, jd = scrape_jd.load_job(a.job_id)
    meta = generate_cv_cl.generate(job, jd, kb, latest_prediction(a.job_id),
                             "file" if a.from_file else a.llm, a.model, a.allow_sensitive,
                             a.from_file, replace=not a.keep_previous)
    print(f"Generation {meta['generation_id']}")
    if meta.get("replaced"):
        print(f"  moved {len(meta['replaced'])} earlier unreviewed draft(s) to data/generate_cv_cl/<job>/_replaced/")
    if meta.get("replace_skipped"):
        print(f"  {meta['replace_skipped']}")
    for kind, doc in meta["documents"].items():
        print(f"  {kind}: {len(doc['evidence_ids'])} evidence ids, {len(doc['claim_flags'])} flags")
        for f in doc["claim_flags"]:
            print(f"    [{f['type']}] {f['text'][:90]}")


def cmd_review(a):
    ratings = {k: int(v) for k, v in (kv.split("=") for kv in a.ratings.split(","))} if a.ratings else {}
    rec = review_cv_cl.save_feedback(a.job_id, a.gen_id, a.doc, ratings, a.comment or "",
                               a.error or [], a.edited, a.approve)
    print(f"Feedback saved: {rec['feedback_id']} approved={rec['approved']}")


def cmd_show(a):
    """List the saved records for a job, step by step (data/<step>/...)."""
    places = [("label_job", store.DATA_DIR / "label_job", f"{a.job_id}.json"),
              ("match_jd/requirements", store.DATA_DIR / "match_jd" / "requirements", f"{a.job_id}.json"),
              ("match_jd/predictions", store.DATA_DIR / "match_jd" / "predictions" / a.job_id, "*"),
              ("evaluate_match", store.DATA_DIR / "evaluate_match" / a.job_id, "*"),
              ("decide_apply", store.DATA_DIR / "decide_apply" / a.job_id, "*"),
              ("generate_cv_cl", store.DATA_DIR / "generate_cv_cl" / a.job_id, "*"),
              ("review_cv_cl", store.DATA_DIR / "review_cv_cl" / a.job_id, "*"),
              ("submit_application", store.DATA_DIR / "submit_application" / a.job_id, "*")]
    for name, folder, pattern in places:
        items = sorted(p.name for p in folder.glob(pattern)) if folder.exists() else []
        print(f"{name}: {items or '-'}")


def has_records(*parts) -> bool:
    folder = store.DATA_DIR.joinpath(*parts)
    return folder.exists() and any(p for p in folder.iterdir() if not p.name.startswith("_"))


def job_status(job_id: str) -> str:
    """The next step for a job: what the pipeline (or you) should do next."""
    if not label_job.label_exists(job_id):
        return "label"
    if not has_records("match_jd", "predictions", job_id):
        return "match"
    d = decide_apply.latest_decision(job_id)
    if not d:
        return "decide"
    if d["decision"] == "skip":
        return "done (skip)"
    if not has_records("generate_cv_cl", job_id):
        return "generate"
    if "cv" not in submit_application.approved_documents(job_id):
        return "review"
    if not submit_application.submitted(job_id):
        return "submit"
    return "done"


def cmd_run(a):
    """The whole pipeline: every automatic step that is ready, then what waits for you."""
    if a.linkedin:
        print("== search_jobs + scrape_jd ==")
        try:
            cmd_search(a)
            cmd_scrape(argparse.Namespace(run=None, max=a.max))
        except SystemExit as e:  # no approved searches, no session, no new URLs...
            print(f"  skipped: {e}")

    jev = a.jev and bool(os.environ.get("OPENROUTER_API_KEY"))
    if a.jev and not jev:
        print("  (OPENROUTER_API_KEY not set: matching without the Jev score)")
    jobs = sorted(scrape_jd.load_registry())
    ready = [j for j in jobs if job_status(j) == "match"]
    print(f"== match_jd + score_llm + evaluate_match: {len(ready)} labelled job(s) ==")
    kb = kbmod.load() if ready else None
    errors = []
    for job_id in ready:
        try:
            pred, cmp, _, _ = match_job(job_id, jev=jev, kb=kb)
        except Exception as e:  # a Jev timeout or a bad JD shouldn't stop the other jobs
            errors.append(job_id)
            print(f"  {job_id}: FAILED {type(e).__name__}: {e}")
            continue
        jev_p = (pred.get("jev") or {}).get("probability")
        print(f"  {job_id}: fit {pred['fit_score']} -> {pred['recommendation']}, Jev {jev_p}, label {cmp['label']}")
    if errors:
        print(f"  {len(errors)} job(s) failed and stay in the match queue: run again, or match JOB_ID to see the error")

    ranked = []
    for job_id in jobs:
        p = store.latest(store.path("match_jd", "predictions", job_id, "x").parent)
        if p:  # only labelled jobs have predictions, so this never shows a score before your label
            pr = store.read_json(p)
            ranked.append((pr["fit_score"], (pr.get("jev") or {}).get("probability"), label_job.read(job_id)["value"], job_id))
    if ranked:
        print("== ranked by fit (labelled jobs; nothing is dropped by threshold) ==")
        for fit, jev_p, lbl, job_id in sorted(ranked, key=lambda r: -r[0]):
            print(f"  fit {fit:.3f}  Jev {jev_p if jev_p is not None else '-':<6}  label {lbl:<6}  {job_id}")
    path, n = evaluate_match.export_dataset()
    print(f"== dataset: {n} labelled job(s) -> {path} ==")

    print("== waiting for you ==")
    todo = {"label": "label-page (read and choose in the browser), then label-import FILE",
            "decide": "decide JOB_ID apply|skip --fit 1-5 --pref 1-5",
            "generate": "generate JOB_ID (or tailor in a Claude session, then --from-file)",
            "review": "edit cv_edited.md / cover_letter_edited.md, then: review JOB_ID GEN_ID --doc cv --edited FILE --approve",
            "submit": "prepare JOB_ID, send the files, then: submit JOB_ID --method referral|company-site|... --status submitted|sent-to-referrer"}
    waiting = [(j, job_status(j)) for j in jobs]
    for step, how in todo.items():
        ids = [j for j, s in waiting if s == step]
        if ids:
            print(f"  {step} ({len(ids)}): {how}")
            for j in ids:
                print(f"    {j}")
    if not any(s in todo for _, s in waiting):
        print("  nothing")


def main(argv=None):
    p = argparse.ArgumentParser(prog="fmnj", description="Find My Next Job V0.1")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("run", help="the whole pipeline: automatic steps that are ready, then what waits for you")
    s.add_argument("--no-linkedin", dest="linkedin", action="store_false", help="skip LinkedIn search and scrape")
    s.add_argument("--days", type=int, default=7, help="search: jobs posted in the last N days (default 7)")
    s.add_argument("--only", nargs="+", metavar="NAME", help="search: run these searches even if not approved")
    s.add_argument("--max", type=int, default=25, help="scrape: at most this many job pages (default 25)")
    s.add_argument("--no-jev", dest="jev", action="store_false", help="match without the Jev score")
    s.set_defaults(f=cmd_run)

    s = sub.add_parser("linkedin-login", help="sign in to LinkedIn once in a browser; saves the session")
    s.set_defaults(f=cmd_linkedin_login)

    s = sub.add_parser("search", help="run approved LinkedIn searches; collect new job URLs")
    s.add_argument("--days", type=int, default=7, help="only jobs posted in the last N days (default 7)")
    s.add_argument("--only", nargs="+", metavar="NAME", help="run these searches even if not approved")
    s.set_defaults(f=cmd_search)

    s = sub.add_parser("scrape", help="fetch job pages from a search run and save each JD")
    s.add_argument("--run", help="only this search run id (default: every run's unsaved jobs, newest first)")
    s.add_argument("--max", type=int, default=25, help="at most this many job pages (default 25)")
    s.set_defaults(f=cmd_scrape)

    s = sub.add_parser("ingest", help="save a JD")
    s.add_argument("job_id", nargs="?", help="default: <company>_<role>=<uuid>")
    s.add_argument("--jd", required=True, help="text file with the JD")
    s.add_argument("--company", required=True); s.add_argument("--title", required=True)
    s.add_argument("--url"); s.add_argument("--req-id"); s.add_argument("--location")
    s.set_defaults(f=cmd_ingest)

    s = sub.add_parser("label", help="save the human apply/skip label BEFORE matching")
    s.add_argument("job_id"); s.add_argument("value", choices=list(label_job.VALUES))
    s.add_argument("--by", required=True); s.add_argument("--source", required=True)
    s.set_defaults(f=cmd_label)

    s = sub.add_parser("label-page", help="build a local page to read unlabelled JDs and choose apply/skip")
    s.add_argument("--no-open", dest="open", action="store_false", help="don't open it in the browser")
    s.set_defaults(f=cmd_label_page)

    s = sub.add_parser("label-import", help="save labels from the JSON downloaded from the label page")
    s.add_argument("file")
    s.set_defaults(f=cmd_label_import)

    s = sub.add_parser("match", help="extract requirements, score fit, compare with label")
    s.add_argument("job_id")
    s.add_argument("--no-jev", dest="jev", action="store_false",
                   help="skip the Jev score (Jev needs OPENROUTER_API_KEY)")
    s.add_argument("--judge-model", help="OpenRouter model id for the extra yes/no LLM judge (optional)")
    s.add_argument("--cv", help="CV text file for --judge-model; default builds one from the KB")
    s.set_defaults(f=cmd_match)

    s = sub.add_parser("decide", help="final human apply/skip after seeing the match")
    s.add_argument("job_id"); s.add_argument("value", choices=["apply", "skip"])
    s.add_argument("--reason", default=""); s.add_argument("--fit", type=int, help="1-5")
    s.add_argument("--pref", type=int, help="1-5")
    s.set_defaults(f=cmd_decide)

    s = sub.add_parser("generate", help="write CV and cover letter")
    s.add_argument("job_id"); s.add_argument("--llm", choices=["anthropic", "openrouter"],
                                             help="default: extractive, no API")
    s.add_argument("--model", help="model id, required for openrouter; a label for --from-file")
    s.add_argument("--from-file", help="JSON with cv and cover_letter lines written elsewhere")
    s.add_argument("--allow-sensitive", action="store_true")
    s.add_argument("--keep-previous", action="store_true",
                   help="leave earlier drafts in place (default: move unreviewed ones to _replaced/; reviewed drafts never move)")
    s.set_defaults(f=cmd_generate)

    s = sub.add_parser("review", help="rate, edit and approve a document")
    s.add_argument("job_id"); s.add_argument("gen_id")
    s.add_argument("--doc", required=True, choices=list(review_cv_cl.RUBRICS))
    s.add_argument("--ratings", help="optional, e.g. factual_accuracy=5,relevance=4,... (all or none)")
    s.add_argument("--comment"); s.add_argument("--error", action="append", help="a factual error")
    s.add_argument("--edited", help="your edited version (markdown file)")
    s.add_argument("--approve", action="store_true")
    s.set_defaults(f=cmd_review)

    s = sub.add_parser("prepare", help="upload-ready files: contact details filled in, proofread, PDF")
    s.add_argument("job_id")
    s.add_argument("--allow-issues", action="store_true", help="make the files even if checks flag something")
    s.set_defaults(f=cmd_prepare)

    s = sub.add_parser("proofread", help="spelling, grammar and punctuation check (offline, British spelling)")
    s.add_argument("files", nargs="+"); s.set_defaults(f=cmd_proofread)

    s = sub.add_parser("pdf", help="export a markdown CV or cover letter as an A4 PDF (preview; placeholders stay)")
    s.add_argument("file"); s.add_argument("--out"); s.set_defaults(f=cmd_pdf)

    s = sub.add_parser("submit", help="record an application you sent (needs an approved CV review)")
    s.add_argument("job_id")
    s.add_argument("--method", required=True, choices=list(submit_application.METHODS))
    s.add_argument("--status", required=True, choices=list(submit_application.STATUSES))
    s.add_argument("--confirmation", help="application id, email subject, referrer's reply...")
    s.add_argument("--note"); s.add_argument("--by", default="me")
    s.set_defaults(f=cmd_submit)

    s = sub.add_parser("check-writing", help="flag signs of AI writing in text files (skills/application-writing/humanize.md)")
    s.add_argument("files", nargs="+")
    s.set_defaults(f=cmd_check_writing)

    s = sub.add_parser("export-dataset", help="one row per labelled job (label + model features) for future training")
    s.set_defaults(f=cmd_export)

    s = sub.add_parser("show", help="list saved records for a job")
    s.add_argument("job_id"); s.set_defaults(f=cmd_show)

    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
