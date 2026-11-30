"""Step: submit. Prepare the files to upload, then record the application.

1. prepare: copy the approved CV and cover letter to
   data/submit_application/<job_id>/ready/, fill the private placeholders
   ({email}, {phone}, {linkedin}, ...) from data/common/contact.json, run the
   proofreading and AI-writing checks, and export ATS-friendly PDFs.
   Drafts and reviews only ever hold the placeholders; contact details appear
   only in these upload-ready files. Refused if a placeholder has no value.
2. You send the application yourself (company site, LinkedIn, email or a referral).
3. record: data/submit_application/<job_id>/<submission_id>.json with the
   approved files and the PDFs you sent, and outcome "pending" until you hear back.
   Refused until prepare has run for the documents approved now.
Both steps are refused until the CV for this job has an approved review.
"""
import re
from pathlib import Path

from ..common import data_store as store

PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")
CONTACT_TEMPLATE = {"email": "", "phone": "", "linkedin": ""}

METHODS = ("referral", "company-site", "linkedin", "email", "other")
STATUSES = ("submitted", "sent-to-referrer")


def approved_documents(job_id: str) -> dict:
    """doc -> latest approved review record (cv, cover_letter)."""
    approved = {}
    for p in sorted(store.path("review_cv_cl", job_id, "x").parent.glob("*.json")):
        fb = store.read_json(p)
        if fb.get("approved"):
            approved[fb["document"]] = fb
    return approved


def contact_details() -> dict:
    """data/common/contact.json (gitignored). Created empty on first use for you to fill in."""
    p = store.path("common", "contact.json")
    if not p.exists():
        store.write_json(p, CONTACT_TEMPLATE)
    return store.read_json(p)


def fill(text: str, values: dict) -> tuple[str, list[str]]:
    """Replace {key} with values[key]. Returns the text and the keys with no value."""
    missing = sorted({k for k in PLACEHOLDER.findall(text) if not values.get(k)})
    return PLACEHOLDER.sub(lambda m: values.get(m.group(1)) or m.group(0), text), missing


def prepare(job_id: str, allow_issues: bool = False) -> dict:
    """Upload-ready files for the approved documents: placeholders filled, proofread, then PDF.

    Writes data/submit_application/<job_id>/ready/: cv.md, cover_letter.md and
    <Name>_CV.pdf, <Name>_Cover_Letter.pdf. Refused (nothing written) while a
    placeholder is empty or the proofreader or AI-writing check flags anything,
    unless allow_issues.
    """
    from ..common import proofread, writing_check
    docs = approved_documents(job_id)
    if "cv" not in docs:
        raise SystemExit("The CV has no approved review yet (review --approve).")
    values = contact_details()
    texts, missing, problems = {}, set(), []
    for doc, fb in docs.items():
        src = store.DATA_DIR / "generate_cv_cl" / job_id / fb["generation_id"] / fb["approved_file"]
        if not src.exists():
            src = store.DATA_DIR / "generate_cv_cl" / job_id / "_replaced" / fb["generation_id"] / fb["approved_file"]
        text, miss = fill(src.read_text(), values)
        missing.update(miss)
        texts[doc] = text
        problems += [f"{doc} line {i['line']}: {i['rule']}: {i['detail']}" for i in proofread.proofread(text)]
        problems += [f"{doc} line {h['line']}: AI-writing sign ({h['sign']}): {h['match']}"
                     for h in writing_check.check_text(text)]
    if missing:
        raise SystemExit(f"Fill these in data/common/contact.json first: {sorted(missing)}")
    if problems and not allow_issues:
        raise SystemExit("Not ready to send. Fix these in the approved file (or review again):\n  "
                         + "\n  ".join(problems))

    out_dir = store.path("submit_application", job_id, "ready", "x").parent
    name = candidate_name(texts["cv"])
    files = {}
    for doc, text in texts.items():
        md = out_dir / f"{doc}.md"
        md.write_text(text)
        files[doc] = str(md)
        pdf = out_dir / f"{name.replace(' ', '_')}_{'CV' if doc == 'cv' else 'Cover_Letter'}.pdf"
        if doc == "cover_letter":
            text = letter_header() + text
        files[f"{doc}_pdf"] = render_pdf(text, pdf, kind=doc)
    files["issues_allowed"] = problems
    # what was prepared, from which approved review, so submit can check it is current
    store.write_json(out_dir / "prepared.json", {
        "prepared_at": store.now(),
        "documents": {d: {"feedback_id": fb["feedback_id"], "generation_id": fb["generation_id"],
                          "approved_file": fb["approved_file"],
                          "sent_file": str(Path(files[f"{d}_pdf"]).relative_to(store.DATA_DIR))}
                      for d, fb in docs.items()},
        "issues_allowed": problems}, overwrite=True)
    return files


