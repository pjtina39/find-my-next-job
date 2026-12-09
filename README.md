# find-my-next-job

Takes a job description, checks it against my career evidence, and drafts a
tailored CV and cover letter. A human makes every decision and approves every
document. It never submits anything on its own.

Status: **V0.1**, one job end to end, CLI only.

## Privacy

This repo is public, so it holds **code and synthetic test data only**.

Real data lives outside the repo:

- Career evidence: the private `career-knowledge-base` repo, read-only (`FMNJ_KB_DIR`).
- JDs, labels, predictions, CVs and feedback: `data/` (`FMNJ_DATA_DIR`), which is gitignored.

## Folder layout

One directory per step. `src/<step>/<step>.py` is the step's only script and `data/<step>/` holds its inputs and outputs.
`src/main.py` runs them: `python -m src run` does every automatic step that is ready, then lists what waits for you.

| Step | Code (`src/`) | Data (`data/`) |
|---|---|---|
| search | `search_jobs/search_jobs.py` (queries come from the `job-search-boolean` skill) | `search_jobs/searches.json`, `search_jobs/runs/` |
| scrape | `scrape_jd/scrape_jd.py` | `scrape_jd/jd/<job_id>.txt`, `scrape_jd/job.json`, `scrape_jd/runs/` |
| label | `label_job/label_job.py`, `label_job/build_review_jd_html.py` (labelling page) | `label_job/<job_id>.json`, `label_job/review_jd.html` |
| match | `match_jd/match_jd.py` | `match_jd/requirements/`, `match_jd/predictions/<job_id>/` |
| LLM scores | `score_llm/score_llm.py` (Jev, LLM judge; question in `score_llm/prompts/`) | saved inside each prediction |
| embedding | `embed_jd_cv/embed_jd_cv.py` | `embed_jd_cv/<job_id>/<prediction_id>.npz` (requirement vectors), `embed_jd_cv/_kb/` (KB evidence vectors, once per KB version) |
| evaluate | `evaluate_match/evaluate_match.py` | `evaluate_match/<job_id>/`, `evaluate_match/dataset.jsonl` (one row per labelled job), `evaluate_match/_investigations/` |
| decide | `decide_apply/decide_apply.py` | `decide_apply/<job_id>/` |
| generate | `generate_cv_cl/generate_cv_cl.py` | `generate_cv_cl/<job_id>/<gen_id>/`, `generate_cv_cl/<job_id>/_replaced/`, `generate_cv_cl/_tailoring/` |
| review | `review_cv_cl/review_cv_cl.py` | `review_cv_cl/<job_id>/` |
| submit | `submit_application/submit_application.py` | `submit_application/<job_id>/` |

Shared helpers (`data_store.py`, `knowledge_base.py`, `linkedin_browser.py`) are in `src/common/`. There are no `__init__.py` files: Python 3.3+ imports folders without them.
Folders starting with `_` are not per-job records.

## How it works

```
search LinkedIn -> scrape JDs (or ingest one by hand) -> label (human, before any model)
  -> match -> decide (human) -> generate CV + cover letter -> review, edit, approve (human)
```

| Step | Module | What it does |
|---|---|---|
| search | `search_jobs/search_jobs.py` | Runs your approved boolean searches on LinkedIn; saves new job URLs |
| scrape | `scrape_jd/scrape_jd.py` | Opens each new job page, one at a time, and saves the JD |
| ingest | `scrape_jd/scrape_jd.py` | Saves the JD text as-is with a stable job id (scrape uses it too) |
| label | `label_job/label_job.py` | Saves my apply/skip call **before** matching |
| match | `match_jd/`, `embed_jd_cv/embed_jd_cv.py` | Splits the JD into requirements and finds evidence for each by SBERT embedding similarity; scores fit, recommends apply/consider/skip |
| compare | `evaluate_match/evaluate_match.py` | Compares the recommendation with my label |
| decide | `decide_apply/decide_apply.py` | My final apply/skip, plus fit and preference ratings |
| generate | `generate_cv_cl/generate_cv_cl.py` | Writes the CV and cover letter from evidence, then checks every claim (writing rules: the `application-writing` skill) |
| review | `review_cv_cl/review_cv_cl.py` | Ratings, comments, edits and approval for each document |

Rules the code enforces:

