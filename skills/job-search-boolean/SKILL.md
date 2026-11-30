---
name: job-search-boolean
description: Turn Tina's career knowledge base and CV into LinkedIn boolean job searches (keywords, phrases, exclusions, queries) saved for her review. Use when asked to create, refresh or improve job searches, or before running the job search/ingest step.
version: job-search-boolean-v0.1
---

# Boolean job searches from the KB (v0.1)

Output: `$FMNJ_DATA_DIR/search_jobs/searches.json` (default `data/search_jobs/searches.json`,
gitignored). Search strategy is private: never write it into the repo.
Tina reviews every search. The search command runs only searches with
`"approved": true`.

## 1. Read the inputs

From `$FMNJ_KB_DIR` (read-only):

- `sources/cv-2026-11.md` (or the newest CV in `sources/`): headline, summary, roles.
- `data/skills.json`: skill ids and aliases. Aliases are the words recruiters use.
- `data/evidence.json`: count how many records support each skill id. This
  is the strength of a skill.
- `data/experience.json`: titles and dates, for seniority.
- `data/projects.json`: shipped projects, for extra themes.

Record the KB version: `git -C $FMNJ_KB_DIR rev-parse --short HEAD`.

## 2. Build the keyword bank

Every term must come from the KB. Don't add skills Tina has no evidence for,
even if they're popular (no "computer vision" when the KB has none).

| Group | What goes in | Source |
|---|---|---|
| Titles | Job titles that match her current and next role. Include the names other companies use for the same job. | CV headline, experience titles |
| Core skills | Skills with 3 or more evidence records | evidence counts |
| Supporting skills | Skills with 1–2 records, or only on the CV | evidence, CV |
| Synonyms | Both spellings and both forms: LLM / "large language model", NLP / "natural language processing", optimisation / optimization | skill aliases |
| Exclusions | Roles that are clearly wrong: wrong seniority (intern, graduate, director, head of) or wrong field | experience dates, Tina's stated preferences |

For each term keep the skill id or evidence ids it rests on.

## 3. Write the searches

- **Broad first.** Start with 1–2 broad searches: `(titles) NOT (exclusions)`,
  with no skill AND group, `"theme": "broad"` and a higher limit (about 15).
  The labels collected from them are the training data, so they must include
  jobs Tina would skip, not only close matches. Don't narrow to her current
  experience.
- Then 3–5 themed searches, one **theme** each (e.g. applied AI and LLM evaluation, NLP
  data science, analytics engineering for AI products). Order by fit: the
  theme with the most evidence first.
- Themed shape: `(titles) AND (core skills) NOT (exclusions)`. Add a third AND group
  only if the first run returns too many off-target jobs.
- Default location: the CV's location line. Tina's stated preference wins.
- Put a niche search (e.g. a language skill) last, with `"approved": false`
  and a reason, so Tina decides.

### LinkedIn syntax rules

- Operators in capitals: `AND`, `OR`, `NOT`. Lower-case words are search terms.
- Exact phrases in straight double quotes: `"applied AI"`.
- Group with brackets. Every `OR` list sits inside brackets.
- No wildcards (`*`) and no `+` or `-`. LinkedIn ignores them.
- Keep a query under about 250 characters. Long queries return odd results.
- Words next to each other with no operator are joined by AND, so quote
  multi-word titles.

### Check before saving

- Brackets and quotes balance; no lower-case `and`/`or`/`not` used as operators.
- Every term is in the keyword bank and traces to the KB.
- No client names, colleague names or internal tool names in any query.
- Each query was pasted into LinkedIn's job search box once, if a browser is
  available, and the first page looked mostly relevant. If not checked, say so.

## 4. File format

```json
{
  "version": "searches-v1",
  "skill_version": "job-search-boolean-v0.1",
  "kb_version": "<short sha>",
  "created_at": "<ISO time>",
  "created_by": "claude session (<model>)",
  "defaults": {"location": "London, United Kingdom", "limit": 10},
  "keyword_bank": {
    "titles": [{"term": "applied AI", "from": ["experience:<id>"]}],
    "core_skills": [{"term": "LLM", "skill_id": "llm", "evidence_count": 16}],
    "supporting_skills": [],
    "exclusions": [{"term": "intern", "reason": "seniority"}]
  },
  "searches": [
    {"name": "applied-ai-llm-eval", "theme": "applied AI and LLM evaluation",
     "query": "(\"applied AI\" OR \"AI researcher\") AND (LLM OR \"large language model\") NOT (intern OR director)",
     "location": "London, United Kingdom", "limit": 10,
     "why": "Strongest evidence: evaluation and LLM skills.",
     "approved": false, "checked_on_linkedin": false}
  ]
}
```

Rewrite the whole file when refreshing. Keep `approved` true only for searches
whose query didn't change.

## 5. Hand over

Show Tina a table: name, query, why, and the result of the LinkedIn check.
Ask her to set `approved` (or tell you which ones to approve) and to add any
preferences: location, remote, salary floor, industries to avoid.

## 6. Improve from results

Once jobs from a search have labels, count how many Tina labelled apply.
A search where most jobs get skip needs a tighter AND group or more
exclusions. Note the change and the reason under that search's `why`.
