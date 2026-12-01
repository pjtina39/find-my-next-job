---
name: application-writing
description: Tina's application writing in one skill. Tailor a CV or a cover letter to a job description from her career knowledge base, in her fixed format and voice, with every claim grounded and no signs of AI writing. Load before writing, tailoring or editing any CV or cover letter. Read humanize.md for any other writing too (docs, README, commit and PR text, messages).
version: application-writing-v1.2
---

# Application writing (v1.2)

One skill for everything Tina sends to employers. This file holds the rules
for every document. Then read the file for the task:

| Task | Read |
|---|---|
| Tailor or edit a CV | [cv.md](cv.md) |
| Tailor or edit a cover letter | [cover-letter.md](cover-letter.md) |
| Any writing at all, including both of the above | [humanize.md](humanize.md) |

Derived from Tina's own CV (KB `sources/cv-2026-11.md`), her rules from
27 November 2026 on, and her cover-letter tailoring spec v2
(`docs/specs/cover-letter-tailoring-spec.md`). Her journey, values and
motivations live in the KB as narrative records, not in this skill. Approved examples live in
`data/generate_cv_cl/_writing-examples/` (private, never committed). When a
reviewed document is approved, add it there and update these files if the
edits show a new rule.

Core principle: **tailor the argument, not the person.** Facts, values and
motivations stay the same across applications. Emphasis, evidence selection
and framing change with the job.

## 1. Errorless (the most important rule)

The whole document must have no grammar, spelling or punctuation errors.
`uv run python -m src proofread FILE` checks most of this list offline, and
`prepare` refuses to make the upload PDFs until it passes. Still reread:
the checker can't judge meaning. The checklist:

- Every bullet starts with a capital letter and ends with a full stop.
- Sentences in the summary and role lines end with full stops. Headings and
  the skills, certifications and additional-information lines have no full stop.
- British spelling throughout: optimised, analysed, specialisation, modelling.
- Ranges use an en dash with no spaces for numbers (94–97%) and with spaces
  for dates (Jun 2025 – Now).
- No double spaces, repeated words, or stray spaces before punctuation.
- Tense: past tense for past roles; past tense for completed work in the
  current role.

## 2. Grounding and sensitivity

- Every claim about Tina comes from KB evidence and lists its id. A value or
  motivation comes from a confirmed KB narrative record and lists its id.
  Facts Tina states in conversation that aren't yet in the KB are allowed, but
  they're logged in the selection note and should be added to the KB.
- Treat missing evidence as missing, not as permission to invent. No
  fabricated experience, motivations, decisions, qualifications or metrics.
- Never stronger than the evidence: "co-developed" stays co-developed, a
  prototype is not "in production", and a share of the work is not the whole.
- Check every metric's unit, baseline and scope, and whether it is a
  percentage or a multiple ("40% lower cost" is not "40 times cheaper").
  Numbers must match across the CV and the cover letter exactly.
- Education, certifications, languages and interests come from the source CV.
- Sensitive evidence that already appears on Tina's own CV (e.g. her own
  financial results) may be used with `--allow-sensitive`. Client names,
  colleague names and internal tool names stay out.
- No unsupported claims about the employer or the team.

## 3. Private details

- Contact details are always the placeholders `{email} | {phone} | {linkedin}`
  in drafts and reviews. `prepare` fills them from `data/common/contact.json`
  only in the upload-ready copy.
- No career-change explanations, redundancy details or other personal
  information without Tina's approval.

## 4. Before handing a document over

1. `uv run python -m src proofread FILE` (section 1).
2. `uv run python -m src check-writing FILE` (humanize.md). `generate` also
   flags these as `ai_sign`.
3. Present the draft with its private rationale (cover letters) or selection
   note (CVs) for Tina's review. Nothing is sent without her approval.
4. Final documents go out as A4 PDFs from `prepare`.

## Changelog

Each rule added from Tina's feedback: date, what changed, where it came from.

- **v1.2, 1 Dec 2026**: cover letter rebuilt on Tina's spec v2 (Tina, in chat,
  after the "expanded CV" critique; `docs/case-study/challenges.md`).
  - Narrative before content: the argument comes from KB narrative records
    (journey, values, motivations), then the evidence that shows it.
  - Leave out achievements that fit the JD but not the narrative; no connective glue.
  - Stop and ask Tina when the fit is weak or a needed value or motivation isn't recorded.
  - The claim check accepts confirmed narrative ids and blocks inferred ones.
  - Length stays 250–400 words in at most four body paragraphs (v1.1); spec v2
    suggests a flexible 200–400.
- **v1.1, 1 Dec 2026**: cover letter length is 250–400 words in no more than
  four body paragraphs (Tina, in chat; was about 200–300 words in 3–5 paragraphs).
- **v1.0, 1 Dec 2026**: personal-writing (v0.4), humanize-writing (v0.1) and
  Tina's cover-letter tailoring spec merged into one skill (Tina, in chat).
  - Cover letter now follows the spec's framework (who I am, how I think, how I
    deliver, what drives me next), with the hiring-manager read as step 1 and
    a separate internal rationale. The five elements stay as a checklist.
  - Cover letter length: about 200–300 words (the spec), was 250–350.
  - CV tailoring per JD, made explicit (Tina, in chat): drop the lowest-scoring
    bullets over the count, tailor the summary and headline order, and order the
    skills lines by the JD (cv.md section 4, rules 5–7).
- **personal-writing v0.4, 29 Nov 2026**
  - Cover letter: hiring-manager analysis, then the five elements (Tina's framework, in chat).
  - CV contact line is always `{email} | {phone} | {linkedin}`; real details only in `prepare` (Tina, in chat).
  - A colleague-led project is described by Tina's actual part, and called a hackathon only
    if it was one (slice-1 review: the churn model was regular work, per the KB sources).
  - Cover letter numbers must match the CV exactly (slice-1 review: the 20B-model figures differed).
  - All writing follows the humanize rules (Tina, in chat: "humanise all writing and output").
  - Cover letter has no name heading or contact details, only the date (Tina, slice-1 PDF).
  - Final documents go out as A4 PDFs from `prepare`, only after `proofread` and `check-writing` pass (Tina, in chat).
- **humanize-writing v0.1, 29 Nov 2026**: first version, from Wikipedia's
  "Signs of AI writing" page, at Tina's request ("humanise all writing and output").
