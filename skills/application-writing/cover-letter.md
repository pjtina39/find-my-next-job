# Cover letter (application-writing)

Read SKILL.md first: errorless, grounding and private-details rules apply here too.
Built from Tina's spec v2 (`docs/specs/cover-letter-tailoring-spec.md`).

**Don't build a story around achievements. Use achievements to tell Tina's story.**

A cover letter complements the CV; it doesn't turn its bullets into prose.
It shows how Tina came to this work, what she values in it, how that shows
in what she has done, and why this role is a natural next step.

- CV: what have I done, and what did I achieve?
- Cover letter: how do I think, why did my actions matter, and why is this
  opportunity relevant to me?

Three kinds of tailoring, kept apart:

| Layer | What it picks | Where it matters |
|---|---|---|
| Content | Relevant, verified evidence and technical detail | The CV; in a letter, only what shows the narrative |
| Narrative | Tina's journey, values and motivations that link her to the role | The letter. Decide this **before** choosing any achievement |
| Style | Her own plain wording | Both. Sophisticated prose is not her voice |

The aim is not to cover as many requirements as possible. It is one coherent,
honest argument. Covering requirements is the CV's job.

## 1. Inputs

- The JD and any employer or team context available, and the job's apply/skip label.
- **Narrative records**: `<KB>/data/narrative.json` (KB at `FMNJ_KB_DIR`,
  default `../career-knowledge-base`). Tina's journey, values, principles and
  motivations, in her words, each with the evidence ids that show it. The
  letter's argument comes from here. Use only records with `status: confirmed`.
  An `inferred` record needs Tina's approval first.
- **Evidence records**: `<KB>/data/evidence.json`. The facts and numbers.
- Tina's CV, preferably the version tailored to this job.
- Approved letters in `data/generate_cv_cl/_writing-examples/` and feedback
  from earlier applications.

## 2. Stop before drafting when

- **The fit is weak.** The job has no apply label and Tina hasn't asked for
  it, or a central requirement is missing (strong similarity doesn't make up
  for it). Flag it for her instead of tailoring. LLM evaluation transfers to
  model validation; it isn't credit-risk or fraud modelling experience.
