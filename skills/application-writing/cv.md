# CV (application-writing)

Read SKILL.md first: errorless, grounding and private-details rules apply here too.
A CV answers: what have I done, and what did I achieve?

## 1. Fixed format (November CV)

Keep these sections in this order. Don't add or rename sections, except
Technical Projects.

1. Name, then location line, then contact line, then headline.
   The contact line is always the placeholders `{email} | {phone} | {linkedin}`.
   Never write real contact details into a draft: `prepare` fills them from
   `data/common/contact.json` only in the upload-ready copy.
   `APPLIED AI | DATA SCIENCE | DATA ANALYTICS`
2. `## Summary`: 2–3 sentences
3. `## Technical skills`: `Programming & Data:` and `Machine Learning & AI:` lines
4. `## Work and leadership experience`: `### Company, City, Country`, then
   `**Role**, Mon YYYY – Mon YYYY`, an optional one-sentence role summary, then bullets
5. `## Technical Projects`, with `### Personal projects` first and `### Hackathons`
   underneath. Each entry follows this shape:
   - Heading line: `**Name** | Event or context, Mon YYYY | Tina's actual role`
     (e.g. Team lead, Co-developer with one engineer).
   - Bullet 1, what was built and why: the problem, the working prototype or MVP,
     and the main tech stack.
   - Bullet 2, the outcome: award, votes, metrics or later use. If there's none yet, add a `todo`.
   - `Links:` line, only for public links that look finished (a live site, or a repo
     with a README). Leave out links to internal tools and to empty repos.
   - Order: personal projects with public links first; hackathons by JD relevance.
6. `## Education`: `- Institution, Degree, YYYY – YYYY`
7. `## Certifications`: one line, separated by ` | `
8. `## Additional information`: Languages, Interests

## 2. Bullets

- **Structure:** strong verb → method, tools, size or problem tackled →
  impact or outcome (a number where there is one).
  Verbs: Led, Built, Designed, Evaluated, Analysed, Optimised, Co-developed,
  Delivered, Secured. Avoid weak openers such as Helped, Worked on,
  Responsible for, Conducted.
- **Length:** 1–2 lines, no more than about 230 characters.
- **Keywords:** reuse the JD's own words where they're true: model evaluation,
  evaluation frameworks, agentic, statistical analysis, experimentation,
  stakeholders, measurable outcomes, reduce costs, cloud-based platforms.
- **Count:** most recent and most relevant role up to 6 bullets; other roles
  3–5. If the KB has fewer true bullets for an old role, use what exists.
  Never pad.
- **Never stronger than the evidence.** "Co-developed" stays co-developed.

## 3. Team work

- A team project or piece of research Tina took part in, where someone else led
  (she's named as co-researcher or contributor), is written as
  **Co-developed** or **Co-researched**. It's shared work and fair to list.
- A colleague's solo work that Tina wasn't part of is **not** listed on the CV.
  It can be discussed in an interview as team context. Source:
  `knowledge/team-research-shared-knowledge.md` says who did what.
- Don't name clients or colleagues in a CV.

## 4. Selecting and ordering evidence for a JD

1. Map each JD requirement to the evidence that actually **meets** it.
   Keep the map in the generation's private selection note.
2. Score = sum of the weights of the requirements met (required 1.0,
   responsibility 0.7, preferred 0.5).
3. Roles in reverse chronological order. Within a role, order bullets by score;
   break ties by whether the bullet has a metric, then by recency.
4. Every required JD item should be covered by at least one bullet or skill.
   If not, add a `todo`.
5. **Cut, don't just reorder.** When a role has more true bullets than the
   count allows (section 2), drop the lowest-scoring ones. A bullet that meets
   no requirement goes first, unless the role would fall below 3 bullets.
   Dropped bullets are listed in the selection note, not deleted from the KB.
6. **Tailor the summary.** Rewrite its 2–3 sentences for each job: open with
   the experience closest to the JD's top needs, in the JD's words where true,
   and name one or two results that answer them. Same facts every time; only
   the emphasis changes. The headline keeps its three terms, with the one
   closest to the role first (e.g. `DATA SCIENCE | APPLIED AI | DATA ANALYTICS`).
7. **Order the skills lines by the JD.** On each Technical skills line, put the
   tools and methods the JD names first, then the rest. Never add a skill the
   KB doesn't support, and don't drop one just because the JD doesn't mention it.