def candidate_name(cv_text: str) -> str:
    m = re.search(r"^# (.+)$", cv_text, re.M)
    return m.group(1).strip() if m else "Candidate"


def letter_header() -> str:
    """Today's date above the letter. No name heading or contact line: the CV carries those."""
    from datetime import date
    today = date.today()
    return f"{today.day} {today:%B %Y}\n\n"


# ── PDF ──────────────────────────────────────────────────────────────────────

PDF_CSS = """
@page { size: A4; margin: 13mm 16mm; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #111; font-size: 9.8pt; line-height: 1.3; }
h1 { font-size: 18pt; margin: 0 0 1pt; letter-spacing: .2pt; }
h2 { font-size: 10.5pt; text-transform: uppercase; letter-spacing: .6pt; border-bottom: 1px solid #999;
     padding-bottom: 1.5pt; margin: 8pt 0 4pt; break-after: avoid; }
h3 { font-size: 10pt; margin: 6pt 0 1pt; break-after: avoid; }
p { margin: 0 0 2pt; }
ul { margin: 1pt 0 4pt; padding-left: 13pt; }
li { margin: 0 0 1.5pt; break-inside: avoid; }
body.cover_letter { font-size: 11pt; line-height: 1.5; }
body.cover_letter p { margin: 0 0 9pt; }
body.cover_letter h1 { font-size: 16pt; }
"""


def md_to_html(text: str) -> str:
    """The small Markdown subset our documents use: #/##/### headings, - bullets, **bold**, lines."""
    import html as h
    out, in_list = [], False
    for raw in text.splitlines():
        line = raw.strip()
        esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", h.escape(line))
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{esc[2:]}</li>")
            continue
        if in_list:
            out.append("</ul>"); in_list = False
        if not line:
            continue
        m = re.match(r"(#{1,3}) (.*)", esc)
        out.append(f"<h{len(m.group(1))}>{m.group(2)}</h{len(m.group(1))}>" if m else f"<p>{esc}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def render_pdf(text: str, out_path, kind: str = "cv") -> str:
    """A4 PDF with real, selectable text in one column (what applicant tracking systems read).
    Rendered locally by Playwright's Chromium; nothing leaves the machine."""
    from playwright.sync_api import sync_playwright
    page_html = (f"<!doctype html><html><head><meta charset='utf-8'><style>{PDF_CSS}</style></head>"
                 f"<body class='{kind}'>{md_to_html(text)}</body></html>")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(page_html)
        page.pdf(path=str(out_path), format="A4", print_background=False, prefer_css_page_size=True)
        browser.close()
    return str(out_path)


def record(job_id: str, method: str, status: str, confirmation: str = "", note: str = "",
           submitted_by: str = "me") -> dict:
    from ..decide_apply import decide_apply
    assert method in METHODS and status in STATUSES
    decision = decide_apply.latest_decision(job_id)
    if not decision or decision["decision"] != "apply":
        raise SystemExit("No human 'apply' decision for this job (decide).")
    docs = approved_documents(job_id)
    if "cv" not in docs:
        raise SystemExit("The CV has no approved review yet (review --approve). Nothing is recorded as sent unapproved.")
    manifest = store.path("submit_application", job_id, "ready", "prepared.json")
    prepared = store.read_json(manifest)["documents"] if manifest.exists() else {}
    stale = [d for d, fb in docs.items() if prepared.get(d, {}).get("feedback_id") != fb["feedback_id"]]
    if stale:
        raise SystemExit(f"No upload-ready files for the approved {', '.join(stale)}. Run: uv run python -m src prepare {job_id}")
    sub_id = store.new_id("sub")
    rec = {
        "submission_id": sub_id,
        "job_id": job_id,
        "decision_id": decision["decision_id"],
        "method": method,
        "status": status,
        "confirmation": confirmation,          # e.g. application id, email subject, referrer's reply
        "note": note,
        "documents": {d: {"generation_id": fb["generation_id"], "feedback_id": fb["feedback_id"],
                          "approved_file": f"generate_cv_cl/{job_id}/{fb['generation_id']}/{fb['approved_file']}",
                          "sent_file": prepared[d]["sent_file"]}   # the filled-in PDF from prepare
                      for d, fb in docs.items()},
        "approved_by_human": True,              # the CV review was approved before this record could exist
        "submitted_by": submitted_by,
        "submitted_at": store.now(),
        "outcome": "pending",                   # later: acknowledged, screening, interview, rejected, offer
    }
    store.write_json(store.path("submit_application", job_id, f"{sub_id}.json"), rec)
    return rec


def submitted(job_id: str) -> bool:
    folder = store.path("submit_application", job_id, "x").parent
    return any(folder.glob("*.json"))
