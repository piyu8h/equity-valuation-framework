"""Stage A2b: freeze fetched data into the case, record the analyst's decisions, and bring figures in on request.

No Streamlit here. Rules (docs/17, docs/18):
* Nothing enters the case without a click: freeze, each decision and each of the three "bring in" groups is separate.
* The snapshot is frozen as fetched, so a saved case reproduces after the live data changes (P3, P5).
* Checks flag, never correct: a decision changes only what the analyst chose (P8); an open flag stays in the report.
* Only observed figures are brought in. Growth rates and expected ROE are judgements and are never filled in. WACC
  is brought in only when the analyst chose the app's proposal, with a reason (A7a, docs/20 F3).
"""
from __future__ import annotations

import statistics
from datetime import datetime, timezone

from evf import __version__
from evf.data.draft import FLAG, Draft, build_draft
from evf.data.settings import DataSettings, load_settings
from evf.fundamentals.ratios import load_settings as load_fa_settings

LIVE = "External source (live)"
CALC = "Calculated"

# The choices for each flagged check (first = the usual choice). C2 and C3 are decided by the beta and D0 proposals.
CHOICES = {
    "C1": [("convert", "Convert the statements at the fetched exchange rate"),
           ("separate", "Keep the statement currency (Module 7 amounts are then not brought in)")],
    "C4": [("shareholders", "Shareholders' equity (without minority interests)"),
           ("total", "Total equity including minority interests")],
    "C5": [("mark", "Mark as one-off: leave the year out of page 11 ratios and trends"),
           ("keep", "Keep the year as reported")],
    "C6": [("mark", "Mark the break: page 11 ratios and trends start after it"),
           ("keep", "Keep all years")],
    "C7": [("normalise", "Normalise the flagged item to its median share of revenue in the Module 7 starting values"),
           ("keep", "Keep the latest year as reported")],
    "C8": [("leave", "Leave the missing figures missing"),
           ("enter", "I will enter them from the annual report")],
    "C9": [("accept", "Accept the dates as they are"),
           ("replace", "I will replace an input with a newer one")],
    "C10": [("confirm", "Confirm: a financial institution (sets the asset type in Module 2)"),
            ("not", "Not a bank or insurer")],
}
PROPOSAL_CHOICES = {
    "beta": [("b5", "5-year weekly beta"), ("b2", "2-year weekly beta"), ("adj", "Adjusted (Blume) beta")],
    "d0": [("ttm", "Paid in the last 12 months"), ("fiscal", "Declared in the latest fiscal year"),
           ("cashflow", "Cash-flow statement dividends / shares")],
    "wacc": [("proposed", "Use the proposed WACC"),
             ("own", "Not this one: I will set my own WACC in Module 7")],
}
DECIDED_BY_PROPOSAL = {"C2": "beta", "C3": "d0"}
NEVER = ("g", "g1", "g2", "n", "roe", "synergies", "liq_costs", "corporate_costs")
RD_HIGH = 20.0            # % pre-tax cost of debt above which the proposal is flagged


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------- freeze and decide ----------------
def freeze(case, raw: dict) -> None:
    """Store the fetched data in the case, as fetched. Replacing a snapshot clears the decisions taken on it."""
    case.live_data = {"symbol": raw["symbol"], "fetched_at": raw["fetched_at"], "frozen_at": now_iso(),
                      "app_version": __version__, "snapshot": raw, "decisions": {}, "proposals": {}, "imported": {}}


def frozen(case) -> bool:
    return bool((case.live_data or {}).get("snapshot"))


def case_draft(case, st: DataSettings | None = None) -> Draft | None:
    """The draft from the frozen data, with the official figures the analyst chose in place of Yahoo's (A2c)."""
    from evf.data.official import effective_raw
    return build_draft(effective_raw(case), st) if frozen(case) else None


def decide(case, check_id: str, choice: str, reason: str) -> None:
    valid = [c for c, _ in CHOICES[check_id]]
    if choice not in valid:
        raise ValueError(f"{check_id}: '{choice}' is not one of {valid}")
    if not (reason or "").strip():
        raise ValueError("A reason is required.")
    case.live_data["decisions"][check_id] = {"choice": choice, "reason": reason.strip(), "at": now_iso()}
    if check_id == "C10" and choice == "confirm":
        case.facts["asset_type"] = "financial_institution"


