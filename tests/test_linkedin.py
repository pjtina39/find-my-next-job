"""LinkedIn search and scrape with a fake browser and fake scrapers. No network."""
import importlib
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest


@pytest.fixture
def mods(tmp_path, monkeypatch):
    monkeypatch.setenv("FMNJ_DATA_DIR", str(tmp_path / "data"))
    from src.common import data_store as store
    importlib.reload(store)
    from src.scrape_jd import scrape_jd
    from src.search_jobs import search_jobs
    return SimpleNamespace(store=store, ingest=scrape_jd, search=search_jobs,
                           scrape=scrape_jd, data=tmp_path / "data")


@asynccontextmanager
async def fake_page():
    yield "page"


async def no_pause():
    pass


RESULTS = {  # query -> URLs LinkedIn would return
    "q-a": ["https://www.linkedin.com/jobs/view/111/?trk=x", "https://www.linkedin.com/jobs/view/222/"],
    "q-b": ["https://www.linkedin.com/jobs/view/222/", "https://www.linkedin.com/jobs/view/333/"],
}


class FakeSearch:
    calls = []

    def __init__(self, page, days):
        self.days = days

    async def search(self, keywords, location, limit):
        FakeSearch.calls.append((keywords, location, limit, self.days))
        return RESULTS[keywords][:limit]


class FakeJob:
    def __init__(self, page):
        pass

    async def scrape(self, url):
        jid = url.rstrip("/").split("/")[-1]
        if jid == "333":
            raise RuntimeError("page did not load")
        return SimpleNamespace(job_title=f"Role {jid}", company="Acme", location="London",
                               posted_date="2 days ago", applicant_count="40 applicants",
                               job_description=f"Description for job {jid}. Python and SQL.")


def write_searches(m, approved=("a", "b")):
    m.store.write_json(m.store.path("search_jobs", "searches.json"), {
        "version": "searches-v1", "skill_version": "test", "kb_version": "kb1",
        "defaults": {"location": "London, United Kingdom", "limit": 10},
        "searches": [{"name": n, "query": f"q-{n}", "approved": n in approved} for n in ("a", "b")]},
        overwrite=True)


def test_search_runs_only_approved_and_dedupes(mods):
    m = mods
    write_searches(m, approved=("a", "b"))
    m.ingest.ingest(None, "old JD", {"company": "Old", "title": "Old",
                                     "source_url": "https://www.linkedin.com/jobs/view/111/"})
    FakeSearch.calls = []
    rec = m.search.run(days=3, open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)
    assert [c[0] for c in FakeSearch.calls] == ["q-a", "q-b"]
    assert FakeSearch.calls[0][1:] == ("London, United Kingdom", 10, 3)
    # 111 is already saved; 222 is found twice but counted once
    assert rec["new_urls"] == ["https://www.linkedin.com/jobs/view/222/", "https://www.linkedin.com/jobs/view/333/"]
    assert rec["kb_version"] == "kb1"
    assert (m.data / "search_jobs" / "runs" / f"{rec['run_id']}.json").exists()

    write_searches(m, approved=())
    with pytest.raises(SystemExit):  # nothing approved
        m.search.run(open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)
    FakeSearch.calls = []
    m.search.run(only=["b"], open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)
    assert [c[0] for c in FakeSearch.calls] == ["q-b"]


def test_recent_filter_is_added_to_the_search_url():
    pytest.importorskip("linkedin_scraper")
    from src.search_jobs import search_jobs
    url = search_jobs.search_scraper(page=None, days=7)._build_search_url("x", "London")
    assert "keywords=x" in url and url.endswith("&f_TPR=r604800")


def test_scrape_saves_new_jobs_and_records_failures(mods):
    m = mods
    write_searches(m)
    m.search.run(open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)
    rec = m.scrape.run(open_page=fake_page, make_scraper=FakeJob, pause=no_pause)
    assert len(rec["saved"]) == 2 and rec["failed"][0]["url"].endswith("/333/")
    registry = json.loads((m.data / "scrape_jd" / "job.json").read_text())
    job = registry[rec["saved"][0]]
    assert job["source"] == "linkedin" and job["search"] == "a" and job["posted_date"] == "2 days ago"
    assert (m.data / "scrape_jd" / "jd" / f"{job['job_id']}.txt").read_text().startswith("Description for job")

    again = m.scrape.run(open_page=fake_page, make_scraper=FakeJob, pause=no_pause)
    assert again["saved"] == [] and again["asked"] == 1, "saved jobs are never fetched twice; the failed one is retried"


