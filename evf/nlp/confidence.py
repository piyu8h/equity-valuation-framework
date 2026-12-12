"""The confidence rules (design doc section 5). Every point of the index comes from a listed word or rule.

  C1 Certainty balance  = 3 x (boosters per 100 words - hedges per 100 words), kept within -20..+20
  C2 Specificity        = 4 x (figures and periods per 100 words), kept within 0..+15
  C3 Responsiveness     = 20 x (share of the question's key words used in the answer) - 10   (answers only)
  C4 Non-answers        = -15 per non-answer phrase, at most -30
  Index                 = 50 + C1 + C2 + C3 + C4, kept within 0..100
The numbers above are the defaults; the live values come from config/nlp/confidence.yaml.
The index describes LANGUAGE (how certain, specific and direct the words are), never intent or honesty.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import mean

from evf.nlp.settings import ConfidenceConfig, load_config
from evf.nlp.text import clean_quotes, find_phrases, normalized, same_word, stem, tokenize
from evf.nlp.transcript import Call, QAPair

CATEGORY_LABELS = {"hedge": "Hedge", "negated": "Negated booster (counts as a hedge)", "booster": "Booster",
                   "nonanswer": "Non-answer phrase", "figure": "Figure or period"}


@dataclass
class Match:
    category: str      # hedge | negated | booster | nonanswer | figure
    text: str          # as written in the scored text
    start: int         # character offsets in the scored text (for highlighting)
    end: int


@dataclass
class Score:
    words: int
    matches: list = field(default_factory=list)
    key_words: list = field(default_factory=list)     # the question's key words (answers only)
    keys_used: list = field(default_factory=list)
    c1: float = 0.0
    c2: float = 0.0
    c3: float | None = None                           # None when there is no question (remarks)
    c4: float = 0.0
    index: float | None = None                        # None when too short to score
    band: str = ""
    band_label: str = ""
    note: str = ""

    def count(self, *cats) -> int:
        return sum(1 for m in self.matches if m.category in cats)

    @property
    def hedges(self) -> int:
        return self.count("hedge", "negated")

    @property
    def boosters(self) -> int:
        return self.count("booster")

    @property
    def nonanswers(self) -> int:
        return self.count("nonanswer")

    @property
    def figures(self) -> int:
        return self.count("figure")

    @property
    def scored(self) -> bool:
        return self.index is not None


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def band_of(index: float, cfg: ConfidenceConfig) -> tuple[str, str]:
    for b in cfg.bands:
        if index >= b["min"]:
            return b["id"], b["label"]
    return cfg.bands[-1]["id"], cfg.bands[-1]["label"]


def question_key_words(question: str, cfg: ConfidenceConfig) -> list[str]:
    """Distinct stems of the question's words with 3+ letters that are not stop words, in order."""
    out = []
    for w, _ in normalized(tokenize(question)):
        if len(w) < 3 or not w.isalpha() or w in cfg.stopwords:
            continue
        s = stem(w)
        if s not in out:
            out.append(s)
    return out


def score_text(text: str, question: str | None = None, cfg: ConfidenceConfig | None = None) -> Score:
    cfg = cfg or load_config()
    w = cfg.weights
    tokens = tokenize(text)
    norm = normalized(tokens)
    words = [x for x, _ in norm]
    res = Score(words=len(tokens))
    text_clean = clean_quotes(text)        # same length as `text`: offsets stay valid

    def span(a: int, b: int, cat: str):
        first, last = tokens[norm[a][1]], tokens[norm[b - 1][1]]
        res.matches.append(Match(cat, text_clean[first.start:last.end], first.start, last.end))

    # 0. "may" as a month ("in May", "15th of May", "May 15") is a period, not a hedge
    taken = [False] * len(words)
    fig_taken = [False] * len(words)

    def has_digit(k: int) -> bool:
        return 0 <= k < len(words) and any(ch.isdigit() for ch in tokens[norm[k][1]].text)

    for k, x in enumerate(words):
        if x == "may" and ((k > 0 and words[k - 1] in cfg.may_month_after) or has_digit(k - 1) or has_digit(k + 1)):
            taken[k] = fig_taken[k] = True
            span(k, k + 1, "figure")

    # 1. non-answer phrases first, then hedges and boosters (longest phrase wins, each word used once)
    for a, b in find_phrases(words, cfg.nonanswers, taken):
        span(a, b, "nonanswer")
    for a, b in find_phrases(words, cfg.hedges | cfg.boosters, taken):
        key = tuple(words[a:b])
        if key in cfg.boosters:
            window = words[max(0, a - cfg.negation_window):a]
            span(a, b, "negated" if any(x in cfg.negators for x in window) else "booster")
        else:
            span(a, b, "hedge")

    # 2. figures and periods (independent of step 1): each period phrase once, each run of figure words once
    for a, b in find_phrases(words, cfg.periods | {(m,) for m in cfg.months}, fig_taken):
        span(a, b, "figure")
    i = 0
    while i < len(words):
        if fig_taken[i]:
            i += 1
            continue
        j, real = i, False
        while j < len(words) and not fig_taken[j] and (
                any(ch.isdigit() for ch in tokens[norm[j][1]].text) or words[j] in cfg.number_words
                or words[j] in cfg.unit_words):
            real = real or any(ch.isdigit() for ch in tokens[norm[j][1]].text) or words[j] in cfg.number_words
            j += 1
        if j > i and real:
            span(i, j, "figure")
            i = j
        else:
            i = max(j, i + 1)
    res.matches.sort(key=lambda m: m.start)

    # 3. responsiveness (answers only)
    if question is not None:
        res.key_words = question_key_words(question, cfg)
        answer_stems = {stem(x) for x in words if x.isalpha()}
        res.keys_used = [k for k in res.key_words if any(same_word(k, s) for s in answer_stems)]

    if res.words < cfg.min_words:
        res.note = f"too short to score (under {cfg.min_words} words)"
        return res

    per100 = 100.0 / res.words
    res.c1 = _clamp(w["certainty_multiplier"] * (res.boosters - res.hedges) * per100,
                    -w["certainty_cap"], w["certainty_cap"])
    res.c2 = _clamp(w["specificity_multiplier"] * res.figures * per100, 0, w["specificity_cap"])
    if question is not None:
        if res.key_words:
            share = len(res.keys_used) / len(res.key_words)
            res.c3 = w["responsiveness_scale"] * share - w["responsiveness_offset"]
        else:
            res.c3 = 0.0
            res.note = "the question has no key words, so responsiveness counts 0"
    res.c4 = -min(w["nonanswer_points"] * res.nonanswers, w["nonanswer_cap"]) or 0.0   # avoid showing "-0"
    res.index = _clamp(w["base"] + res.c1 + res.c2 + (res.c3 or 0.0) + res.c4, 0, 100)
    res.band, res.band_label = band_of(res.index, cfg)
    return res


