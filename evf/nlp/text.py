"""Words, contractions, light stemming and phrase matching. Pure functions, no third-party NLP library."""
from __future__ import annotations

import re
from dataclasses import dataclass

# A token is either a figure (anything holding a digit: 6%, 2027, Q3, $1.2, 1,200) or a word (year's, forward-looking).
_TOKEN = re.compile(r"[$€£]?[A-Za-z]*\d[\w.,%]*|[A-Za-z]+(?:'[A-Za-z]+)*(?:-[A-Za-z]+(?:'[A-Za-z]+)*)*")

_IS_CONTRACTIONS = {"it's", "that's", "there's", "what's", "here's", "he's", "she's", "who's", "where's", "how's"}
_SPECIAL = {"won't": ["will", "not"], "can't": ["can", "not"], "shan't": ["shall", "not"], "let's": ["let", "us"],
            "cannot": ["can", "not"]}
_SUFFIXES = {"'ll": "will", "'re": "are", "'ve": "have", "'m": "am", "'d": "would"}


@dataclass
class Token:
    text: str      # as written
    start: int     # character offsets in the scored text
    end: int


def clean_quotes(s: str) -> str:
    return s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')


def tokenize(text: str) -> list[Token]:
    """Every word and figure in the text, with its position (used for word counts and highlighting)."""
    out = []
    for m in _TOKEN.finditer(clean_quotes(text)):
        tok, start = m.group(0), m.start()
        stripped = tok.rstrip(".,")          # "2027." -> "2027"
        out.append(Token(stripped, start, start + len(stripped)))
    return out


def expand(word: str) -> list[str]:
    """Lower-case a word and expand contractions: don't -> do not, we'll -> we will, year's -> year."""
    w = clean_quotes(word).lower()
    if w in _SPECIAL:
        return list(_SPECIAL[w])
    if w in _IS_CONTRACTIONS:
        return [w[:-2], "is"]
    if w.endswith("n't") and len(w) > 3:
        return [w[:-3], "not"]
    for suf, full in _SUFFIXES.items():
        if w.endswith(suf) and len(w) > len(suf):
            return [w[: -len(suf)], full]
    if w.endswith("'s"):
        return [w[:-2]]                     # possessive
    return [w]


def normalized(tokens: list[Token]) -> list[tuple[str, int]]:
    """(word, index of the original token) after contraction expansion."""
    out = []
    for i, t in enumerate(tokens):
        for w in expand(t.text):
            out.append((w, i))
    return out


def phrase_key(phrase: str) -> tuple[str, ...]:
    """A configured phrase in the same normalized form as the text ("don't" and "do not" become alike)."""
    words = []
    for t in tokenize(phrase):
        words.extend(expand(t.text))
    return tuple(words)


def stem(word: str) -> str:
    """Very light stemming for matching a question's key words: margins -> margin, pricing/price -> pric."""
    w = word.lower()
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("ing") and len(w) > 5:
        w = w[:-3]
    elif w.endswith("ed") and len(w) > 4:
        w = w[:-2]
    elif w.endswith(("ches", "shes", "sses", "xes", "zes")) and len(w) > 4:
        w = w[:-2]
    elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        w = w[:-1]
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    return w


def same_word(a: str, b: str) -> bool:
    """Stems match, or one is the start of the other and the shorter has at least 4 letters (grow / growth)."""
    if a == b:
        return True
    short, long_ = sorted((a, b), key=len)
    return len(short) >= 4 and long_.startswith(short)


def find_phrases(words: list[str], phrases: set[tuple[str, ...]], taken: list[bool]) -> list[tuple[int, int]]:
    """Left to right, longest phrase first, each word used once. Returns (start, end) spans in `words`."""
    if not phrases:
        return []
    longest = max(len(p) for p in phrases)
    spans, i = [], 0
    while i < len(words):
        hit = 0
        for n in range(min(longest, len(words) - i), 0, -1):
            if not any(taken[i:i + n]) and tuple(words[i:i + n]) in phrases:
                hit = n
                break
        if hit:
            spans.append((i, i + hit))
            for k in range(i, i + hit):
                taken[k] = True
            i += hit
        else:
            i += 1
    return spans
