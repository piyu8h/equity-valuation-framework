"""Real-data audit, step 2: run four real companies through the app's own engine, ratios and calculators.

Reads ONLY the frozen snapshot written by tools/real_data_fetch.py, so the results are the same on every run.
Writes audit/real_data_audit_results.md (the numbers); docs/16_real_data_audit.md holds the conclusions.

Nothing here is investment advice. The "starting inputs" are the audit's sourced, mechanical choices, made to test the
framework; they are not anyone's judgement about these companies.

Run:  python tools/real_data_audit.py
"""
from __future__ import annotations

import json
import statistics
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evf.calcs import registry as R                       # noqa: E402
from evf.config_loader import load_pack                   # noqa: E402
from evf.engine.engine import VERDICT_LABELS, evaluate    # noqa: E402
from evf.calcs.models import LONG_RUN_GROWTH_CAP           # noqa: E402
from evf.fundamentals.ratios import analyse_history, load_settings  # noqa: E402

SNAP = ROOT / "audit" / "real_data_snapshot.json"
OUT = ROOT / "audit" / "real_data_audit_results.md"
ST = load_settings()

# Yahoo row -> page 11 line (sign: +1 as reported, -1 when Yahoo reports an outflow as negative)
LINE_MAP = {
    "Revenue": ("Operating Revenue", 1), "Gross profit": ("Gross Profit", 1), "EBIT": ("Operating Income", 1),
    "Depreciation & amortisation": ("Reconciled Depreciation", 1), "Interest expense": ("Interest Expense", 1),
    "Pre-tax income": ("Pretax Income", 1), "Income tax expense": ("Tax Provision", 1),
    "Net income": ("Net Income Common Stockholders", 1), "Operating cash flow": ("Operating Cash Flow", 1),
    "Capital expenditure": ("Capital Expenditure", -1), "Dividends paid": ("Cash Dividends Paid", -1),
    "Total assets": ("Total Assets", 1), "Current assets": ("Current Assets", 1),
    "Cash": ("Cash Cash Equivalents And Short Term Investments", 1), "Trade receivables": ("Accounts Receivable", 1),
    "Inventory": ("Inventory", 1), "Current liabilities": ("Current Liabilities", 1),
    "Trade payables": ("Accounts Payable", 1), "Total debt": ("Total Debt", 1),
    "Book value of equity": ("Common Stock Equity", 1), "Shares outstanding": ("Ordinary Shares Number", 1),
}
CASH_FALLBACK = "Cash And Cash Equivalents"
HEADLINE = ["revenue_growth", "ebit_margin", "net_margin", "roe", "ocf_to_net_income", "capex_to_da", "payout_ratio",
            "sustainable_growth", "net_debt_to_ebitda", "current_ratio", "dso", "dio"]

