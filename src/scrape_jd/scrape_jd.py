"""Step: scrape. Save job descriptions to data/scrape_jd/.

  - Save one JD by hand (`ingest`), or
  - fetch the job pages found by LinkedIn search runs (`scrape`) and save each JD.
    Every search run's unsaved jobs stay queued until scraped, newest run first.

Saved as data/scrape_jd/jd/<job_id>.txt (the text, unchanged) plus an entry in
data/scrape_jd/job.json. The job id is <company>_<role>=<uuid>, e.g.
acme_data-scientist=3f2a9c1e-... Scrape runs are logged in data/scrape_jd/runs/.

LinkedIn pages are opened one at a time with a 7-10 s pause, never in parallel.
A run stops early, keeping what it has, if LinkedIn asks you to sign in again
or rate-limits.
"""
import re
import uuid
import asyncio

from ..common import data_store as store
from ..common import linkedin_browser


# ── Save a job description ────────────────────────────────────────────────

def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def new_job_id(company: str, title: str) -> str:
    """<company>_<role>=<uuid>. Every ingested JD (manual or scraped) gets one."""
    return f"{slug(company)}_{slug(title)}={uuid.uuid4()}"


def jd_path(job_id: str):
    return store.path("scrape_jd", "jd", f"{job_id}.txt")


def load_registry() -> dict:
    """job.json: job id -> metadata, for every ingested job."""
    p = store.path("scrape_jd", "job.json")
    return store.read_json(p) if p.exists() else {}


LINKEDIN_FIELDS = ("search", "search_run_id", "posted_date", "applicant_count")


def linkedin_job_id(url: str | None) -> str | None:
    """'https://www.linkedin.com/jobs/view/4123456789/?trk=x' -> '4123456789'."""
    m = re.search(r"/jobs/view/(\d+)", url or "")
    return m.group(1) if m else None


def ingested_linkedin_ids() -> set[str]:
    """LinkedIn job ids already saved, so search and scrape never fetch a job twice."""
    return {i for j in load_registry().values() if (i := linkedin_job_id(j.get("source_url")))}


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
    # scraped jobs also keep where they came from
    job.update({k: meta[k] for k in LINKEDIN_FIELDS if meta.get(k)})
    registry = load_registry()
    registry[job_id] = job
    store.write_json(store.path("scrape_jd", "job.json"), registry, overwrite=True)
    return job


def load_job(job_id: str) -> tuple[dict, str]:
    return load_registry()[job_id], jd_path(job_id).read_text()


# ── Scrape LinkedIn job pages ─────────────────────────────────────────────

def job_scraper(page):
    from linkedin_scraper import JobScraper
    return JobScraper(page)


def stop_errors() -> tuple:
    try:
        from linkedin_scraper import AuthenticationError, RateLimitError
        return AuthenticationError, RateLimitError
    except ImportError:
        return ()


async def fetch(page, todo: list[tuple[str, str]], make_scraper=job_scraper,
                pause=linkedin_browser.pause) -> tuple[list, str | None]:
    """todo: (url, search name). Returns ([(url, search, Job | error text)], stop reason)."""
    out, scraper, stops = [], make_scraper(page), stop_errors()
    for i, (url, search) in enumerate(todo):
        if i:
            await pause()
        try:
            job = await scraper.scrape(url)
        except stops as e:
            return out, f"{type(e).__name__}: {e}"
        except Exception as e:  # one bad page shouldn't end the run
            job = f"{type(e).__name__}: {e}"
        if linkedin_browser.signed_out(getattr(page, "url", "")):
            return out, linkedin_browser.SIGN_IN_AGAIN  # this job stays queued for the next run
        out.append((url, search, job))
    return out, None


def clean(text: str) -> str:
    """Drop the page's trailing 'show more' button text."""
    return re.sub(r"\s*(…|\.\.\.)\s*(see |show )?more\s*$", "", text, flags=re.I).rstrip() + "\n"


def queued(run_id: str | None = None) -> list[tuple[str, str, str]]:
    """Job URLs from search runs that aren't saved yet: (url, search name, search run id).
    Every search run counts, newest first, so a job left over by an earlier run
    is never dropped. One entry per LinkedIn job. run_id: only that run."""
    folder = store.path("search_jobs", "runs", "x").parent
    if run_id:
        runs = [store.read_json(folder / f"{run_id}.json")]
    else:
        runs = [store.read_json(p) for p in sorted(folder.glob("*.json"), reverse=True)] if folder.exists() else []
    if not runs:
        raise SystemExit("No search run yet. Run: uv run python -m src search")
    done, out = ingested_linkedin_ids(), []
    for r in runs:
        for res in r["results"]:
            for u in res["new_urls"]:
                jid = linkedin_job_id(u)
                if jid and jid not in done:
                    done.add(jid)
                    out.append((u, res["name"], r["run_id"]))
    return out


def run(run_id: str | None = None, max_jobs: int = 25, open_page=linkedin_browser.open_page,
        make_scraper=job_scraper, pause=linkedin_browser.pause) -> dict:
    pending = queued(run_id)
    todo = pending[:max_jobs]
    run_of = {u: rid for u, _, rid in todo}

    async def go():
        async with open_page() as page:
            return await fetch(page, [(u, name) for u, name, _ in todo], make_scraper, pause)

    fetched, stopped = asyncio.run(go()) if todo else ([], None)
    saved, failed = [], []
    for url, name, job in fetched:
        if isinstance(job, str) or not (job.job_description or "").strip():
            failed.append({"url": url, "reason": job if isinstance(job, str) else "no description"})
            continue
        rec = ingest(None, clean(job.job_description), {
            "company": job.company or "unknown", "title": job.job_title or "unknown",
            "source_url": url, "location": job.location, "source": "linkedin",
            "search": name, "search_run_id": run_of[url],
            "posted_date": job.posted_date, "applicant_count": job.applicant_count})
        saved.append(rec["job_id"])

    scrape_id = store.new_id("scrape")
    record = {"scrape_id": scrape_id, "search_run_ids": sorted(set(run_of.values())), "created_at": store.now(),
              "code_version": store.git_rev(store.REPO_DIR), "asked": len(todo),
              "saved": saved, "failed": failed, "stopped_early": stopped,
              "left_for_next_run": len(pending) - len(fetched),
              "guard_blocked": list(linkedin_browser.blocked)}
    store.write_json(store.path("scrape_jd", "runs", f"{scrape_id}.json"), record)
    return record
