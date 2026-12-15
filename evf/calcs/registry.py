"""Calculator registry: input specifications, unit conversion, running, sensitivity, tornado, implied values."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Callable

import yaml

from evf.calcs import models
from evf.calcs.models import CalcResult, _num

PROVENANCE = ["User-provided", "External source", "External source (live)", "Calculated", "Illustrative assumption"]


@dataclass
class InputSpec:
    key: str
    label: str
    unit: str = "money"      # pct | money | count | shares | multiple
    required: bool = True
    help: str = ""


@dataclass
class Calculator:
    method_id: str
    title: str
    fn: Callable
    modes: dict                      # mode -> (label, [InputSpec])
    table: dict = field(default_factory=dict)   # mode or "*" -> list of (column, unit)
    sens: dict = field(default_factory=dict)    # mode or "*" -> ((key, kind), (key, kind))

    def specs(self, mode: str) -> list[InputSpec]:
        return self.modes[mode][1]

    def table_columns(self, mode: str) -> list | None:
        return self.table.get(mode) or self.table.get("*")

    def sens_axes(self, mode: str):
        return self.sens.get(mode) or self.sens.get("*")


def S(key, label, unit="money", required=True, help=""):
    return InputSpec(key, label, unit, required, help)


_G = [S("g1", "High-growth rate g1 (% a year)", "pct"), S("n", "Years of high growth n (0 = single stage)", "count"),
      S("g2", "Long-term growth rate g_L (%)", "pct")]
_R_EQ = S("r", "Required return on equity r (%)", "pct")
_SHARES = S("shares", "Shares outstanding", "shares")
_FCFF_COMMON = _G + [S("wacc", "WACC (%)", "pct"), S("debt", "Market value of debt"),
                     S("cash", "Non-operating cash (optional)", required=False),
                     S("synergies", "PV of buyer-specific synergies (optional; investment value only)", required=False),
                     _SHARES]

CALCULATORS: dict[str, Calculator] = {
    "ddm": Calculator("ddm", "Dividend discount model", models.ddm, {
        "gordon": ("Constant growth (Gordon)", [S("d0", "Current annual dividend per share D0"),
                                                S("g", "Constant growth rate g (%)", "pct"), _R_EQ]),
        "two_stage": ("Two-stage", [S("d0", "Current annual dividend per share D0")] + _G + [_R_EQ]),
    }, sens={"gordon": (("r", "pct"), ("g", "pct")), "two_stage": (("r", "pct"), ("g2", "pct"))}),
    "fcfe": Calculator("fcfe", "Free cash flow to equity", models.fcfe, {
        "components": ("Build base-year FCFE from components", [
            S("ni", "Net income"), S("ncc", "Non-cash charges (depreciation etc.)"),
            S("fcinv", "Fixed capital investment (capex)"), S("wcinv", "Working capital investment"),
            S("net_borrowing", "Net borrowing (new debt - repayments)")] + _G + [_R_EQ, _SHARES]),
        "direct": ("Enter base-year FCFE directly", [S("fcfe0", "Base-year FCFE (FCFE0)")] + _G + [_R_EQ, _SHARES]),
        "explicit": ("Explicit yearly forecasts", [S("g2", "Long-term growth after the last year g_L (%)", "pct"), _R_EQ, _SHARES]),
    }, table={"explicit": [("Year", "count"), ("FCFE", "money")]}, sens={"*": (("r", "pct"), ("g2", "pct"))}),
    "fcff": Calculator("fcff", "Free cash flow to the firm", models.fcff, {
        "components": ("Build base-year FCFF from components", [
            S("ebit", "EBIT"), S("tax_rate", "Tax rate (%)", "pct"), S("dep", "Depreciation"),
            S("fcinv", "Fixed capital investment (capex)"), S("wcinv", "Working capital investment")] + _FCFF_COMMON),
        "direct": ("Enter base-year FCFF directly", [S("fcff0", "Base-year FCFF (FCFF0)")] + _FCFF_COMMON),
        "explicit": ("Explicit yearly forecasts", [S("g2", "Long-term growth after the last year g_L (%)", "pct")] +
                     _FCFF_COMMON[3:]),
    }, table={"explicit": [("Year", "count"), ("FCFF", "money")]}, sens={"*": (("wacc", "pct"), ("g2", "pct"))}),
    "ri": Calculator("ri", "Residual income", models.residual_income, {
        "single": ("Single-stage", [S("b0", "Current book value per share B0"), S("roe", "Expected ROE (%)", "pct"),
                                    _R_EQ, S("g", "Long-term growth of residual income g (%)", "pct")]),
    }, sens={"*": (("r", "pct"), ("roe", "pct"))}),
    "multiples": Calculator("multiples", "Relative valuation (multiples)", models.multiples, {
        "P/E": ("P/E", [S("metric", "Company EPS (per share)")]),
        "P/B": ("P/B", [S("metric", "Company book value per share")]),
        "P/S": ("P/S", [S("metric", "Company sales per share")]),
        "EV/EBITDA": ("EV/EBITDA", [S("metric", "Company EBITDA (total)"), S("net_debt", "Net debt"), _SHARES]),
        "EV/Sales": ("EV/Sales", [S("metric", "Company sales (total)"), S("net_debt", "Net debt"), _SHARES]),
    }, table={"*": [("Company", "text"), ("Multiple", "multiple")]},
        sens={"*": (("_mult_scale", "scale"), ("metric", "money"))}),
    "asset_based": Calculator("asset_based", "Asset-based valuation", models.asset_based, {
        "standard": ("Market value of assets less liabilities", [S("liabilities", "Total liabilities"), _SHARES]),
    }, table={"*": [("Asset", "text"), ("Book value", "money"), ("Market value", "money")]},
        sens={"*": (("_mv_scale", "scale"), ("liabilities", "money"))}),
    "liquidation": Calculator("liquidation", "Liquidation value", models.liquidation, {
        "standard": ("Forced vs orderly liquidation", [S("liabilities", "Total liabilities"),
                                                       S("liq_costs", "Liquidation costs (optional)", required=False), _SHARES]),
    }, table={"*": [("Asset", "text"), ("Book value", "money"), ("Forced recovery %", "pct_plain"),
                    ("Orderly recovery %", "pct_plain")]},
        sens={"*": (("_rec_scale", "scale"), ("liabilities", "money"))}),
    "sotp": Calculator("sotp", "Sum-of-the-parts", models.sotp, {
        "standard": ("Segment values", [S("corporate_costs", "Capitalised corporate costs (optional)", required=False),
                                        S("net_debt", "Net debt"), _SHARES]),
    }, table={"*": [("Segment", "text"), ("Metric", "money"), ("Multiple", "multiple"), ("Direct value", "money")]},
        sens={"*": (("_mult_scale", "scale"), ("net_debt", "money"))}),
}


def default_mode(method_id: str) -> str:
    return next(iter(CALCULATORS[method_id].modes))


def to_model_params(specs: list[InputSpec], raw: dict) -> dict:
    """raw: key -> {"value": ..., ...} as entered (percent as e.g. 8 for 8%)."""
    out = {}
    for s in specs:
        v = _num((raw.get(s.key) or {}).get("value"))
        if v is not None and s.unit == "pct":
            v = v / 100.0
        if v is not None and s.unit == "count":
            v = int(round(v))
        out[s.key] = v
    # Context keys (leading underscore, e.g. '_premise') are passed through unchanged: they are not user inputs.
    for k, v in raw.items():
        if isinstance(k, str) and k.startswith("_"):
            out[k] = v.get("value") if isinstance(v, dict) else v
    return out


def input_label(method_id: str, mode: str, key: str) -> str:
    """Readable name of an input key (e.g. 'fcinv' -> 'Fixed capital investment'); free text is returned as is."""
    for s in CALCULATORS[method_id].specs(mode):
        if s.key == key:
            return s.label
    return key


GROWTH_LIMITS_PATH = Path(__file__).resolve().parents[2] / "config" / "calcs" / "growth_limits.yaml"


def build_growth_limits(raw: dict) -> dict:
    """Validated {currency: (limit as a fraction, basis text)} plus "*" for the default. Audit finding 13 (docs/16)."""
    def one(code, d):
        v = d.get("limit") if isinstance(d, dict) else None
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 20:
            raise ValueError(f"config/calcs/growth_limits.yaml: {code}: limit must be a percent between 0 and 20")
        basis = str(d.get("basis") or "").strip()
        if not basis:
            raise ValueError(f"config/calcs/growth_limits.yaml: {code}: basis is required")
        extra = ", ".join(str(d[k]) for k in ("source", "as_of") if d.get(k))
        return v / 100.0, basis + (f", {extra}" if extra else "")
    out = {"*": one("default", raw.get("default") or {})}
    for code, d in (raw.get("currencies") or {}).items():
        out[str(code).upper()] = one(code, d)
    return out


@lru_cache(maxsize=1)
def growth_limits() -> dict:
    return build_growth_limits(yaml.safe_load(GROWTH_LIMITS_PATH.read_text(encoding="utf-8")) or {})


def growth_limit(currency: str | None) -> tuple[float, str] | None:
    """The long-run growth limit for a currency; None when no currency is known (the illustrative 4% then applies)."""
    if not currency:
        return None
    lim = growth_limits()
    return lim.get(str(currency).strip().upper()) or lim["*"]


def run(method_id: str, mode: str, raw_params: dict, rows: list, currency: str | None = None) -> CalcResult:
    calc = CALCULATORS[method_id]
    params = to_model_params(calc.specs(mode), raw_params)
    limit = growth_limit(currency)
    if limit:
        params[models.GROWTH_LIMIT_KEY] = limit
    return calc.fn(params, rows or [], mode)


def run_model(method_id: str, mode: str, params: dict, rows: list) -> CalcResult:
    return CALCULATORS[method_id].fn(params, rows or [], mode)


def _axis_values(params: dict, key: str, kind: str) -> list[float]:
    if kind == "scale":
        return [0.8, 0.9, 1.0, 1.1, 1.2]
    base = params.get(key)
    if base is None:
        return []
    if kind == "pct":
        return [base + d for d in (-0.01, -0.005, 0.0, 0.005, 0.01)]
    return [base * f for f in (0.8, 0.9, 1.0, 1.1, 1.2)]


def sensitivity_2d(method_id: str, mode: str, raw_params: dict, rows: list) -> dict | None:
    calc = CALCULATORS[method_id]
    axes = calc.sens_axes(mode)
    if not axes:
        return None
    params = to_model_params(calc.specs(mode), raw_params)
    (kx, tx), (ky, ty) = axes
    xs, ys = _axis_values(params, kx, tx), _axis_values(params, ky, ty)
    if not xs or not ys:
        return None
    grid = []
    for y in ys:
        row = []
        for x in xs:
            p = dict(params)
            p[kx], p[ky] = x, y
            r = calc.fn(p, rows or [], mode)
            row.append(r.value_per_share if r.ok else None)
        grid.append(row)
    return {"x_key": kx, "x_kind": tx, "xs": xs, "y_key": ky, "y_kind": ty, "ys": ys, "grid": grid}


def value_range(sens: dict | None, result: CalcResult) -> tuple[float, float] | None:
    vals = []
    if sens:
        vals = [v for row in sens["grid"] for v in row if v is not None]
    if "range" in result.extra:
        vals += list(result.extra["range"])
    if result.value_per_share is not None:
        vals.append(result.value_per_share)
    return (min(vals), max(vals)) if vals else None


def tornado(method_id: str, mode: str, raw_params: dict, rows: list, shock: float = 0.10) -> list[dict]:
    """Vary each numeric input by +/- shock (relative) and record the change in value per share."""
    calc = CALCULATORS[method_id]
    params = to_model_params(calc.specs(mode), raw_params)
    base = calc.fn(params, rows or [], mode)
    if not base.ok:
        return []
    out = []
    keys = [s for s in calc.specs(mode) if params.get(s.key) not in (None, 0) and s.unit not in ("count", "shares")]
    scale_axes = [a for a in (calc.sens_axes(mode) or ()) if a[1] == "scale"]
    items = [(s.key, s.label) for s in keys] + [(k, "Table values (scaled together)") for k, _ in scale_axes]
    for key, label in items:
        vals = []
        for f in (1 - shock, 1 + shock):
            p = dict(params)
            p[key] = (p.get(key) if p.get(key) is not None else 1.0) * f
            r = calc.fn(p, rows or [], mode)
            vals.append(r.value_per_share if r.ok else None)
        if None in vals:
            continue
        if abs(vals[1] - vals[0]) > 1e-12:
            out.append({"input": label, "low": min(vals), "high": max(vals), "swing": abs(vals[1] - vals[0])})
    out.sort(key=lambda d: -d["swing"])
    return out


def solve_for(method_id: str, mode: str, raw_params: dict, rows: list, key: str, target: float,
              lo: float, hi: float, iters: int = 80) -> float | None:
    """Bisection: find the value of `key` (model units) that makes value per share equal `target`."""
    calc = CALCULATORS[method_id]
    params = to_model_params(calc.specs(mode), raw_params)

    def f(x):
        p = dict(params)
        p[key] = x
        r = calc.fn(p, rows or [], mode)
        return None if not r.ok else r.value_per_share - target

    # scan for a bracket inside [lo, hi]
    grid = [lo + (hi - lo) * i / 60 for i in range(61)]
    vals = [(x, f(x)) for x in grid]
    vals = [(x, v) for x, v in vals if v is not None]
    for (x1, v1), (x2, v2) in zip(vals, vals[1:]):
        if v1 == 0:
            return x1
        if v1 * v2 < 0:
            a, b, fa = x1, x2, v1
            for _ in range(iters):
                m = (a + b) / 2
                fm = f(m)
                if fm is None:
                    return None
                if fa * fm <= 0:
                    b = m
                else:
                    a, fa = m, fm
            return (a + b) / 2
    return None


# ---------------- helpers for discount rates (CFA, supplementary to R17) ----------------
def capm(rf: float, beta: float, erp: float) -> float:
    return rf + beta * erp


def wacc(we: float, re: float, wd: float, rd: float, tax: float) -> float:
    return we * re + wd * rd * (1 - tax)