def choose(case, proposal: str, choice: str, reason: str) -> None:
    valid = [c for c, _ in PROPOSAL_CHOICES[proposal]]
    if choice not in valid:
        raise ValueError(f"{proposal}: '{choice}' is not one of {valid}")
    if not (reason or "").strip():
        raise ValueError("A reason is required.")
    case.live_data["proposals"][proposal] = {"choice": choice, "reason": reason.strip(), "at": now_iso()}


def decision(case, check_id: str) -> dict | None:
    if check_id in DECIDED_BY_PROPOSAL:
        return (case.live_data.get("proposals") or {}).get(DECIDED_BY_PROPOSAL[check_id])
    return (case.live_data.get("decisions") or {}).get(check_id)


def choice_label(check_or_proposal: str, choice: str) -> str:
    opts = dict(CHOICES.get(check_or_proposal) or PROPOSAL_CHOICES.get(check_or_proposal) or [])
    return opts.get(choice, choice)


def open_flags(case, d: Draft) -> list:
    return [k for k in d.flags if not decision(case, k.id)]


# ---------------- the chosen figures ----------------
def chosen_beta(case, d: Draft) -> tuple[float, str] | None:
    pick = (case.live_data.get("proposals") or {}).get("beta")
    if not pick or not d.beta:
        return None
    if pick["choice"] == "b2":
        return (d.beta["short"]["beta"], "2-year weekly beta") if d.beta.get("short") else None
    if pick["choice"] == "adj":
        return d.beta["adjusted"], "adjusted (Blume) beta"
    return d.beta["beta"], "5-year weekly beta"


def chosen_r(case, d: Draft) -> tuple[float, str] | None:
    b, k = chosen_beta(case, d), d.cost_of_equity
    if not b or not k:
        return None
    r = k["rf"] + b[0] * k["erp"]
    note = (f"CAPM: risk-free {k['rf']:.2f}% ({k['bond']['label']} {k['bond']['value']:.2f}% on {k['bond']['date']} less "
            f"{k['spread']:.2f}% default spread) + {b[1]} {b[0]:.2f} x equity risk premium {k['erp']:.2f}% "
            f"({k['erp_source']})")
    return r, note


def _fy_amounts(d: Draft, line: str) -> dict:
    """{fiscal year end: value in millions of the statement currency} for a page 11 line."""
    row = next((r for r in d.history_rows if r["Line item"] == line), None)
    if not row:
        return {}
    cols = [k for k in row if k not in ("Line item", "Provenance", "Note")]
    use = ([None] * (len(cols) - len(d.years)) + d.years)[-len(cols):]
    return {y: row[c] for c, y in zip(cols, use) if y and row[c] is not None}


def chosen_d0(case, d: Draft, raw: dict, factor: float | None) -> tuple[float, str] | None:
    pick = (case.live_data.get("proposals") or {}).get("d0")
    if not pick:
        return None
    if pick["choice"] == "ttm":
        if not d.d0:
            return None
        return d.d0["total"], f"dividends paid in the 12 months to {d.d0['to']} ({len(d.d0['payments'])} payments)"
    y0 = d.years[-1] if d.years else None
    if pick["choice"] == "fiscal":
        from datetime import date, timedelta
        from evf.data.draft import payments_between
        end = date.fromisoformat(y0)
        got = payments_between(raw.get("dividends") or {}, end - timedelta(days=365), end)
        return sum(v for _, v in got), f"dividends declared in the fiscal year to {y0}"
    paid, sh = _fy_amounts(d, "Dividends paid").get(y0), _fy_amounts(d, "Shares outstanding").get(y0)
    if not paid or not sh or factor is None:
        return None
    return paid * factor / sh, f"cash-flow statement dividends paid / shares, fiscal year to {y0}"


