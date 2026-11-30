"""A LinkedIn browser signed in as you, shared by search and scrape.

Uses joeyism/linkedin_scraper (Playwright). LinkedIn has no public job-search
API, so this drives a real Chrome window with your saved login cookies.
LinkedIn's terms ban automated access, and this runs on your account, so:
visible window, one page at a time, pauses between pages, small runs.

The session file holds your login cookies. It lives in data/common/ (gitignored).

Jobs only. While search or scrape runs, every request goes through
`allowed()`:
- Pages: only linkedin.com/jobs/... can open (plus the sign-in pages LinkedIn
  redirects to when the session expires, so the run can stop cleanly).
  Feed, messaging, My Network, notifications, profiles, posts and every
  other site are blocked.
- Background calls: LinkedIn API calls for messaging, notifications, feed,
  network, invitations and profiles are blocked, even from a Jobs page.
- The code only reads pages and scrolls. It never clicks Apply, Save,
  Message, Follow or Connect, and never types into LinkedIn.
The sign-in window (linkedin-login) isn't guarded: you drive it by hand.
"""
import asyncio
import random
import re
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from . import data_store as store

SIGN_IN_PATHS = ("/login", "/checkpoint", "/authwall", "/uas/")
BLOCKED_API = re.compile(r"messag|conversation|notification|/feed\b|voyagerFeed|feedDash|mynetwork|invitation|connection"
                         r"|identity/profiles|/me\b|/profile|realtime", re.I)
blocked: list[str] = []  # URLs refused during the current run


def allowed(url: str, is_page: bool) -> bool:
    """Jobs-only rule. is_page: a page load (navigation), not a background call."""
    u = urlparse(url)
    host, path = u.hostname or "", u.path or "/"
    on_linkedin = host == "linkedin.com" or host.endswith(".linkedin.com")
    if is_page:
        return on_linkedin and (path.startswith("/jobs/") or path.startswith(SIGN_IN_PATHS))
    if on_linkedin and BLOCKED_API.search(path):
        return False
    return True  # scripts, images, styles and job data the Jobs page needs


class SignedOut(SystemExit):
    """LinkedIn sent the browser to a sign-in page: the saved session has expired."""


SIGN_IN_AGAIN = "LinkedIn signed you out. Run: uv run python -m src linkedin-login"


def signed_out(url: str) -> bool:
    """True for LinkedIn's sign-in, checkpoint and authwall pages."""
    u = urlparse(url or "")
    host = u.hostname or ""
    return (host == "linkedin.com" or host.endswith(".linkedin.com")) and (u.path or "/").startswith(SIGN_IN_PATHS)


def check_signed_in(page) -> None:
    """Raise SignedOut if the page landed on a sign-in page. The library only spots
    checkpoint and authwall, not /login, so without this an expired session looks
    like "0 jobs found" or "no description"."""
    if signed_out(getattr(page, "url", "")):
        raise SignedOut(SIGN_IN_AGAIN)


async def _guard(route):
    req = route.request
    if allowed(req.url, req.is_navigation_request()):
        await route.continue_()
    else:
        blocked.append(req.url)
        await route.abort()


def session_path():
    return store.path("common", "linkedin_session.json")


async def login(timeout_min: int = 5) -> str:
    """Open LinkedIn, wait for you to sign in by hand (2FA/CAPTCHA included), save cookies."""
    from linkedin_scraper import BrowserManager, wait_for_manual_login
    async with BrowserManager(headless=False) as b:
        await b.page.goto("https://www.linkedin.com/login")
        print(f"Sign in to LinkedIn in the browser window (you have {timeout_min} minutes)...")
        await wait_for_manual_login(b.page, timeout=timeout_min * 60_000)
        await b.save_session(str(session_path()))
    return str(session_path())


@asynccontextmanager
async def open_page():
    """A signed-in Playwright page. Fails with a clear message if there's no session yet."""
    from linkedin_scraper import BrowserManager
    if not session_path().exists():
        raise SystemExit("No LinkedIn session. Run: uv run python -m src linkedin-login")
    async with BrowserManager(headless=False) as b:
        await b.load_session(str(session_path()))
        blocked.clear()
        await b.context.route("**/*", _guard)  # jobs-only rule, before any page opens
        yield b.page
    if blocked:
        print(f"Jobs-only guard blocked {len(blocked)} request(s) outside LinkedIn Jobs.")


async def pause(lo: float = 7.0, hi: float = 10.0) -> None:
    """A random 7–10 s pause between LinkedIn pages. With ~1–2 s to load a page,
    that is about 10 s per job."""
    await asyncio.sleep(random.uniform(lo, hi))
