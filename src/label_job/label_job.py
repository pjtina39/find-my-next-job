"""The human apply/skip label, saved before any model runs.

Saved in data/label_job/<job_id>.json. Model code (scrape, match, embedding,
generate) never imports this module: only evaluate reads label values.
"""
from pathlib import Path

from ..common import data_store as store

VALUES = ("apply", "skip", "unsure")  # unsure: reviewed, but no call yet; still a label


def label_path(job_id: str):
    return store.path("label_job", f"{job_id}.json")


def save_label(job_id: str, value: str, decided_by: str, source: str, reason: str = "",
               fit: int | None = None, interest: int | None = None) -> dict:
    """fit: 1-5, how qualified you think you are. interest: 1-5, how much you want it.
    Both optional and kept separate from apply/skip."""
    assert value in VALUES, f"label must be one of {VALUES}"
    for r in (fit, interest):
        assert r is None or 1 <= r <= 5, "ratings must be 1-5"
    p = label_path(job_id)
    record = {
        "label_id": f"lbl-{job_id}-001",
        "job_id": job_id,
        "label_type": "apply_decision",
        "value": value,
        "reason": reason,
        "qualification_fit_rating": fit,
        "interest_rating": interest,
        "recorded_at": store.now(),
        "provenance": {"source": source, "decided_by": decided_by,
                       "established_before_inference": True},
        "semantics": "Personal application preference. Not proof of fit or hiring success.",
        "model_input_policy": "excluded",
    }
    return store.write_json(p, record) and record


def label_exists(job_id: str) -> bool:
    """Used by the pipeline to enforce 'label first'. Does not read the value."""
    return label_path(job_id).exists()


def import_answers(path: str) -> dict:
    """Save labels from the JSON downloaded from the review page (build_review_jd_html.py).
    Labels are write-once: a job that already has one is skipped, never overwritten."""
    from ..scrape_jd import scrape_jd
    known = scrape_jd.load_registry()
    answers = store.read_json(path)
    saved, skipped, unknown = [], [], []
    for a in answers["answers"]:
        if a.get("label") not in VALUES:
            continue  # undecided: stays unlabelled
        if a["job_id"] not in known:
            unknown.append(a["job_id"])
            continue
        if label_exists(a["job_id"]):
            skipped.append(a["job_id"])
            continue
        save_label(a["job_id"], a["label"], answers.get("decided_by") or "me",
                   f"review page, read JD before matching ({Path(path).name})",
                   a.get("reason", ""), a.get("fit"), a.get("interest"))
        saved.append(a["job_id"])
    return {"saved": saved, "already_labelled": skipped, "unknown_job": unknown}


def read(job_id: str) -> dict:
    """The label value. Only evaluate_match.py calls this; model code never does."""
    return store.read_json(label_path(job_id))