def wacc_proposal(case, d: Draft) -> dict:
    """The WACC proposal from the frozen data (A7a, docs/20 section 4). Returns {"ok": False, "why": ...} when it
    cannot or should not be offered; otherwise the parts, each with its evidence, and flags (shown, never corrected).
    Equity at market value (price x shares), debt at book value (a proxy: no market value is fetched)."""
    dec = case.live_data.get("decisions") or {}
    if (dec.get("C10") or {}).get("choice") == "confirm" or case.facts.get("asset_type") == "financial_institution":
        return {"ok": False, "why": "not offered for a bank or insurer: debt is its raw material, so WACC and FCFF are "
                                    "not meaningful (use the dividend or residual income model)"}
    if any(k.id == "C10" for k in d.flags) and not dec.get("C10"):
        return {"ok": False, "why": "decide check C10 first (is this a bank or insurer?)"}
    raw = case.live_data["snapshot"]
    f = factor(case, d, raw)
    if f is None:
        return {"ok": False, "why": "the statements are in another currency: decide check C1 first"}
    r = chosen_r(case, d)
    if not r:
        return {"ok": False, "why": "choose a beta first: the cost of equity comes from it"}
    y0 = d.years[-1] if d.years else None
    prev = d.years[-2] if len(d.years) >= 2 else None
    price, shares = (raw.get("meta") or {}).get("price"), raw.get("shares")
    debt = _fy_amounts(d, "Total debt")
    pt, tax = _fy_amounts(d, "Pre-tax income").get(y0), _fy_amounts(d, "Income tax expense").get(y0)
    if not price or not shares or debt.get(y0) is None or not pt or pt <= 0 or tax is None:
        return {"ok": False, "why": "the price, shares, latest debt or pre-tax income is missing from the data"}
    E, D = price * shares / 1e6, debt[y0] * f
    flags = []
    t = tax / pt * 100
    interest = _fy_amounts(d, "Interest expense").get(y0)
    if D <= 0:
        rd, rd_note = 0.0, "no debt: the WACC equals the cost of equity"
    elif not interest:
        return {"ok": False, "why": "interest expense is missing, so the cost of debt cannot be estimated"}
    else:
        both = [v for v in (debt.get(y0), debt.get(prev)) if v]
        avg = sum(both) / len(both)
        rd = abs(interest) / avg * 100
        rd_note = (f"interest expense {abs(interest):,.0f} / average total debt {avg:,.0f} "
                   f"({' and '.join(y for y in (prev, y0) if y and debt.get(y))}), millions")
        k = d.cost_of_equity or {}
        if k.get("rf") is not None and rd < k["rf"]:
            flags.append(f"The cost of debt ({rd:.2f}%) is below the risk-free rate ({k['rf']:.2f}%): interest may "
                         "be capitalised or netted, or the debt includes interest-free items such as leases.")
        if rd > RD_HIGH:
            flags.append(f"The cost of debt ({rd:.2f}%) is above {RD_HIGH:.0f}%: interest may include other finance "
                         "costs, or debt was low for part of the year.")
        if prev and debt.get(prev) and not 0.5 <= debt[y0] / debt[prev] <= 2:
            flags.append(f"Debt moved from {debt[prev]:,.0f} to {debt[y0]:,.0f} million in the latest year: the "
                         "average may misstate the cost of the debt now held.")
    we, wd = E / (E + D), D / (E + D)
    w = we * r[0] + wd * rd * (1 - t / 100)
    note = (f"WACC proposal: equity {we:.1%} at market value x cost of equity {r[0]:.2f}% + debt {wd:.1%} at book "
            f"value x pre-tax cost of debt {rd:.2f}% x (1 - tax {t:.1f}%); fiscal year to {y0}, frozen "
            f"{case.live_data['frozen_at'][:10]}")
    return {"ok": True, "wacc": w, "re": r[0], "re_note": r[1], "rd": rd, "rd_note": rd_note, "tax": t,
            "E": E, "D": D, "we": we, "wd": wd, "price": price, "shares_m": shares / 1e6, "year": y0,
            "currency": valuation_currency(raw), "flags": flags, "note": note}


def chosen_wacc(case, d: Draft) -> tuple[float, str] | None:
    pick = (case.live_data.get("proposals") or {}).get("wacc")
    if not pick or pick["choice"] != "proposed":
        return None
    p = wacc_proposal(case, d)
    return (p["wacc"], p["note"]) if p["ok"] else None