# Evidence-based answers to the Module 1-5 questions the engine uses (audit's answers, stated in the report)
FACTS = {
    "ITC.NS": dict(industry="Consumer staples (cigarettes, FMCG, agri, paperboard)", country="India",
                   growth_stage="mature", profitability="profitable", earnings_stability="stable",
                   dividends="growing", dividend_link="yes", fcf_sign="positive", leverage="low",
                   leverage_change="no", intangibles="moderate", asset_type="asset_heavy", segments_count="4+",
                   data_comps="good", data_forecast="medium"),
    "INFY.NS": dict(industry="IT services", country="India", growth_stage="mature", profitability="profitable",
                    earnings_stability="stable", dividends="growing", dividend_link="no", fcf_sign="positive",
                    leverage="low", leverage_change="no", intangibles="significant", asset_type="asset_light",
                    segments_count="1", data_comps="good", data_forecast="medium"),
    "HDFCBANK.NS": dict(industry="Banking", country="India", growth_stage="mature", profitability="profitable",
                        earnings_stability="stable", dividends="growing", dividend_link="no", fcf_sign="mixed",
                        leverage="high", leverage_change="yes", intangibles="minor",
                        asset_type="financial_institution", segments_count="1", data_comps="good",
                        data_forecast="medium"),
    "MSFT": dict(industry="Software and cloud", country="United States", growth_stage="high_growth",
                 profitability="profitable", earnings_stability="stable", dividends="growing", dividend_link="no",
                 fcf_sign="positive", leverage="low", leverage_change="no", intangibles="significant",
                 asset_type="asset_light", segments_count="3", data_comps="good", data_forecast="medium"),
}
FACT_EVIDENCE = {
    "ITC.NS": "dividends paid every year and DPS rising; debt about 3% of equity; four businesses; Yahoo history 4 years.",
    "INFY.NS": "dividends plus buybacks (FY2023 and FY2026), so dividends are not the whole payout; lease debt only.",
    "HDFCBANK.NS": "a bank; merged with HDFC Ltd in July 2023, so leverage and size changed (total assets +71% in FY2024).",
    "MSFT": "revenue growth 15-18% a year; capex rising fast (3.0x depreciation in the latest year); lease and bond debt small "
            "against market value.",
}
COUNTRY = {"ITC.NS": "India", "INFY.NS": "India", "HDFCBANK.NS": "India", "MSFT": "United States"}
RF_SERIES = {"India": "INDIRLTLT01STM", "United States": "DGS10"}


def pct(x, d=1):
    return "-" if x is None else f"{x * 100:.{d}f}%"


def num(x, d=2):
    return "-" if x is None else f"{x:,.{d}f}"


def latest(obs: dict):
    items = [(k, v) for k, v in obs.items() if v is not None]
    return items[-1] if items else (None, None)


def series(c: dict, row: str) -> dict:
    for part in ("income_stmt", "balance_sheet", "cashflow"):
        if row in c[part]:
            return c[part][row]
    return {}


def years_of(c: dict) -> list[str]:
    """Fiscal years with revenue reported, oldest first."""
    return sorted(k for k, v in series(c, "Operating Revenue").items() if v is not None)


def val(c, row, yr, sign=1, scale=1.0):
    v = series(c, row).get(yr)
    return None if v is None else sign * v * scale


# ---------------- data-quality checks ----------------
def beta(prices: dict, stock: str, index: str, weeks: int) -> dict:
    s, m = prices[stock]["close"], prices[index]["close"]
    dates = sorted(d for d in s if d in m and s[d] and m[d])
    dates = dates[-(weeks + 1):]
    rs = [s[b] / s[a] - 1 for a, b in zip(dates, dates[1:])]
    rm = [m[b] / m[a] - 1 for a, b in zip(dates, dates[1:])]
    n = len(rs)
    mx, my = statistics.fmean(rm), statistics.fmean(rs)
    sxx = sum((x - mx) ** 2 for x in rm)
    b = sum((x - mx) * (y - my) for x, y in zip(rm, rs)) / sxx
    a = my - b * mx
    resid = [y - a - b * x for x, y in zip(rm, rs)]
    se = (sum(e * e for e in resid) / (n - 2) / sxx) ** 0.5
    r2 = 1 - sum(e * e for e in resid) / sum((y - my) ** 2 for y in rs)
    return {"beta": b, "se": se, "r2": r2, "n": n, "from": dates[0], "to": dates[-1], "adjusted": 0.67 * b + 0.33}


def ttm_dps(c: dict, asof: date) -> tuple[float, list]:
    got = [(d, v) for d, v in c["dividends"].items() if asof - timedelta(days=365) < date.fromisoformat(d) <= asof]
    return sum(v for _, v in got), got


