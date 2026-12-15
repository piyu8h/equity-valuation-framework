"""Practice cases: fictional examples that load into a FRESH case (never merged with existing data)."""
from __future__ import annotations

import copy

import yaml

from evf.conditions import norm
from evf.config_loader import CONFIG_ROOT
from evf.engine.engine import evaluate
from evf.session.state import CaseState, new_case


def load_examples(reading: str = "reading17") -> dict:
    with open(CONFIG_ROOT / reading / "examples.yaml", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    for ex in data.values():
        ex["facts"] = {k: (v if isinstance(v, (list, float)) or k == "market_price" else norm(v))
                       for k, v in ex["facts"].items()}
    return data


def build_case(pack, example: dict) -> CaseState:
    case = new_case(pack.reading_id)
    case.facts = copy.deepcopy(example["facts"])
    eng = evaluate(pack, case.facts, with_gaps=False)
    has_inputs = set(example.get("inputs") or {})
    for m, r in eng.methods.items():
        # Tick only eligible methods the practice case has numbers for; the others stay visible
        # (with their verdict) in Module 6 so the learner can tick them and enter inputs.
        if r.verdict in ("primary", "supporting") and (m in has_inputs or r.verdict == "primary"):
            case.selection[m] = {"selected": True, "role": "primary" if r.verdict == "primary" else "supporting"}
    case.selection_basis = {m: eng.methods[m].verdict for m in case.selection}
    for m, spec in (example.get("inputs") or {}).items():
        mode = spec["mode"]
        params = {k: {"value": float(v), "provenance": "Illustrative assumption", "note": "practice case"}
                  for k, v in spec.get("params", {}).items()}
        rows = [dict(r, Provenance="Illustrative assumption", Note="practice case") for r in spec.get("rows", [])]
        case.inputs[m] = {"mode": mode, "params": {mode: params}, "rows": {mode: rows}}
    extras = example.get("extras") or {}
    if extras.get("historicals") == "sample":            # page 11 practice figures (tagged Illustrative assumption)
        from evf.fundamentals.ratios import sample_rows
        case.historicals = sample_rows()[0]
        case.fundamentals = {"units": "millions"}
    if extras.get("transcript") == "sample":             # Module 10 practice call
        from evf.nlp.case_link import SAMPLE_SOURCE, sample_text
        case.transcript = {"text": sample_text(), "source": SAMPLE_SOURCE,
                           "label": "Q3 2026 earnings call (fictional)", "roles": {}}
    case.nav = {"module": extras.get("open_at", "m6"), "step": {}}
    return case
