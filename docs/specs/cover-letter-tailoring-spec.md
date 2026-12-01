# Cover Letter Tailoring — Skill Design Specification

Tina's spec, 1 Dec 2026. The skill built from it: `skills/application-writing/cover-letter.md`.
Section 12 (validation logic and tests) is not built yet.

## 1. Objective

Create a skill that generates authentic, concise, role-specific cover letters using a candidate's career knowledge base (KB), CV and target job description (JD).

The cover letter should complement the CV, not convert its bullet points into prose. It should communicate who the candidate is, how they think, how they deliver value and why the opportunity is a logical next step.

**Core principle: Tailor the argument, not the person.**

## 2. Inputs

- Job description and available employer/team context.
- Candidate CV, preferably the version tailored to this job.
- Career KB: professional identity, career journey, working principles, projects, decisions, challenges, outcomes and career motivations.
- Writing preferences and approved factual claims.
- Optional human feedback from previous applications.

Treat missing evidence as missing, not as permission to invent details.

## 3. Tailoring framework

| Component | Tailoring level | Purpose |
|---|---|---|
| Who I am | Low | Establish a consistent professional identity and career trajectory. |
| How I think | Medium | Select a genuine working principle relevant to the employer's priorities. |
| How I deliver | High | Retrieve evidence demonstrating that principle in practice. |
| What drives me next | High | Connect genuine career motivations to this specific opportunity. |
| Closing | None | Close briefly and professionally. |

These are narrative functions, not mandatory paragraph headings. Combine them when it improves flow.

### Stable identity vs. adaptable emphasis

Keep facts, values and underlying motivations consistent across applications. Change the emphasis, evidence selection and framing according to the role. Do not manufacture a new persona or motivation.

## 4. Narrative design

Use one central argument throughout the letter:

```text
Professional identity / career journey
    ↓
Relevant observation or working principle
    ↓
Evidence: decision → action → outcome
    ↓
Genuine motivation for this opportunity
```

How I think and How I deliver must be connected: the evidence should demonstrate the stated principle rather than introduce an unrelated achievement.

Where supported by the KB, use reasoning-driven storytelling:

```text
Observation or challenge → judgment → action → outcome → relevance
```

Not every example needs every step. Select the details that reveal the candidate's thinking without making the letter unnecessarily long. Never invent a challenge, thought process or causal relationship to complete this structure.

### CV vs. cover letter

- CV: What have I done, and what did I achieve?
- Cover letter: How do I think, why did my actions matter, and why is this opportunity relevant to me?

Reuse strong CV evidence when appropriate, but add context, reasoning or motivation rather than merely repeating it.

## 5. Role-specific examples

The following are illustrative narrative directions, not fixed claims to insert automatically. Validate them against the KB and the actual JD.

| Role | How I think | How I deliver |
|---|---|---|
| Applied AI / ML | AI development should be systematic, measurable and reproducible; model selection should be evidence-driven. | Reusable evaluation frameworks, model benchmarking, production retrieval experiments. |
| Forward Deployed Engineer | Technical solutions matter when they solve real user problems and can be adopted in practice. | Entity-resolution pipelines, agentic workflows, rapid prototyping, stakeholder collaboration and technical communication. |
| Data Scientist | Reliable decisions require rigorous validation, uncertainty awareness and business context. | Experimental design, statistical analysis, model evaluation and business recommendations. |
| AI Researcher | Aggregate metrics alone may conceal important failure modes. | Error analysis, prompt refinement, model comparisons and reproducible experiments. |

Select the narrative based on actual job priorities, not the job title alone.

## 6. Generation workflow

1. **Analyse the JD:** Identify the top two or three employer priorities, expected outcomes and relevant team context. Distinguish explicit requirements from inference.
2. **Retrieve candidate context:** Retrieve professional identity, relevant working principles, evidence and genuine motivations. Retrieve reasoning and decisions, not only achievement summaries.
3. **Select the central argument:** Choose one authentic theme that connects the candidate's experience to the employer's needs.
4. **Select supporting evidence:** Prefer one or two strong examples over a catalogue of achievements. Check personal contribution, relevance, measurable outcomes and supporting sources.
5. **Build the narrative:** Connect identity, thinking, delivery and motivation. Ensure each paragraph advances the argument.
6. **Draft:** Write a concise, natural cover letter in the candidate's voice.
7. **Validate:** Check factual grounding, coherence, authenticity, language and CV complementarity. Flag unsupported claims and unresolved questions.
8. **Human review:** Present the draft and a separate rationale for approval before submission. Capture feedback for future tailoring.