def checks(sym: str, c: dict, snap: dict) -> tuple[list, dict]:
    i, out, ctx = c["info"], [], {}
    yrs = years_of(c)
    y0 = yrs[-1]
    px_date = datetime.fromtimestamp(i["regularMarketTime"], tz=timezone.utc).date()
    ctx.update(y0=y0, years=yrs, price=i["currentPrice"], px_date=px_date)
    fx = 1.0
    if i["financialCurrency"] != i["currency"]:
        pair = f"{i['financialCurrency']}/{i['currency']}"
        d, fx = latest(snap["fx"][pair]["close"])
        out.append(("High", "Currency", f"Statements are in {i['financialCurrency']}, the share price in {i['currency']}. "
                    f"Converted at {pair} {fx:.2f} ({d}). The app has no currency conversion: mixing them would be "
                    f"wrong by a factor of {fx:.0f}."))
    ctx["fx"] = fx
    out.append(("Info", "History", f"{len(yrs)} fiscal years with revenue ({yrs[0]} to {y0}); page 11 has 5 columns."
                + (" One column stays empty." if len(yrs) < 5 else "")))
    # shares
    sh_bs = val(c, "Ordinary Shares Number", y0)
    mc_sh = i["marketCap"] / i["currentPrice"] if i.get("marketCap") and i.get("currentPrice") else None
    diffs = {k: v for k, v in {"balance sheet": sh_bs, "market cap / price": mc_sh}.items() if v}
    sh = i["sharesOutstanding"]
    worst = max(abs(v / sh - 1) for v in diffs.values()) if diffs else 0
    out.append(("Medium" if worst > 0.02 else "Info", "Shares",
                f"Shares: Yahoo summary {sh / 1e9:.3f}bn; " + "; ".join(f"{k} {v / 1e9:.3f}bn" for k, v in diffs.items())
                + f" (largest gap {worst:.1%})."))
    ctx["shares"] = sh
    # book value: per-share figure vs balance sheet
    eq = val(c, "Common Stock Equity", y0)
    if i.get("bookValue") and eq:
        bv_total = i["bookValue"] * sh / fx
        gap = bv_total / eq - 1
        out.append(("High" if abs(gap) > 0.15 else "Info", "Book value",
                    f"Yahoo book value per share {i['bookValue']:.2f} x shares = {bv_total / 1e9:,.1f}bn against "
                    f"balance-sheet equity {eq / 1e9:,.1f}bn ({gap:+.1%})."
                    + (" Two Yahoo figures disagree; the annual report must decide." if abs(gap) > 0.15 else "")))
    # net income vs pre-tax minus tax
    for yr in yrs:
        ni, pt, tx = val(c, "Net Income Common Stockholders", yr), val(c, "Pretax Income", yr), val(c, "Tax Provision", yr)
        if None not in (ni, pt, tx) and abs(ni - (pt - tx)) > 0.10 * abs(pt - tx):
            out.append(("High", "One-off items", f"{yr}: net income {ni / 1e9:,.1f}bn but pre-tax income less tax is "
                        f"{(pt - tx) / 1e9:,.1f}bn: about {(ni - (pt - tx)) / 1e9:+,.1f}bn comes from items outside "
                        "continuing operations (for example a demerger or discontinued business). Growth, ROE and payout "
                        "for that year are distorted; the app has no 'normalised earnings' line."))
    # structural break
    ta = [val(c, "Total Assets", y) for y in yrs]
    for (ya, a), (yb, b) in zip(zip(yrs, ta), list(zip(yrs, ta))[1:]):
        if a and b and b / a - 1 > 0.5:
            out.append(("High", "Structural break", f"Total assets rose {b / a - 1:.0%} in {yb}: a merger or "
                        "acquisition. Growth rates across that year compare two different companies; the app cannot "
                        "mark a break."))
    # EBIT definitions
    e1, e2 = val(c, "EBIT", y0), val(c, "Operating Income", y0)
    if e1 and e2 and abs(e1 / e2 - 1) > 0.05:
        out.append(("Medium", "EBIT definition", f"Yahoo 'EBIT' {e1 / 1e9:,.1f}bn vs 'Operating Income' {e2 / 1e9:,.1f}bn "
                    f"({e1 / e2 - 1:+.0%}): Yahoo's EBIT adds non-operating income. The audit uses operating income."))
    # dividends
    dps, got = ttm_dps(c, px_date)
    ctx["dps"] = dps
    alts = {"Yahoo trailing": i.get("trailingAnnualDividendRate"), "Yahoo forward": i.get("dividendRate")}
    spread = [v for v in alts.values() if v]
    if spread and dps and max(abs(v / dps - 1) for v in spread) > 0.10:
        out.append(("High", "Dividend per share", f"D0 = {dps:.2f} from dividends paid in the 12 months to {px_date} "
                    f"({len(got)} payments), but " + ", ".join(f"{k} {v:.2f}" for k, v in alts.items() if v)
                    + ". A DDM value moves one-for-one with D0; the source must be chosen and stated."))
    else:
        out.append(("Info", "Dividend per share", f"D0 = {dps:.2f} (12 months to {px_date}); Yahoo trailing "
                    f"{alts['Yahoo trailing']}, forward {alts['Yahoo forward']}."))
    ni0, div0 = val(c, "Net Income Common Stockholders", y0), val(c, "Cash Dividends Paid", y0, -1)
    bb0 = val(c, "Repurchase Of Capital Stock", y0, -1)
    if ni0 and div0:
        msg = f"Cash dividends {div0 / ni0:.0%} of net income in {y0}; Yahoo payout ratio {pct(i.get('payoutRatio'), 0)}."
        if bb0:
            msg += f" Buybacks add {bb0 / ni0:.0%}: total payout {(div0 + bb0) / ni0:.0%}. A dividend-only model misses them."
        out.append(("Medium" if bb0 else "Info", "Payout", msg))
    # beta
    b5 = beta(snap["prices"], sym, c["index"], 260)
    b2 = beta(snap["prices"], sym, c["index"], 104)
    ctx["beta5"], ctx["beta2"] = b5, b2
    yb = i.get("beta")
    sev = "High" if yb is not None and (yb < 0.3 or abs(yb - b5["beta"]) > 0.3) else "Info"
    out.append((sev, "Beta", f"Yahoo beta {num(yb)}; computed against {c['index']}: 5 years weekly {b5['beta']:.2f} "
                f"(standard error {b5['se']:.2f}, R² {b5['r2']:.2f}), 2 years weekly {b2['beta']:.2f} (SE {b2['se']:.2f}); "
                f"adjusted (0.67β+0.33) {b5['adjusted']:.2f}."
                + (" Yahoo's figure is not usable as a cost-of-equity input." if sev == "High" else "")))
    if c["info"]["industry"] and FACTS[sym]["asset_type"] == "financial_institution":
        out.append(("High", "Bank statements", "No gross profit, EBIT, current assets or current liabilities; 'Total "
                    "Debt' is the bank's borrowing, which is raw material for a bank, not financing. Page 11 ratios "
                    "built for industrial companies (margins, net debt/EBITDA, current ratio, DSO) are meaningless here, "
                    "and the app has no bank ratios (net interest margin, cost-to-income, credit costs, capital ratios)."))
    return out, ctx


