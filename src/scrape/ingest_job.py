"""Save a job description. Every JD, pasted by hand or scraped, lands in data/scrape/:
  jd/<job_id>.txt   the original text, unchanged
  job.json          metadata for every job, keyed by job id
The job id is <company>_<role>=<uuid>, e.g.
  acme_data-scientist=3f2a9c1e-...
"""
import re
import uuid

from ..common import data_store as store


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def new_job_id(company: str, title: str) -> str:
    """<company>_<role>=<uuid>. Every ingested JD (manual or scraped) gets one."""
    return f"{slug(company)}_{slug(title)}={uuid.uuid4()}"


def jd_path(job_id: str):
    return store.path("scrape", "jd", f"{job_id}.txt")


def load_registry() -> dict:
    """job.json: job id -> metadata, for every ingested job."""
    p = store.path("scrape", "job.json")
    return store.read_json(p) if p.exists() else {}


def ingest(job_id: str | None, jd_text: str, meta: dict) -> dict:
    """Save the raw JD and metadata. Refuses to overwrite an existing job.
    No job_id: one is made from company, title and a new uuid."""
    job_id = job_id or new_job_id(meta["company"], meta["title"])
    path = jd_path(job_id)
    if path.exists():
        raise FileExistsError(f"Job {job_id} already ingested.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(jd_text)
    job = {
        "job_id": job_id,
        "company": meta.get("company"),
        "title": meta.get("title"),
        "source_url": meta.get("source_url"),
        "requisition_id": meta.get("requisition_id"),
        "location": meta.get("location"),
        "source": meta.get("source", "manual"),
        "ingested_at": store.now(),
        "jd_file": f"jd/{job_id}.txt",
    }
    registry = load_registry()
    registry[job_id] = job
    store.write_json(store.path("scrape", "job.json"), registry, overwrite=True)
    return job


def load_job(job_id: str) -> tuple[dict, str]:
    return load_registry()[job_id], jd_path(job_id).read_text()