## 7. Suggested career KB extensions

Reuse existing schemas where possible; do not create a duplicate knowledge base. Suggested information to capture:

| Knowledge category | Fields or content |
|---|---|
| Professional identity | Career trajectory, background, transferable strengths |
| Working principles | Principle, context, supporting evidence IDs, candidate confirmation |
| Project evidence | Problem, observation, decision, rationale, contribution, action, outcome, metric definitions, source references |
| Career motivations | Genuine interests, preferred work, future direction, candidate confirmation |
| Writing preferences | Tone, length, preferred language, expressions to avoid |
| Feedback | JD ID, draft version, accepted/rejected claims, edits, reasons, approval status |

Distinguish candidate-confirmed facts and motivations from model-inferred interpretations. Ask for confirmation when an inference is important to the narrative.

## 8. Writing guidelines

- Use plain, natural English; be concise, direct, confident and professional.
- Default to approximately 200–300 words, adjusting to the employer's instructions and available evidence.
- Show qualities through decisions and actions rather than unsupported self-description.
- Preserve meaningful technical detail and verified business outcomes.
- Use active voice and accurate ownership verbs: led, co-developed, contributed, evaluated, etc.
- Avoid excessive corporate language, flattery, generic enthusiasm, keyword stuffing and formulaic transitions.
- Avoid repeating motivation in multiple paragraphs or listing unrelated achievements.
- Do not force personal storytelling where the evidence does not support it.
- Do not introduce career-change explanations, redundancy details or other personal information without approval.

## 9. Validation rubric

Evaluate each dimension separately; do not confuse writing quality with factual accuracy.

| Dimension | Validation question |
|---|---|
| Authenticity | Does this sound like a specific person with genuine experience and motivations? |
| Factual grounding | Can each material claim be traced to the KB or confirmed candidate input? |
| Reasoning | Does the letter reveal how the candidate approaches problems? |
| Evidence | Do the examples demonstrate the stated working principle? |
| Narrative coherence | Do paragraphs build on one another rather than merely list skills? |
| Role relevance | Does the central argument address the employer's actual priorities? |
| CV complementarity | Does the letter add information or interpretation beyond the CV? |
| Motivation | Is the reason for applying specific, credible and consistent with the candidate's goals? |
| Language | Is the writing natural, concise and free from unnecessary jargon? |

### Hard validation rules

- No fabricated experience, motivations, decisions, qualifications or metrics.
- No unsupported claims about the employer or team.
- No exaggeration of personal ownership or production deployment.
- Verify metric units, baselines, comparison scope and percentage vs. multiplicative differences.
- Do not treat an LLM's confidence score as proof of factual accuracy.
- Unresolved material claims require human review before submission.

## 10. Output contract

Return two separate outputs:

### A. Cover letter

A complete, ready-to-review letter without internal annotations, evidence IDs or analysis headings.

### B. Tailoring rationale (internal)

- Employer priorities and central narrative.
- Selected working principle and supporting evidence IDs.
- Why each example was selected.
- What was tailored versus kept consistent.
- Unsupported claims, assumptions and questions for the candidate.
- Validation results and human approval status.

The internal rationale must never be included in the submitted cover letter.

## 11. Acceptance criteria

- Different JDs produce meaningfully different arguments and evidence selections while preserving the candidate's identity and factual record.
- Every material factual claim is traceable to evidence.
- The letter connects thinking, action and impact instead of merely paraphrasing the CV.
- The candidate can review and correct motivations or interpretations before submission.
- The workflow integrates with the existing JD matching, evidence retrieval and human-in-the-loop application pipeline.

## 12. Implementation request

Use this specification to create a reusable cover-letter-tailoring skill. Inspect the existing repository structure, career KB schemas and application-generation workflow first. Reuse existing components and conventions. Produce the skill instructions, input/output contract, validation logic and representative tests covering different job types, missing evidence, conflicting metrics and unsupported motivations. Keep the first implementation minimal and human-in-the-loop; do not introduce a new database, classifier or complex orchestration unless justified.
