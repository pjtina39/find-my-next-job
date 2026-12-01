# Challenges log (for the portfolio case study)

Problems found while building and using Find My Next Job, newest first. Each
entry says what happened, why, what I learned and what changes. Written to be
reused in the public case study, so it has no employer, client or private
career details.

## 1. Tailored cover letters read like an expanded CV (1 Dec 2026)

### What happened

The first real application went through two cover-letter drafts. The second
followed a new tailoring framework (who I am, how I think, how I deliver, what
drives me next), yet it still read like the CV in prose: one achievement per
paragraph, with numbers, chosen to cover the job's requirements. Phrases such
as "That is why..." and "I hold the systems I build to the same standard"
joined unrelated achievements to make them look like one argument.

The framework was right; the letter didn't follow it. I wanted narrative
tailoring and got content tailoring:

- **Content tailoring** picks the relevant skills, projects and achievements.
  A CV needs this.
- **Narrative tailoring** picks one central professional theme and shows how I
  notice problems, form judgements, decide and deliver. A cover letter needs this.

The aim is not to cover as many requirements as possible. It is a coherent,
honest argument about who I am, how I think, how I deliver and why this role
is a natural next step.

### Diagnosis

I checked three layers before changing anything.

| Layer | Finding | Weight |
|---|---|---|
| Knowledge base schema | Evidence records hold achievements only: claim, metrics, skills, source, my share of the work. No fields for what I noticed, the options I weighed, why I decided or what I learned. No records for working principles, motivations or professional identity. Of 45 evidence records, five mention a purpose or a cause ("to inform model selection"); none records what I noticed first, what I weighed or why I chose an approach. | Root cause |
| Retrieval strategy | Requirement-first: list the job's needs, then fetch evidence for each, the same way the matcher maps requirements to evidence. Every line had to cite an evidence record, and the claim check rewards sentences full of numbers. | Made it worse |
| Skill instructions | The narrative framework was there, but step 1 produced a list of needs, a checklist item asked to connect skills "in the JD's words", and a table suggested a stock principle per role type. Nothing said to drop relevant achievements that don't serve the argument, to avoid connective glue, or to stop when reasoning or motivation is missing. | Let it happen |

The "how I think" and "what drives me next" parts had nothing to retrieve, so
the generator filled them with achievements. My earlier identity and
motivation sentences existed only as chat edits to a previous draft, never
in the knowledge base.

### What I learned

- **A model can only tell the stories its data can hold.** A knowledge base
  built for CV bullets produces CV-shaped letters, however good the prompt.
- **Retrieval order sets the shape of the output.** Starting from requirements
  gives coverage; starting from a theme gives an argument. The job description
  should choose the theme, not set a quota.
- **Grounding checks need a second kind of source.** Facts trace to evidence
  records; reasoning and motivation have to trace to statements the candidate
  confirmed, or the system will invent them or leave them out.
- **The right response to missing material is a question, not a draft.** When
  there is no confirmed principle, reasoning or motivation, the system should
  ask for it rather than write around the gap.

### What changes

1. **Skill:** separate content from narrative tailoring; order the workflow as
   theme, then a genuine working principle, then stories that show it, then a
   check against the job; exclude achievements that don't serve the narrative;
   ban connective glue; stop and ask when reasoning or motivation is missing.
2. **Retrieval:** narrative-first, from the new knowledge-base fields. The
   claim check stays for facts.
3. **Knowledge base schema:** optional story fields on evidence (observation,
   decision, rationale, lesson), and new principle and motivation records
   marked as confirmed by me or inferred.
4. **Me:** write down the working principles, decision reasoning and career
   motivations that only I know. The system can't infer these.

### Status

Diagnosed. Skill and retrieval changes and a question worksheet come next; the
schema change and a new letter wait for my answers.