- `match` will not run without a saved label. Model code never reads label values.
- `generate` will not run without a human "apply" decision.
- Every generated line lists the evidence ids it uses. The claim check flags numbers that are not in the cited evidence, claims with no evidence, and sensitive evidence.
- Evidence marked sensitive in the KB is left out unless you pass `--allow-sensitive`.
- A document with a known factual error cannot be approved until you supply an edited version.
- Records are append-only and carry job id, KB version, code version, and model/prompt version.

Rubrics and record fields: [docs/rubrics.md](docs/rubrics.md).
How the agent will be evaluated, step by step: [docs/eval-plan.md](docs/eval-plan.md).

## How matching works

Everything is compared with SBERT embeddings (`all-MiniLM-L6-v2`). The model
turns a sentence into one 384-number vector; similar meanings give a high
cosine. There is no keyword or alias matching.

1. Each line under a known JD section is one requirement.
2. For each requirement and each evidence record: score = cosine(requirement, evidence claim + its skill names).
3. The requirement keeps its best evidence: >= 0.6 matched, >= 0.3 partial, else unsupported.
4. Overall fit = weighted mean over requirements (required 1.0, responsibility 0.7, preferred 0.5).
   >= 0.6 apply, >= 0.4 consider, else skip.
   A required item with no evidence (unsupported) caps the result at consider, never skip:
   no evidence in the KB is not proof the skill is missing. See `missing_required` in the prediction.

The thresholds are uncalibrated. Slice 1 is frozen as the baseline in
[docs/investigations/2026-11-27-cosine-baseline.md](docs/investigations/2026-11-27-cosine-baseline.md).
Improvement ideas are collected in [docs/ideas.md](docs/ideas.md).

### Extra: LLM judge (optional)

`match --judge-model VENDOR/MODEL` sends the JD and a CV to the model through
OpenRouter and asks one question: "should this candidate be shortlisted? Yes or No".
It reads the probability of the first answer token:

    p_yes = P(Yes) / (P(Yes) + P(No))

This is stored beside the fit score (`llm_judge` in the prediction) and compared
with the label (`judge_p_yes`, `judge_agree` in the evaluation). It does not change
the fit score or the recommendation. The CV is built from non-sensitive KB evidence
unless you pass `--cv file.txt`. The label is never in the prompt.

The model must return logprobs. Many OpenRouter models do not; then `p_yes` is
empty and a note says why.

### Second score: Jev

`match` also asks TypeSafe's Jev model, through OpenRouter: does the candidate's
experience and skill set align with the requirements of the job description? Jev gets three things as its state: the JD, the candidate's
experience (roles + non-sensitive evidence from the KB) and skills (KB skill names).
It returns the probability of yes. Needs `OPENROUTER_API_KEY`; `--no-jev` skips it.

The question and its yes/no criteria are in `src/score_llm/prompts/jev_shortlist.json`.
Edit that file to change the question. The result is stored as `jev` in the
prediction (probability, cost, latency, tokens) and compared with the label
(`jev_probability`, `jev_agree`). Like the LLM judge, it does not change the fit
score or the recommendation, and the label is never sent.

Code: `src/score_llm/score_llm.py` (the Jev question and call, the OpenRouter client, and the LLM judge).
`langchain-typesafe` is pinned to `0.0.1a3` because the OpenRouter client overrides internals that changed in 0.1.0.

We do not embed the whole JD as one vector. The model cuts input at about 256
word pieces, and one vector would blur twenty requirements together.

## Setup

```bash
uv sync                                        # creates .venv; add --extra anthropic for --llm anthropic
source .venv/bin/activate                      # or prefix commands with `uv run`
export FMNJ_KB_DIR=../career-knowledge-base
# FMNJ_DATA_DIR defaults to data/ (gitignored); set it to keep data elsewhere
export FMNJ_CANDIDATE_NAME="Your Name"
export OPENROUTER_API_KEY=...                  # only for --llm openrouter; type it in your terminal, never commit it
uv run playwright install chromium               # browser for LinkedIn search/scrape
git config core.hooksPath .githooks              # once per clone: blocks committing data/ (CVs, contacts, labels)
uv run pytest -q
```

Both repos should sit side by side:

```bash
git clone https://github.com/pjtina39/find-my-next-job
git clone https://github.com/pjtina39/career-knowledge-base   # private
cd find-my-next-job
```

## Run

