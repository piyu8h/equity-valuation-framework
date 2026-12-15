"""Builds the combined view from a case: three parts, the topic table and the pointers (design sections 5 and 6).

Everything is recomputed from the case on each call. The only things the user adds are topic moves and readings
(CaseState.combined), and nothing here writes to Modules 1-11.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from statistics import mean

import yaml

from evf.data.importer import history_exclusions
from evf.analysis import CaseAnalysis, apply_adjustments, method_inputs
from evf.calcs import registry as R
from evf.config_loader import ReadingPack
from evf.fundamentals.checks import (ChecklistLink, ForecastRow, LONG_TERM_KEYS, checklist_links, classification,
                                     forecast_check)
from evf.fundamentals.ratios import Fundamentals, analyse_history, load_settings, trend_points, is_financial_institution
from evf.nlp.case_link import TranscriptAnalysis, analyse_transcript
from evf.nlp.text import find_phrases, normalized, phrase_key, tokenize
from evf.nlp.tone import ToneScore, pooled
from evf.session.state import CaseState

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "combined" / "combined.yaml"
OTHER = "other"
POINTER_IDS = ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]
THRESHOLDS = ["cautious_below", "confident_from", "gap_at_most", "mispricing_beyond"]


# ---------------- settings ----------------
@dataclass
class Topic:
    id: str
    label: str
    words: set               # normalized phrase keys
    ratios: list
    direction_ratios: list
    checklist: list


@dataclass
class CombinedSettings:
    topics: list
    other_label: str
    thresholds: dict
    pointers: dict           # id -> {"enabled": bool, "text": str}

    def topic(self, tid: str) -> Topic | None:
        return next((t for t in self.topics if t.id == tid), None)

    def label(self, tid: str) -> str:
        t = self.topic(tid)
        return t.label if t else self.other_label


def build_combined_settings(raw: dict) -> CombinedSettings:
    for k in ("topics", "other_label", "thresholds", "pointers"):
        if k not in raw:
            raise ValueError(f"combined.yaml is missing: {k}")
    ratio_ids = {r["id"] for r in load_settings().ratios}
    topics, seen = [], set()
    for t in raw["topics"]:
        if t["id"] in seen or t["id"] == OTHER:
            raise ValueError(f"combined.yaml: topic id '{t['id']}' is used twice or reserved")
        seen.add(t["id"])
        for r in list(t.get("ratios", [])) + list(t.get("direction_ratios", [])):
            if r not in ratio_ids:
                raise ValueError(f"combined.yaml: topic '{t['id']}' names unknown ratio '{r}'")
        if not set(t.get("direction_ratios", [])) <= set(t.get("ratios", [])):
            raise ValueError(f"combined.yaml: topic '{t['id']}' has direction ratios that are not in its ratios")
        topics.append(Topic(t["id"], t["label"], {k for k in (phrase_key(str(w)) for w in t["words"]) if k},
                            list(t.get("ratios", [])), list(t.get("direction_ratios", [])),
                            list(t.get("checklist", []))))
    th = raw["thresholds"]
    missing = [k for k in THRESHOLDS if k not in th]
    if missing:
        raise ValueError(f"combined.yaml 'thresholds' is missing: {', '.join(missing)}")
    ptr = raw["pointers"]
    missing = [k for k in POINTER_IDS if k not in ptr]
    if missing:
        raise ValueError(f"combined.yaml 'pointers' is missing: {', '.join(missing)}")
    return CombinedSettings(topics, raw["other_label"], {k: float(th[k]) for k in THRESHOLDS},
                            {k: {"enabled": bool(v.get("enabled", True)), "text": " ".join(str(v["text"]).split())}
                             for k, v in ptr.items()})


@lru_cache(maxsize=1)
def load_combined_settings(path: str | None = None) -> CombinedSettings:
    p = Path(path) if path else CONFIG_PATH
    return build_combined_settings(yaml.safe_load(p.read_text(encoding="utf-8")))


# ---------------- topic finder ----------------
def topic_hits(text: str, st: CombinedSettings) -> dict:
    """topic id -> the topic words found in the text, as written."""
    tokens = tokenize(text)
    norm = normalized(tokens)
    words = [w for w, _ in norm]
    out = {}
    for t in st.topics:
        taken = [False] * len(words)
        found = []
        for a, b in find_phrases(words, t.words, taken):
            first, last = tokens[norm[a][1]], tokens[norm[b - 1][1]]
            phrase = text[first.start:last.end].lower()
            if phrase not in found:
                found.append(phrase)
        if found:
            out[t.id] = found
    return out


def place_question(question: str, answer: str, st: CombinedSettings) -> tuple[list, str, dict]:
    """(topic ids, where they were found: question | answer | none, {topic: words}). Question first: the analyst
    sets the topic; the answer is used only when the question names none."""
    hits = topic_hits(question, st)
    if hits:
        return list(hits), "question", hits
    hits = topic_hits(answer, st)
    if hits:
        return list(hits), "answer", hits
    return [OTHER], "none", {}


# ---------------- the three parts ----------------
@dataclass
class ValuationPart:
    price: float | None
    point: float | None                 # Module 8 point estimate (None: no conclusion yet)
    range_low: float | None
    range_high: float | None
    approach: str
    rationale: str
    methods: list                       # [(method id, title, role, value after adjustments)]

    @property
    def present(self) -> bool:
        return bool(self.methods)

    @property
    def has_conclusion(self) -> bool:
        return self.point is not None

    @property
    def mispricing(self) -> float | None:
        if self.point is None or not self.price:
            return None
        return self.point / self.price - 1


@dataclass
class TopicAnswer:
    number: int
    analyst: str
    question: str
    answer: str
    confidence: object                  # Score (Module 10)
    tone: ToneScore | None
    placed_by: str                      # question | answer | none | you
    words: list                         # topic words that placed it


@dataclass
class Pointer:
    id: str
    topic: str | None                   # topic id; None for whole-call / valuation pointers
    text: str
    evidence: list = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.topic or 'call'}:{self.id}" + (f":{self.evidence[0]}" if self.id == "P7" and self.evidence
                                                       else "")


@dataclass
class TopicRow:
    id: str
    label: str
    answers: list                       # [TopicAnswer]
    ratios: list                        # [RatioResult]
    assumptions: list                   # [ForecastRow]
    links: list                         # [ChecklistLink]
    pointers: list = field(default_factory=list)

    @property
    def confidence(self) -> float | None:
        vals = [a.confidence.index for a in self.answers if a.confidence.scored]
        return mean(vals) if vals else None

    @property
    def tone(self) -> ToneScore | None:
        scores = [a.tone for a in self.answers if a.tone is not None and a.answer]
        return pooled(scores) if scores else None


@dataclass
class CombinedView:
    valuation: ValuationPart
    figures: Fundamentals
    forecast: list                      # [ForecastRow]
    links: list                         # [ChecklistLink]
    language: TranscriptAnalysis | None
    topics: list                        # [TopicRow], configured topics in order, then Other
    call_pointers: list                 # [Pointer] P5 and P7

    @property
    def parts(self) -> dict:
        lang = self.language is not None and (self.language.result.scored_answers or
                                              (self.language.result.remarks and self.language.result.remarks.scored))
        return {"valuation": self.valuation.present, "figures": self.figures.has_data, "language": bool(lang)}

    @property
    def ready(self) -> bool:
        return sum(self.parts.values()) >= 2

    @property
    def missing(self) -> list:
        where = {"valuation": "the valuation (Modules 6-8)", "figures": "the company's figures (page 11)",
                 "language": "an earnings-call transcript (Module 10)"}
        return [where[k] for k, v in self.parts.items() if not v]

    @property
    def pointers(self) -> list:
        return [p for t in self.topics for p in t.pointers] + self.call_pointers


def valuation_part(case: CaseState, an: CaseAnalysis | None) -> ValuationPart:
    it = case.interpretation or {}
    methods = []
    if an is not None:
        for m, o in an.outcomes.items():
            if o.result.ok and o.adjusted_value is not None:
                methods.append((m, o.title, o.role, o.adjusted_value))

    def num(v):
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    return ValuationPart(num(case.facts.get("market_price")), num(it.get("point_estimate")) if methods else None,
                         num(it.get("range_low")), num(it.get("range_high")), it.get("approach_label", ""),
                         it.get("approach_rationale", ""), methods)


# ---------------- formatting (shared with page 12 and the report) ----------------
def fmt_ratio(v, unit: str) -> str:
    if v is None:
        return "-"
    return f"{v:.1%}" if unit == "pct" else f"{v:,.1f} days" if unit == "days" else f"{v:,.0f}" if unit == "money" \
        else f"{v:,.2f}"


def _pct(v: float) -> str:
    return f"{v:.1%}"


def in_sentence(label: str) -> str:
    """An input label for use mid-sentence: "High-growth rate g1 (% a year)" -> "high-growth rate g1";
    "ROE (%)" stays "ROE"."""
    s = label.split(" (")[0].strip()
    return s[0].lower() + s[1:] if len(s) > 1 and s[1].islower() else s


# ---------------- pointers ----------------
def _say(st: CombinedSettings, pid: str, **kw) -> str | None:
    p = st.pointers[pid]
    return p["text"].format(**kw) if p["enabled"] else None


def _by_assumption(rows: list) -> dict:
    """(method id, input key) -> its forecast-check rows that have history."""
    out = {}
    for fr in rows:
        if fr.position is not None:
            out.setdefault((fr.method_id, fr.key), []).append(fr)
    return out


def _topic_pointers(row: TopicRow, st: CombinedSettings, fa: Fundamentals, case: CaseState,
                    pack: ReadingPack) -> list:
    out, th = [], st.thresholds
    conf, tone = row.confidence, row.tone
    pid = None if conf is None else ("P1" if conf < th["cautious_below"] else
                                     "P2" if conf >= th["confident_from"] else None)
    for rows in _by_assumption(row.assumptions).values() if pid else []:
        if any(r.position != "above" for r in rows):
            continue                            # "above history" only when above every history on the topic
        fr = max(rows, key=lambda r: r.high)
        text = _say(st, pid, assumption=in_sentence(fr.assumption), value=_pct(fr.value), high=_pct(fr.high),
                    confidence=f"{conf:.0f}")
        if text:
            out.append(Pointer(pid, row.id, text, [fr.method, fr.assumption] + [r.compared_with for r in rows]))
    if tone is not None and tone.scored and tone.label in ("positive", "negative"):
        want = "falling" if tone.label == "positive" else "rising"
        pid = "P3" if tone.label == "positive" else "P4"
        moved = [fa.ratios[rid] for rid in st.topic(row.id).direction_ratios if fa.ratios[rid].trend == want]
        if moved:                               # one pointer per topic, naming every ratio that moved
            parts = []
            for r in moved:
                pts = trend_points(r.cells)
                parts.append(f"{in_sentence(r.label)} {fmt_ratio(pts[0].value, r.unit)} to "
                             f"{fmt_ratio(pts[-1].value, r.unit)}")
            text = _say(st, pid, tone=f"net tone {tone.net:+.2f}: {tone.positive} positive, "
                                      f"{tone.negative} negative", ratios="; ".join(parts))
            if text:
                out.append(Pointer(pid, row.id, text, [r.label for r in moved]))
    if row.answers:
        for lk in row.links:
            text = _say(st, "P6", check=lk.check_id, title=lk.title, pattern=lk.pattern,
                        classification=classification(pack.content, case.facts, lk.check_id))
            if text:
                out.append(Pointer("P6", row.id, text, [lk.check_id]))
    return out


def _whatif(case: CaseState, fr: ForecastRow, edge: float) -> float | None:
    calc = R.CALCULATORS.get(fr.method_id)
    mode, raw, rows = method_inputs(case, fr.method_id)
    if calc is None or mode not in calc.modes:
        return None
    raw2 = {k: dict(v) if isinstance(v, dict) else v for k, v in raw.items()}
    raw2[fr.key] = {**(raw2.get(fr.key) or {}), "value": edge * 100.0}
    res = R.run(fr.method_id, mode, raw2, rows, case.facts.get("currency"))
    if not res.ok or res.value_per_share is None:
        return None
    return apply_adjustments(case, fr.method_id, res.value_per_share)[0]


def _call_pointers(view: CombinedView, st: CombinedSettings, case: CaseState) -> list:
    out, th = [], st.thresholds
    lang = view.language
    if lang is not None and lang.result.gap is not None and lang.result.gap <= th["gap_at_most"]:
        r = lang.result
        text = _say(st, "P5", qa=f"{r.qa_index:.1f}", remarks=f"{r.remarks.index:.1f}", gap=f"{r.gap:+.1f}")
        if text:
            out.append(Pointer("P5", None, text, ["Module 10"]))
    v = view.valuation
    gap = v.mispricing
    if gap is None or abs(gap) <= th["mispricing_beyond"]:
        return out
    valued = {m for m, *_ in v.methods}
    for (m, key), rows in _by_assumption(view.forecast).items():
        positions = {r.position for r in rows}
        if m not in valued or len(positions) != 1 or positions & {"within"}:
            continue                                 # only when above (or below) EVERY history it is compared with
        pos = positions.pop()
        if pos == "below" and key in LONG_TERM_KEYS:
            continue                                 # below history is normal for a long-term rate
        edge = max(r.high for r in rows) if pos == "above" else min(r.low for r in rows)
        wi = _whatif(case, rows[0], edge)
        if wi is None or not v.price:
            continue
        text = _say(st, "P7", gap=f"{gap:+.0%}", method=rows[0].method, assumption=in_sentence(rows[0].assumption),
                    value=_pct(rows[0].value), position=pos, edge=_pct(edge), whatif=f"{wi:,.2f}",
                    whatif_gap=f"{wi / v.price - 1:+.0%}")
        if text:
            out.append(Pointer("P7", None, text, [f"{m}.{key}", f"{wi:.4f}"]))
    return out


# ---------------- build ----------------
def build_combined(pack: ReadingPack, case: CaseState, an: CaseAnalysis | None,
                   st: CombinedSettings | None = None) -> CombinedView:
    st = st or load_combined_settings()
    fa = analyse_history(case.historicals, financial_institution=is_financial_institution(case.facts),
                         excluded=history_exclusions(case))
    forecast = forecast_check(case, fa) if fa.has_data else []
    links = checklist_links(fa, pack.content["checklist"]) if fa.has_data else []
    lang = analyse_transcript(case.transcript)
    moves = {str(k): v for k, v in ((case.combined or {}).get("topics") or {}).items()}

    by_topic = {t.id: [] for t in st.topics}
    by_topic[OTHER] = []
    if lang is not None:
        tones = lang.tone.answers if lang.tone else [None] * len(lang.result.answers)
        for ar, tone in zip(lang.result.answers, tones):
            p = ar.pair
            tids, where, hits = place_question(p.question, p.answer, st)
            if str(p.number) in moves:
                tids = [t for t in moves[str(p.number)] if t in by_topic] or [OTHER]
                where, hits = "you", {}
            for tid in tids:
                by_topic[tid].append(TopicAnswer(p.number, p.analyst, p.question, p.answer, ar.score, tone, where,
                                                 hits.get(tid, [])))

    rows = []
    for t in st.topics:
        rs = [fa.ratios[r] for r in t.ratios] if fa.has_data else []
        fr = [f for f in forecast if f.ratio_id in t.ratios]
        lk = [x for x in links if x.check_id in t.checklist]
        row = TopicRow(t.id, t.label, by_topic[t.id], rs, fr, lk)
        if fa.has_data or lang is not None:
            row.pointers = _topic_pointers(row, st, fa, case, pack) if fa.has_data else []
        rows.append(row)
    rows.append(TopicRow(OTHER, st.other_label, by_topic[OTHER], [], [], []))

    view = CombinedView(valuation_part(case, an), fa, forecast, links, lang, rows, [])
    view.call_pointers = _call_pointers(view, st, case)
    return view