# ---------------- page 11 ----------------
def history_rows(c: dict, yrs: list[str]) -> list[dict]:
    cols = list(ST.years)
    use = ([None] * (len(cols) - len(yrs)) + yrs)[-len(cols):]
    rows = []
    for line in ST.lines:
        src, sign = LINE_MAP[line]
        if line == "Cash" and not series(c, src):
            src = CASH_FALLBACK
        cells = {col: (val(c, src, yr, sign, 1e-6) if yr else None) for col, yr in zip(cols, use)}
        rows.append({"Line item": line, **cells, "Provenance": "External source", "Note": f"Yahoo: {src}"})
    return rows


def page11(c: dict, yrs: list[str]) -> tuple[list, int, int]:
    fa = analyse_history(history_rows(c, yrs), ST)
    lines, valued, total = [], 0, 0
    for rid, r in fa.ratios.items():
        cells = r.cells[-len(yrs):]
        total += len(cells)
        valued += sum(1 for x in cells if x.has_value)
        if rid in HEADLINE:
            def f(x):
                if not x.has_value:
                    return x.status
                return pct(x.value) if r.unit == "pct" else f"{x.value:.2f}" if r.unit == "times" else f"{x.value:.0f}"
            lines.append([r.label] + [f(x) for x in r.cells[-len(yrs):]] + [r.trend or ""])
    return lines, valued, total


