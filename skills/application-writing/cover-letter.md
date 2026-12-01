# Cover letter (application-writing)

Read SKILL.md first: errorless, grounding and private-details rules apply here too.

A cover letter complements the CV; it doesn't turn its bullets into prose.
It shows who Tina is, how she thinks, how she delivers value and why this
opportunity is a logical next step.

- CV: what have I done, and what did I achieve?
- Cover letter: how do I think, why did my actions matter, and why is this
  opportunity relevant to me?

Reuse strong CV evidence where it fits, but add context, reasoning or
motivation rather than repeating it.

## 1. Inputs

- The JD and any employer or team context available.
- Tina's CV, preferably the version tailored to this job.
- The career KB: identity, career path, working principles, projects,
  decisions, challenges, outcomes and motivations.
- Her writing preferences (this skill) and approved claims.
- Feedback from earlier applications, if any.

## 2. Workflow

Think before writing. Steps 1–4 go in the generation's private rationale
(`data/generate_cv_cl/_tailoring/`) before a word of the letter is drafted.

1. **Read the JD as the hiring manager.** Take the role of an experienced
   hiring manager at {company} for this team, and write down:
   - the top 2–5 things they most need, in the JD's own words (what is
     repeated or stressed), keeping explicit requirements apart from inference;
   - the most revealing evidence: what in Tina's record would make them stop and read;
   - the worries they would have (career change, seniority, domain, gaps) and
     the evidence that answers each.
2. **Retrieve Tina's context**: identity, working principles, evidence and
   genuine motivations. Retrieve reasoning and decisions, not only achievement summaries.
3. **Choose the central argument**: one true theme that links her experience
   to the employer's needs. This is **the punchline**, one sentence on why
   Tina for this role. The letter opens on it.
4. **Choose the evidence**: one or two strong examples, not a catalogue.
   Check her personal part, relevance, measurable outcome and source.
5. **Build the narrative** (section 3), so each paragraph moves the argument on.
6. **Draft** a concise, natural letter in Tina's voice.
7. **Validate** with section 6 and the checks in SKILL.md section 4.
8. **Human review**: give Tina the letter and the rationale (section 7)
   separately, for approval before anything is sent.

## 3. Tailoring framework

| Part | How much it changes per job | Purpose |
|---|---|---|
| Who I am | Low | A consistent professional identity and career path |
| How I think | Medium | A real working principle that fits the employer's priorities |
| How I deliver | High | Evidence that shows that principle in practice |
| What drives me next | High | Her real motivations, linked to this opportunity |
| Closing | None | Brief and professional |

These are narrative functions, not paragraph headings: combine them when it
reads better. One argument runs through the letter:

```text
Professional identity / career path
    ↓
Relevant observation or working principle
    ↓
Evidence: decision → action → outcome
    ↓
Real motivation for this opportunity
```

"How I think" and "How I deliver" must connect: the evidence shows the
stated principle, not an unrelated achievement. Where the KB supports it, tell
it as observation or challenge → judgement → action → outcome → relevance.
Not every example needs every step. Never invent a challenge, thought process
or cause to complete the shape.

### Role examples

Directions to check against the KB and the actual JD, not claims to insert.
Choose by the job's priorities, not its title.

| Role | How I think | How I deliver |
|---|---|---|
| Applied AI / ML | AI development should be systematic, measurable and reproducible; model choice should follow evidence. | Reusable evaluation frameworks, model benchmarking, production retrieval experiments. |
| Forward Deployed Engineer | A technical solution matters when it solves a real user problem and gets adopted. | Entity-resolution pipelines, agentic workflows, rapid prototyping, stakeholder work and technical communication. |
| Data Scientist | Reliable decisions need rigorous validation, awareness of uncertainty and business context. | Experiment design, statistical analysis, model evaluation and business recommendations. |
| AI Researcher | Aggregate metrics can hide important failure modes. | Error analysis, prompt refinement, model comparisons and reproducible experiments. |

## 4. The five elements (checklist)

Every letter also does these:

1. **Connects skills to the role**: the most relevant experience and results,
   matched to the needs from step 1, named in the JD's words.
2. **Shows motivation**: why this role, company and industry. It must be
   Tina's own words or confirmed by her; leave a `todo` until then.
3. **Gives extra context** (career change, gaps, relocation, visa status, a
   non-traditional path), framed as a strength, only when true, useful and approved.
4. **Demonstrates communication**: clear, plain and errorless, in short paragraphs.
5. **Stands out**: a pitch that couldn't be sent to another company, with at
   least one link between Tina's evidence and this team's specific problem.

## 5. Writing and format

- Plain, natural British English: concise, direct, confident, professional.
- 250–400 words and no more than four body paragraphs, unless the employer asks
  otherwise. The greeting and the fixed closing lines (thank you, sign-off, name)
  don't count as body paragraphs.
- Show qualities through decisions and actions, not self-description.
- Keep meaningful technical detail and verified business outcomes.
- Active voice and accurate ownership verbs: led, co-developed, contributed, evaluated.
- No flattery, generic enthusiasm, keyword stuffing or formula transitions
  (see humanize.md). Don't repeat motivation in several paragraphs, list
  unrelated achievements or force a personal story the evidence doesn't support.
- Don't repeat CV bullets word for word or start consecutive paragraphs the same way.
- Every number matches the CV exactly.
- No name heading and no contact line (the CV carries them); `prepare` adds
  only the date above the greeting.
- Open with "Dear Hiring Team," unless a name is known. Close with "Thank you
  for your time. I would welcome the chance to talk." then "Kind regards," and her name.

## 6. Validation

Rate each dimension separately; writing quality is not factual accuracy.

| Dimension | Question |
|---|---|
| Authenticity | Does it sound like a specific person with real experience and motivations? |
| Factual grounding | Can every material claim be traced to the KB or to Tina's confirmed input? |
| Reasoning | Does it show how she approaches problems? |
| Evidence | Do the examples show the stated working principle? |
| Coherence | Do the paragraphs build on each other rather than list skills? |
| Role relevance | Does the central argument answer the employer's actual priorities? |
| CV complementarity | Does it add something beyond the CV? |
| Motivation | Is the reason for applying specific, credible and consistent with her goals? |
| Language | Natural, concise, free of needless jargon? |

Hard rules: SKILL.md section 2. An LLM's confidence is not proof of a fact.
An unresolved material claim needs Tina's review before anything is sent.

Across jobs: different JDs should give clearly different arguments and
evidence while her identity and facts stay the same.

## 7. Output

Two separate outputs:

**A. The letter**, complete and ready to review, with no annotations,
evidence ids or analysis headings.

**B. The tailoring rationale** (internal, in `data/generate_cv_cl/_tailoring/`, never sent):
- employer priorities and the central argument;
- the working principle chosen and its evidence ids;
- why each example was chosen;
- what was tailored and what stayed the same;
- unsupported claims, assumptions and questions for Tina;
- validation results and approval status.

Mark which facts and motivations Tina confirmed and which are inferred, and
ask her to confirm an inference the letter relies on.
