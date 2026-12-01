"""Document ratings, edits and approval. Saved in data/review_cv_cl/<job_id>/.

Rubrics are in docs/rubrics.md. Ratings are 1-5.
A document cannot be approved while it has known factual errors,
whatever its overall score. An unedited draft also can't be approved while
the claim check flagged it (a number not in the evidence, a line with no
evidence, a TODO): fix it in an edited file first.
"""
import hashlib
from pathlib import Path

from ..common import data_store as store

# claim-check flags that block approving the draft as generated (ai_sign is a style flag)
BLOCKING_FLAGS = ("unsupported_number", "no_evidence", "unknown_evidence", "todo", "sensitive",
                  "unconfirmed_narrative")

RUBRICS = {
    "cv": ["factual_accuracy", "relevance", "evidence_selection", "impact", "writing_style", "overall"],
    "cover_letter": ["factual_accuracy", "relevance", "personalisation", "writing_style", "overall"],
}


def save_feedback(job_id: str, gen_id: str, doc: str, ratings: dict, comment: str,
                  factual_errors: list[str], edited_file: str | None, approve: bool) -> dict:
    assert doc in RUBRICS, f"doc must be one of {list(RUBRICS)}"
    # Ratings are optional: the edited file and its diff are the main feedback.
    # If any are given, give them all, so they stay comparable across reviews.
    missing = [k for k in RUBRICS[doc] if k not in ratings]
    if ratings and missing:
        raise ValueError(f"Missing ratings: {missing}")
    if any(not 1 <= v <= 5 for v in ratings.values()):
        raise ValueError("Ratings must be 1-5.")

    gen_dir = store.DATA_DIR / "generate_cv_cl" / job_id / gen_id
    if not gen_dir.exists():  # a replaced draft can still be reviewed
        gen_dir = store.DATA_DIR / "generate_cv_cl" / job_id / "_replaced" / gen_id
    meta = store.read_json(gen_dir / "meta.json")
    original = (gen_dir / f"{doc}.md").read_text()

    fb_id = store.new_id("fb")
    edited_rel = None
    if edited_file:
        edited = Path(edited_file).read_text()
        edited_rel = f"{doc}.{fb_id}.edited.md"
        (gen_dir / edited_rel).write_text(edited)

    if approve and (factual_errors or ratings.get("factual_accuracy", 5) < 5) and not edited_file:
        raise ValueError("Factual errors must be fixed before approval. Pass an edited file.")
    flagged = [f for f in meta["documents"][doc].get("claim_flags", []) if f["type"] in BLOCKING_FLAGS]
    if approve and flagged and not edited_file:
        raise ValueError(f"The claim check flagged {len(flagged)} line(s) in this draft "
                         f"({', '.join(sorted({f['type'] for f in flagged}))}). Fix them in an edited file "
                         "and pass --edited.")

    rec = {
        "feedback_id": fb_id,
        "job_id": job_id,
        "generation_id": gen_id,
        "document": doc,
        "ratings": ratings,
        "comment": comment,
        "factual_errors": factual_errors,
        "original_sha256": sha(original),
        "edited_file": edited_rel,
        "preference_pair": ({"chosen": edited_rel, "rejected": f"{doc}.md"} if edited_rel else None),
        "approved": approve,
        "approved_file": (edited_rel or f"{doc}.md") if approve else None,
        "evidence_ids": meta["documents"][doc]["evidence_ids"],
        "kb_version": meta["kb_version"],
        "generator": meta["generator"],
        "model": meta["model"],
        "prompt_version": meta["prompt_version"],
        "created_at": store.now(),
    }
    store.write_json(store.path("review_cv_cl", job_id, f"{fb_id}.json"), rec)
    return rec


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()
