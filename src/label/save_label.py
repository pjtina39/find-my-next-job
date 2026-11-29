"""The human apply/skip label, saved before any model runs.

Saved in data/label/<job_id>.json. Model code (scrape, match, embedding,
generate) never imports this module: only evaluate reads label values.
"""
from ..common import data_store as store


def label_path(job_id: str):
    return store.path("label", f"{job_id}.json")


def save_label(job_id: str, value: str, decided_by: str, source: str) -> dict:
    assert value in ("apply", "skip"), "label must be apply or skip"
    p = label_path(job_id)
    record = {
        "label_id": f"lbl-{job_id}-001",
        "job_id": job_id,
        "label_type": "apply_decision",
        "value": value,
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


def read(job_id: str) -> dict:
    """The label value. Only compare_with_label.py calls this; model code never does."""
    return store.read_json(label_path(job_id))