def test_scrape_respects_max_jobs(mods):
    m = mods
    write_searches(m)
    m.search.run(open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)
    rec = m.scrape.run(max_jobs=1, open_page=fake_page, make_scraper=FakeJob, pause=no_pause)
    assert rec["asked"] == 1 and rec["left_for_next_run"] == 2


def test_jobs_only_guard():
    from src.common.linkedin_browser import allowed
    page_ok = ["https://www.linkedin.com/jobs/search/?keywords=x", "https://www.linkedin.com/jobs/view/123/",
               "https://www.linkedin.com/checkpoint/challenge/abc"]
    page_blocked = ["https://www.linkedin.com/feed/", "https://www.linkedin.com/messaging/",
                    "https://www.linkedin.com/mynetwork/", "https://www.linkedin.com/in/someone/",
                    "https://www.linkedin.com/notifications/", "https://www.linkedin.com/company/acme/",
                    "https://example.com/jobs/1", "https://linkedin.com.evil.io/jobs/1"]
    calls_blocked = ["https://www.linkedin.com/voyager/api/messaging/conversations",
                     "https://www.linkedin.com/voyager/api/voyagerNotificationsDashBadge",
                     "https://www.linkedin.com/voyager/api/relationships/invitationViews",
                     "https://www.linkedin.com/realtime/connect"]
    assert all(allowed(u, True) for u in page_ok)
    assert not any(allowed(u, True) for u in page_blocked)
    assert not any(allowed(u, False) for u in calls_blocked)
    assert allowed("https://www.linkedin.com/voyager/api/jobs/jobPostings/123", False)
    assert allowed("https://www.linkedin.com/voyager/api/voyagerJobsDashJobsFeed?q=x", False)
    assert not allowed("https://www.linkedin.com/voyager/api/feed/updates", False)
    assert allowed("https://static.licdn.com/sc/h/app.js", False)


def test_clean_drops_show_more():
    from src.scrape_jd.scrape_jd import clean
    assert clean("Role Number: 2001 /\n\n… more") == "Role Number: 2001 /\n"
    assert clean("We offer pizza.\n...see more") == "We offer pizza.\n"


def signed_out_page():
    @asynccontextmanager
    async def page():
        yield SimpleNamespace(url="https://www.linkedin.com/login?session_redirect=x")
    return page


def test_expired_session_stops_search_and_scrape(mods):
    m = mods
    write_searches(m)
    with pytest.raises(SystemExit) as e:  # not "0 found"
        m.search.run(open_page=signed_out_page(), make_scraper=FakeSearch, pause=no_pause)
    assert "linkedin-login" in str(e.value)

    m.search.run(open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)
    rec = m.scrape.run(open_page=signed_out_page(), make_scraper=FakeJob, pause=no_pause)
    assert "linkedin-login" in rec["stopped_early"]
    assert rec["saved"] == [] and rec["failed"] == [] and rec["left_for_next_run"] == 3, "nothing marked as failed"


def test_scrape_keeps_jobs_from_earlier_search_runs(mods):
    m = mods
    write_searches(m)
    m.search.run(open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)   # finds 111, 222, 333
    m.scrape.run(max_jobs=1, open_page=fake_page, make_scraper=FakeJob, pause=no_pause)
    RESULTS["q-c"] = ["https://www.linkedin.com/jobs/view/444/"]
    try:
        m.store.write_json(m.store.path("search_jobs", "searches.json"), {
            "searches": [{"name": "c", "query": "q-c", "approved": True}]}, overwrite=True)
        m.search.run(open_page=fake_page, make_scraper=FakeSearch, pause=no_pause)  # a newer run, only 444
        rec = m.scrape.run(open_page=fake_page, make_scraper=FakeJob, pause=no_pause)
    finally:
        del RESULTS["q-c"]
    urls = [f["url"] for f in rec["failed"]]
    saved = [json.loads((m.data / "scrape_jd" / "job.json").read_text())[j]["source_url"] for j in rec["saved"]]
    assert sorted(saved) == ["https://www.linkedin.com/jobs/view/222/", "https://www.linkedin.com/jobs/view/444/"]
    assert urls == ["https://www.linkedin.com/jobs/view/333/"], "the older run's jobs are still scraped"
    assert len(rec["search_run_ids"]) == 2
