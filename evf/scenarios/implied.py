"""Stage A3b: what the price implies, and break-even values (docs/21 section 6; docs/22 M1, M4, M5). No Streamlit.

- Prices reflect expectations (CFA Reading 34 LOS b). For each selected method and each scenario driver it uses, the
  app finds the driver value at which the method's value equals today's price, holding every other input at Base.
- Many combinations of drivers fit one price, so this is one driver at a time and says so. It is never presented as
  "the" market view (G7).
- The same number is the method's break-even: the value at which its verdict (above or below the price) flips. That
  is a reverse stress test (Reading 38 LOS h): start from the outcome "the conclusion fails" and find what causes it.
- Each implied value is placed against the evidence (A3a) and against your own Bear and Bull cases.
Nothing here changes an input. Percentages are shown as typed (8 = 8%).
"""
from __future__ import annotations

from dataclasses import dataclass

from evf.analysis import apply_adjustments, method_inputs, selected_methods
from evf.calcs import registry as R
from evf.scenarios import scenarios as S

RANGES = {"growth": (-0.30, 0.60), "long_growth": (-0.10, 0.30), "r": (0.0001, 0.40), "wacc": (0.0001, 0.40),
          "roe": (-0.30, 0.80)}
MAX_YEARS = 50
ONE_AT_A_TIME = ("One driver at a time, every other input held at your Base. Many combinations of drivers fit the same "
                 "price, so none of these is 'the' market's view: each says what the price needs if only that driver "
                 "were different.")


@dataclass
class Row:
    method: str
    title: str
    role: str
    driver: str
    label: str
    unit: str
    base: float | None          # as typed
    implied: float | None       # as typed units (percent or whole years); None = no value fits the price
    note: str = ""              # why there is no value, or the years text
    evidence: str = ""          # where the implied value sits against the evidence
    beyond: bool = False
    base_value: float | None = None     # the method's value per share at Base (after adjustments)
    scenario_text: str = ""     # whether your Bear or Bull case already crosses the price for this method


def _price(case) -> float | None:
    p = (case.facts or {}).get("market_price")
    return float(p) if isinstance(p, (int, float)) and not isinstance(p, bool) and p > 0 else None


def _target(case, m, value_unadjusted: float, price: float) -> float:
    """The unadjusted model value that, after Module 7's adjustments, equals the price."""
    adjusted = apply_adjustments(case, m, value_unadjusted)[0]
    factor = adjusted / value_unadjusted if value_unadjusted else 1.0
    return price / factor if factor else price


def _rate(raw: dict, key: str) -> float | None:
    v = (raw.get(key) or {}).get("value")
    return float(v) / 100 if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _solve_years(m, mode, raw, rows, key, target):
    """The first whole number of years at which the value crosses the target, or None."""
    calc = R.CALCULATORS[m]
    params = R.to_model_params(calc.specs(mode), raw)
    prev = None
    for n in range(0, MAX_YEARS + 1):
        res = calc.fn({**params, key: n}, rows or [], mode)
        if not res.ok:
            prev = None
            continue
        d = res.value_per_share - target
        if d == 0:
            return n
        if prev is not None and prev * d < 0:
            return n
        prev = d
    return None


def _solve(case, m, mode, raw, rows, did, key, target):
    if did == "years":
        n = _solve_years(m, mode, raw, rows, key, target)
        return (None, f"no number of years up to {MAX_YEARS} gives the price") if n is None else (float(n), "")
    lo, hi = RANGES[did]
    if did == "long_growth":
        rate = _rate(raw, "wacc" if m == "fcff" else "r")
        if rate is not None:
            hi = min(hi, rate - 1e-4)
    if did in ("r", "wacc"):
        g = _rate(raw, S.BY_ID["long_growth"].key(m, mode) or "")
        if g is not None:
            lo = max(lo, g + 1e-4)
    if lo >= hi:
        return None, "no value fits inside the model's limits"
    x = R.solve_for(m, mode, raw, rows, key, target, lo, hi)
    if x is None:
        return None, f"no value between {lo:.0%} and {hi:.0%} gives the price"
    return x * 100, ""


def _scenario_text(case, mv, price: float, base_value: float) -> str:
    """Whether the scenario on the other side of the price already reaches it: Bear when the Base is above the price,
    Bull when it is below."""
    if mv is None or not mv.has_drivers:
        return ""
    above = base_value > price
    other = "bear" if above else "bull"
    word = S.NAMES[other]
    if not S.stored(case).get(other):
        return f"no {word} case saved yet (Module 7, Scenarios)"
    v = mv.values.get(other)
    if v is None:
        return f"the {word} case gives no value ({mv.errors.get(other) or 'see Module 7'})"
    if (v <= price) if above else (v >= price):
        return f"your {word} case already crosses the price ({v:,.2f})"
    return f"your {word} case stays {'above' if above else 'below'} the price ({v:,.2f})"


