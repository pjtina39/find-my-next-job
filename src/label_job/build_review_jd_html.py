"""Build a local page for labelling jobs: read each JD, choose apply or skip.

    uv run python -m src label-page            # writes data/label_job/review_jd.html and opens it
    ... read, click, then "Download answers"   # saves labels-<time>.json to your Downloads
    uv run python -m src label-import ~/Downloads/labels-<time>.json

The page lists every saved job that has no label yet. It shows the JD and its
details only: no fit score, no Jev score, no recommendation, so the label stays
your own call. To speed up reading, your own terms are highlighted by plain word
matching: green = your skills and target titles (KB skill names and aliases, and
the keyword bank in data/search_jobs/searches.json), red = your exclusion terms. Answers are kept in the browser (localStorage) until you
download them, so closing the tab loses nothing. The page needs no server and
no internet, and it lives in data/ (gitignored).
"""
import html
import json
import re
import webbrowser

from ..common import data_store as store
from ..common import knowledge_base
from ..scrape_jd import scrape_jd
from . import label_job


def unlabelled_jobs() -> list[dict]:
    jobs = []
    for job_id, job in sorted(scrape_jd.load_registry().items()):
        if label_job.label_exists(job_id):
            continue
        jd = scrape_jd.jd_path(job_id)
        jobs.append({k: job.get(k) for k in ("job_id", "company", "title", "location", "source_url",
                                              "posted_date", "applicant_count", "search", "source")}
                    | {"jd": jd.read_text() if jd.exists() else "(JD file missing)"})
    return jobs


def highlight_terms() -> dict:
    """Words to highlight: {"match": [...], "exclude": [...]}. Single letters (e.g. R) are left out."""
    match, exclude = set(), set()
    try:
        for s in knowledge_base.load()["skills"]:
            match.update([s["name"], *s.get("aliases", [])])
    except FileNotFoundError:
        pass
    searches = store.path("search_jobs", "searches.json")
    if searches.exists():
        bank = store.read_json(searches).get("keyword_bank", {})
        for group in ("titles", "core_skills", "supporting_skills"):
            match.update(t["term"] for t in bank.get(group, []))
        exclude.update(t["term"] for t in bank.get("exclusions", []))
    keep = lambda terms: sorted({t for t in terms if len(t) > 1 and "(" not in t}, key=str.lower)
    return {"match": keep(match), "exclude": keep(exclude)}