# ---------------- valuation ----------------
def raw(**kw):
    return {k: {"value": v} for k, v in kw.items()}


def implied(method, mode, base: dict, key: str, target: float, lo: float, hi: float):
    """Value of input `key` (in %) at which the model's value per share equals `target`; None if not in [lo, hi]."""
    def f(x):
        r = R.run(method, mode, {**base, key: {"value": x}}, [])
        return None if not r.ok else r.value_per_share - target
    flo, fhi = f(lo), f(hi)
    if flo is None or fhi is None or flo * fhi > 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        fm = f(mid)
        if fm is None:
            hi = mid
            continue
        if (fm > 0) == (fhi > 0):
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def coe(snap, country, b_adj):
    d = snap["damodaran"]["rows"][country]
    spread, erp = float(d["Adj. Default Spread"].rstrip("%")), float(d["Equity Risk Premium"].rstrip("%"))
    yd, y = latest(snap["fred"][RF_SERIES[country]]["observations"])
    rf = y - spread
    return {"bond": y, "bond_date": yd, "spread": spread, "rf": rf, "erp": erp, "r": rf + b_adj * erp}


def valuations(sym, c, ctx, snap) -> list[str]:
    i, y0, yrs, fx = c["info"], ctx["y0"], ctx["years"], ctx["fx"]
    k = coe(snap, COUNTRY[sym], ctx["beta5"]["adjusted"])
    r, P, sh = k["r"], ctx["price"], ctx["shares"]
    L = [f"- Cost of equity (CAPM, audit's mechanical choice): risk-free {k['rf']:.2f}% = {k['bond']:.2f}% "
         f"government bond ({k['bond_date']}, FRED {RF_SERIES[COUNTRY[sym]]}) less {k['spread']:.2f}% default "
         f"spread; ERP {k['erp']:.2f}% (Damodaran, {snap['damodaran']['last_updated']}); adjusted beta "
         f"{ctx['beta5']['adjusted']:.2f} → **r = {r:.2f}%**. Note the ERP is {snap['damodaran']['last_updated']} and the "
         f"bond yield {k['bond_date']}: different dates."]
    eq0 = val(c, "Common Stock Equity", y0) * fx
    eqm1 = val(c, "Common Stock Equity", yrs[-2]) * fx
    ni0 = val(c, "Net Income Common Stockholders", y0) * fx
    roe = ni0 / ((eq0 + eqm1) / 2) * 100
    b0 = eq0 / sh
    div0 = val(c, "Cash Dividends Paid", y0, -1) * fx
    retention = 1 - div0 / ni0
    L.append(f"- Price {P:,.2f} {i['currency']} ({ctx['px_date']}); book value per share {b0:,.2f}; ROE {y0} "
             f"{roe:.1f}% (on average equity); retention {retention:.0%} → sustainable growth {roe * retention:.1f}%.")
    # DDM
    if ctx["dps"]:
        base = raw(d0=ctx["dps"], r=r)
        g_imp = implied("ddm", "gordon", base, "g", P, -20, r - 0.01)
        lim = R.growth_limit(i["currency"]) or (LONG_RUN_GROWTH_CAP, "")
        g_sus = roe * retention
        g_use = min(g_sus, k["rf"])
        v = R.run("ddm", "gordon", {**base, "g": {"value": g_use}}, [])
        line = (f"- **DDM (Gordon)**, D0 {ctx['dps']:.2f}: price implies perpetual dividend growth **{num(g_imp)}%**"
                + (f" (the app warns: above the {i['currency']} long-run limit of {lim[0]:.1%})"
                   if g_imp and g_imp / 100 > lim[0] else f" (within the {i['currency']} long-run limit of {lim[0]:.1%})"
                   if g_imp else "")
                + ". ")
        if g_sus > k["rf"]:
            line += (f"One year's sustainable growth (ROE × retention) is {g_sus:.1f}%, above the risk-free rate "
                     f"{k['rf']:.2f}%: it cannot be a perpetual rate (plugged in, Gordon gives an absurd value). ")
        line += (f"At g = {g_use:.1f}% the value is {num(v.value_per_share)} ({v.value_per_share / P - 1:+.0%} vs price)."
                 if v.ok else f"At g = {g_use:.1f}%: {v.errors}")
        L.append(line)
    # residual income
    base = raw(b0=b0, roe=roe, r=r)
    g_imp = implied("ri", "single", base, "g", P, -30, r - 0.01)
    v0 = R.run("ri", "single", {**base, "g": {"value": 0}}, [])
    L.append(f"- **Residual income (single stage)**, B0 {b0:,.2f}, ROE {roe:.1f}%: "
             + (f"price implies residual-income growth **{num(g_imp)}%**; " if g_imp is not None else
                "no growth rate below r reconciles the price (ROE is below r, so the model values the bank below "
                "book while the market pays above it); ")
             + f"with no growth the value is {num(v0.value_per_share)} ({v0.value_per_share / P - 1:+.0%}). "
             f"Read the other way, with no growth the price implies a lasting ROE of **{r * P / b0:.1f}%** (r × P/B)."
             if v0.ok else f"- RI: {v0.errors}")
    bvps_y = i.get("bookValue")
    if bvps_y and abs(bvps_y / fx / (eq0 / sh / fx) - 1) > 0.15:
        roe_y = ni0 / (bvps_y * sh) * 100
        L.append(f"  - On Yahoo's per-share book value ({bvps_y:,.2f}) instead, ROE is about {roe_y:.1f}% and the "
                 f"implied lasting ROE {r * P / bvps_y:.1f}%. Which book value is right decides the answer.")
    # FCFF (not for banks)
    if FACTS[sym]["asset_type"] != "financial_institution":
        ebit = val(c, "Operating Income", y0) * fx
        t = val(c, "Tax Provision", y0) / val(c, "Pretax Income", y0)
        dep = val(c, "Reconciled Depreciation", y0) * fx
        capex = val(c, "Capital Expenditure", y0, -1) * fx
        wc = val(c, "Change In Working Capital", y0, -1) * fx
        debt = val(c, "Total Debt", y0) * fx
        cash = val(c, "Cash Cash Equivalents And Short Term Investments", y0) * fx
        mv_e = P * sh
        intexp = val(c, "Interest Expense", y0) * fx
        rd = min(max(intexp / debt * 100, k["rf"]), 15) if debt else k["rf"]
        wacc = (mv_e * r + debt * rd * (1 - t)) / (mv_e + debt)
        fcff0 = ebit * (1 - t) + dep - capex - wc
        common = raw(ebit=ebit, tax_rate=t * 100, dep=dep, fcinv=capex, wcinv=wc, wacc=wacc, debt=debt, cash=cash,
                     shares=sh, g1=0, n=0)
        g_imp = implied("fcff", "components", common, "g2", P, -20, wacc - 0.01)
        L.append(f"- **FCFF**, base year {y0}: EBIT {ebit / 1e9:,.1f}bn, tax {t:.0%}, D&A {dep / 1e9:,.1f}bn, capex "
                 f"{capex / 1e9:,.1f}bn, working capital {wc / 1e9:+,.1f}bn → FCFF {fcff0 / 1e9:,.1f}bn "
                 f"({i['currency']}); WACC {wacc:.2f}%. Price implies perpetual FCFF growth **{num(g_imp)}%** "
                 f"(risk-free {k['rf']:.2f}%).")
        rev = [val(c, "Operating Revenue", y) for y in yrs]
        cx = [val(c, "Capital Expenditure", y, -1) for y in yrs]
        ratios = [a / b for a, b in zip(cx, rev) if a and b]
        if len(ratios) >= 3 and ratios[-1] > 1.3 * statistics.fmean(ratios[:-1]):
            norm = statistics.fmean(ratios[:-1]) * rev[-1] * fx
            alt = {**common, "fcinv": {"value": norm}}
            g2 = implied("fcff", "components", alt, "g2", P, -20, wacc - 0.01)
            L.append(f"  - Capex was {ratios[-1]:.0%} of revenue in {y0} against an average {statistics.fmean(ratios[:-1]):.0%} "
                     f"before. With capex at that average share ({norm / 1e9:,.1f}bn) the implied growth is "
                     f"**{num(g2)}%**. The base year alone decides the answer; the app has no way to normalise it.")
    # multiples (P/E, P/B) for reference
    eps = ni0 / sh
    L.append(f"- Multiples for reference: P/E {P / eps:.1f} (on {y0} net income), P/B {P / b0:.2f}. The app cannot "
             "use them without a peer set (A4).")
    return L


