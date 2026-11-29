"""Sentence embeddings with SBERT (sentence-transformers), and where they are kept.

The model downloads from Hugging Face on first use (about 90 MB for the
default), then runs locally on CPU. Change it with FMNJ_EMBED_MODEL.

Saved for later classifier training (data/embed_jd_cv/):
  <job_id>/<prediction_id>.npz        one vector per JD requirement
  _kb/<kb_version>__<model>.npz        one vector per KB evidence record (once per KB version)
Each .npz holds vectors, ids, texts and the model name.
"""
import os

import re

import numpy as np

from ..common import data_store as store

MODEL_NAME = os.environ.get("FMNJ_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
_model = None


def encode(texts: list[str]) -> np.ndarray:
    """Return one unit-length vector per text, so dot product = cosine."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
    return np.asarray(_model.encode(texts, normalize_embeddings=True))


def _save(path, vecs, ids, texts) -> str:
    np.savez_compressed(path, vectors=np.asarray(vecs, dtype=np.float32), ids=np.array(ids),
                        texts=np.array(texts), model=np.array(MODEL_NAME))
    return str(path.relative_to(store.DATA_DIR))


def save(job_id: str, prediction_id: str, kb_version: str, vectors: dict) -> dict:
    """Store the JD requirement vectors, and the KB evidence vectors if this KB version is new."""
    out = {"requirements": _save(store.path("embed_jd_cv", job_id, f"{prediction_id}.npz"), *vectors["requirements"])}
    kb_file = store.path("embed_jd_cv", "_kb", f"{kb_version}__{re.sub(r'[^A-Za-z0-9.-]+', '-', MODEL_NAME)}.npz")
    out["evidence"] = str(kb_file.relative_to(store.DATA_DIR)) if kb_file.exists() else _save(kb_file, *vectors["evidence"])
    return out