def implied(case) -> list[Row]:
    """Every (method, driver) pair with its implied value; empty without a market price."""
    price = _price(case)
    if price is None:
        return []
    ev = S.evidence(case)
    vals = {mv.method: mv for mv in S.values(case)}
    out = []
    for m in selected_methods(case):
        if m not in R.CALCULATORS:
            continue
        mode, raw, rows = method_inputs(case, m)
        res = R.run(m, mode, raw, rows, case.facts.get("currency"))
        if not res.ok or not res.value_per_share:
            continue
        base_value = apply_adjustments(case, m, res.value_per_share)[0]
        target = _target(case, m, res.value_per_share, price)
        for d in S.DRIVERS:
            key = d.key(m, mode)
            if not key:
                continue
            b = (raw.get(key) or {}).get("value")
            base = float(b) if isinstance(b, (int, float)) and not isinstance(b, bool) else None
            if base is None:
                continue
            x, note = _solve(case, m, mode, raw, rows, d.id, key, target)
            row = Row(m, R.CALCULATORS[m].title, case.selection[m].get("role", "supporting"), d.id, d.label, d.unit,
                      base, x, note, base_value=base_value)
            if x is not None:
                e = ev.get(d.id)
                row.beyond = S.beyond(e, x)
                if e is None or (e.low is None and e.high is None):
                    row.evidence = "no evidence on file"
                else:
                    row.evidence = f"{S.BEYOND} ({e.range_text})" if row.beyond else f"inside the evidence ({e.range_text})"
                if d.unit == "count":
                    row.note = f"at {x:.0f} years the value crosses the price"
            row.scenario_text = _scenario_text(case, vals.get(m), price, base_value)
            out.append(row)
    return out


def margin_text(r: Row) -> str:
    if r.implied is None or r.base is None:
        return "-"
    if r.unit == "count":
        return f"{r.base - r.implied:+.0f} years"
    return f"{r.base - r.implied:+.2f} points"


def conclusion_lines(case, rows: list[Row]) -> list[str]:
    """The challenge in plain words: where the conclusion stands against the price, and which break-evens lie inside
    the evidence or inside your own scenarios. Only about methods marked primary (or all, if none is)."""
    price = _price(case)
    if price is None or not rows:
        return []
    it = case.interpretation or {}
    pt = it.get("point_estimate")
    lines = []
    if isinstance(pt, (int, float)) and pt:
        lines.append(f"Your concluded value {pt:,.2f} is {pt / price - 1:+.1%} against the price {price:,.2f}. For it to "
                     "be right, the market's expectations below must be wrong in the direction you claim.")
    prim = [r for r in rows if r.role == "primary"] or rows
    for m in dict.fromkeys(r.method for r in prim):
        rs = [r for r in prim if r.method == m]
        side = "above" if rs[0].base_value > price else "below"
        found = [r for r in rs if r.implied is not None]
        inside = [r for r in found if r.evidence.startswith("inside")]
        txt = (f"{rs[0].title} ({rs[0].role}) values the share {side} the price at Base ({rs[0].base_value:,.2f}). "
               f"Its verdict flips at: " + "; ".join(f"{r.label} {S.fmt(r.implied, r.unit)} (yours "
                                                     f"{S.fmt(r.base, r.unit)})" for r in found) + "." if found else
               f"{rs[0].title}: no driver value within the model's limits gives the price.")
        if inside:
            txt += (" Break-evens inside the evidence: " + ", ".join(r.label for r in inside)
                    + ". The evidence alone does not rule out the market's view.")
        if rs[0].scenario_text:
            txt += f" Scenarios: {rs[0].scenario_text}."
        lines.append(txt)
    return lines


def premium_lines(case, rows: list[Row]) -> list[str]:
    """The equity risk premium the price implies (docs/22 M1): (implied r - risk-free) / your chosen beta. Only when
    the case has frozen beta data and a chosen beta; nothing is assumed otherwise."""
    from evf.data import importer as I
    if not I.frozen(case):
        return []
    d = I.case_draft(case)
    b, k = I.chosen_beta(case, d), d.cost_of_equity
    if not b or not k or not b[0]:
        return []
    out = []
    for r in rows:
        if r.driver == "r" and r.implied is not None:
            erp = (r.implied - k["rf"]) / b[0]
            out.append(f"{r.title}: the price implies a required return of {r.implied:.2f}%. With the risk-free rate "
                       f"{k['rf']:.2f}% and your {b[1]} {b[0]:.2f}, that is an equity risk premium of {erp:.2f}%; the "
                       f"case uses {k['erp']:.2f}% ({k['erp_source']}).")
    return out
