"""Proofreading guardrail: spelling, grammar and punctuation, all offline.

Used by `python -m src proofread FILE ...` and by `prepare`, which refuses to
make upload files while anything is flagged. Rules follow the application-writing
skill: British spelling, every bullet ends with a full stop, en dashes for ranges.

Spelling: pyspellchecker (offline, American word list). A British form is
accepted when its American form is a known word (optimised -> optimized).
Your own words (tools, names, terms) come from the KB and from
data/common/dictionary.txt (one word per line, gitignored): add false alarms there.
Nothing is sent to any outside service.
"""
import re

from . import data_store as store

# American spellings that break the British-spelling rule (word stems)
AMERICAN = re.compile(r"\b(?:(?:optimiz|analyz|organiz|prioritiz|summariz|recogniz|realiz|utiliz|specializ|"
                      r"standardiz|normaliz|visualiz|categoriz|customiz|minimiz|maximiz|characteriz|emphasiz|"
                      r"finaliz|operationaliz)\w*|modeling|labeling|behaviors?|behavioral(?:ly)?|"
                      r"colors?|colored|coloring|favors?|favored|favoring|favorable|favorite|favorites|"
                      r"honors?|honored|honoring|honorable|centers?|centered)\b", re.I)
UK_TO_US = [(r"isation", "ization"), (r"isations", "izations"), (r"ise$", "ize"), (r"ises$", "izes"),
            (r"ised$", "ized"), (r"ising$", "izing"), (r"yse$", "yze"), (r"ysed$", "yzed"), (r"ysing$", "yzing"),
            (r"our$", "or"), (r"ours$", "ors"), (r"tre$", "ter"), (r"tres$", "ters"), (r"lling$", "ling"),
            (r"lled$", "led"), (r"ller$", "ler"), (r"ogue$", "og"), (r"ence$", "ense")]
VOWEL_SOUND_CONSONANT = {"one", "once", "user", "users", "unique", "university", "usual", "useful", "european", "uk"}
CONSONANT_SOUND_VOWEL = {"hour", "hours", "honest", "honour"}
BUILTIN_WORDS = {"tech", "linting", "hackathon", "hackathons", "dataset", "datasets", "workflow", "workflows",
                 "pipeline", "pipelines", "benchmarking", "agentic", "llm", "llms", "frontier", "open-weight",
                 "upskilling", "onboarding", "stakeholder", "stakeholders", "e.g", "i.e"}
NO_STOP_SECTIONS = {"education", "certifications", "additional information", "technical skills"}

_spell = None
_known = None