def language_notes(s: Score) -> list[str]:
    """Plain, neutral descriptions of what drove a score. Describes words only, never intent."""
    if not s.scored:
        return [s.note] if s.note else []
    out = []
    na = [m.text for m in s.matches if m.category == "nonanswer"]
    if na:
        out.append(f"{len(na)} non-answer phrase{'s' if len(na) > 1 else ''} (" +
                   ", ".join(f"“{t}”" for t in na[:3]) + ")")
    if s.hedges or s.boosters:
        out.append(f"{s.hedges} hedge{'s' if s.hedges != 1 else ''} and {s.boosters} "
                   f"booster{'s' if s.boosters != 1 else ''}")
    out.append("no figures or time periods" if not s.figures else
               f"{s.figures} figure{'s' if s.figures > 1 else ''} or time period{'s' if s.figures > 1 else ''}")
    if s.c3 is not None and s.key_words:
        out.append(f"used {len(s.keys_used)} of the question's {len(s.key_words)} key words")
    return out


# ---------------- a whole call ----------------
@dataclass
class AnswerResult:
    pair: QAPair
    score: Score


@dataclass
class CallResult:
    remarks: Score | None
    answers: list                 # [AnswerResult], one per Q&A pair, in call order
    qa_index: float | None        # mean index of the scored answers (each answer counts equally)
    gap: float | None             # qa_index - remarks index (negative = less confident in the Q&A)
    revisit: list                 # [AnswerResult] answers to revisit, lowest first
    notes: list = field(default_factory=list)

    @property
    def scored_answers(self) -> list:
        return [a for a in self.answers if a.score.scored]


def analyse_call(call: Call, cfg: ConfidenceConfig | None = None, revisit_count: int = 3) -> CallResult:
    cfg = cfg or load_config()
    remarks = score_text(call.remarks_text, None, cfg) if call.remarks else None
    answers = [AnswerResult(p, score_text(p.answer, p.question, cfg)) for p in call.pairs]
    scored = [a for a in answers if a.score.scored]
    qa_index = mean(a.score.index for a in scored) if scored else None
    gap = (qa_index - remarks.index) if (qa_index is not None and remarks and remarks.scored) else None
    low = sorted(scored, key=lambda a: a.score.index)
    cautious = [a for a in low if a.score.band == cfg.bands[-1]["id"]]
    revisit = cautious if cautious else low[:revisit_count]
    notes = []
    unanswered = [a.pair.number for a in answers if not a.pair.answer]
    if unanswered:
        notes.append(f"No management answer was recorded for question(s) {', '.join(map(str, unanswered))}.")
    short = [a.pair.number for a in answers if a.pair.answer and not a.score.scored]
    if short:
        notes.append(f"Answer {short[0]} is too short to score." if len(short) == 1 else
                     f"Answers {', '.join(map(str, short))} are too short to score.")
    if call.boilerplate:
        n = len(call.boilerplate)
        notes.append(f"{n} paragraph{'' if n == 1 else 's'} of legal boilerplate (safe-harbour / non-GAAP) "
                     f"{'was' if n == 1 else 'were'} left out and not scored.")
    return CallResult(remarks, answers, qa_index, gap, revisit, notes)