def factor(case, d: Draft, raw: dict) -> float | None:
    """Statement currency -> valuation (share price) currency. None: amounts cannot be brought into Module 7."""
    px, fin = (raw.get("meta") or {}).get("currency"), raw.get("statement_currency")
    if not fin or fin == px:
        return 1.0
    dec = (case.live_data.get("decisions") or {}).get("C1")
    if dec and dec["choice"] == "convert" and raw.get("fx"):
        return raw["fx"]["rate"]
    return None


def valuation_currency(raw: dict) -> str | None:
    return (raw.get("meta") or {}).get("currency")


# ---------------- what each group brings in ----------------
def facts_values(case) -> dict:
    raw = case.live_data["snapshot"]
    m = raw.get("meta") or {}
    out = {"company_name": m.get("name"), "ticker": raw["symbol"], "exchange": m.get("exchange"),
           "currency": m.get("currency"), "listed": "yes", "market_price": m.get("price"),
           "market_price_source": f"Yahoo Finance via yfinance (unofficial), fetched {raw['fetched_at'][:16]} UTC, "
                                  "frozen in this case",
           "market_price_date": (m.get("price_time") or "")[:10] or None}
    if raw.get("country"):
        out["country"] = raw["country"]
    return {k: v for k, v in out.items() if v not in (None, "")}


def history_values(case, d: Draft) -> tuple[list, str]:
    """The page 11 rows, converted when the analyst chose to (C1), and the units text."""
    raw = case.live_data["snapshot"]
    f = factor(case, d, raw)
    fin, px = raw.get("statement_currency"), valuation_currency(raw)
    conv = f not in (None, 1.0)
    cur = px if conv or f == 1.0 else fin
    note = (f"millions of {cur or 'the statement currency'}; Yahoo (unofficial), fetched {raw['fetched_at'][:16]} UTC, "
            "frozen in this case"
            + (f"; converted {raw['fx']['pair']} at {raw['fx']['rate']:,.4f} ({raw['fx']['date']})" if conv else ""))
    from evf.data.official import applied, source_text
    used, src = applied(case), source_text(case)
    rows = []
    for r in d.history_rows:
        cells = {k: (None if v is None else (v * f if conv and r["Line item"] != "Shares outstanding" else v))
                 for k, v in r.items() if k not in ("Line item", "Provenance", "Note")}
        ln, yahoo_row = r["Line item"], r["Note"].split(";")[0].replace("Yahoo (unofficial): ", "Yahoo row: ")
        off_years = used.get(ln) or []
        valued = [k for k in d.years if _fy_amounts(d, ln).get(k) is not None]
        prov = "External source" if off_years and set(valued) <= set(off_years) else LIVE
        extra = (f"; official figures for the years to {', '.join(off_years)}: {src}" if off_years else "")
        rows.append({"Line item": ln, **cells, "Provenance": prov, "Note": note + "; " + yahoo_row + extra})
    return rows, f"millions of {cur or 'the statement currency'}"


HISTORY_UNITS = "millions"      # page 11's units setting (its currency is Module 1's)


