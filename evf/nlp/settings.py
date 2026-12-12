"""Loads config/nlp/confidence.yaml and turns its phrases into the normalized form the matcher uses."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from evf.nlp.text import phrase_key

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "nlp" / "confidence.yaml"
REQUIRED = ["weights", "min_words", "negation_window", "bands", "hedges", "boosters", "nonanswers", "negators",
            "figure_number_words", "figure_unit_words", "period_phrases", "months", "stopwords", "boilerplate",
            "roles", "headings", "qa_start_phrases"]
WEIGHT_KEYS = ["base", "certainty_multiplier", "certainty_cap", "specificity_multiplier", "specificity_cap",
               "responsiveness_scale", "responsiveness_offset", "nonanswer_points", "nonanswer_cap"]


@dataclass
class ConfidenceConfig:
    raw: dict
    weights: dict
    min_words: int
    negation_window: int
    bands: list
    hedges: set
    boosters: set
    nonanswers: set
    negators: set
    number_words: set
    unit_words: set
    periods: set
    months: set
    stopwords: set
    may_month_after: set


def _keys(items) -> set:
    return {k for k in (phrase_key(str(i)) for i in items) if k}


def build_config(raw: dict) -> ConfidenceConfig:
    missing = [k for k in REQUIRED if k not in raw]
    if missing:
        raise ValueError(f"confidence.yaml is missing: {', '.join(missing)}")
    w = raw["weights"]
    missing_w = [k for k in WEIGHT_KEYS if k not in w]
    if missing_w:
        raise ValueError(f"confidence.yaml 'weights' is missing: {', '.join(missing_w)}")
    hedges, boosters = _keys(raw["hedges"]), _keys(raw["boosters"])
    both = hedges & boosters
    if both:
        raise ValueError(f"confidence.yaml lists these as both hedge and booster: {sorted(' '.join(b) for b in both)}")
    stop = set()
    for s in raw["stopwords"]:
        stop.update(phrase_key(str(s)))
    return ConfidenceConfig(
        raw=raw, weights={k: float(w[k]) for k in WEIGHT_KEYS}, min_words=int(raw["min_words"]),
        negation_window=int(raw["negation_window"]),
        bands=sorted(raw["bands"], key=lambda b: -b["min"]),
        hedges=hedges, boosters=boosters, nonanswers=_keys(raw["nonanswers"]),
        negators={str(n).lower() for n in raw["negators"]},
        number_words={str(n).lower() for n in raw["figure_number_words"]},
        unit_words={str(n).lower() for n in raw["figure_unit_words"]},
        periods=_keys(raw["period_phrases"]), months={str(m).lower() for m in raw["months"]},
        stopwords=stop, may_month_after={str(x).lower() for x in raw.get("may_as_month_after", [])})


@lru_cache(maxsize=1)
def load_config(path: str | None = None) -> ConfidenceConfig:
    p = Path(path) if path else CONFIG_PATH
    return build_config(yaml.safe_load(p.read_text(encoding="utf-8")))