def build(open_browser: bool = False) -> tuple[str, int]:
    jobs = unlabelled_jobs()
    safe = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")  # safe inside <script>
    values = {"DATA": safe(jobs), "TERMS": safe(highlight_terms()), "BUILT": html.escape(store.now())}
    page = re.sub(r"__(DATA|TERMS|BUILT)__", lambda m: values[m.group(1)], PAGE)  # one pass: JD text is never re-scanned
    out = store.path("label_job", "review_jd.html")
    out.write_text(page)
    if open_browser:
        webbrowser.open(out.resolve().as_uri())
    return str(out), len(jobs)


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Label jobs</title>
<style>
  :root { --ink:#1d1d1f; --muted:#6e6e73; --line:#e3e3e8; --bg:#f6f6f8; --apply:#1a7f4b; --skip:#b3261e; --accent:#0b57d0; }
  * { box-sizing: border-box; }
  body { margin:0; font:15px/1.5 -apple-system, "Segoe UI", system-ui, sans-serif; color:var(--ink); background:var(--bg); }
  header { position:sticky; top:0; z-index:2; background:#fff; border-bottom:1px solid var(--line);
           padding:12px 24px; display:flex; gap:16px; align-items:center; flex-wrap:wrap; }
  header h1 { font-size:17px; margin:0 8px 0 0; }
  .progress { color:var(--muted); }
  header label { color:var(--muted); font-size:13px; }
  header input { font:inherit; padding:4px 8px; border:1px solid var(--line); border-radius:6px; width:110px; }
  .spacer { flex:1; }
  button { font:inherit; border-radius:8px; border:1px solid var(--line); background:#fff; padding:6px 14px; cursor:pointer; }
  button.primary { background:var(--accent); color:#fff; border-color:var(--accent); }
  button:disabled { opacity:.45; cursor:default; }
  main { max-width:980px; margin:0 auto; padding:20px 24px 80px; }
  .note { color:var(--muted); font-size:13px; margin:0 0 16px; }
  .card { background:#fff; border:1px solid var(--line); border-radius:12px; margin-bottom:18px; overflow:hidden; }
  .card.apply { border-left:5px solid var(--apply); }
  .card.skip { border-left:5px solid var(--skip); }
  .head { padding:16px 20px 8px; }
  .head h2 { margin:0; font-size:18px; }
  .meta { color:var(--muted); font-size:13px; margin-top:4px; }
  .meta a { color:var(--accent); }
  details { border-top:1px solid var(--line); }
  summary { padding:10px 20px; cursor:pointer; color:var(--accent); font-size:14px; }
  .jd { white-space:pre-wrap; padding:4px 20px 16px; max-height:480px; overflow:auto; font-size:14px; }
  .answer { border-top:1px solid var(--line); padding:14px 20px; display:grid; gap:10px;
            grid-template-columns:auto 1fr; align-items:center; }
  .choice { display:flex; gap:8px; }
  .choice button.on.apply { background:var(--apply); color:#fff; border-color:var(--apply); }
  .choice button.on.skip { background:var(--skip); color:#fff; border-color:var(--skip); }
  .choice button.on.unsure { background:#b06d00; color:#fff; border-color:#b06d00; }
  .card.unsure { border-left:5px solid #b06d00; }
  .ratings { display:flex; gap:16px; flex-wrap:wrap; color:var(--muted); font-size:13px; }
  .ratings select { font:inherit; padding:2px 4px; }
  textarea { grid-column:1 / -1; font:inherit; font-size:14px; padding:8px; border:1px solid var(--line);
             border-radius:8px; min-height:44px; resize:vertical; }
  .empty { text-align:center; color:var(--muted); padding:60px 0; }
  mark { background:#d7f5e3; color:inherit; border-radius:3px; padding:0 2px; }
  mark.exclude { background:#fde2e0; }
  .terms { font-size:13px; color:var(--muted); margin-top:6px; }
  .terms b { font-weight:600; color:var(--ink); }
  .terms .ex { color:var(--skip); }
</style></head>
<body>
<header>
  <h1>Label jobs</h1>
  <span class="progress" id="progress"></span>
  <span class="spacer"></span>
  <label>Decided by <input id="by" value="me"></label>
  <button id="clear">Clear answers</button>
  <button class="primary" id="download">Download answers</button>
</header>
<main>
  <p class="note">Read each job and choose before any model runs. Unsure is a label too (it lets the job be matched);
  leave a job undecided to keep it for later.
  Fit = how qualified you are (1–5); interest = how much you want it (1–5). Built __BUILT__.<br>
  Highlights are plain word matches, not a score: <mark>green</mark> = your skills and target titles,
  <mark class="exclude">red</mark> = your exclusion terms.</p>
  <div id="jobs"></div>
</main>
<script id="data" type="application/json">__DATA__</script>
<script id="terms" type="application/json">__TERMS__</script>
<script>
const JOBS = JSON.parse(document.getElementById("data").textContent);
const TERMS = JSON.parse(document.getElementById("terms").textContent);
const KIND = new Map([...TERMS.match.map(t => [t.toLowerCase(), "match"]),
                      ...TERMS.exclude.map(t => [t.toLowerCase(), "exclude"])]);
const esc = t => t.replace(/[.*+?^${}()|[\]\\\/]/g, "\\$&");
const ALL = [...KIND.keys()].sort((a, b) => b.length - a.length);
const RX = ALL.length ? new RegExp(`(?<![\\w])(${ALL.map(esc).join("|")})(?:s|es)?(?![\\w])`, "gi") : null;
const kindOf = m => { const t = m.toLowerCase();
  return KIND.get(t) || KIND.get(t.replace(/es$/, "")) || KIND.get(t.replace(/s$/, "")) || "match"; };
const termOf = m => { const t = m.toLowerCase();
  return KIND.has(t) ? t : KIND.has(t.replace(/es$/, "")) ? t.replace(/es$/, "") : t.replace(/s$/, ""); };

function highlight(text, found) {        // text -> text nodes and <mark>s; never innerHTML
  if (!RX) return [text];
  const out = []; let last = 0;
  for (const m of text.matchAll(RX)) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const kind = kindOf(m[0]);
    const mk = document.createElement("mark");
    if (kind === "exclude") mk.className = "exclude";
    mk.textContent = m[0]; out.push(mk);
    if (found) found[kind].add(termOf(m[0]));
    last = m.index + m[0].length;
  }
  out.push(text.slice(last));
  return out;
}
const KEY = "fmnj-labels";
let answers = JSON.parse(localStorage.getItem(KEY) || "{}");
const save = () => { localStorage.setItem(KEY, JSON.stringify(answers)); progress(); };
const el = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) k === "class" ? e.className = v : e.setAttribute(k, v);
  for (const k of kids) e.append(k);
  return e;
};

function progress() {
  const done = JOBS.filter(j => answers[j.job_id]?.label).length;
  document.getElementById("progress").textContent = `${done} of ${JOBS.length} decided`;
  document.getElementById("download").disabled = done === 0;
}

function ratingSelect(job, field, text) {
  const s = el("select", {}, el("option", {value: ""}, "–"), ...[1,2,3,4,5].map(n => el("option", {value: n}, String(n))));
  s.value = answers[job.job_id]?.[field] ?? "";
  s.onchange = () => { (answers[job.job_id] ||= {})[field] = s.value ? Number(s.value) : null; save(); };
  return el("label", {}, text + " ", s);
}

function card(job) {
  const a = answers[job.job_id] || {};
  const c = el("section", {class: "card " + (a.label || "")});
  const meta = [job.company, job.location, job.posted_date, job.applicant_count, job.search && `search: ${job.search}`]
    .filter(Boolean).join(" · ");
  const m = el("div", {class: "meta"}, meta + " ");
  if (job.source_url) m.append(el("a", {href: job.source_url, target: "_blank", rel: "noopener"}, "open posting"));
  const found = {match: new Set(), exclude: new Set()};
  const title = el("h2", {}, ...highlight(job.title || "(no title)", found));
  const body = el("div", {class: "jd"}, ...highlight(job.jd, found));
  const terms = el("div", {class: "terms"});
  if (found.match.size) terms.append("Your terms here: ", el("b", {}, [...found.match].join(" · ")));
  if (found.exclude.size) terms.append(found.match.size ? "   " : "", el("span", {class: "ex"}, "Watch: " + [...found.exclude].join(" · ")));
  c.append(el("div", {class: "head"}, title, m, terms));
  const d = el("details", {}, el("summary", {}, `Job description (${job.jd.length.toLocaleString()} characters)`), body);
  if (!a.label) d.open = true;
  c.append(d);

  const btns = ["apply", "skip", "unsure"].map(v => {
    const b = el("button", {class: v + (a.label === v ? " on" : "")}, v[0].toUpperCase() + v.slice(1));
    b.onclick = () => {
      const cur = answers[job.job_id] ||= {};
      cur.label = cur.label === v ? null : v;          // click again to undo
      save(); render();
    };
    return b;
  });
  const reason = el("textarea", {placeholder: "Why? (optional, e.g. salary, seniority, domain, location)"});
  reason.value = a.reason || "";
  reason.oninput = () => { (answers[job.job_id] ||= {}).reason = reason.value; save(); };
  c.append(el("div", {class: "answer"}, el("div", {class: "choice"}, ...btns),
    el("div", {class: "ratings"}, ratingSelect(job, "fit", "Fit"), ratingSelect(job, "interest", "Interest")), reason));
  return c;
}

function render() {
  const root = document.getElementById("jobs");
  root.replaceChildren(...(JOBS.length ? JOBS.map(card) : [el("p", {class: "empty"}, "Every saved job has a label.")]));
  progress();
}

document.getElementById("download").onclick = () => {
  const out = {
    exported_at: new Date().toISOString(),
    decided_by: document.getElementById("by").value || "me",
    answers: JOBS.filter(j => answers[j.job_id]?.label).map(j => ({
      job_id: j.job_id, label: answers[j.job_id].label, reason: answers[j.job_id].reason || "",
      fit: answers[j.job_id].fit ?? null, interest: answers[j.job_id].interest ?? null })),
  };
  const stamp = out.exported_at.replace(/[-:]/g, "").slice(0, 15);
  const a = el("a", {href: URL.createObjectURL(new Blob([JSON.stringify(out, null, 2)], {type: "application/json"})),
                     download: `labels-${stamp}.json`});
  document.body.append(a); a.click(); a.remove();
};
document.getElementById("clear").onclick = () => {
  if (confirm("Clear every answer on this page?")) { answers = {}; save(); render(); }
};
render();
</script>
</body></html>
"""


if __name__ == "__main__":
    print(build(open_browser=True))