```bash
uv run python -m src run                                 # the whole pipeline: search, scrape, match labelled jobs, then list what waits for you
                                                         # (--no-linkedin, --no-jev, --days N, --max N)
# or step by step:
# find jobs on LinkedIn (a Claude session writes data/search_jobs/searches.json with the job-search-boolean skill; you approve searches)
uv run python -m src linkedin-login                      # once: sign in by hand; session saved in data/common/ (gitignored)
uv run python -m src search                              # approved searches, jobs posted in the last 7 days (--days N, --only NAME)
uv run python -m src scrape                              # fetch up to 25 new job pages from the latest search (--max N)
# or add one job by hand
uv run python -m src ingest --jd jd.txt --company "Company" --title "Role" --url URL   # saves data/scrape_jd/jd/<company>_<role>=<uuid>.txt + an entry in data/scrape_jd/job.json
uv run python -m src label-page                          # page with every unlabelled JD: choose apply/skip/unsure, add fit/interest, download answers
uv run python -m src label-import ~/Downloads/labels-<time>.json   # saves those labels (never overwrites one)
uv run python -m src label JOB_ID apply --by me --source "decided before running the model"   # or one job by hand
uv run python -m src match JOB_ID                         # embedding score + Jev; --no-jev to skip Jev
uv run python -m src decide JOB_ID apply --fit 4 --pref 5 --reason "..."
uv run python -m src generate JOB_ID                       # no API needed
uv run python -m src generate JOB_ID --llm openrouter --model VENDOR/MODEL   # needs OPENROUTER_API_KEY
uv run python -m src generate JOB_ID --llm anthropic       # needs ANTHROPIC_API_KEY
# A new draft moves earlier unreviewed drafts to data/generate_cv_cl/<job>/_replaced/; reviewed ones stay. --keep-previous moves nothing.
uv run python -m src proofread FILE.md                    # spelling (British), grammar and punctuation, offline
uv run python -m src check-writing FILE.md                # signs of AI writing (skills/application-writing/humanize.md)
uv run python -m src prepare JOB_ID                       # approved CV + cover letter -> contact details filled, both checks, A4 PDFs in data/submit_application/<job>/ready/
uv run python -m src submit JOB_ID --method referral --status sent-to-referrer --confirmation "..."   # after you send it; needs an approved CV review
uv run python -m src export-dataset                       # labels + model features per job, for future training
uv run python -m src review JOB_ID GEN_ID --doc cv \
  --ratings factual_accuracy=5,relevance=4,evidence_selection=4,impact=4,writing_style=4,overall=4 \
  --comment "..." --edited my_cv.md --approve
uv run python -m src show JOB_ID
```

## Results

First real run done on 26 Nov 2026 (one job). Results are kept in the private
data folder, not here. One job is one case, not an accuracy number.

## Limitations

- **Requirement extraction is rule-based.** It relies on headings and bullets. Odd JD layouts need a check (`requirements.json` lists warnings).
- **The model downloads from Hugging Face on first run.** The build environment blocks that, so SBERT matching has only been tested with a fake encoder. Run it locally.
- **Thresholds and weights are guesses** (0.6/0.3 per requirement, 0.6/0.4 overall). None are tuned for SBERT yet. Re-check them after the first SBERT run. Tune them when there are more labelled jobs.
- **Education and seniority** are not in the KB, so they come back as `needs_human`.
- **Years of experience** is an estimate from role dates, not a claim.
- **The extractive generator** reuses evidence wording. It is safe but reads like a list. The LLM option writes better prose but has not been run yet (no key in the build environment).
- **The claim check** catches numbers and missing evidence. It does not catch a reworded claim that says more than the evidence.
- **Jobs only.** While search or scrape runs, a guard in `src/common/linkedin_browser.py` lets the browser open only `linkedin.com/jobs/...` pages and blocks LinkedIn's messaging, notifications, feed, network, invitation and profile calls. The code reads and scrolls; it never clicks Apply, Message, Connect or Follow. Each run record lists anything the guard blocked.
- **LinkedIn search uses your own account.** LinkedIn has no public job-search API, and its terms ban automated access. Search and scrape drive a visible browser signed in as you, one page at a time with a random 7–10 s pause between pages (about 10 s per job). Keep runs small. They depend on LinkedIn's page layout, via [joeyism/linkedin_scraper](https://github.com/joeyism/linkedin_scraper) pinned to a commit; when LinkedIn changes its pages, update that pin.
- **LinkedIn's AI-powered job search** (seen 29 Nov 2026) redirects `/jobs/search/` to `/jobs/search-results/`, drops the location parameter (it fell back to United Kingdom) and may read boolean operators loosely. The first real run still returned on-target London and UK jobs. Check results before trusting a search.
- **No UI, no application filling.** Planned for Friday.
