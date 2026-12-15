"""Turn fetched data into a DRAFT: dated figures, the ten checks C1-C10 and proposals with their evidence.

Read-only in stage A2a: nothing here changes a case. Checks flag, never correct (protocol P8). Proposals are never
defaults: each shows its evidence and is for the analyst to accept, change or reject (bringing them in is A2b).
Design: docs/18_a2_live_data_design.md. The rules come from the real-data audit (docs/16).
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from evf.data.settings import DataSettings, load_settings
from evf.fundamentals.ratios import load_settings as load_fa_settings

FLAG, PASS, NOT_CHECKED = "flag", "pass", "not_checked"


@dataclass
class Check:
    id: str
    title: str
    status: str                  # flag | pass | not_checked
    finding: str
    why: str = ""
    then: str = ""               # what the analyst can decide
    data: dict = field(default_factory=dict)   # structured detail for the decision (years, items)


@dataclass
class Draft:
    symbol: str
    fetched_at: str
    sources: list
    ok: bool                     # False when even the quote could not be fetched
    company: list = field(default_factory=list)        # (label, value, source)
    years: list = field(default_factory=list)          # fiscal year ends used, oldest first
    history_rows: list = field(default_factory=list)   # page 11 format, millions of the statement currency
    units: str = ""
    checks: list = field(default_factory=list)
    beta: dict | None = None
    beta_note: str = ""
    cost_of_equity: dict | None = None
    cost_note: str = ""
    d0: dict | None = None
    growth: list = field(default_factory=list)
    payout: dict | None = None
    notes: list = field(default_factory=list)

    @property
    def flags(self) -> list:
        return [c for c in self.checks if c.status == FLAG]


# ---------------- helpers ----------------
def _series(raw: dict, row: str) -> dict:
    for part in ("income_stmt", "balance_sheet", "cashflow"):
        s = (raw.get("statements") or {}).get(part) or {}
        if row in s:
            return s[row]
    return {}


def _val(raw, row, yr, sign=1):
    v = _series(raw, row).get(yr)
    return None if v is None else sign * v


def _line(raw, st: DataSettings, line: str, yr: str):
    """(value, yahoo row used) for a page 11 line, trying the rows in order of preference."""
    for row, sign in st.lines[line]:
        v = _val(raw, row, yr, sign)
        if v is not None:
            return v, row
    return None, None


def _years(raw, st) -> list[str]:
    s = {}
    for row, _ in st.lines["Revenue"] + st.lines["Total assets"]:
        s = {k: v for k, v in _series(raw, row).items() if v is not None}
        if s:
            break
    return sorted(s)


def _d(text: str | None) -> date | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _pct(x, d=1):
    return "-" if x is None else f"{x * 100:.{d}f}%"


def _m(x):
    return "-" if x is None else f"{x / 1e6:,.0f}m"


def beta(stock: dict, index: dict, weeks: int) -> dict | None:
    dates = sorted(d for d in stock if d in index and stock[d] and index[d])[-(weeks + 1):]
    if len(dates) < 30:
        return None
    rs = [stock[b] / stock[a] - 1 for a, b in zip(dates, dates[1:])]
    rm = [index[b] / index[a] - 1 for a, b in zip(dates, dates[1:])]
    n, mx, my = len(rs), statistics.fmean(rm), statistics.fmean(rs)
    sxx = sum((x - mx) ** 2 for x in rm)
    syy = sum((y - my) ** 2 for y in rs)
    if sxx == 0 or syy == 0:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(rm, rs)) / sxx
    a = my - b * mx
    sse = sum((y - a - b * x) ** 2 for x, y in zip(rm, rs))
    return {"beta": b, "se": (sse / (n - 2) / sxx) ** 0.5, "r2": 1 - sse / syy, "n": n, "from": dates[0], "to": dates[-1]}


def payments_between(divs: dict, start: date, end: date) -> list:
    return [(d, v) for d, v in sorted(divs.items()) if v and start < date.fromisoformat(d) <= end]


def cagr(first, last, years):
    if first is None or last is None or first <= 0 or last <= 0 or years <= 0:
        return None
    return (last / first) ** (1 / years) - 1


# ---------------- the draft ----------------
def build_draft(raw: dict, st: DataSettings | None = None) -> Draft:
    st = st or load_settings()
    fa = load_fa_settings()
    srcs = [{"Source": k, **v} for k, v in raw["sources"].items()]
    meta = raw.get("meta") or {}
    dr = Draft(symbol=raw["symbol"], fetched_at=raw["fetched_at"], sources=srcs, ok=bool(meta))
    if not dr.ok:
        return dr
    lim = st.checks
    px_cur, fin_cur = meta.get("currency"), raw.get("statement_currency")
    fx = raw.get("fx")
    to_px = fx["rate"] if fx else (1.0 if fin_cur in (None, px_cur) else None)   # statement -> price currency
    px_date = _d(meta.get("price_time")) or _d(raw["fetched_at"])
    yrs_all = _years(raw, st)
    yrs = yrs_all[-len(fa.years):]
    dr.years = yrs
    y0 = yrs[-1] if yrs else None
    sh_bs = _line(raw, st, "Shares outstanding", y0)[0] if y0 else None
    shares = raw.get("shares") or sh_bs
    yahoo = "Yahoo (unofficial)"
    dr.company = [("Name", meta.get("name") or "-", yahoo), ("Exchange", meta.get("exchange") or "-", yahoo),
                  ("Share price", f"{meta['price']:,.2f} {px_cur} ({meta.get('price_time', '')[:16].replace('T', ' ')})"
                   if meta.get("price") else "-", yahoo),
                  ("Statements reported in", fin_cur or "not stated", yahoo),
                  ("Shares outstanding", f"{shares / 1e6:,.1f}m" if shares else "-",
                   yahoo + (" (balance sheet)" if not raw.get("shares") and sh_bs else "")),
                  ("Market value", f"{meta['price'] * shares / 1e6:,.0f}m {px_cur}" if meta.get("price") and shares else "-",
                   "Calculated: price x shares"),
                  ("Country for the risk premium", raw.get("country") or "not determined",
                   "Assumed from the exchange and currency")]

    # ---- page 11 history (millions of the statement currency, as reported)
    cols = list(fa.years)
    use = ([None] * (len(cols) - len(yrs)) + yrs)[-len(cols):]
    for line in fa.lines:
        cells, used = {}, set()
        for col, yr in zip(cols, use):
            v, row = _line(raw, st, line, yr) if yr else (None, None)
            cells[col] = None if v is None else v / 1e6
            if row:
                used.add(row)
        dr.history_rows.append({"Line item": line, **cells, "Provenance": "External source",
                                "Note": f"Yahoo (unofficial): {', '.join(sorted(used)) or 'not reported'}; "
                                        f"fetched {raw['fetched_at'][:16].replace('T', ' ')} UTC"})
    dr.units = f"millions of {fin_cur or 'the statement currency (not stated)'}"
    if y0:
        e1, e2 = _val(raw, st.yahoo_ebit_row, y0), _line(raw, st, "EBIT", y0)[0]
        if e1 and e2 and abs(e1 / e2 - 1) > lim["ebit_gap"]:
            dr.notes.append(f"EBIT line = operating income ({_m(e2)}), not Yahoo's 'EBIT' ({_m(e1)}, {e1 / e2 - 1:+.0%}), "
                            "which adds non-operating income (audit finding 5).")

    # ---- C1 currency
    if fin_cur and px_cur and fin_cur != px_cur:
        dr.checks.append(Check("C1", "Currency", FLAG,
                               f"Statements are in {fin_cur}, the share price in {px_cur}. " +
                               (f"Fetched rate {fx['pair']} {fx['rate']:,.4f} ({fx['date']})." if fx else
                                "The exchange rate could not be fetched."),
                               "Mixing them is wrong by the size of the exchange rate (Infosys: about 92 times).",
                               "Convert at the fetched rate (rate and date recorded), or keep them separate."))
    elif not fin_cur:
        dr.checks.append(Check("C1", "Currency", NOT_CHECKED, "Yahoo did not state the statement currency.",
                               "Check it in the annual report before using per-share figures."))
    else:
        dr.checks.append(Check("C1", "Currency", PASS, f"Statements and share price are both in {px_cur}."))

    # ---- C2 beta (the app's own; Yahoo's figure is refused to an honest client)
    stock, index = raw["prices"].get("stock") or {}, raw["prices"].get("index") or {}
    idx = raw["prices"].get("index_symbol")
    b5 = beta(stock, index, st.beta["weeks"]) if index else None
    b2 = beta(stock, index, st.beta["short_weeks"]) if index else None
    if b5:
        w = st.beta["blume_weight"]
        dr.beta = {**b5, "index": st.beta["index_names"].get(idx, idx), "adjusted": w * b5["beta"] + (1 - w),
                   "short": b2}
        issues = []
        if b5["beta"] < lim["beta_floor"]:
            issues.append(f"the 5-year beta {b5['beta']:.2f} is below {lim['beta_floor']}")
        if b5["r2"] < lim["beta_min_r2"]:
            issues.append(f"the index explains only {b5['r2']:.0%} of the share's weekly moves")
        if b2 and abs(b2["beta"] - b5["beta"]) > lim["beta_standard_errors"] * max(b5["se"], b2["se"]):
            issues.append(f"the 2-year beta ({b2['beta']:.2f}) differs from the 5-year one ({b5['beta']:.2f}) by more "
                          f"than {lim['beta_standard_errors']:.0f} standard errors: beta has changed")
        fact = (f"5-year weekly beta {b5['beta']:.2f} against the {dr.beta['index']} (standard error {b5['se']:.2f}, "
                f"R² {b5['r2']:.2f}, {b5['n']} weeks)" + (f"; 2-year {b2['beta']:.2f}" if b2 else "") + ".")
        dr.checks.append(Check("C2", "Beta", FLAG if issues else PASS, fact + (" But " + "; ".join(issues) + "."
                                                                              if issues else ""),
                               "Beta drives the required return; Yahoo's own figure was unusable for 3 of 4 audit "
                               "companies (ITC -0.10 against 0.62 computed).",
                               "Choose 5-year, 2-year or adjusted beta, with a reason."))
    else:
        dr.beta_note = ("not calculated: " + ("no home market index on file" if not idx else "too few matching weeks"))
        dr.checks.append(Check("C2", "Beta", NOT_CHECKED, "Beta " + dr.beta_note + "."))

    # ---- D0 and C3 dividend
    divs = raw.get("dividends") or {}
    divs_fetched = (raw["sources"].get("Yahoo: dividends") or {}).get("status") == "fetched"
    if px_date and divs_fetched:
        got = payments_between(divs, px_date - timedelta(days=365), px_date)
        dr.d0 = {"total": sum(v for _, v in got), "payments": got, "to": str(px_date), "currency": px_cur}
    fy_end = _d(y0) if y0 else None
    paid = _line(raw, st, "Dividends paid", y0)[0] if y0 else None
    if not divs_fetched:
        dr.checks.append(Check("C3", "Dividend", NOT_CHECKED, "The dividend history could not be fetched, so the "
                               "current dividend is not proposed. Nothing is assumed in its place."))
    elif fy_end and paid and sh_bs and to_px:
        in_fy = sum(v for _, v in payments_between(divs, fy_end - timedelta(days=365), fy_end))
        per_share = paid / sh_bs * to_px
        gap = in_fy / per_share - 1 if per_share else None
        txt = (f"Dividends declared per share in fiscal year to {fy_end}: {in_fy:,.2f} {px_cur}; cash-flow statement "
               f"dividends paid / shares: {per_share:,.2f} {px_cur}" + (f" ({gap:+.0%})." if gap is not None else "."))
        dr.checks.append(Check("C3", "Dividend", FLAG if gap is None or abs(gap) > lim["dividend_gap"] else PASS, txt,
                               "Payment dates and cash-flow timing differ, and special dividends distort a year. A "
                               "DDM value moves one-for-one with D0 (ITC: Yahoo showed 8.00, 14.50 and 16.00).",
                               "Choose D0 from the listed payments, with a reason."))
    elif not divs:
        dr.checks.append(Check("C3", "Dividend", PASS, "No dividends in Yahoo's history."))
    else:
        dr.checks.append(Check("C3", "Dividend", NOT_CHECKED,
                               "Not enough data to compare payments with the cash-flow statement."))

    # ---- C4 book value
    eq_rows = st.raw["equity_rows"]
    eq, tot = (_val(raw, eq_rows["shareholders"], y0), _val(raw, eq_rows["total"], y0)) if y0 else (None, None)
    if eq and tot:
        gap = tot / eq - 1
        dr.checks.append(Check("C4", "Book value", FLAG if abs(gap) > lim["book_value_gap"] else PASS,
                               f"Shareholders' equity {_m(eq)}; total equity including minority interests {_m(tot)} "
                               f"({gap:+.1%}).",
                               "Per-share value needs the shareholders' part only. In the audit, two Yahoo book values "
                               "for HDFC Bank differed by 25%: only the annual report can settle it.",
                               "Choose which equity, and check it in the annual report (A2c)."))
    else:
        dr.checks.append(Check("C4", "Book value", NOT_CHECKED, "Equity figures not reported for the latest year."))

    # ---- C5 one-off years
    oneoff, oneoff_years = [], []
    for yr in yrs:
        ni, pt, tx = (_val(raw, st.raw[k], yr) for k in ("net_income_row", "pre_tax_row", "tax_row"))
        if None not in (ni, pt, tx) and pt - tx and abs(ni - (pt - tx)) > lim["one_off_gap"] * abs(pt - tx):
            oneoff.append(f"{yr}: net income {_m(ni)} against pre-tax income less tax {_m(pt - tx)} "
                          f"({_m(ni - (pt - tx))} from outside continuing operations)")
            oneoff_years.append(yr)
    dr.checks.append(Check("C5", "One-off year", FLAG if oneoff else PASS,
                           "; ".join(oneoff) + "." if oneoff else "Net income matches pre-tax income less tax each year.",
                           "Growth, ROE and payout for that year are distorted (ITC FY2025: about +147bn).",
                           "Mark the year as one-off: it is then left out of averages and trends.",
                           {"years": oneoff_years}))

    # ---- C6 structural break
    breaks, break_years = [], []
    for line in ("Total assets", "Revenue"):
        v = [(_line(raw, st, line, y)[0], y) for y in yrs]
        for (a, _), (b, yb) in zip(v, v[1:]):
            if a and b and a > 0 and abs(b / a - 1) > lim["break_change"]:
                breaks.append(f"{line.lower()} {b / a - 1:+.0%} in the year to {yb}")
                break_years.append(yb)
    dr.checks.append(Check("C6", "Structural break", FLAG if breaks else PASS,
                           ("; ".join(breaks) + ".") if breaks else
                           f"No change above {lim['break_change']:.0%} in total assets or revenue.",
                           "Growth across a merger compares two different companies (HDFC Bank: assets +71%).",
                           "Mark the break: trends then start after it.", {"years": sorted(set(break_years))}))

    # ---- C7 unusual base year
    unusual, unusual_items = [], {}
    if len(yrs) >= 3:
        def share(line, yr):
            a, r = _line(raw, st, line, yr)[0], _line(raw, st, "Revenue", yr)[0]
            return a / r if a is not None and r else None
        k = lim["base_year_multiple"]
        for label, line in (("capex", "Capital expenditure"), ("operating margin", "EBIT")):
            hist = [s for s in (share(line, y) for y in yrs[:-1]) if s is not None and s > 0]
            last = share(line, y0)
            if hist and last and last > 0:
                med = statistics.median(hist)
                if last > k * med or last < med / k:
                    unusual.append(f"{label} {_pct(last)} of revenue in the latest year against a median of {_pct(med)}")
                    unusual_items[line] = med

        def wc(yr):
            ca, cash, cl, r = (_line(raw, st, n, yr)[0] for n in ("Current assets", "Cash", "Current liabilities",
                                                                    "Revenue"))
            return (ca - (cash or 0) - cl) / r if None not in (ca, cl) and r else None
        hist = [w for w in (wc(y) for y in yrs[:-1]) if w is not None]
        last = wc(y0)
        if hist and last is not None and abs(last - statistics.median(hist)) * 100 > lim["working_capital_points"]:
            unusual.append(f"working capital {_pct(last)} of revenue against a median of {_pct(statistics.median(hist))}")
        dr.checks.append(Check("C7", "Unusual base year", FLAG if unusual else PASS,
                               ("; ".join(unusual) + ".") if unusual else "The latest year looks like the earlier ones.",
                               "A model grows the latest year forever: an unusual year moves the value a lot "
                               "(Microsoft capex 35% of revenue against 18% before).",
                               "Normalise to the median, or keep the year, with a reason.",
                               {"median_share": unusual_items}))
    else:
        dr.checks.append(Check("C7", "Unusual base year", NOT_CHECKED, "Fewer than three years to compare."))

    # ---- C8 missing years and lines
    missing_lines = [r["Line item"] for r in dr.history_rows if r[cols[-1]] is None]
    short = len(yrs) < lim["min_years"]
    dr.checks.append(Check("C8", "Missing data", FLAG if short or missing_lines else PASS,
                           (f"{len(yrs)} fiscal years reported (the table has {len(cols)} columns); " if short else
                            f"{len(yrs)} fiscal years reported; ")
                           + (f"not reported for the latest year: {', '.join(missing_lines)}." if missing_lines else
                              "every line reported for the latest year."),
                           "Missing figures stay empty and marked missing: never filled in.",
                           "Enter them from the annual report, or leave them missing."))

    # ---- proposals: required return
    rp = st.risk_premiums
    country = raw.get("country")
    prem = rp["countries"].get(country or "")
    bond = raw.get("bond")
    if bond and prem and dr.beta:
        rf = bond["value"] - prem["default_spread"]
        dr.cost_of_equity = {"bond": bond, "spread": prem["default_spread"], "rf": rf, "erp": prem["erp"],
                             "erp_source": f"{rp['source']} ({rp['as_of']})", "erp_link": rp["link"],
                             "country": country,
                             "r_raw": rf + dr.beta["beta"] * prem["erp"], "r_adj": rf + dr.beta["adjusted"] * prem["erp"]}
    else:
        dr.cost_note = "not proposed: " + ", ".join(x for x, ok in (("no bond yield", bond), ("no risk premium on file for "
                                                                       + (country or "this country"), prem),
                                                                      ("no beta", dr.beta)) if not ok)

    # ---- C9 dates
    dates = {"share price": px_date, "bond yield": _d(bond["date"]) if bond else None,
             "equity risk premium": _d(rp["as_of"]) if prem else None}
    known = {k: v for k, v in dates.items() if v}
    if len(known) >= 2:
        span = (max(known.values()) - min(known.values())).days
        dr.checks.append(Check("C9", "Dates", FLAG if span > lim["date_spread_days"] else PASS,
                               "; ".join(f"{k} {v}" for k, v in known.items()) + f" ({span} days apart).",
                               "Inputs from different moments can disagree (rates move).",
                               "Accept, or replace an input with a newer one."))
    else:
        dr.checks.append(Check("C9", "Dates", NOT_CHECKED, "Fewer than two dated market inputs."))

    # ---- C10 bank or insurer (from the shape of the statements; Yahoo's sector is refused)
    absent = [r for r in lim["financial_absent_rows"] if _val(raw, r, y0) is None] if y0 else []
    fi = y0 is not None and len(absent) == len(lim["financial_absent_rows"])
    dr.checks.append(Check("C10", "Bank or insurer", FLAG if fi else PASS,
                           f"The statements have no {', '.join(absent)}: the shape of a bank or insurer." if fi else
                           "The statements have the shape of an industrial company.",
                           "Industrial ratios mean nothing for a bank (page 11 shows them as n/m).",
                           "Confirm 'financial institution' in Module 4."))

    # ---- growth and payout history
    n = len(yrs) - 1
    for line in ("Revenue", "Net income", "Dividends paid"):
        first, last = (_line(raw, st, line, yrs[0])[0], _line(raw, st, line, y0)[0]) if yrs else (None, None)
        g = cagr(first, last, n)
        dr.growth.append({"Measure": f"{line}: growth a year", "Value": _pct(g),
                          "Evidence": f"{yrs[0]} to {y0} ({n} years), as reported" if g is not None else
                          "not calculable (missing or negative values)"})
    if y0 and len(yrs) >= 2:
        ni = _line(raw, st, "Net income", y0)[0]
        eq0, eq1 = _line(raw, st, "Book value of equity", y0)[0], _line(raw, st, "Book value of equity", yrs[-2])[0]
        div = _line(raw, st, "Dividends paid", y0)[0] or 0
        if ni and eq0 and eq1 and ni > 0:
            roe = ni / ((eq0 + eq1) / 2)
            dr.growth.append({"Measure": "ROE x retention (latest year only)", "Value": _pct(roe * (1 - div / ni)),
                              "Evidence": f"ROE {_pct(roe)} x retention {_pct(1 - div / ni, 0)}. One year: not a "
                                          "long-run growth rate (Microsoft's was 27%)."})
        bb = _val(raw, st.buybacks_row[0], y0, st.buybacks_row[1])
        if ni and ni > 0:
            dr.payout = {"dividends": div / ni, "buybacks": (bb or 0) / ni, "total": (div + (bb or 0)) / ni, "year": y0,
                         "buybacks_reported": bb is not None}
    return dr