- **The narrative records can't carry the role.** The role needs a value,
  principle or motivation that no confirmed record states. Ask Tina the
  specific question (for example "what made you want to work closer to
  users?") and wait. Don't write around the gap with achievements or
  connecting phrases, and don't infer enthusiasm for the employer's domain
  from the JD.

## 3. Workflow

Steps 1–4 go in the private rationale (`data/generate_cv_cl/_tailoring/`)
before a word of the letter is drafted.

1. **Read the JD as the hiring manager.** Take the role of an experienced
   hiring manager at {company} for this team, and write down:
   - the top two or three things they most need, in the JD's own words,
     keeping explicit requirements apart from inference;
   - the worries they would have (career change, seniority, domain, gaps)
     and what in Tina's record answers each.
2. **Read the narrative records** in full. Then the CV.
3. **Choose the central narrative**: the journey, the one or two values and
   the motivation that best answer the employer's top needs. Write it as one
   sentence on why Tina for this role (the punchline). The letter opens on it.
4. **Choose the evidence that shows it.** Start from the chosen records'
   `evidence_ids`; add another record only if it shows the same value better.
   One or two examples. Check her personal part, outcome and source.
   **Leave out achievements that fit the JD but don't show the narrative**,
   however strong. They stay on the CV. Note each one left out, and why, in
   the rationale.
5. **Build the narrative** (section 4).
6. **Draft** in Tina's voice (section 6).
7. **Validate** with section 7 and the checks in SKILL.md section 4.
8. **Human review**: the letter and the rationale go to Tina separately.
   Nothing is sent without her approval.

## 4. Narrative framework

| Part | How much it changes per job | Purpose |
|---|---|---|
| My journey | Low | The experiences, curiosity and decisions that shaped her career |
| What I value in research or analytical work | Medium | What she enjoys about investigating problems and reading findings |
| What I value in problem-solving | Medium | What makes a solution worth it to her |
| Supporting evidence | High | The examples that show those values and meet the employer's needs |
| What I look for next | High | Her real motivations, linked to this role |
| Closing | None | Fixed (section 6) |

These are narrative functions, not paragraph headings. With at most four body
paragraphs, combine them, for example:

1. Journey and the punchline.
2. One value, shown by one example.
3. The second value and example, or more depth on the first. Leave this out
   rather than pad it.
4. What she looks for next and why this role fits.

Tell an example as observation or challenge → judgement → action → outcome →
relevance, where the records support it. Not every example needs every step.
Never invent a challenge, thought process or cause to complete the shape.

**No connective glue.** Each paragraph follows from the one before because the
argument does, not because a phrase says so. Phrases such as "That is why…",
"I hold X to the same standard" or "This same approach…" used to join
unrelated achievements are a sign that one of them doesn't belong. Drop the
example, not just the phrase.

### Role directions

Where to start looking, by the job's priorities rather than its title. Check
each against the narrative records; these are not claims to insert.

| Role | Value to lead with | Evidence that may show it |
|---|---|---|
| Applied AI / ML | Research: find out whether a model works; model choice follows evidence | Evaluation frameworks, model benchmarking, retrieval experiments |
| Forward Deployed Engineer | Problem-solving: a solution matters when it saves people time and gets adopted | Entity resolution, agentic workflows, prototyping, work with stakeholders |
| Data Scientist | Research, with business context and honest uncertainty | Experiment design, analysis, model evaluation, recommendations |
| AI Researcher | Research: aggregate metrics can hide failure modes | Error analysis, prompt refinement, model comparisons |

## 5. The five elements (checklist)

1. **Connects to the role**: the narrative answers the needs from step 1.
   It doesn't have to touch every requirement.
2. **Shows motivation**: why this role and company, from a confirmed
   narrative record or Tina's words. Leave a `todo` until then.
3. **Gives extra context** (career change, gaps, relocation, visa status, a
   non-traditional path), framed as a strength, only when true, useful and approved.
4. **Demonstrates communication**: clear, plain and errorless, in short paragraphs.
5. **Stands out**: couldn't be sent to another company unchanged; at least
   one link between Tina's evidence and this team's specific problem.

## 6. Writing and format

- 250–400 words and no more than four body paragraphs, unless the employer
  asks otherwise. The greeting and the fixed closing lines don't count as body
  paragraphs.
- Words Tina would write, not only words she would understand. Plain sentence
  structures and varied openings. No run of participial openings ("Having…"),
  no dangling modifiers, no elaborate transitions.
- Keep her technical terms where they are accurate; explain internal terms
  for an outside reader. Internal tool and model names stay out.
- Each paragraph adds something new. Don't restate a value or motivation in
  other words.
- Show qualities through decisions and actions, not self-description.
- Active voice and accurate ownership verbs: led, co-developed, contributed, evaluated.
- No flattery, generic enthusiasm, keyword stuffing or formula transitions
  (see humanize.md). "Journey" is on the humanize list: say what happened
  instead of "my journey".
- Don't repeat CV bullets word for word or start consecutive paragraphs the same way.
- Every number matches the CV exactly.
- No name heading and no contact line (the CV carries them); `prepare` adds
  only the date above the greeting.
- Open with "Dear Hiring Team," unless a name is known. Close with "Thank you
  for your time. I would welcome the chance to talk." then "Kind regards," and her name.

## 7. Validation

Rate each dimension separately; writing quality is not factual accuracy.

| Dimension | Question |
|---|---|
| Authenticity | Does it sound like a specific person with real experience and motivations? |
| Factual grounding | Can every fact be traced to an evidence record, and every value or motivation to a confirmed narrative record? |
| Reasoning | Does it show how she approaches problems? |
| Evidence | Does each example show the value it sits next to? |
| Coherence | Do the paragraphs build one argument rather than list achievements? |
| Role relevance | Does the narrative answer the employer's actual priorities? |
| CV complementarity | Does it add something beyond the CV? |
| Motivation | Is the reason for applying specific, credible and confirmed? |
| Language | Natural, concise, in her voice, free of needless jargon? |

Two quick tests:

- **Remove each example in turn.** If the argument doesn't get weaker, the
  example is there for coverage. Cut it.
- **Read only the first sentence of each paragraph.** They should make the
  argument on their own.

Hard rules (with SKILL.md section 2):

- Agreement between models is not accuracy against people; don't generalise a
  result beyond the task it was measured on.
- The letter doesn't hide a core qualification gap.
- Wording matches her accepted edits; simplify anything she wouldn't write.
- An LLM's confidence is not proof of a fact. An unresolved material claim
  needs Tina's review before anything is sent.

Across jobs: different JDs should give clearly different arguments and
evidence while her identity, values and facts stay the same.

## 8. Output

**A. The letter**, complete and ready to review, with no annotations,
evidence ids or analysis headings.

**B. The tailoring rationale** (internal, in `data/generate_cv_cl/_tailoring/`, never sent):
- the fit check (section 2), employer priorities and the central narrative;
- the narrative record ids used, and the evidence ids that show each;
- achievements left out and why;
- what was tailored and what stayed the same;
- unsupported claims, assumptions and questions for Tina;
- validation results and approval status.

In the lines file, a sentence that states a value or motivation cites its
narrative id in `evidence_ids`, the same way a fact cites evidence. The claim
check accepts confirmed narrative ids and flags `unconfirmed_narrative` for an
inferred one, which blocks approval until Tina edits the letter.

## 9. After review

Record accepted and rejected edits with reasons: factual correction, evidence
choice, narrative or style. A new statement Tina confirms about her journey,
values or motivations goes into the KB (`sources/narrative/` and
`data/narrative.json`), not into this skill. Promote a style preference into
this skill only when it recurs.
