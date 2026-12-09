# Personal AI Engineering — Roadmap

**Last updated:** 30 November 2026  
**Sprint:** Complete first vertical slice, then publish portfolio case study  
**Milestone:** Career Agent on portfolio and CV  
**Current focus:** `find-my-next-job` — V0.1 slice done (CV and cover letter approved, PDFs ready for the referral) and V0.2 job discovery

Key: `[x]` done and checked against the repo or saved records · `[ ]` not done; *partial* notes say what exists.

## Objective

Build a personalised, feedback-driven AI system that automates the job application lifecycle: ingest a JD, assess career fit, decide whether to apply, tailor a CV and cover letter, assist with submission, and learn from human feedback and recruitment outcomes.

Build one real end-to-end vertical slice before scaling to multiple job sources.

## Master roadmap — priority order

- [x] Finish the Career Agent first vertical slice (the slice-1 job): the slice ends when I approve the tailored CV and cover letter. Done 29 Nov: ingest → label → match → decide → generate → review → approve, then `prepare` made the upload-ready PDFs. The application itself goes through a friend's referral, outside the agent.
- [ ] Send the PDFs to my friend, then record it: `submit JOB_ID --method referral --status sent-to-referrer` (run `prepare` again first).
- [ ] Publish a privacy-safe project case study on the existing [Vercel portfolio](https://tina-portfolio-jet.vercel.app/).
- [ ] Add the project and portfolio link to the CV.
- [ ] Continue using and improving the agent during the job search.
- [ ] Evaluate the agent: initial plan written 9 Dec in [docs/eval-plan.md](../docs/eval-plan.md). Next: label up to 30 jobs, add a report across all labelled jobs, hold out 10.
- [ ] Build additional GitHub projects and add each completed project to the portfolio in turn.

## Completed

### Personal Portfolio — V1
- [x] Build and deploy personal portfolio to Vercel

### Career Knowledge Base — V0.1
Repository: [career-knowledge-base](https://github.com/pjtina39/career-knowledge-base) (private).
- [x] Define experience, project, skill and evidence schemas
- [x] Ingest 4 roles, 21 atomic evidence records and 26 skills (since grown to 45 evidence records and 14 projects at KB `cfc8f65`)
- [x] Implement source traceability and verification status
- [x] Implement privacy and sensitivity controls
- [x] Pass schema, integrity, traceability and privacy validation
- [x] Pass 7 automated tests
- [x] Configure GitHub Actions
- [x] Document results and limitations

Status is based on the repository README supplied by the owner. Freeze the knowledge base for this sprint; do not duplicate or redesign it.

## V0.1 — First vertical slice: one real job

**Input:** One manually supplied Applied AI & ML Senior Associate JD and the existing private career knowledge base.

**Ground truth:** Human application decision = Apply (positive label, established before inference). This is a personal application preference, not proof of qualification fit or hiring success.

**Output:** Evidence-grounded match assessment, reviewed and approved CV and cover letter, and persistent feedback records. Submission is by a friend's referral, outside the agent, so this slice stops at approval.

```mermaid
flowchart TD
    A[Manual JD] --> B[Normalise JD and extract requirements]
    API[Future job API adapters] -.-> B
    K[Private career knowledge base] --> C[Embed atomic evidence]
    B --> D[Embed requirements]
    C --> E[Cosine similarity and top-k retrieval]
    D --> E
    E --> F[JEV or authorised match scorer]
    F --> G[Requirement scores and job recommendation]
    H[Pre-inference human Apply label] --> V[Evaluation only]
    G --> V
    V --> I{Human apply or skip}
    I -->|Skip| T[Private feedback store]
    I -->|Apply| J[Generate tailored CV and cover letter]
    K --> J
    W[Personal writing skill and approved examples] --> J
    J --> L{Human quality and style review}
    L -->|Revise| J
    L -->|Approve| M[Populate fields and upload documents]
    M --> N[Final human approval and submit]
    N --> O[Application record]
    V --> T
    L --> T
    O --> T
    T -.-> P[Future training and held-out evaluation]
    P -.-> F
    P -.-> J
    O -.-> Q[Future HR outcome tracking]
    Q -.-> T
```

## P0 — Complete the first vertical slice

Prioritise a working local pipeline and real application over UI or deployment. Reconfirm outstanding tasks against the repository.

### 1. Setup and ingest
- [x] Establish human decision for the slice-1 job: Apply
- [x] Create or open `find-my-next-job` and connect existing private KB (read-only via `FMNJ_KB_DIR`; KB commit recorded on every record)
- [ ] Confirm exact JD, vacancy status and referral route. *Partial: route = a friend's referral; the approved CV and cover letter PDFs are ready to send. Vacancy status not rechecked.*
- [x] Persist original JD, job ID, source and pre-inference human label; keep label out of inference context (`match` refuses to run without a label; a test checks model code never reads labels)
- [ ] Extract required/preferred skills, experience, achievements expected, responsibilities and mandatory requirements into a standard job schema. *Partial: rule-based extraction gives required / preferred / responsibility / context lines, years and education flags (24 requirements for this JD). No achievements field yet; an LLM extractor (Haiku) is planned.*

### 2. Retrieval, matching and decision
- [x] Embed atomic evidence records and job requirements using the same embedding model (SBERT `all-MiniLM-L6-v2`)
- [x] Compute cosine similarity and retrieve top-k evidence per requirement, retaining evidence IDs and scores
- [ ] Define replaceable MatchScorer interface; use JEV only if authorised and available, otherwise use an independent baseline and label it accurately. *Partial: Jev runs through TypeSafe on OpenRouter as a separate job-level shortlist score beside the cosine baseline, both labelled. No shared scorer interface yet.*
- [ ] Score requirement/evidence support using JEV probability (or baseline score); distinguish unsupported evidence from proven absence of a skill. *Partial: requirement support uses the cosine baseline; Jev scores the whole job, not each requirement. Unsupported ≠ absent is done: a missing required item caps the result at consider, never skip.*
- [x] Aggregate requirement scores with explicit weights and mandatory requirement checks; do not treat cosine or aggregate score as hiring probability (required 1.0, responsibility 0.7, preferred 0.5; `missing_required` cap)
- [x] Save retrieval results, scorer outputs, model/prompt versions, strengths, gaps and independent apply/skip recommendation
- [ ] Compare recommendation with human Apply label; record fit rating, preference, corrections and final apply/skip decision. *Partial: comparison saved (embedding disagreed, Jev agreed) and final decision = apply recorded; fit and preference ratings were left empty.*
- [x] Generate documents only after human decision to apply (enforced by `generate`)

### 3. Personal writing skill and application generation
- [x] Create `skills/personal-writing/SKILL.md` with concise, plain English, evidence-grounded claims, achievement-focused bullets and natural professional tone (v0.4: fixed November CV format, Technical Projects section, cover letter framework: hiring-manager read first, then five elements). Merged into `skills/application-writing` v1.0 on 1 Dec
- [x] `skills/humanize-writing/SKILL.md` (v0.1): avoid Wikipedia's signs of AI writing in every output; `check-writing` flags them. Now `skills/application-writing/humanize.md`
- [ ] Add separate CV and cover letter style rules and private approved writing examples. *Partial: separate CV and cover letter rules are in the skill; the private examples folder exists but has no approved examples yet.*
- [x] Generate tailored CV and cover letter using JD, retrieved evidence and versioned writing skill (Claude session, `generate --from-file`)
- [x] Validate claims and metrics against source evidence; check sensitivity before external use (claim check flags unsupported numbers, missing evidence, sensitive items and TODOs)
- [x] Save original outputs and evidence references
- [x] Review each document separately for factual accuracy, relevance, evidence selection, writing style and overall quality. *Both reviewed and edited by hand; no 1–5 ratings given (ratings are now optional: the edits are the feedback).*
- [x] Save ratings, comments, edits, approved versions and explicit preference pairs where appropriate. *Edits, approved versions and preference pairs (edited vs generated) saved for both documents; no ratings.*
- [x] Approve final documents only after factual errors are resolved (an unedited draft with claim-check flags can't be approved)
- [x] Contact details stay as `{email}`-style placeholders in every draft and review; `prepare` fills them from a private file and refuses if one is empty
- [x] Proofreading guardrail before sending: British spelling, grammar, punctuation, bullet full stops, en dashes; offline, nothing sent out
- [x] Export ATS-friendly A4 PDFs (selectable text, one column); the cover letter carries only the date, no name heading or contacts

### 4. Application automation

*Not part of slice 1: that application goes through a friend's referral. Kept for later jobs that are applied for directly.*

- [ ] Inspect the employer's application form and permitted automation options
- [ ] Map known career data to fields; request missing information instead of guessing. *Partial: `prepare` fills contact placeholders and names what's missing; no form mapping yet.*
- [ ] Populate fields and upload approved documents where supported. *Partial: upload-ready PDFs; no upload.*
- [ ] Pause for final human review and explicit submission approval
- [ ] Submit application or use manual fallback for login, CAPTCHA, referral or platform restrictions
- [ ] Save confirmed submission status, application ID, document versions and timestamp; initialise recruitment outcome as pending. *Code ready and tested: `submit` records the approved and sent files with outcome pending; not used for a real job yet.*

### 5. Feedback persistence and smoke test
- [ ] Persist separate job decision, CV quality, cover letter quality and application outcome records. *Partial: decision, CV and cover letter review records exist; no application outcome record yet.*
- [ ] Link records by job/application/generation IDs; store KB, embedding, scorer, prompt and writing skill versions. *Partial: job, prediction and generation ids link up; KB, embedding model, code and Jev model versions are stored. Writing skill version is not yet stored in the generation record.*
- [ ] Test one end-to-end run and confirm feedback survives restart. *Partial: the full pipeline is tested on synthetic data (33 tests); the real run reached approval and upload-ready PDFs, and records survive restarts. `run` does every automatic step and lists what waits for me.*
- [x] Commit code without private data or secrets; document actual results and blockers (all private data in gitignored `data/`; slice-1 baseline documented)

### Definition of done
- [x] Slice-1 JD ingested and relevant evidence retrieved using embeddings and cosine similarity
- [x] Independent match scoring completed with JEV or explicitly identified fallback; human decision recorded
- [x] Tailored CV and cover letter reviewed for accuracy and personal writing style; feedback and approved versions saved
- [ ] ~~Application populated and submitted with explicit approval, or external blocker documented and manual fallback used~~ *Not for this slice: application by a friend's referral.*
- [x] First labelled case and document feedback available for future training (label, edits and preference pairs; `export-dataset` writes one row per labelled job)

### Repository changes since the first run
- Slice-1 baseline and investigation logged; ideas log started (27 Nov).
- Regenerating moves unreviewed drafts to `data/generate_cv_cl/<job>/_replaced/` and records them; reviewed drafts never move (PR #3, merged 29 Nov).
- One folder per step in `src/` and `data/` (search, scrape, label, match, embedding, evaluate, decide, generate, review); descriptive file names; skills discoverable in `.claude/skills/`.
- Employer name removed from public files (older git history still contains it).
- One script per step, `main.py` runs the pipeline, labelling page, proofreading and AI-writing checks, PDF export; ten review fixes (PR #4, merged 30 Nov).
- Roadmap tracked; the hook that blocks `data/` from commits is in `.githooks/` so clones get it (PR #5, merged 30 Nov).

## P1 — Publish Career Agent and update CV

- [ ] Add a scalable project gallery to the existing Vercel portfolio (not a rolling dashboard).
- [ ] Create a dedicated Find My Next Job case study page with problem, architecture, technical approach, human review, evaluation, actual results, limitations and changelog.
- [ ] Add privacy-safe screenshots or a synthetic demo and link to public GitHub code/documentation where available.
- [ ] Keep private career evidence, real application documents, feedback and employer-proprietary assets out of the public site.
- [ ] Add a Selected Personal Projects entry to the CV and link directly to the case study; add portfolio URL to CV header.
- [ ] Describe implemented and tested capabilities accurately; distinguish planned learning features.

## First matching experiment — progress to verify

**Frozen as the slice-1 baseline (27 Nov 2026)** in `docs/investigations/2026-11-27-cosine-baseline.md`, with prediction id, code commit `20f6399` and KB commit `cfc8f65` so it can be reproduced. 24 requirements extracted, 20 scored. Best cosine per requirement ranged 0.201–0.479 (median 0.427), so none reached "matched" (0.6). Fit 0.397 → skip; human label apply; Jev shortlist probability 0.83 (agrees with the label).

Findings so far: the KB has the coverage (low scores are not missing evidence); the top-3 candidates are often near-tied; 10 of 20 requirements pick one of the same 3 generic records ("hub" evidence). Next: Q1–Q4 in the investigation note (retrieval, evidence representation, meets-vs-related discrimination, input context), then thresholds once there are about 5 apply and 5 skip labels. Do not treat the shortlist score as requirement-level support or a calibrated hiring probability. Ideas logged in `docs/ideas.md` (store KB embeddings once, re-embed only changed records).

## Learning and automation design

Initially use human decision gates and a versioned writing skill. Ratings do not update model weights automatically. Collect positive and negative job labels, separate qualification and preference scores, document ratings and approved edits. Keep held-out jobs separate from training and assess agreement, false apply/skip decisions, factual grounding, style quality and editing effort. One positive sample is not enough to train or validate a classifier.

As sufficient representative data accumulates, train and validate personalised matching/ranking models and optimise generation through approved examples, prompt refinement or preference learning. Reduce routine human review only when held-out results and safety checks justify it; retain review for uncertain cases, factual issues and final submission approval. Connect permitted job website APIs via adapters for discovery and use supported application interfaces; discovery APIs do not necessarily support submission.

## Future backlog — Find My Next Job

### V0.2 — Scale job discovery and automation

Started 29 Nov 2026 (branch `feature/boolean-search`):
- [x] `job-search-boolean` skill: a Claude session turns the KB and CV into LinkedIn boolean searches with a keyword bank traced to evidence; saved to `data/search_jobs/searches.json` for approval (8 searches drafted, broad first; none approved yet)
- [x] `linkedin-login`, `search` and `scrape` commands (Playwright via joeyism/linkedin_scraper, pinned): approved searches → job URLs from the last N days → one job page at a time (random 7–10 s pause, about 10 s per job) → JD saved with source URL, search name and posted date
- [x] Jobs-only guard: the browser can open only `linkedin.com/jobs` pages; messaging, notifications, feed, network and profile calls are blocked and logged
- [x] First real run: 1 search → 10 new jobs; 3 scraped, 7 queued. LinkedIn's AI-powered search drops the location filter and may read boolean loosely
- [x] Queued jobs from every search run are kept until scraped; an expired LinkedIn session stops the run with a sign-in message
- [x] Labelling page: one HTML page with each unlabelled JD, matched search words highlighted, Apply / Skip / Unsure with reasons and ratings; answers saved as JSON and imported with `label-import`
- [ ] Label the 3 scraped jobs; approve searches
- [ ] Haiku extraction in parallel (facts and requirement list per JD; no apply/skip score before the human label)
- [ ] Integrate permitted job APIs through independent adapters. *LinkedIn has no public job-search API; current search uses your own signed-in browser, so keep runs small.*
- [ ] Support multiple sources, scheduled ingestion and deduplication. *Partial: deduplication by LinkedIn job id, within a run and against saved jobs; one source, no scheduling.*
- [ ] Implement batch matching and personalised ranking
- [ ] Extend application assistance to supported platforms

### V0.3 — Personalised classifier and active learning

**Goal:** Learn P(Apply | job, career evidence, preferences) from my independent Yes/No decisions, not the probability of hiring success.

```mermaid
flowchart TD
    A[Job API or manual JD] --> B[Frozen JD embeddings]
    A --> C[Career evidence retrieval and JEV scoring]
    A --> D[Structured job preference features]
    B --> E[Personalised classifier]
    C --> E
    D --> E
    E --> F[Apply / Unsure / Skip recommendation]
    F --> G[Human review and independent label]
    G --> H[Versioned labelled dataset]
    H --> I[Train and held-out evaluation]
    I --> J{Validated improvement?}
    J -->|Yes| E
    J -->|No| K[Retain baseline]
```

- [x] Build job review interface: Yes / No, optional unsure or deferred, reasons and separate qualification-fit and interest ratings (the labelling page).
- [x] Capture labels independently of model recommendations where practical; log whether reviewer saw the prediction. *Matching refuses to run before a label exists and the labelling page shows no model output, so no label is made after seeing a prediction.*
- [ ] Review diverse jobs, including positive and negative examples and jobs outside current retrieval shortlist.
- [ ] Persist original JD, source, job ID, embedding model/version, JD embedding, cosine retrieval features, JEV scores, skill coverage, seniority, salary/location where known, preference features, label and timestamp.
- [ ] Keep missing features explicit; exclude post-decision information and human labels from inference inputs.
- [ ] Freeze retrieval embeddings initially; train a regularised logistic regression classifier on top of embeddings and matching features once both classes have enough representative examples.
- [ ] Compare feature-only, embedding-only and combined classifiers against cosine, JEV and rules baselines; tune regularisation and thresholds on validation data.
- [ ] Deduplicate and group near-identical jobs; use held-out or chronological evaluation to avoid leakage.
- [ ] Evaluate precision, recall, F1, PR-AUC, false skips, false applies and probability calibration; report sample sizes and uncertainty.
- [ ] Define Apply / Unsure / Skip thresholds based on validation results and cost of missing suitable jobs.
- [ ] Implement uncertainty sampling plus random audits of confident predictions; retain representative evaluation data separate from active-learning samples.
- [ ] Retrain in batches, version models and deploy only validated improvements; retain rollback.
- [ ] Explore personalised ranking when enough preference comparisons exist.
- [ ] Later experiment with contrastive embedding fine-tuning using suitable positive/negative pairs or triplets; job-level labels alone do not establish requirement-to-evidence relevance.
- [ ] Evaluate fine-tuned embeddings on both preference matching and evidence retrieval before replacing any frozen encoder.
- [ ] Gradually automate routine matching and document generation only after quality gates are met; retain explicit final submission approval.

### V0.3b — Personal writing learning
- [ ] Collect separate CV and cover letter quality ratings, corrections and approved versions.
- [ ] Version the personal writing skill and retrieve approved examples.
- [ ] Compare prompt refinement and example retrieval against baseline; explore preference learning when data permits.
- [ ] Evaluate factual grounding, style, relevance and editing effort on held-out jobs.

### V0.4 — Recruitment outcome tracking
- [ ] Integrate authorised email API and classify recruitment messages
- [ ] Link messages to application records
- [ ] Distinguish automatic acknowledgements from positive HR responses
- [ ] Track screening, interviews, rejections and offers
- [ ] Measure positive HR response rate as primary early outcome metric
- [ ] Measure interview and offer conversion rates using defined observation windows
- [ ] Treat pending applications as unresolved, not failures

### V0.5 — Closed-loop optimisation
- [ ] Analyse relationships between matching, document quality and recruitment outcomes
- [ ] Define reward signals; account for noisy, delayed outcomes and external hiring factors
- [ ] Explore reward modelling, outcome-driven ranking and contextual bandits if data supports them
- [ ] Validate and version model updates; monitor performance

## Success metrics

- Human-model agreement on apply decisions (one sample is a case result, not overall accuracy)
- Qualification-fit and preference rating agreement
- CV and cover letter quality ratings, factual grounding and human editing effort
- Time saved per application
- Positive HR response rate, interview conversion rate and offer conversion rate

## Future backlog — Career Knowledge Base
- [ ] Model education, certifications and languages
- [ ] Ingest additional verified public projects
- [ ] Implement approved public export
- [ ] Automate CV extraction and evidence deduplication
- [ ] Resolve unsupported portfolio metric
- [ ] Improve source verification

## Independent learning and research — no sprint deadline

Separate from `find-my-next-job`. Build as independent GitHub projects, then add completed, suitable projects to the Vercel gallery individually. No separate live deployment required unless useful.

### Personal Intelligence Agent
- [ ] Define learning interests and connect permitted information sources
- [ ] Implement relevance classification, ranking and personalised digest
- [ ] Collect feedback and explore recommendation models

### LLM Evaluation
- [ ] Build reusable evaluation framework on public or synthetic data
- [ ] Compare models and prompts; study calibration, consistency and uncertainty
- [ ] Explore paired bootstrap confidence intervals and agent evaluation
- [ ] Document reproducible experiments

### Retrieval Lab
- [ ] Compare chunking, embeddings, lexical/semantic and hybrid retrieval
- [ ] Explore reranking and evaluate relevance, latency and cost

### AI Engineering Skills
- [ ] Develop system design, APIs, databases, Docker, CI/CD, model serving and observability skills

## Development principles

- One real vertical slice before scaling; timebox optional complexity.
- Human ground truth before inference; keep labels separate from model inputs.
- Collect feedback from the first interaction; ratings do not automatically train a model.
- Ground every claim in evidence; preserve privacy and never invent qualifications.
- Never submit without explicit human approval; respect platform restrictions.
- Evaluate before updating models; distinguish implemented, tested and planned features.
