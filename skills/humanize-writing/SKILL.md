---
name: humanize-writing
description: Write like a person, not a chatbot. Avoid the signs of AI writing listed on Wikipedia. Use for every piece of writing and output (CVs, cover letters, docs, README, commit and PR text, messages), and run `check-writing` on files before handing them over.
version: humanize-writing-v0.1
---

# Write like a person (v0.1)

Source: [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing),
read 29 November 2026. The page warns that no single sign proves anything;
clusters do. The aim is not to hide AI, it is to write specific, plain,
checkable text: concrete facts instead of generic praise.

Check files with `uv run python -m src check-writing FILE ...`. It flags the
word and pattern signs below. A flag is a prompt to rewrite, not an automatic
error: a literal use ("robust standard errors") can stay.

## 1. Say the specific thing

Chatbots "regress to the mean": a specific fact becomes a generic positive
("inventor of the first train-coupling device" becomes "a revolutionary titan
of industry"). In a CV: give the number, the tool and what changed, not
"drove significant impact".

- **No claims of significance.** Avoid "plays a pivotal/crucial/key role",
  "stands as", "serves as", "is a testament to", "underscores/highlights the
  importance", "reflects broader trends", "setting the stage for", "marks a
  shift", "evolving landscape", "indelible mark", "deeply rooted". Say what
  happened and what it changed.
- **No vague -ing tails.** A sentence ending in ", highlighting / underscoring /
  emphasising / ensuring / reflecting / contributing to / fostering /
  enhancing / showcasing ..." is padding. If the consequence matters, state it
  as a fact in its own clause: "and cut costs by 13%".
- **No vague connections.** "In connection with", "associated with", "in
  association with": say the role ("built", "led", "tested").
- **No weasel sources.** "Experts argue", "industry reports", "observers have
  noted": name the source or drop the claim.
- **No formula endings.** "Despite these challenges, X remains ...", or a
  challenges-then-bright-future paragraph.

## 2. Words to avoid

AI vocabulary (the page's list): additionally (at the start of a sentence),
align with, boasts, bolstered, crucial, deep dive, delve, emphasising, enduring,
enhance, fostering, garner, highlight (verb), interplay, intricate,
intricacies, landscape (abstract), meticulous, pivotal, robust, showcase,
tapestry, testament, underscore (verb), valuable, vibrant.

Promotional and CV filler: rich, profound, groundbreaking, renowned,
exemplifies, commitment to, diverse array, cutting-edge, seamless, leverage
(verb), synergy, passionate, dynamic, transformative, unlock, empower, elevate,
game-changer, navigate (abstract), journey (abstract), realm, multifaceted,
holistic, invaluable, spearheaded, results-driven, proven track record, unique
blend.

One of these alone may be fine. Several in one paragraph is the clearest tell:
rewrite the paragraph.

## 3. Sentence patterns to avoid

- **"Serves as" instead of "is".** "Serves as", "stands as", "boasts",
  "features", "offers" in place of "is" or "has". Write "is" and "has".
- **Negative parallelism.** "Not just X, but also Y", "not X, but Y", "Y rather
  than X", when nobody thought X. State Y.
- **Rule of three by reflex.** Three adjectives or three nouns to sound
  complete ("quality, efficiency and scalability"). List what is true: two or
  four items are fine.
- **Elegant variation.** Model, then system, then solution, then tool for the
  same thing. Repeat the noun.
- **Summary openers.** "In summary", "In conclusion", "Overall", "Ultimately".
- **Didactic hedges.** "It's important to note", "it is worth noting", "not
  widely documented".
- **Chatbot talk in a document.** "Certainly!", "I hope this helps", "Would you
  like ...", "let me know".
- **Em dashes.** Use a comma, colon, brackets or a new sentence. (Tina's
  style: en dashes only for ranges, as in 94–97% and Jun 2025 – Now.)
- **Stock cover-letter lines.** "I am excited/thrilled to apply", "I am confident
  that", "I would welcome the opportunity to discuss how my experience could
  contribute", "make a meaningful impact", "fast-paced environment", "hit the
  ground running", "a combination of X, Y and Z".

## 4. Formatting

- Headings in sentence case (fixed CV headings Tina chose stay as they are).
- Bold only where the format needs it (CV labels); never inside prose.
- No emoji. One quote style, straight quotes.
- No Markdown left in plain-text output (an email, a form field).
- No leftover placeholders: TODO, "2026-xx-xx", INSERT_X. The deliberate
  `{email}`-style placeholders that `prepare` fills are the only exception.

## 5. What reads as human

- Plain verbs: is, has, built, wrote, cut, found, tested.
- Concrete nouns and real numbers. First person in letters ("I built").
- Mixed sentence lengths, including short ones.
- The reason in plain words ("so account managers could compare their calls").
- One detail only this reader would recognise (their team, product or problem).

## 6. Don't over-correct

The page lists these as **not** reliable signs: perfect grammar, formal tone,
transition words on their own ("Notably", "Consequently"), plain or "bland"
prose. Keep writing errorless. Don't make text sloppy to look human.

## Changelog

- **v0.1, 29 Nov 2026**: first version, from the Wikipedia page, at Tina's request
  ("humanise all writing and output").
