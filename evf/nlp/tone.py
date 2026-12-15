"""Tone (sentiment): is the news described as good or bad? Design: docs/12_combined_view_design.md, section 4.

  net tone = (positive words - negative words) / (positive + negative), from -1 to +1
  "positive" above +0.2, "negative" below -0.2, otherwise "mixed"; fewer than 3 tone words: no score.
The thresholds and word lists come from config/nlp/tone.yaml. Separate from confidence, which asks how certain the
words are. Tone describes the WORDS, never the business or management's intent.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

from evf.nlp.text import clean_quotes, find_phrases, normalized, phrase_key, tokenize
from evf.nlp.transcript import Call

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "nlp" / "tone.yaml"
REQUIRED = ["net_tone", "min_tone_words", "negation_window", "negators", "positive", "negative"]
LABELS = {"positive": "Positive", "mixed": "Mixed", "negative": "Negative"}
CATEGORY_LABELS = {"positive": "Positive word", "negative": "Negative word",
                   "negated": "Negated positive word (counts as negative)"}


@dataclass
class ToneConfig:
    raw: dict
    positive_above: float
    negative_below: float
    min_tone_words: int
    negation_window: int
    negators: set
    positive: set
    negative: set


def _keys(items) -> set:
    return {k for k in (phrase_key(str(i)) for i in items) if k}


def build_tone_config(raw: dict) -> ToneConfig:
    missing = [k for k in REQUIRED if k not in raw]
    if missing:
        raise ValueError(f"tone.yaml is missing: {', '.join(missing)}")
    pos, neg = _keys(raw["positive"]), _keys(raw["negative"])
    both = pos & neg
    if both:
        raise ValueError(f"tone.yaml lists these as both positive and negative: {sorted(' '.join(b) for b in both)}")
    nt = raw["net_tone"]
    lo, hi = float(nt["negative_below"]), float(nt["positive_above"])
    if not -1 <= lo <= hi <= 1:
        raise ValueError("tone.yaml: need -1 <= negative_below <= positive_above <= 1")
    return ToneConfig(raw, hi, lo, int(raw["min_tone_words"]), int(raw["negation_window"]),
                      {str(n).lower() for n in raw["negators"]}, pos, neg)


@lru_cache(maxsize=1)
def load_tone_config(path: str | None = None) -> ToneConfig:
    p = Path(path) if path else CONFIG_PATH
    return build_tone_config(yaml.safe_load(p.read_text(encoding="utf-8")))


@dataclass
class ToneMatch:
    category: str      # positive | negative | negated
    text: str
    start: int
    end: int


@dataclass
class ToneScore:
    words: int
    matches: list = field(default_factory=list)
    net: float | None = None          # None when there are too few tone words
    label: str = ""                   # positive | mixed | negative ("" when not scored)
    note: str = ""

    @property
    def positive(self) -> int:
        return sum(1 for m in self.matches if m.category == "positive")

    @property
    def negative(self) -> int:
        return sum(1 for m in self.matches if m.category in ("negative", "negated"))

    @property
    def tone_words(self) -> int:
        return self.positive + self.negative

    @property
    def scored(self) -> bool:
        return self.net is not None

    @property
    def label_text(self) -> str:
        return LABELS.get(self.label, "Too few tone words")

    def summary(self) -> str:
        if not self.scored:
            return f"too few tone words ({self.tone_words})"
        return f"{self.label_text.lower()} ({self.net:+.2f}: {self.positive} positive, {self.negative} negative)"


def _finish(res: ToneScore, cfg: ToneConfig) -> ToneScore:
    n = res.tone_words
    if n < cfg.min_tone_words:
        res.note = f"too few tone words ({n}; at least {cfg.min_tone_words} needed)"
        return res
    res.net = (res.positive - res.negative) / n
    res.label = ("positive" if res.net > cfg.positive_above else
                 "negative" if res.net < cfg.negative_below else "mixed")
    return res


def score_tone(text: str, cfg: ToneConfig | None = None) -> ToneScore:
    cfg = cfg or load_tone_config()
    tokens = tokenize(text)
    norm = normalized(tokens)
    words = [w for w, _ in norm]
    res = ToneScore(words=len(tokens))
    text_clean = clean_quotes(text)
    taken = [False] * len(words)
    for a, b in find_phrases(words, cfg.positive | cfg.negative, taken):
        first, last = tokens[norm[a][1]], tokens[norm[b - 1][1]]
        if tuple(words[a:b]) in cfg.positive:
            window = words[max(0, a - cfg.negation_window):a]
            cat = "negated" if any(x in cfg.negators for x in window) else "positive"
        else:
            cat = "negative"
        res.matches.append(ToneMatch(cat, text_clean[first.start:last.end], first.start, last.end))
    return _finish(res, cfg)


def pooled(scores: list, cfg: ToneConfig | None = None) -> ToneScore:
    """One tone for several passages: all their tone words counted together (each word counts once, so a long
    answer weighs more than a short one)."""
    cfg = cfg or load_tone_config()
    res = ToneScore(words=sum(s.words for s in scores))
    for s in scores:
        res.matches.extend(s.matches)       # offsets refer to each passage; used for counts only
    return _finish(res, cfg)


@dataclass
class CallTone:
    remarks: ToneScore | None
    answers: list                       # [ToneScore], one per Q&A pair, in call order
    qa: ToneScore | None                # all answers pooled
    notes: list = field(default_factory=list)


def tone_call(call: Call, cfg: ToneConfig | None = None) -> CallTone:
    """Boilerplate is already removed from `call` (as for confidence), so legal text never counts."""
    cfg = cfg or load_tone_config()
    remarks = score_tone(call.remarks_text, cfg) if call.remarks else None
    answers = [score_tone(p.answer, cfg) for p in call.pairs]
    qa = pooled([a for p, a in zip(call.pairs, answers) if p.answer], cfg) if call.pairs else None
    notes = []
    few = [p.number for p, a in zip(call.pairs, answers) if p.answer and not a.scored]
    if few:
        notes.append(f"Answer {few[0]} has too few tone words to read its tone." if len(few) == 1 else
                     f"Answers {', '.join(map(str, few))} have too few tone words to read their tone.")
    return CallTone(remarks, answers, qa, notes)
