# Evaluation plan

Initial plan, 9 Dec 2026. Nothing in the "Status" column is new work: it says
what the repo already does. Everything else is planned and not built.

## Why evaluate

The agent is a pipeline, not one model call: search, scrape, match, decide,
generate, review, submit. A single "does it work" number would hide which step
is failing. So the plan scores each step on its own question, then looks at the
whole run.

Public coding benchmarks (HumanEval, SWE-bench, Terminal-Bench) do not apply.
None of them involve job descriptions, my evidence or my writing. The same idea
carries over: a fixed set of cases, a fixed way to grade, and a number to
compare between versions.

## What we evaluate, step by step

| Step | Question | Check | Metric | Status |
|---|---|---|---|---|
| search | Are the jobs it finds worth my time? | Share of found jobs I label apply; dead or duplicate links | precision of search results; duplicate rate | Labelling page and dedup by job id exist. No metric yet. |
| scrape | Is the saved JD complete? | Requirement sections non-empty; page failures logged | scrape success rate; share of JDs with parsed requirements | Run logs exist. No metric yet. |
| match | Does the recommendation agree with my call? | Compare recommendation with the label saved before matching | strict and lenient agreement; false skips; false applies | `evaluate_match` compares one job. Only one labelled case so far. |
| match (requirements) | Is the evidence it picked for each requirement the right evidence? | I check a sample by hand: right, related, wrong | share of requirements with correct top-1 and top-3 evidence | Not built. The baseline note found near-tied candidates and "hub" records, so this matters. |
| match (LLM score) | Does Jev's probability separate apply from skip? | Jev `p_yes` against the label | PR-AUC and calibration once there are enough labels | `jev_probability` and `jev_agree` are stored per job. |
| generate | Is every claim true and traceable? | Claim check: unsupported numbers, claims with no evidence, sensitive items | flags per document; share of documents with zero flags | Claim check exists. |
| generate | Is it good writing in my voice? | CV and cover letter rubrics (1–5) plus `check-writing` | mean rubric score; AI-writing flags per document | Rubrics exist in `docs/rubrics.md`. Ratings are optional and none are filled in yet. |
| review | How much do I have to fix? | Compare generated and approved text | edit effort: share of words changed | Preference pairs (edited vs generated) are saved. The metric is not computed. |
| whole run | Is it worth using? | Time per application, compared with doing it by hand | minutes saved per application | Not tracked. |
| outcomes | Do applications get replies? | V0.4 email tracking | positive response rate, interview rate | Planned in V0.4. |

The decide and submit steps are human decisions, so they are recorded but not
scored.

## Test sets

1. Labelled jobs. Target 30 jobs, about half apply and half skip, labelled by me
   before any model sees them. Today there is 1. Include hard cases on purpose:
   a vague JD, a role one level too senior, a role in a different field, two
   near-identical postings, a posting that has since closed.
2. Held-out jobs. Set aside 10 of the 30 and do not use them to tune thresholds
   or prompts. Look at them only when comparing finished versions.
3. Frozen snapshots. Keep the scraped JD text so a re-run next month uses the
   same input. LinkedIn results change daily, so search results themselves
   cannot be a fixed test set.
4. Synthetic fixtures in `tests/fixtures` stay for CI. They check that the code
   runs, not that matching is good.
5. Documents. Every approved CV and cover letter adds one row to the review
   set. Ten reviewed documents is enough to check whether an LLM judge agrees
   with my ratings.

## How to grade

Use the cheapest method that works, in this order.

1. Code checks. Claim check, `check-writing`, link and field checks. Free, repeatable.
2. LLM judge. Only for fuzzy questions such as "does this paragraph tie to the
   role". Before trusting it, compare it with my own ratings on about 10
   documents. If they disagree, fix the judge prompt first.
3. Human review. I read a sample every round. This is the ground truth, and
   the labels and rubric scores come from it.

## How to read the numbers

- With fewer than 30 labelled jobs, report counts ("7 of 10 agree"), not
  percentages, and say the sample is small.
- False skip is the costly error: the agent says skip and I would have applied.
  Report it separately from false apply.
- Compare against baselines, not against zero: a random guess, the cosine
  rules, Jev alone and a plain keyword match. A new method must beat these.
- Tune thresholds on the non-held-out jobs only. The 0.6 and 0.4 cut-offs are
  first guesses.
- One job is one case, not an accuracy figure.

## The loop

1. Freeze the test set and write down the current scores.
2. Change one thing: the extractor, the embedding model, a threshold, a prompt.
3. Re-run the same set.
4. Keep the change only if the scores improve and no important case gets worse.
5. Log it in `docs/investigations/` with prediction ids, code commit and KB
   commit, as the cosine baseline note does.

## Risks to avoid

- Leakage. Labels never reach extraction, matching or generation. This is
  already enforced and tested. Keep it that way.
- Tuning on the held-out jobs.
- Judging only the final document. Also look at which evidence it chose.
- Counting a pending application as a failure.
- Changing the test set to make scores look better.

## Order of work

1. Label the 3 scraped jobs, then keep labelling until there are 30.
2. Add one report command that reads `evaluate_match/dataset.jsonl` and prints
   agreement, false skips, false applies and Jev scores across all labelled jobs.
3. Hand-check requirement evidence on 5 jobs.
4. Compute edit effort from the saved preference pairs.
5. Fill in the document ratings for the next approved CV and cover letter.
6. Freeze the held-out 10.
7. Add a search precision number from the labelled search results.

## Open questions

- Is 30 labelled jobs enough to say anything about thresholds, or should the
  first claim be only "better than the baselines"?
- Which baseline is the fair keyword match: the boolean search terms or a TF-IDF
  score?
- Should the held-out set be chosen at random or by date?