def known_words() -> set[str]:
    """Words that are always right: from the KB, the source CV and data/common/dictionary.txt."""
    global _known
    if _known is None:
        words = set()
        try:
            from . import knowledge_base
            kb = knowledge_base.load()
            texts = [s["name"] + " " + " ".join(s.get("aliases", [])) for s in kb["skills"]]
            texts += [e["claim"] for e in kb["evidence"]] + [p.get("name", "") + " " + p.get("summary", "")
                                                            for p in kb["projects"]]
            cv = store.KB_DIR / "sources" / "cv-2026-11.md"
            if cv.exists():
                texts.append(cv.read_text())
            for t in texts:
                words.update(w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'’-]*", t))
        except FileNotFoundError:
            pass
        user = store.DATA_DIR / "common" / "dictionary.txt"
        if user.exists():
            words.update(w.strip().lower() for w in user.read_text().splitlines() if w.strip())
        _known = words | BUILTIN_WORDS
    return _known


def is_spelled_right(word: str) -> bool:
    global _spell
    if _spell is None:
        from spellchecker import SpellChecker
        _spell = SpellChecker()
    w = word.lower().strip("'’")
    if not w or w in known_words() or w in _spell:
        return True
    for uk, us in UK_TO_US:
        if re.search(uk + ("" if uk.endswith("$") else "$"), w) and re.sub(uk + ("" if uk.endswith("$") else "$"), us, w) in _spell:
            return True
    if w.endswith("'s") or w.endswith("’s"):
        return is_spelled_right(w[:-2])
    if "-" in w:
        return all(is_spelled_right(p) for p in w.split("-") if p)
    return False


def spelling(line: str) -> list[str]:
    text = re.sub(r"https?://\S+|\S+@\S+|\{[a-z_]+\}|\S+\.(?:com|app|io|ai|co\.uk|org)\S*", " ", line)
    bad = []
    for w in re.findall(r"[A-Za-z][A-Za-z'’-]*", text):
        if (any(c.isupper() for c in w[1:]) or w.isupper()     # acronyms and names like LightGBM
                or is_spelled_right(w)):
            continue
        bad.append(w)
    return bad


def proofread(text: str) -> list[dict]:
    """[{line, rule, detail}] for every problem found. Empty list = clean."""
    issues = []
    add = lambda n, rule, detail: issues.append({"line": n, "rule": rule, "detail": detail})
    section = ""
    lines = text.splitlines()
    for n, raw in enumerate(lines, 1):
        line = raw.rstrip("\n")
        s = line.strip()
        if raw != raw.rstrip():
            add(n, "trailing space", repr(raw[-12:]))
        if not s:
            continue
        if s.startswith("#"):
            section = s.lstrip("#").strip().lower()
            continue
        body = re.sub(r"^- ", "", s)
        # punctuation and spacing
        if re.search(r"\S {2,}\S", body):
            add(n, "double space", body[:60])
        for m in re.finditer(r"\w \s*([,.;:!?])(?=\s|$)", body):
            add(n, "space before punctuation", body[max(0, m.start() - 15):m.end() + 5])
        for m in re.finditer(r"[a-z][,;][A-Za-z]", body):
            add(n, "missing space after punctuation", body[max(0, m.start() - 10):m.end() + 10])
        for m in re.finditer(r"\b(\w+) \1\b", body, re.I):
            add(n, "repeated word", m.group(0))
        for o, c in ("()", "[]"):
            if body.count(o) != body.count(c):
                add(n, "unbalanced brackets", body[:60])
        if body.count('"') % 2:
            add(n, "unbalanced quotes", body[:60])
        for m in re.finditer(r"\b[A-Z][a-z]{2} \d{4} - ", body):
            add(n, "hyphen in date range (use an en dash: Jun 2025 – Now)", m.group(0))
        for m in re.finditer(r"\b\d+(?:\.\d+)?-\d+(?:\.\d+)?%", body):
            add(n, "hyphen in number range (use an en dash: 94–97%)", m.group(0))
        for m in re.finditer(r"[.!?]\s+([a-z]\w*)", body):
            if not re.search(r"\b(?:e\.g|i\.e|etc|vs)\.\s+" + re.escape(m.group(1)) + r"\b", body):
                add(n, "sentence starts lower case", m.group(0))
        # a / an
        for m in re.finditer(r"\b([Aa]n?) ([a-z][\w-]*)", body):
            art, nxt = m.group(1).lower(), m.group(2).lower()
            vowel = nxt[0] in "aeiou"
            if art == "a" and vowel and nxt not in VOWEL_SOUND_CONSONANT and not nxt.startswith(("uni", "use", "eu")):
                add(n, "use 'an'", m.group(0))
            if art == "an" and not vowel and nxt not in CONSONANT_SOUND_VOWEL:
                add(n, "use 'a'", m.group(0))
        # bullets: capital first, full stop last (except list-like sections)
        if s.startswith("- ") and section not in NO_STOP_SECTIONS:
            if body[:1].islower():
                add(n, "bullet starts lower case", body[:40])
            if not body.endswith((".", "!", "?")):
                add(n, "bullet has no full stop", body[-40:])
        # prose paragraphs (cover letter): end with sentence punctuation
        elif not s.startswith(("- ", "**", "|", "Links:")) and len(s.split()) > 8 and ":" not in s[:30] \
                and section not in NO_STOP_SECTIONS and not s.endswith((".", "!", "?", ",")):
            add(n, "sentence has no full stop", s[-40:])
        # spelling
        for m in AMERICAN.finditer(body):
            add(n, "American spelling (use British)", m.group(0))
        for w in spelling(body):
            add(n, "spelling?", w)
    return issues
