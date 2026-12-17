"""Valuation calculators (pure functions).

Every calculator takes (params, rows, mode) where params are already in model units
(percentages as decimals) and returns a CalcResult. Formulas follow the CFA Level II
equity readings (tagged CFA); Reading 17 itself only names the models.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

TV_SHARE_WARNING = 0.85      # illustrative threshold (S)
LONG_RUN_GROWTH_CAP = 0.04   # illustrative threshold (S); used only when no currency limit is given
GROWTH_LIMIT_KEY = "_growth_limit"   # params key set by registry.run: (limit as a fraction, basis text)


@dataclass
class CalcResult:
    ok: bool
    value_per_share: float | None = None
    equity_value: float | None = None
    lines: list = field(default_factory=list)      # (label, value, unit) calculated values
    formula: str = ""
    warnings: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)


def _missing(params: dict, keys: list[str]) -> list[str]:
    return [k for k in keys if params.get(k) is None]


def _num(v):
    try:
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        f = float(v)
        return None if f != f else f  # NaN -> None
    except (TypeError, ValueError):
        return None


# ---------------- discounting helpers ----------------
def multistage(base: float, g1: float, n: int, g2: float, r: float) -> dict:
    """Grow `base` at g1 for n years, then a Gordon terminal value at g2, discounted at r."""
    flows, cf = [], base
    for _ in range(n):
        cf *= (1 + g1)
        flows.append(cf)
    last = flows[-1] if n > 0 else base
    tv = last * (1 + g2) / (r - g2)
    pv_flows = sum(f / (1 + r) ** (t + 1) for t, f in enumerate(flows))
    pv_tv = tv / (1 + r) ** n
    return {"flows": flows, "tv": tv, "pv_flows": pv_flows, "pv_tv": pv_tv, "value": pv_flows + pv_tv}


def explicit(cfs: list[float], g2: float, r: float) -> dict:
    n = len(cfs)
    tv = cfs[-1] * (1 + g2) / (r - g2)
    pv_flows = sum(f / (1 + r) ** (t + 1) for t, f in enumerate(cfs))
    pv_tv = tv / (1 + r) ** n
    return {"flows": cfs, "tv": tv, "pv_flows": pv_flows, "pv_tv": pv_tv, "value": pv_flows + pv_tv}


def _rate_checks(res: CalcResult, r: float, g: float, r_name: str, n: int, out: dict | None,
                 p: dict | None = None) -> bool:
    if r <= g:
        res.errors.append(f"The {r_name} ({r:.2%}) must exceed the long-term growth rate ({g:.2%}); otherwise the terminal value is infinite or negative.")
        return False
    limit = (p or {}).get(GROWTH_LIMIT_KEY)
    if limit:
        cap, basis = limit
        if g > cap:
            res.warnings.append(f"Long-term growth of {g:.2%} is above the long-run limit for this currency ({cap:.1%}: "
                                f"{basis}). Long-run growth should not exceed the risk-free rate in the same currency: "
                                "no company can outgrow the economy forever.")
    elif g > LONG_RUN_GROWTH_CAP:
        res.warnings.append(f"Long-term growth of {g:.2%} is above a typical long-run nominal growth range (illustrative cap {LONG_RUN_GROWTH_CAP:.0%}). No company can outgrow the economy forever.")
    if out and n > 0 and out["value"] > 0 and out["pv_tv"] / out["value"] > TV_SHARE_WARNING:
        res.warnings.append(f"The terminal value is {out['pv_tv'] / out['value']:.0%} of the total: the estimate rests mostly on the long-term assumptions.")
    return True


def _explicit_flows(rows: list[dict], col: str) -> list[float]:
    vals = [_num(r.get(col)) for r in rows]
    return [v for v in vals if v is not None]


# ---------------- DDM ----------------
def ddm(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    if mode == "gordon":
        res = CalcResult(False, formula="V0 = D0 x (1 + g) / (r - g)   [Gordon growth model, CFA]")
        res.missing = _missing(p, ["d0", "g", "r"])
        if res.missing:
            return res
        n, g1, g2 = 0, 0.0, p["g"]
    else:
        res = CalcResult(False, formula="V0 = sum[D_t / (1+r)^t, t=1..n] + [D_n x (1+g_L) / (r - g_L)] / (1+r)^n   [multi-stage DDM, CFA]")
        res.missing = _missing(p, ["d0", "g1", "n", "g2", "r"])
        if res.missing:
            return res
        n, g1, g2 = int(p["n"]), p["g1"], p["g2"]
    if p["d0"] <= 0:
        res.errors.append("The current dividend must be positive for a DDM.")
        return res
    if not _rate_checks(res, p["r"], g2, "required return on equity", n, None, p):
        return res
    out = multistage(p["d0"], g1, n, g2, p["r"])
    if n > 0 and out["value"] > 0 and out["pv_tv"] / out["value"] > TV_SHARE_WARNING:
        res.warnings.append(f"The terminal value is {out['pv_tv'] / out['value']:.0%} of the total.")
    res.ok, res.value_per_share = True, out["value"]
    d1 = (out["flows"][0] if n > 0 else p["d0"] * (1 + g2))
    res.lines = [("Next year's dividend D1", d1, "money")]
    if n > 0:
        res.lines += [("PV of explicit dividends", out["pv_flows"], "money"),
                      ("Terminal value at year n", out["tv"], "money"),
                      ("PV of terminal value", out["pv_tv"], "money")]
    res.lines.append(("Value per share", out["value"], "money"))
    res.extra = {"schedule": out["flows"]}
    return res


# ---------------- FCFE ----------------
def fcfe(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    res = CalcResult(False, formula=("FCFE = NI + non-cash charges - FCInv - WCInv + net borrowing;  "
                                     "Equity = PV(FCFE) discounted at r;  per share = Equity / shares   [CFA]"))
    common = ["g2", "r", "shares"]
    if mode == "explicit":
        flows = _explicit_flows(rows, "FCFE")
        res.missing = _missing(p, common) + ([] if flows else ["explicit FCFE forecasts (table)"])
        if res.missing:
            return res
        if flows[-1] <= 0:
            res.errors.append("The final explicit FCFE must be positive to compute a terminal value.")
            return res
        if not _rate_checks(res, p["r"], p["g2"], "required return on equity", len(flows), None, p):
            return res
        out = explicit(flows, p["g2"], p["r"])
        base = None
    else:
        need = ["g1", "n"] + common
        if mode == "components":
            need = ["ni", "ncc", "fcinv", "wcinv", "net_borrowing"] + need
        else:
            need = ["fcfe0"] + need
        res.missing = _missing(p, need)
        if res.missing:
            return res
        base = p["fcfe0"] if mode == "direct" else p["ni"] + p["ncc"] - p["fcinv"] - p["wcinv"] + p["net_borrowing"]
        if base <= 0:
            res.errors.append(f"Base-year FCFE is {base:,.2f} (not positive). Growing a negative number gives a meaningless value: switch to 'Explicit yearly forecasts' or use FCFF.")
            return res
        if not _rate_checks(res, p["r"], p["g2"], "required return on equity", int(p["n"]), None, p):
            return res
        out = multistage(base, p["g1"], int(p["n"]), p["g2"], p["r"])
    if p["shares"] <= 0:
        res.errors.append("Shares outstanding must be positive.")
        return res
    if out["value"] > 0 and len(out["flows"]) > 0 and out["pv_tv"] / out["value"] > TV_SHARE_WARNING:
        res.warnings.append(f"The terminal value is {out['pv_tv'] / out['value']:.0%} of equity value.")
    res.ok, res.equity_value = True, out["value"]
    res.value_per_share = out["value"] / p["shares"]
    if base is not None:
        res.lines.append(("Base-year FCFE (FCFE0)", base, "money"))
    res.lines += [("PV of explicit FCFE", out["pv_flows"], "money"), ("PV of terminal value", out["pv_tv"], "money"),
                  ("Equity value", out["value"], "money"), ("Value per share", res.value_per_share, "money")]
    res.extra = {"schedule": out["flows"]}
    return res


# ---------------- FCFF ----------------
def fcff(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    res = CalcResult(False, formula=("FCFF = EBIT x (1 - tax) + depreciation - FCInv - WCInv;  Firm value = PV(FCFF) at WACC;  "
                                     "Equity = Firm value - debt + non-operating cash;  per share = Equity / shares   [CFA]"))
    common = ["g2", "wacc", "debt", "shares"]
    if mode == "explicit":
        flows = _explicit_flows(rows, "FCFF")
        res.missing = _missing(p, common) + ([] if flows else ["explicit FCFF forecasts (table)"])
        if res.missing:
            return res
        if flows[-1] <= 0:
            res.errors.append("The final explicit FCFF must be positive to compute a terminal value.")
            return res
        if not _rate_checks(res, p["wacc"], p["g2"], "WACC", len(flows), None, p):
            return res
        out, base = explicit(flows, p["g2"], p["wacc"]), None
    else:
        need = ["g1", "n"] + common
        need = (["ebit", "tax_rate", "dep", "fcinv", "wcinv"] if mode == "components" else ["fcff0"]) + need
        res.missing = _missing(p, need)
        if res.missing:
            return res
        base = p["fcff0"] if mode == "direct" else p["ebit"] * (1 - p["tax_rate"]) + p["dep"] - p["fcinv"] - p["wcinv"]
        if base <= 0:
            res.errors.append(f"Base-year FCFF is {base:,.2f} (not positive). For a growth company with negative cash flow today, use 'Explicit yearly forecasts'.")
            return res
        if not _rate_checks(res, p["wacc"], p["g2"], "WACC", int(p["n"]), None, p):
            return res
        out = multistage(base, p["g1"], int(p["n"]), p["g2"], p["wacc"])
    if p["shares"] <= 0:
        res.errors.append("Shares outstanding must be positive.")
        return res
    cash = p.get("cash") or 0.0
    syn = p.get("synergies") or 0.0
    firm = out["value"]
    equity_standalone = firm - p["debt"] + cash
    equity = equity_standalone + syn
    if out["value"] > 0 and len(out["flows"]) > 0 and out["pv_tv"] / out["value"] > TV_SHARE_WARNING:
        res.warnings.append(f"The terminal value is {out['pv_tv'] / out['value']:.0%} of firm value.")
    if equity <= 0:
        res.warnings.append("Equity value is zero or negative: debt exceeds the value of the operations.")
    res.ok, res.equity_value = True, equity
    res.value_per_share = equity / p["shares"]
    if base is not None:
        res.lines.append(("Base-year FCFF (FCFF0)", base, "money"))
    res.lines += [("PV of explicit FCFF", out["pv_flows"], "money"), ("PV of terminal value", out["pv_tv"], "money"),
                  ("Firm (enterprise) value", firm, "money"), ("Less: debt", -p["debt"], "money"),
                  ("Plus: non-operating cash", cash, "money"),
                  ("Equity value, stand-alone", equity_standalone, "money")]
    if syn:
        res.lines += [("Plus: buyer-specific synergies (PV) - investment value only", syn, "money"),
                      ("Equity value incl. synergies", equity, "money")]
        res.extra["standalone_per_share"] = equity_standalone / p["shares"]
    res.lines.append(("Value per share", res.value_per_share, "money"))
    res.extra["schedule"] = out["flows"]
    return res


# ---------------- Residual income ----------------
def residual_income(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    res = CalcResult(False, formula="V0 = B0 + (ROE - r) x B0 / (r - g)   [single-stage residual income model, CFA]")
    res.missing = _missing(p, ["b0", "roe", "r", "g"])
    if res.missing:
        return res
    if not _rate_checks(res, p["r"], p["g"], "required return on equity", 0, None, p):
        return res
    ri1 = (p["roe"] - p["r"]) * p["b0"]
    pv_ri = ri1 / (p["r"] - p["g"])
    v = p["b0"] + pv_ri
    if p["roe"] < p["r"]:
        res.warnings.append("ROE is below the cost of equity: the model values the share below book value.")
    res.ok, res.value_per_share = True, v
    res.lines = [("Residual income next year per share (ROE - r) x B0", ri1, "money"),
                 ("PV of residual income", pv_ri, "money"), ("Book value per share B0", p["b0"], "money"),
                 ("Value per share", v, "money")]
    return res


# ---------------- Multiples ----------------
MULTIPLE_TYPES = {
    "P/E": ("EPS (per share)", False), "P/B": ("Book value per share", False), "P/S": ("Sales per share", False),
    "EV/EBITDA": ("Company EBITDA (total)", True), "EV/Sales": ("Company sales (total)", True),
}


BENCH_LABEL = {"median": "median", "mean": "arithmetic mean", "harmonic": "harmonic mean"}


def multiples(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    metric_label, is_ev = MULTIPLE_TYPES.get(mode, ("Metric", False))
    bench_name = p.get("_benchmark") or "median"
    prem = _num(p.get("_premium")) or 0.0
    res = CalcResult(False, formula=(f"Value = benchmark ({BENCH_LABEL.get(bench_name, bench_name)}) peer multiple" +
                                     (" x (1 + your premium or discount)" if prem else "") + " x company metric" +
                                     ("; Equity = EV - net debt; per share = Equity / shares" if is_ev else "") +
                                     "   [method of comparables, R17 p6; mechanics CFA]"))
    peers = [v for v in (_num(r.get("Multiple")) for r in rows) if v is not None]
    need = ["metric"] + (["net_debt", "shares"] if is_ev else [])
    res.missing = _missing(p, need) + ([] if len(peers) >= 2 else ["at least 2 peer multiples (table)"])
    if res.missing:
        return res
    if is_ev and p.get("_bank"):
        res.errors.append("An enterprise-value multiple is not meaningful for a bank or insurer: its debt is its raw "
                          "material (F3). Choose P/B or P/E.")
        return res
    if p["metric"] <= 0:
        res.errors.append(f"The company's {metric_label} is not positive, so this multiple is not meaningful. Choose a sales-based multiple.")
        return res
    if any(v <= 0 for v in peers):
        res.warnings.append("Some peer multiples are zero or negative and were excluded.")
        peers = [v for v in peers if v > 0]
    scale = p.get("_mult_scale", 1.0)
    stat = {"median": statistics.median, "mean": statistics.fmean, "harmonic": statistics.harmonic_mean}.get(
        bench_name, statistics.median)
    bench_raw = stat(peers) * scale
    f = 1 + prem / 100.0
    bench = bench_raw * f
    q = statistics.quantiles(peers, n=4) if len(peers) >= 3 else [min(peers), statistics.median(peers), max(peers)]
    low_m, high_m = q[0] * scale * f, q[2] * scale * f

    def to_ps(m):
        v = m * p["metric"]
        return (v - p["net_debt"]) / p["shares"] if is_ev else v

    if is_ev and p["shares"] <= 0:
        res.errors.append("Shares outstanding must be positive.")
        return res
    vps = to_ps(bench)
    res.ok, res.value_per_share = True, vps
    if is_ev:
        res.equity_value = bench * p["metric"] - p["net_debt"]
    res.lines = [("Number of peers", len(peers), "number"),
                 (f"Benchmark multiple ({BENCH_LABEL.get(bench_name, bench_name)})", bench_raw, "multiple"),
                 ("Peer multiple, 25th percentile" + (" (after your premium)" if prem else ""), low_m, "multiple"),
                 ("Peer multiple, 75th percentile" + (" (after your premium)" if prem else ""), high_m, "multiple")]
    if prem:
        res.lines += [("Your premium (+) or discount (-), %", prem, "number"), ("Multiple applied", bench, "multiple")]
    if is_ev:
        res.lines += [("Implied enterprise value", bench * p["metric"], "money"), ("Less: net debt", -p["net_debt"], "money")]
    res.lines.append(("Value per share (relative value)", vps, "money"))
    res.extra = {"range": (to_ps(low_m), to_ps(high_m))}
    res.warnings.append("Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6).")
    return res


# ---------------- Asset-based ----------------
def asset_based(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    res = CalcResult(False, formula="Equity = sum(market value of assets owned or controlled) - liabilities;  per share = Equity / shares   [R17 p6]")
    assets = [(r.get("Asset") or "asset", _num(r.get("Market value"))) for r in rows if (r.get("Asset") or _num(r.get("Market value")) is not None)]
    missing_rows = [a for a, v in assets if v is None]
    res.missing = _missing(p, ["liabilities", "shares"]) + ([] if assets else ["asset market values (table)"]) + \
        [f"market value of '{a}'" for a in missing_rows]
    if res.missing:
        return res
    scale = p.get("_mv_scale", 1.0)
    total = sum(v for _, v in assets) * scale
    equity = total - p["liabilities"]
    if p["shares"] <= 0:
        res.errors.append("Shares outstanding must be positive.")
        return res
    res.ok, res.equity_value, res.value_per_share = True, equity, equity / p["shares"]
    res.lines = [("Total market value of assets", total, "money"), ("Less: liabilities", -p["liabilities"], "money"),
                 ("Equity value", equity, "money"), ("Value per share", res.value_per_share, "money")]
    if equity < 0:
        res.warnings.append("Liabilities exceed the market value of the assets.")
    return res


# ---------------- Liquidation ----------------
FORCED_PREMISES = ("liquidation", "uncertain")
PREMISE_NOTE = {
    "liquidation": "Headline = forced-sale value, because the premise chosen in Module 3 is liquidation (a quick sale). "
                   "The orderly figure is shown as the alternative (R17 p2).",
    "uncertain": "Headline = forced-sale value, used as the downside because the going-concern assumption is uncertain. "
                 "The orderly figure is shown as the alternative (R17 p2).",
    "orderly_liquidation": "Headline = orderly liquidation value, because the premise chosen in Module 3 is orderly "
                           "liquidation (assets sold over time for better prices, R17 p2).",
    None: "Headline = orderly liquidation value (computed as a floor; the premise in Module 3 is not liquidation). "
          "The forced-sale figure is shown as the alternative.",
}
PREMISE_NOTE["going_concern"] = PREMISE_NOTE[None]
def liquidation(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    res = CalcResult(False, formula=("Liquidation value = sum(book value x recovery rate) - liquidation costs - liabilities "
                                     "(net of liabilities, R17 p2). Forced vs orderly recovery rates; per share = value / shares"))
    items = []
    for r in rows:
        bv = _num(r.get("Book value"))
        if not r.get("Asset") and bv is None:
            continue
        items.append((r.get("Asset") or "asset", bv, _num(r.get("Forced recovery %")), _num(r.get("Orderly recovery %"))))
    res.missing = _missing(p, ["liabilities", "shares"]) + ([] if items else ["assets with book values and recovery rates (table)"])
    for a, bv, fr, orr in items:
        if bv is None or fr is None or orr is None:
            res.missing.append(f"book value / recovery rates of '{a}'")
    if res.missing:
        return res
    scale = p.get("_rec_scale", 1.0)
    costs = p.get("liq_costs") or 0.0
    forced = sum(bv * min(1.0, fr / 100 * scale) for _, bv, fr, _ in items)
    orderly = sum(bv * min(1.0, orr / 100 * scale) for _, bv, _, orr in items)
    eq_forced = forced - costs - p["liabilities"]
    eq_orderly = orderly - costs - p["liabilities"]
    if any(orr < fr for _, _, fr, orr in items):
        res.warnings.append("Some orderly recovery rates are below forced rates; orderly liquidation should fetch better prices (R17 p2).")
    if p["shares"] <= 0:
        res.errors.append("Shares outstanding must be positive.")
        return res
    ps = lambda e: max(0.0, e) / p["shares"]
    # Headline follows the premise of value chosen in Module 3 (R17 p2; audit finding F1):
    # liquidation (quick sale) or uncertain (downside anchor) -> forced; orderly liquidation or going concern -> orderly.
    premise = p.get("_premise")
    use_forced = premise in FORCED_PREMISES
    head = eq_forced if use_forced else eq_orderly
    res.ok, res.equity_value, res.value_per_share = True, head, ps(head)
    res.lines = [("Forced-sale proceeds", forced, "money"), ("Orderly-sale proceeds", orderly, "money"),
                 ("Less: liquidation costs", -costs, "money"), ("Less: liabilities", -p["liabilities"], "money"),
                 ("Liquidation value to equity (forced)", eq_forced, "money"),
                 ("Orderly liquidation value to equity", eq_orderly, "money"),
                 ("Per share, forced" + (" (headline)" if use_forced else ""), ps(eq_forced), "money"),
                 ("Per share, orderly" + ("" if use_forced else " (headline)"), ps(eq_orderly), "money")]
    res.extra = {"range": (ps(eq_forced), ps(eq_orderly)), "headline": "forced" if use_forced else "orderly"}
    res.warnings.append(PREMISE_NOTE.get(premise, PREMISE_NOTE[None]))
    if eq_forced < 0:
        res.warnings.append("In a forced liquidation, shareholders would receive nothing (equity floored at zero per share).")
    return res


# ---------------- Sum-of-the-parts ----------------
def sotp(params: dict, rows: list, mode: str) -> CalcResult:
    p = params
    res = CalcResult(False, formula=("Segment value = metric x multiple (or a direct value);  SOTP equity = sum(segment values) "
                                     "- capitalised corporate costs - net debt;  per share = equity / shares   [R17 p6]"))
    segs = []
    for r in rows:
        name = r.get("Segment")
        m, mult, direct = _num(r.get("Metric")), _num(r.get("Multiple")), _num(r.get("Direct value"))
        if not name and m is None and direct is None:
            continue
        segs.append((name or "segment", m, mult, direct))
    res.missing = _missing(p, ["net_debt", "shares"]) + ([] if len(segs) >= 2 else ["at least 2 segments (table)"])
    for name, m, mult, direct in segs:
        if direct is None and (m is None or mult is None):
            res.missing.append(f"value inputs for segment '{name}' (metric and multiple, or a direct value)")
    if res.missing:
        return res
    scale = p.get("_mult_scale", 1.0)
    values = [(n, direct if direct is not None else m * mult * scale) for n, m, mult, direct in segs]
    total = sum(v for _, v in values)
    corp = p.get("corporate_costs") or 0.0
    equity = total - corp - p["net_debt"]
    if p["shares"] <= 0:
        res.errors.append("Shares outstanding must be positive.")
        return res
    res.ok, res.equity_value, res.value_per_share = True, equity, equity / p["shares"]
    res.lines = [(f"Segment: {n}", v, "money") for n, v in values]
    res.lines += [("Sum of the parts (enterprise)", total, "money"), ("Less: capitalised corporate costs", -corp, "money"),
                  ("Less: net debt", -p["net_debt"], "money"), ("SOTP equity value", equity, "money"),
                  ("Value per share", res.value_per_share, "money")]
    res.extra = {"segments": values}
    return res