def starting_values(case, d: Draft) -> tuple[dict, list]:
    """{calculator key: (value, provenance, note)} from the latest fiscal year, and the reasons for anything left out.
    Amounts in millions of the valuation currency, shares in millions, per-share figures in the share-price currency."""
    raw = case.live_data["snapshot"]
    f, skipped = factor(case, d, raw), []
    y0 = d.years[-1] if d.years else None
    if not y0:
        return {}, ["no statements in the snapshot"]
    dec = case.live_data.get("decisions") or {}
    src = f"Yahoo (unofficial), fiscal year to {y0}, frozen {case.live_data['frozen_at'][:10]}"
    out = {}

    def a(line, yr=y0):
        return _fy_amounts(d, line).get(yr)

    prev = d.years[-2] if len(d.years) >= 2 else None
    sh_m = (raw.get("shares") / 1e6) if raw.get("shares") else a("Shares outstanding")
    if sh_m:
        out["shares"] = (sh_m, LIVE, "shares outstanding, millions (Yahoo, unofficial)")
    r = chosen_r(case, d)
    if r:
        out["r"] = (r[0], CALC, r[1])
    w = chosen_wacc(case, d)
    if w:
        out["wacc"] = (w[0], CALC, w[1] + " (your choice, Company data step 4)")
    d0 = chosen_d0(case, d, raw, f)
    if d0:
        out["d0"] = (d0[0], LIVE if (case.live_data["proposals"]["d0"]["choice"] != "cashflow") else CALC,
                     d0[1] + " (Yahoo, unofficial)")
    if f is None:
        skipped.append("Amounts: the statements are in another currency and you have not chosen to convert them (C1).")
        return out, skipped
    rev, ni, dep, capex = a("Revenue"), a("Net income"), a("Depreciation & amortisation"), a("Capital expenditure")
    ebit, pt, tax = a("EBIT"), a("Pre-tax income"), a("Income tax expense")
    debt, cash, eq = a("Total debt"), a("Cash"), a("Book value of equity")
    if (dec.get("C5") or {}).get("choice") == "mark" and y0 in (next((k.data.get("years") for k in d.checks
                                                                       if k.id == "C5"), []) or []):
        if pt is not None and tax is not None:
            ni = pt - tax
            out["_ni_note"] = "pre-tax income less tax: the latest year is marked one-off (C5)"
    c7 = next((k for k in d.checks if k.id == "C7"), None)
    norm = (dec.get("C7") or {}).get("choice") == "normalise" and c7 is not None and c7.status == FLAG
    med = (c7.data.get("median_share") or {}) if c7 else {}
    capex_note = ebit_note = ""
    if norm and "Capital expenditure" in med and rev:
        capex, capex_note = med["Capital expenditure"] * rev, f"; normalised to the median {med['Capital expenditure']:.1%} of revenue (C7)"
    if norm and "EBIT" in med and rev:
        ebit, ebit_note = med["EBIT"] * rev, f"; normalised to the median margin {med['EBIT']:.1%} (C7)"

    def put(key, v, prov, note):
        if v is not None:
            out[key] = (v * f, prov, note + (" " if note else "") + f"({src}, millions"
                        + (f", converted at {raw['fx']['rate']:,.4f}" if f != 1.0 else "") + ")")

    ni_note = out.pop("_ni_note", "net income")
    put("ni", ni, LIVE if "less tax" not in ni_note else CALC, ni_note)
    put("ncc", dep, LIVE, "depreciation & amortisation")
    put("dep", dep, LIVE, "depreciation & amortisation")
    put("fcinv", capex, LIVE if not capex_note else CALC, "capital expenditure" + capex_note)
    put("ebit", ebit, LIVE if not ebit_note else CALC, "operating income (not Yahoo's 'EBIT')" + ebit_note)
    if pt and tax is not None and pt > 0:
        out["tax_rate"] = (tax / pt * 100, CALC, f"income tax / pre-tax income ({src})")

    def nwc(y):
        ca, ch, cl = a("Current assets", y), a("Cash", y), a("Current liabilities", y)
        return None if None in (ca, cl) else ca - (ch or 0) - cl
    wc = nwc(y0) - nwc(prev) if prev and nwc(y0) is not None and nwc(prev) is not None else None
    put("wcinv", wc, CALC, "change in working capital (current assets less cash less current liabilities)")
    nb = debt - a("Total debt", prev) if prev and debt is not None and a("Total debt", prev) is not None else None
    put("net_borrowing", nb, CALC, "change in total debt")
    put("debt", debt, LIVE, "total debt at book value (no market value fetched)")
    put("cash", cash, LIVE, "all cash and short-term investments (reduce for operating cash if needed)")
    if None not in (ni, dep, capex, wc, nb):
        put("fcfe0", ni + dep - capex - wc + nb, CALC, "FCFE0 = net income + D&A - capex - working capital + net borrowing")
    if None not in (ebit, dep, capex, wc) and "tax_rate" in out:
        t = out["tax_rate"][0] / 100
        put("fcff0", ebit * (1 - t) + dep - capex - wc, CALC, "FCFF0 = EBIT x (1 - tax rate) + D&A - capex - working capital")
    if debt is not None:
        put("net_debt", debt - (cash or 0), CALC, "total debt less cash")
    eq_choice = (dec.get("C4") or {}).get("choice", "shareholders")
    eq_val = eq
    if eq_choice == "total":
        tot = (raw.get("statements") or {}).get("balance_sheet", {}).get("Total Equity Gross Minority Interest", {}).get(y0)
        eq_val = tot / 1e6 if tot is not None else None
    ta = a("Total assets")
    tot_eq = (raw.get("statements") or {}).get("balance_sheet", {}).get("Total Equity Gross Minority Interest", {}).get(y0)
    if ta is not None and tot_eq is not None:
        put("liabilities", ta - tot_eq / 1e6, CALC, "total assets less total equity")
    if sh_m:
        per = lambda v: None if v is None else v * f / sh_m  # noqa: E731
        if eq_val is not None:
            out["b0"] = (per(eq_val), CALC, f"book value per share: {'total' if eq_choice == 'total' else 'shareholders'}'"
                                            f" equity / shares ({src})")
        out["metric:P/E"] = (per(ni), CALC, f"earnings per share: net income / shares ({src})") if ni is not None else None
        out["metric:P/B"] = (per(eq_val), CALC, f"book value per share ({src})") if eq_val is not None else None
        out["metric:P/S"] = (per(rev), CALC, f"sales per share ({src})") if rev is not None else None
    if ebit is not None and dep is not None:
        put("metric:EV/EBITDA", ebit + dep, CALC, "EBITDA = operating income + D&A")
    if rev is not None:
        put("metric:EV/Sales", rev, LIVE, "revenue")
    return {k: v for k, v in out.items() if v is not None}, skipped


