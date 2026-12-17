"""Case-level analysis: runs the engine and every selected calculator for a CaseState.

Used by the UI pages and by the report generator, so both always show the same numbers.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from evf.calcs import registry as R
from evf.config_loader import ReadingPack
from evf.engine.engine import EngineResult, evaluate
from evf.interview import flow
from evf.session.state import CaseState


@dataclass
class MethodOutcome:
    method_id: str
    title: str
    role: str
    mode: str
    result: object
    sens: dict | None = None
    vrange: tuple | None = None
    tornado: list = field(default_factory=list)
    adjusted_value: float | None = None
    adjustment_steps: list = field(default_factory=list)


@dataclass
class CaseAnalysis:
    engine: EngineResult
    facts: dict
    quality: dict
    industry: dict
    outcomes: dict
    unresolved: list
    alerts: list
    stale_selection: bool

    def valued(self) -> list[MethodOutcome]:
        return [o for o in self.outcomes.values() if o.result.ok]


def selected_methods(case: CaseState) -> list[str]:
    return [m for m, s in case.selection.items() if s.get("selected")]


def method_inputs(case: CaseState, method_id: str) -> tuple[str, dict, list]:
    entry = case.inputs.get(method_id) or {}
    mode = entry.get("mode") or R.default_mode(method_id)
    raw = entry.get("params", {}).get(mode, {})
    if method_id == "liquidation":
        # The premise chosen in Module 3 decides which liquidation figure is the headline (audit finding F1).
        raw = dict(raw, _premise={"value": case.facts.get("going_concern")})
    if method_id == "multiples":
        # Stage A4a (docs/24): the peers come from the Comparable companies table, with their rules applied. Old cases'
        # bare-number rows are read through the same table, so they give the answer they gave before.
        from evf.comparables import model as CM
        rows, ctx = CM.method_rows(case, mode)
        return mode, dict(raw, **ctx), rows
    return mode, raw, entry.get("rows", {}).get(mode, [])


ILLUSTRATIVE = "Illustrative assumption"


def illustrative_inputs(case: CaseState) -> dict[str, list[str]]:
    """Selected methods whose current inputs still contain teaching values: method -> list of input names."""
    out = {}
    for m in selected_methods(case):
        if m not in R.CALCULATORS:
            continue
        mode, raw, rows = method_inputs(case, m)
        names = [k for k, v in raw.items() if isinstance(v, dict) and v.get("provenance") == ILLUSTRATIVE
                 and v.get("value") is not None]
        if any((r or {}).get("Provenance") == ILLUSTRATIVE for r in rows):
            names.append("table rows")
        if names:
            out[m] = names
    return out


def apply_adjustments(case: CaseState, method_id: str, value: float) -> tuple[float, list]:
    adj = case.adjustments or {}
    if method_id not in (adj.get("apply_to") or []):
        return value, []
    steps, v = [], value
    for key, label, sign in (("control_premium", "Control premium", +1),
                             ("dlom", "Discount for lack of marketability", -1),
                             ("illiquidity", "Illiquidity discount", -1)):
        pct = (adj.get(key) or {}).get("pct")
        if pct:
            nv = v * (1 + sign * pct / 100.0)
            steps.append((f"{label} {'+' if sign > 0 else '-'}{pct:g}%", nv))
            v = nv
    return v, steps


def analyse(pack: ReadingPack, case: CaseState, with_sensitivity: bool = True) -> CaseAnalysis:
    facts = case.facts
    eng = evaluate(pack, facts)
    outcomes = {}
    for m in selected_methods(case):
        calc = R.CALCULATORS[m]
        mode, raw, rows = method_inputs(case, m)
        res = R.run(m, mode, raw, rows, facts.get("currency"))
        o = MethodOutcome(m, calc.title, case.selection[m].get("role", "supporting"), mode, res)
        if res.ok and with_sensitivity:
            o.sens = R.sensitivity_2d(m, mode, raw, rows)
            o.vrange = R.value_range(o.sens, res)
            o.tornado = R.tornado(m, mode, raw, rows)
        if res.ok:
            o.adjusted_value, o.adjustment_steps = apply_adjustments(case, m, res.value_per_share)
        outcomes[m] = o
    basis = case.selection_basis or {}
    stale = bool(basis) and any(basis.get(m) != v for m, v in eng.verdicts().items() if m in basis)
    return CaseAnalysis(
        engine=eng,
        facts=flow.effective_facts(pack, facts),
        quality=flow.quality_summary(pack, facts),
        industry=flow.industry_assessment(facts),
        outcomes=outcomes,
        unresolved=flow.unresolved_items(pack, facts),
        alerts=flow.consistency_alerts(pack, facts),
        stale_selection=stale,
    )


def difference_hints(a: MethodOutcome, b: MethodOutcome, analysis: CaseAnalysis, pack: ReadingPack) -> list[str]:
    """Automatic hints on WHY two methods differ: assumptions, methodology/perspective or data quality (FR-8.3)."""
    hints = []
    fam = {m["id"]: m["family"] for m in pack.rules["methods"]}
    ids = {a.method_id, b.method_id}
    if fam[a.method_id] != fam[b.method_id]:
        text = f"Methodology: {a.title} is '{fam[a.method_id]}' and {b.title} is '{fam[b.method_id]}'."
        if "multiples" in ids:
            text += " Relative valuation only says whether the stock is cheap versus peers; absolute models estimate intrinsic value (R17 p6)."
        elif "sotp" in ids:
            text += " SOTP values each division with its own risk and growth; a consolidated model blends divisions with different risk characteristics (R17 p6)."
        elif "liquidation" in ids or "asset_based" in ids:
            text += " Asset-based and liquidation values ignore going-concern value created by operations (R17 p2, p6)."
        hints.append(text)
    if "ddm" in ids and ids & {"fcff", "fcfe"}:
        hints.append("Perspective: DDM values only the dividends paid to minority holders today; free cash flow models value all cash "
                     "available, which a controlling owner could direct (R17 p7). Retained cash that is not paid out separates the two.")
    for o in (a, b):
        if o.tornado:
            top = o.tornado[0]
            hints.append(f"Assumptions: {o.title} is most sensitive to '{top['input']}' (a +/-10% change moves value between {top['low']:,.2f} and {top['high']:,.2f}).")
    if analysis.quality["overall"] in ("significant", "some_warning"):
        hints.append("Data quality: Module 5 found warning signs. Models that use reported earnings or book values (RI, P/E) are affected most.")
    if any(o.adjustment_steps for o in (a, b)) and not (a.adjustment_steps and b.adjustment_steps):
        hints.append("Adjustments: a control premium or discount was applied to only one of the two methods.")
    return hints
