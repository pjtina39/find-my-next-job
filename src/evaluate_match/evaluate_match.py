"""Prediction-vs-label comparison. Saved in data/evaluate_match/<job_id>/.

This is the only module that reads label values. Labels are saved before
any prediction, and the comparison checks that order.

How 'consider' is handled:
  strict:  agree only if prediction == label
  lenient: 'consider' counts as agreeing with 'apply' (not with 'skip')
We report both. One job is one case, not an accuracy number.
"""
from ..common import data_store as store
from ..label_job import label_job as labels


def compare(prediction: dict) -> dict:
    label = labels.read(prediction["job_id"])
    if label["recorded_at"] > prediction["created_at"]:
        raise ValueError("Label was recorded after the prediction. Not a valid comparison.")
    pred, truth = prediction["recommendation"], label["value"]
    sure = truth in ("apply", "skip")  # an 'unsure' label can't agree or disagree
    lenient = (pred == truth or (pred == "consider" and truth == "apply")) if sure else None
    j = prediction.get("llm_judge") or {}
    judge_agree = None if j.get("p_yes") is None or not sure else (j["p_yes"] >= 0.5) == (truth == "apply")
    jev = prediction.get("jev") or {}
    jev_agree = None if jev.get("probability") is None or not sure else (jev["probability"] >= 0.5) == (truth == "apply")
    return {
        "job_id": prediction["job_id"],
        "judge_p_yes": j.get("p_yes"),
        "judge_agree": judge_agree,   # p_yes >= 0.5 counts as apply
        "jev_probability": jev.get("probability"),
        "jev_agree": jev_agree,       # probability >= 0.5 counts as apply
        "prediction_id": prediction["prediction_id"],
        "label_id": label["label_id"],
        "predicted": pred,
        "label": truth,
        "agree_strict": (pred == truth) if sure else None,
        "agree_lenient": lenient,
        "label_recorded_before_prediction": True,
        "compared_at": store.now(),
    }


def export_dataset() -> tuple[str, int]:
    """One row per labelled job: the human label and the model features, for a future classifier.
    Writes data/evaluate_match/dataset.jsonl (rebuilt each time from the saved records)."""
    import json
    rows = []
    for lp in sorted(store.path("label_job", "x").parent.glob("*.json")):
        label = store.read_json(lp)
        job_id = label["job_id"]
        pp = store.latest(store.path("match_jd", "predictions", job_id, "x").parent)
        pred = store.read_json(pp) if pp else {}
        dp = store.latest(store.path("decide_apply", job_id, "x").parent)
        decision = store.read_json(dp) if dp else {}
        reqs = [r for r in pred.get("requirements", []) if r.get("score") is not None]
        by_type = {t: [r["score"] for r in reqs if r["type"] == t] for t in ("required", "responsibility", "preferred")}
        rows.append({
            "job_id": job_id,
            "label": label["value"], "label_reason": label.get("reason", ""),
            "label_fit": label.get("qualification_fit_rating"), "label_interest": label.get("interest_rating"),
            "label_recorded_at": label["recorded_at"],
            "prediction_id": pred.get("prediction_id"),
            "fit_score": pred.get("fit_score"), "recommendation": pred.get("recommendation"),
            "n_requirements": len(reqs), "n_missing_required": len(pred.get("missing_required", [])),
            "mean_required": avg(by_type["required"]), "mean_responsibility": avg(by_type["responsibility"]),
            "mean_preferred": avg(by_type["preferred"]), "max_score": max((r["score"] for r in reqs), default=None),
            "counts": pred.get("counts"),
            "jev_probability": (pred.get("jev") or {}).get("probability"),
            "judge_p_yes": (pred.get("llm_judge") or {}).get("p_yes"),
            "embedding_files": pred.get("embedding_files"),
            "embed_model": pred.get("embed_model"), "method_version": pred.get("method_version"),
            "kb_version": pred.get("kb_version"),
            "final_decision": decision.get("decision"),
        })
    out = store.path("evaluate_match", "dataset.jsonl")
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return str(out), len(rows)


def avg(xs):
    return round(sum(xs) / len(xs), 4) if xs else None
