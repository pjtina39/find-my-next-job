"""The final human apply/skip decision, after seeing the match.
Saved in data/decide_apply/<job_id>/. Separate from the pre-inference label."""
from ..common import data_store as store


def save_decision(job_id: str, prediction_id: str, decision: str, reason: str,
                  fit_rating: int | None, preference_rating: int | None) -> dict:
    """Final human apply/skip after seeing the prediction. Separate from the pre-inference label."""
    assert decision in ("apply", "skip")
    rec = {
        "decision_id": store.new_id("dec"),
        "job_id": job_id,
        "prediction_id": prediction_id,
        "decision": decision,
        "reason": reason,
        "qualification_fit_rating": fit_rating,     # 1-5, human view of fit
        "personal_preference_rating": preference_rating,  # 1-5, how much she wants it
        "decided_at": store.now(),
    }
    store.write_json(store.path("decide_apply", job_id, f"{rec['decision_id']}.json"), rec)
    return rec


def latest_decision(job_id: str) -> dict | None:
    p = store.latest(store.path("decide_apply", job_id, "x").parent)
    return store.read_json(p) if p else None