def apply_starting_values(case, values: dict, selected: list, specs_for) -> list:
    """Write the values into the selected calculators where the input exists. specs_for(method, mode) -> specs.
    Returns [(method, mode, key)] written. Judgement inputs (growth, expected ROE) are never written; WACC only when
    the analyst chose the proposal."""
    from evf.calcs import registry as R
    done = []
    for m in selected:
        entry = case.inputs.setdefault(m, {"mode": R.default_mode(m), "params": {}, "rows": {}})
        mode = entry.get("mode") or R.default_mode(m)
        params = entry.setdefault("params", {}).setdefault(mode, {})
        for s in specs_for(m, mode):
            if s.key in NEVER:
                continue
            v = values.get(f"metric:{mode}") if s.key == "metric" else values.get(s.key)
            if v:
                params[s.key] = {"value": v[0], "provenance": v[1], "note": v[2], "at": now_iso()}
                done.append((m, mode, s.key))
    return done


def mark_imported(case, group: str, detail=None) -> None:
    case.live_data.setdefault("imported", {})[group] = {"at": now_iso(), **({"detail": detail} if detail else {})}


# ---------------- page 11: years the analyst chose to leave out ----------------
def history_exclusions(case) -> dict:
    """{column index of the history table: reason} from C5 (one-off) and C6 (break) decisions. Applies only while the
    history brought in from the snapshot is in the case."""
    ld = case.live_data or {}
    if not ld.get("snapshot") or "history" not in (ld.get("imported") or {}):
        return {}
    dec = ld.get("decisions") or {}
    if not any((dec.get(k) or {}).get("choice") == "mark" for k in ("C5", "C6")):
        return {}
    d = case_draft(case)
    cols = list(load_fa_settings().years)
    use = ([None] * (len(cols) - len(d.years)) + d.years)[-len(cols):]
    out = {}
    checks = {k.id: k for k in d.checks}
    if (dec.get("C6") or {}).get("choice") == "mark" and checks.get("C6") and checks["C6"].data.get("years"):
        b = max(checks["C6"].data["years"])
        for i, y in enumerate(use):
            if y and y < b:
                out[i] = f"before the structural break in the year to {b} (your decision, Company data C6)"
    if (dec.get("C5") or {}).get("choice") == "mark" and checks.get("C5"):
        for y in checks["C5"].data.get("years") or []:
            if y in use:
                out[use.index(y)] = f"year to {y} marked one-off (your decision, Company data C5)"
    return out


def stamp(case) -> dict | None:
    """The reproducibility stamp (P5): app version, data snapshot and its sources."""
    ld = case.live_data or {}
    if not ld.get("snapshot"):
        return None
    raw = ld["snapshot"]
    from evf.data.official import source_text
    return {"app_version": ld.get("app_version"), "app_version_now": __version__, "symbol": ld["symbol"],
            "fetched_at": ld["fetched_at"], "frozen_at": ld["frozen_at"], "official": source_text(case),
            "sources": [(k, v["status"], v.get("detail", "")) for k, v in raw["sources"].items()]}
