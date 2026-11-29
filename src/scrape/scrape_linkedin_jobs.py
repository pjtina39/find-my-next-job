"""Fetch the job pages found by a search run and save each JD with ingest_job.

Reads  data/search/runs/<run_id>.json   (default: the latest run)
Writes data/scrape/jd/<job_id>.txt + data/scrape/job.json   (one entry per job)
       data/scrape/runs/<scrape_id>.json   (what was saved, skipped or failed)

One page at a time with a pause between pages: never in parallel on your
LinkedIn account. Stops early, keeping what it has, if LinkedIn asks you to
sign in again or rate-limits.
"""
import asyncio
import re

from ..common import data_store as store
from ..common import linkedin_browser
from . import ingest_job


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
            out.append((url, search, await scraper.scrape(url)))
        except stops as e:
            return out, f"{type(e).__name__}: {e}"
        except Exception as e:  # one bad page shouldn't end the run
            out.append((url, search, f"{type(e).__name__}: {e}"))
    return out, None


def clean(text: str) -> str:
    """Drop the page's trailing 'show more' button text."""
    return re.sub(r"\s*(…|\.\.\.)\s*(see |show )?more\s*$", "", text, flags=re.I).rstrip() + "\n"


def run(run_id: str | None = None, max_jobs: int = 25, open_page=linkedin_browser.open_page,
        make_scraper=job_scraper, pause=linkedin_browser.pause) -> dict:
    from ..search import search_linkedin_jobs as search
    search_run = store.read_json(store.path("search", "runs", f"{run_id}.json")) if run_id else search.latest_run()
    if not search_run:
        raise SystemExit("No search run yet. Run: uv run python -m src search")

    done = ingest_job.ingested_linkedin_ids()
    pending = [(u, r["name"]) for r in search_run["results"] for u in r["new_urls"]
               if ingest_job.linkedin_job_id(u) not in done]
    todo = pending[:max_jobs]

    async def go():
        async with open_page() as page:
            return await fetch(page, todo, make_scraper, pause)

    fetched, stopped = asyncio.run(go()) if todo else ([], None)
    saved, failed = [], []
    for url, name, job in fetched:
        if isinstance(job, str) or not (job.job_description or "").strip():
            failed.append({"url": url, "reason": job if isinstance(job, str) else "no description"})
            continue
        rec = ingest_job.ingest(None, clean(job.job_description), {
            "company": job.company or "unknown", "title": job.job_title or "unknown",
            "source_url": url, "location": job.location, "source": "linkedin",
            "search": name, "search_run_id": search_run["run_id"],
            "posted_date": job.posted_date, "applicant_count": job.applicant_count})
        saved.append(rec["job_id"])

    scrape_id = store.new_id("scrape")
    record = {"scrape_id": scrape_id, "search_run_id": search_run["run_id"], "created_at": store.now(),
              "code_version": store.git_rev(store.REPO_DIR), "asked": len(todo),
              "saved": saved, "failed": failed, "stopped_early": stopped,
              "left_for_next_run": len(pending) - len(fetched),
              "guard_blocked": list(linkedin_browser.blocked)}
    store.write_json(store.path("scrape", "runs", f"{scrape_id}.json"), record)
    return record