def engine_rows(pack, sym) -> list[str]:
    facts = {**FACTS[sym], "listed": "yes", "purpose": "equity_research", "interest": "minority",
             "value_definition": "intrinsic", "perspective": "minority", "going_concern": "going_concern",
             "data_history": "3+", "data_dividends": "yes", "data_book_reliable": "yes", "data_asset_values": "no",
             "distress_signals": ["none"], "earnings_growth_estimable": "yes"}
    res = evaluate(pack, facts, with_gaps=False)
    order = sorted(res.methods.values(), key=lambda m: -m.total)
    return [f"{m.name}: **{VERDICT_LABELS[m.verdict]}** (score {m.total})" for m in order]


def main():
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    pack = load_pack("reading17")
    md = ["# Real-data audit: results (generated)", "",
          f"Generated by `tools/real_data_audit.py` from `audit/real_data_snapshot.json` (fetched {snap['created_at']}).",
          "Sources: Yahoo Finance via yfinance (unofficial), FRED, Damodaran. Not investment advice: the inputs are "
          "mechanical, sourced choices made to test the framework.", ""]
    tally = {"High": 0, "Medium": 0}
    for sym, c in snap["companies"].items():
        i = c["info"]
        findings, ctx = checks(sym, c, snap)
        md += [f"## {i['longName']} ({sym})", "",
               f"{i['industry']}; price {i['currentPrice']} {i['currency']}; statements in {i['financialCurrency']}.", "",
               "### Data checks", "", "| Severity | Topic | Finding |", "|---|---|---|"]
        for sev, topic, text in findings:
            tally[sev] = tally.get(sev, 0) + 1
            md.append(f"| {sev} | {topic} | {text} |")
        lines, valued, total = page11(c, ctx["years"])
        md += ["", f"### Page 11 ratios ({valued} of {total} cells could be calculated)", "",
               "| Ratio | " + " | ".join(ctx["years"]) + " | Trend |", "|---" * (len(ctx["years"]) + 2) + "|"]
        md += ["| " + " | ".join(r) + " |" for r in lines]
        md += ["", "### Method engine (Module 6)", "", f"Answers used: {FACT_EVIDENCE[sym]}", ""]
        md += [f"- {x}" for x in engine_rows(pack, sym)]
        md += ["", "### Valuation mechanics (Module 7 calculators)", ""] + valuations(sym, c, ctx, snap) + [""]
    md.insert(5, f"**Findings: {tally['High']} high, {tally['Medium']} medium.**\n")
    OUT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"written {OUT.relative_to(ROOT)}: {tally}")


if __name__ == "__main__":
    main()
