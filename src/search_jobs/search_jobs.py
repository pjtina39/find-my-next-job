"""Run the approved boolean searches on LinkedIn and collect job URLs.

Reads  data/search_jobs/searches.json   (written by the job-search-boolean skill; you set "approved")
Writes data/search_jobs/runs/<run_id>.json   (URLs per search, and which are new)

Only URLs are collected here. scrape_jd/scrape_jd.py fetches the job pages.
A URL is "new" if it isn't already in data/scrape_jd/job.json and wasn't found by
an earlier search in the same run.
"""
import asyncio

from ..common import data_store as store
from ..common import linkedin_browser
from ..scrape_jd import scrape_jd


def searches_path():
    return store.path("search_jobs", "searches.json")


def approved_searches(only: list[str] | None = None) -> tuple[dict, list[dict]]:
    """The searches file and its approved searches (or the named ones, approved or not)."""
    if not searches_path().exists():
        raise SystemExit("No data/search_jobs/searches.json. Ask a Claude session to run the job-search-boolean skill.")
    file = store.read_json(searches_path())
    if only:
        chosen = [s for s in file["searches"] if s["name"] in only]
        missing = set(only) - {s["name"] for s in chosen}
        if missing:
            raise SystemExit(f"No search named {sorted(missing)} in searches.json")
    else:
        chosen = [s for s in file["searches"] if s.get("approved")]
        if not chosen:
            raise SystemExit('No approved searches. Set "approved": true in data/search_jobs/searches.json, or pass --only NAME.')
    return file, chosen


def search_scraper(page, days: int):
    """joeyism's JobSearchScraper, plus LinkedIn's 'posted in the last N days' filter (f_TPR)."""
    from linkedin_scraper import JobSearchScraper

    class RecentJobSearch(JobSearchScraper):
        def _build_search_url(self, keywords=None, location=None):
            return super()._build_search_url(keywords, location) + f"&f_TPR=r{days * 86400}"

        async def _extract_job_urls(self, limit):
            # LinkedIn's AI-powered search page (jobs/search-results, Nov 2026) puts the
            # job id in componentkey="job-card-component-ref-<id>". Older pages: the library's way.
            ids = await self.page.evaluate(CARD_IDS_JS)
            if ids:
                return [f"https://www.linkedin.com/jobs/view/{i}/" for i in ids[:limit]]
            return await super()._extract_job_urls(limit)

    return RecentJobSearch(page)


CARD_IDS_JS = """() => {
    const out = [];
    for (const el of document.querySelectorAll('[componentkey^="job-card-component-ref-"]')) {
        const id = el.getAttribute('componentkey').replace('job-card-component-ref-', '');
        if (/^\\d+$/.test(id) && !out.includes(id)) out.push(id);
    }
    return out;
}"""


async def collect(page, searches: list[dict], days: int, defaults: dict,
                  make_scraper=search_scraper, pause=linkedin_browser.pause) -> list[dict]:
    """One LinkedIn search per entry, one after another. Returns URLs per search."""
    seen = scrape_jd.ingested_linkedin_ids()
    results = []
    for i, s in enumerate(searches):
        if i:
            await pause()
        location = s.get("location") or defaults.get("location")
        limit = s.get("limit") or defaults.get("limit", 10)
        urls = await make_scraper(page, days).search(keywords=s["query"], location=location, limit=limit)
        new = []
        for u in urls:
            jid = scrape_jd.linkedin_job_id(u)
            if jid and jid not in seen:
                seen.add(jid)
                new.append(f"https://www.linkedin.com/jobs/view/{jid}/")
        results.append({"name": s["name"], "query": s["query"], "location": location,
                        "limit": limit, "found": len(urls), "urls": urls, "new_urls": new})
    return results


def run(days: int = 7, only: list[str] | None = None, open_page=linkedin_browser.open_page,
        make_scraper=search_scraper, pause=linkedin_browser.pause) -> dict:
    file, searches = approved_searches(only)

    async def go():
        async with open_page() as page:
            return await collect(page, searches, days, file.get("defaults", {}), make_scraper, pause)

    results = asyncio.run(go())
    run_id = store.new_id("search")
    record = {
        "run_id": run_id,
        "created_at": store.now(),
        "code_version": store.git_rev(store.REPO_DIR),
        "searches_version": file.get("version"),
        "skill_version": file.get("skill_version"),
        "kb_version": file.get("kb_version"),
        "posted_within_days": days,
        "results": results,
        "new_urls": [u for r in results for u in r["new_urls"]],
        "guard_blocked": list(linkedin_browser.blocked),  # requests refused by the jobs-only rule
    }
    store.write_json(store.path("search_jobs", "runs", f"{run_id}.json"), record)
    return record


def latest_run() -> dict | None:
    p = store.latest(store.path("search_jobs", "runs", "x").parent)
    return store.read_json(p) if p else None
