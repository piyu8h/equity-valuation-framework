"""Forecast check (decision FA7) and links to the Module 5 checklist (design section 6, item 6).

Both only DESCRIBE. The forecast check never changes a Module 7 input; the links never conclude that the accounts are
wrong: they point to the checklist item where the analyst classifies the evidence.
"""
from __future__ import annotations

from dataclasses import dataclass

from evf.analysis import method_inputs, selected_methods
from evf.calcs import registry as R
from evf.fundamentals.ratios import Fundamentals, trend_points
from evf.session.state import CaseState

# Which history each Module 7 percentage assumption is compared with: (method or "*", input key) -> ratio ids.
COMPARE = {
    ("ddm", "g"): ("dps_growth", "sustainable_growth", "revenue_growth"),
    ("ddm", "g1"): ("dps_growth", "sustainable_growth", "revenue_growth"),
    ("*", "g1"): ("revenue_growth", "eps_growth", "sustainable_growth"),
    ("*", "g2"): ("revenue_growth", "revenue_cagr"),
    ("ri", "roe"): ("roe",),
    ("ri", "g"): ("sustainable_growth", "revenue_growth"),
    ("fcff", "tax_rate"): ("effective_tax_rate",),
}
LONG_TERM_KEYS = {"g2"}


@dataclass
class ForecastRow:
    method: str            # calculator title
    assumption: str        # input label
    value: float           # as a fraction (0.18 = 18%)
    compared_with: str     # ratio label
    low: float | None
    high: float | None
    years: int             # number of years with a value
    position: str | None   # above | within | below | None (no history)
    note: str = ""
    method_id: str = ""    # e.g. "ddm" (used by the combined view, page 12)
    key: str = ""          # Module 7 input key, e.g. "g1"
    ratio_id: str = ""     # page 11 ratio id, e.g. "dps_growth"


def _comparators(method: str, key: str):
    return COMPARE.get((method, key)) or COMPARE.get(("*", key)) or ()


def forecast_check(case: CaseState, fa: Fundamentals) -> list[ForecastRow]:
    rows = []
    for m in selected_methods(case):
        calc = R.CALCULATORS.get(m)
        if calc is None:
            continue
        mode, raw, _ = method_inputs(case, m)
        if mode not in calc.modes:
            continue
        for spec in calc.specs(mode):
            ids = _comparators(m, spec.key)
            v = (raw.get(spec.key) or {}).get("value")
            if not ids or isinstance(v, bool) or not isinstance(v, (int, float)):
                continue
            value = float(v) / 100.0
            for rid in ids:
                r = fa.ratios[rid]
                hist = [c.value for c in r.cells if c.has_value]
                if not hist:
                    rows.append(ForecastRow(calc.title, spec.label, value, r.label, None, None, 0, None,
                                            ("no history: " + ", ".join(r.needs)) if r.needs else "no history",
                                            m, spec.key, rid))
                    continue
                lo, hi = min(hist), max(hist)
                pos = "above" if value > hi + 1e-12 else ("below" if value < lo - 1e-12 else "within")
                note = ""
                if pos == "above":
                    note = "above every year entered: worth explaining in Module 8"
                elif pos == "below" and spec.key in LONG_TERM_KEYS:
                    note = "below the years entered, which is normal for a long-term rate"
                elif pos == "below":
                    note = "below every year entered: worth explaining in Module 8"
                rows.append(ForecastRow(calc.title, spec.label, value, r.label, lo, hi, len(hist), pos, note,
                                        m, spec.key, rid))
    return rows


def history_text(r: ForecastRow) -> str:
    if r.position is None:
        return "-"
    span = f"{r.low:.1%}" if abs(r.high - r.low) < 1e-12 else f"{r.low:.1%} to {r.high:.1%}"
    return f"{span} ({r.years} yr)"


def classification(pack_content: dict, facts: dict, check_id: str) -> str:
    """The user's Module 5 classification of a check, in words; "not classified yet" when not answered (Module 5
    itself counts an unanswered check as insufficient information, which is not the same as the user saying so)."""
    v = facts.get(f"chk_{check_id}")
    if not v:
        return "not classified yet"
    labels = {c["value"]: c["label"] for c in pack_content.get("checklist_classes", [])}
    return labels.get(v, v)


@dataclass
class ChecklistLink:
    check_id: str          # Module 5 checklist id
    title: str
    pattern: str           # what the figures show, in neutral words


def _fmt(v, unit):
    return f"{v:.1%}" if unit == "pct" else f"{v:,.1f}" if unit == "days" else f"{v:,.2f}"


def checklist_links(fa: Fundamentals, checklist: list[dict]) -> list[ChecklistLink]:
    titles = {it["id"]: it["title"] for it in checklist}
    out = []
    ocf = [c.value for c in fa.ratios["ocf_to_net_income"].cells if c.has_value]
    below = sum(1 for v in ocf if v < 1)
    if below >= 2:
        out.append(ChecklistLink("C1", titles.get("C1", "C1"),
                                 f"Operating cash flow was below net income in {below} of the {len(ocf)} years "
                                 "with both figures."))
    for rid in ("dso", "dio"):
        r = fa.ratios[rid]
        vals = [c.value for c in trend_points(r.cells)]
        if r.trend == "rising":
            out.append(ChecklistLink("C2", titles.get("C2", "C2"),
                                     f"{r.label} rose from {_fmt(vals[0], r.unit)} to {_fmt(vals[-1], r.unit)}."))
    for rid in ("gross_margin", "ebit_margin"):
        r = fa.ratios[rid]
        vals = [c.value for c in trend_points(r.cells)]
        if r.trend == "falling":
            out.append(ChecklistLink("B9", titles.get("B9", "B9"),
                                     f"{r.label} fell from {_fmt(vals[0], r.unit)} to {_fmt(vals[-1], r.unit)}."))
    return out
