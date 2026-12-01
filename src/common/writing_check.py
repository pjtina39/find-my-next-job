"""Flags signs of AI writing (skills/application-writing/humanize.md). Used by generate's claim
check and by `python -m src check-writing FILE ...`.

A flag means "reread and probably rewrite", not "wrong": literal uses can stay.
"""
import re

W = lambda *ws: r"\b(?:" + "|".join(ws) + r")\b"

WORDS = W(
    # Wikipedia's AI vocabulary list
    r"align(?:s|ed)? with", r"boasts?", r"bolstered", r"crucial", r"deep dive", r"delv(?:e|es|ing)",
    r"emphasi[sz](?:e|es|ed|ing)", r"enduring", r"enhanc(?:e|es|ed|ing)", r"foster(?:s|ed|ing)?",
    r"garner(?:s|ed)?", r"highlight(?:s|ed|ing)", r"interplay", r"intricate", r"intricac(?:y|ies)",
    r"landscape", r"meticulous(?:ly)?", r"pivotal", r"robust", r"showcas(?:e|es|ed|ing)", r"tapestry",
    r"testament", r"underscor(?:e|es|ed|ing)", r"valuable", r"vibrant",
    # promotional and CV filler
    r"profound", r"groundbreaking", r"renowned", r"exemplif(?:y|ies)", r"commitment to", r"diverse array",
    r"cutting-edge", r"seamless(?:ly)?", r"leverag(?:e|es|ed|ing)", r"synerg(?:y|ies)", r"passionate",
    r"dynamic", r"transformative", r"unlock(?:s|ed|ing)?", r"empower(?:s|ed|ing)?", r"elevat(?:e|es|ed|ing)",
    r"game-changer", r"journey", r"realm", r"multifaceted", r"holistic", r"invaluable", r"spearhead(?:s|ed|ing)?",
    r"results-driven", r"proven track record", r"unique blend",
)

PATTERNS = [
    ("AI vocabulary", re.compile(WORDS, re.I)),
    ("'Additionally' opening a sentence", re.compile(r"(?:^|[.!?]\s+)Additionally\b")),
    ("'serves/stands as' instead of 'is'", re.compile(r"\b(?:serves?|stands?) as\b", re.I)),
    ("significance claim", re.compile(W(r"(?:a |an )?(?:crucial|pivotal|vital|key) role", r"is a testament",
                                        r"setting the stage", r"marks? a shift", r"evolving landscape",
                                        r"reflects? broader", r"indelible mark", r"deeply rooted"), re.I)),
    ("vague -ing tail", re.compile(r",\s+(?:highlighting|underscoring|emphasi[sz]ing|ensuring|reflecting|"
                                   r"contributing to|fostering|enhancing|showcasing|symboli[sz]ing|"
                                   r"cultivating|encompassing)\b", re.I)),
    ("negative parallelism", re.compile(r"\bnot (?:just|only|merely)\b[^.]{1,80}?\bbut\b", re.I)),
    ("vague connection", re.compile(W(r"in connection with", r"in association with"), re.I)),
    ("weasel source", re.compile(W(r"experts (?:argue|say|agree)", r"industry reports", r"observers have"), re.I)),
    ("summary opener", re.compile(r"(?:^|[.!?]\s+)(?:In summary|In conclusion|Overall|Ultimately)\b")),
    ("didactic hedge", re.compile(W(r"it'?s important to note", r"it is important to note", r"it is worth noting",
                                    r"not widely documented"), re.I)),
    ("chatbot talk", re.compile(r"Certainly!|\bI hope this helps\b|\bWould you like\b|\blet me know\b", re.I)),
    ("em dash", re.compile("—")),
    ("stock cover-letter line", re.compile(W(r"(?:excited|thrilled) to apply", r"I am confident that",
                                             r"welcome the opportunity to discuss", r"make a meaningful impact",
                                             r"fast-paced environment", r"hit the ground running",
                                             r"a combination of"), re.I)),
    ("leftover placeholder", re.compile(r"\bTODO\b|\b\d{4}-xx-xx\b|INSERT_[A-Z_]+")),
]


def check_text(text: str) -> list[dict]:
    """[{sign, match, line}] for every hit, line numbers from 1."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for sign, rx in PATTERNS:
            for m in rx.finditer(line):
                hits.append({"sign": sign, "match": m.group(0).strip(), "line": n})
    return hits
