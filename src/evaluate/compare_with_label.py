"""Prediction-vs-label comparison. Saved in data/evaluate/<job_id>/.

This is the only module that reads label values. Labels are saved before
any prediction, and the comparison checks that order.

How 'consider' is handled:
  strict:  agree only if prediction == label
  lenient: 'consider' counts as agreeing with 'apply' (not with 'skip')
We report both. One job is one case, not an accuracy number.
"""
from ..common import data_store as store
from ..label import save_label as labels


def compare(prediction: dict) -> dict:
    label = labels.read(prediction["job_id"])
    if label["recorded_at"] > prediction["created_at"]:
        raise ValueError("Label was recorded after the prediction. Not a valid comparison.")
    pred, truth = prediction["recommendation"], label["value"]
    lenient = pred == truth or (pred == "consider" and truth == "apply")
    j = prediction.get("llm_judge") or {}
    judge_agree = None if j.get("p_yes") is None else (j["p_yes"] >= 0.5) == (truth == "apply")
    jev = prediction.get("jev") or {}
    jev_agree = None if jev.get("probability") is None else (jev["probability"] >= 0.5) == (truth == "apply")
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
        "agree_strict": pred == truth,
        "agree_lenient": lenient,
        "label_recorded_before_prediction": True,
        "compared_at": store.now(),
    }
