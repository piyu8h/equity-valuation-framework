"""Company data (live): fetch a real company (A2a), then freeze it into the case, decide on the checks and bring
figures in, group by group (A2b). Design: docs/18_a2_live_data_design.md.

Nothing enters the case without a click. Fetched data is held in this browser session's memory only (protocol P3)
until the user clicks Freeze; then it is part of the case (and of a saved case file), so the valuation reproduces.
"""
from __future__ import annotations

import os
import time

import pandas as pd
import streamlit as st

from evf import __version__
from evf.analysis import selected_methods
from evf.calcs import registry as R
from evf.config_loader import ReadingPack
from evf.data import importer as I
from evf.data import official as O
from evf.data import edgar as E
from evf.data import pdf_figures as PF
from evf.data import sources as S
from evf.data.draft import FLAG, PASS, Draft, build_draft
from evf.data.fetch import clean_ticker, fetch_company
from evf.data.settings import load_settings
from evf.session.state import CaseState
from evf.ui.common import go, prov_badge, replace_table, wkey
from evf.ui.page_combined import md

TITLE = "Company data (live)"
MEMORY_KEY = "live_data"          # {symbol: {"at": epoch seconds, "raw": dict}}; not case data, erased by reset
CURRENT_KEY = "live_data_current"
PREFILL_KEY = "live_data_prefill"         # a ticker suggested by the worked-case guide: typed in, not fetched
LIVE_MODE_KEY = "live_data_fetch_mode"   # True: show the fetch form although the case has frozen data
HOW = [
    "**The steps.** Fetch a ticker and look at the draft. Freeze it into your case. Check it against the official "
    "figures from the annual report. Decide on each flag. Then bring figures in, one group at a time: Module 1 facts, "
    "the page 11 history table, Module 7 starting values.",
    "**Sources.** Prices, statements and dividends from Yahoo Finance through the yfinance library: *unofficial*, "
    "free, and sometimes wrong, which is why the checks exist. 10-year government bond yields from FRED (US Federal "
    "Reserve data). Equity risk premiums from Damodaran's annual table, stored with its date.",
    "**Honest requests.** The app names itself to every source and never disguises itself as a web browser. Yahoo "
    "refuses its company-summary figures (its own beta, book value per share, sector) to such a client, and the app "
    "accepts that: it calculates beta itself and works from the statements.",
    "**On the website, Yahoo refuses.** Yahoo limits shared cloud servers like the website's, so fetching works with "
    "the app on your computer (`run_app.bat`). A case saved after freezing carries its data: open it on the website "
    "and everything below works there too.",
    "**Checks flag, never correct.** Ten checks built from the real-data audit (doc 16). Each flag needs your "
    "decision and a reason; an open flag stays visible in the report.",
    "**Only observed figures are brought in.** Growth rates and expected ROE are your judgements: never filled in. "
    "Beta, the required return, D0 and the WACC are proposals you choose between, with a reason.",
    "**Stored only when you freeze.** Before that, fetched data sits in this session's memory for up to an hour. "
    "After freezing it is part of your case: *Save case* writes it to your file; *New analysis* erases it.",
    "Educational tool. Not investment advice.",
]


def memory() -> dict:
    return st.session_state.setdefault(MEMORY_KEY, {})


def get_draft(symbol: str, refresh: bool = False, fetcher=None) -> tuple[Draft, float, dict]:
    """The draft for a ticker: from this session's memory if fetched within keep_minutes, else fetched now."""
    st_ = load_settings()
    mem = memory()
    hit = mem.get(symbol)
    if refresh or not hit or time.time() - hit["at"] > st_.keep_minutes * 60:
        raw = (fetcher or fetch_company)(symbol, st_)
        hit = mem[symbol] = {"at": time.time(), "raw": raw}
    return build_draft(hit["raw"], st_), hit["at"], hit["raw"]


def _fmt(v, d=2):
    return "-" if v is None else f"{v:,.{d}f}"


def _when(iso: str) -> str:
    return (iso or "")[:16].replace("T", " ") + " UTC"


# ---------------- shared views ----------------
def _sources(d: Draft):
    df = pd.DataFrame([{"Source": s["Source"], "Status": s["status"], "Detail": s["detail"], "Link": s["link"] or None}
                       for s in d.sources])
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")})


def _history(d: Draft):
    st.subheader("The statements (as fetched)")
    if not d.years:
        st.info("No statements were returned.")
        return
    cols = [k for k in d.history_rows[0] if k not in ("Line item", "Provenance", "Note")]
    use = ([None] * (len(cols) - len(d.years)) + d.years)[-len(cols):]
    names = {c: (f"{c.split(' ')[0]} (FY to {y})" if y else f"{c.split(' ')[0]} (not reported)") for c, y in zip(cols, use)}
    df = pd.DataFrame([{"Line item": r["Line item"], **{names[c]: "" if r[c] is None else f"{r[c]:,.0f}" for c in cols},
                        "Yahoo row": r["Note"].split(";")[0]} for r in d.history_rows])
    st.caption(f"In {d.units}, as reported by Yahoo (unofficial). Empty cells were not reported and stay empty. "
               "Outflows (capital expenditure, dividends) are shown as positive amounts, as page 11 expects.")
    st.dataframe(df, hide_index=True, width="stretch")
    for n in d.notes:
        st.caption(md(n))


def _beta_table(d: Draft):
    sh = d.beta.get("short")
    st.dataframe(pd.DataFrame([
        {"Measure": "5-year weekly beta", "Value": _fmt(d.beta["beta"]),
         "Evidence": f"{d.beta['n']} weeks against the {d.beta['index']}, {d.beta['from']} to {d.beta['to']}"},
        {"Measure": "Standard error", "Value": _fmt(d.beta["se"]),
         "Evidence": f"about 95% range: {d.beta['beta'] - 2 * d.beta['se']:.2f} to {d.beta['beta'] + 2 * d.beta['se']:.2f}"},
        {"Measure": "R²", "Value": _fmt(d.beta["r2"]), "Evidence": "share of weekly moves the index explains"},
        {"Measure": "2-year weekly beta", "Value": _fmt(sh["beta"]) if sh else "-", "Evidence": "recent period"},
        {"Measure": "Adjusted beta (Blume)", "Value": _fmt(d.beta["adjusted"]),
         "Evidence": "0.67 x 5-year beta + 0.33: pulls towards 1"}]), hide_index=True, width="stretch")


def _capm_table(d: Draft):
    k = d.cost_of_equity
    st.dataframe(pd.DataFrame([
        {"Part": "10-year government bond yield", "Value": f"{k['bond']['value']:.2f}%",
         "Evidence": f"{k['bond']['label']}, {k['bond']['date']} (FRED {k['bond']['series']})"},
        {"Part": "less sovereign default spread", "Value": f"{k['spread']:.2f}%",
         "Evidence": f"{k['country']}: country risk is already in the premium below"},
        {"Part": "= risk-free rate", "Value": f"{k['rf']:.2f}%", "Evidence": "calculated"},
        {"Part": "Equity risk premium", "Value": f"{k['erp']:.2f}%", "Evidence": k["erp_source"]},
        {"Part": "r with 5-year beta", "Value": f"{k['r_raw']:.2f}%", "Evidence": "risk-free + beta x premium"},
        {"Part": "r with adjusted beta", "Value": f"{k['r_adj']:.2f}%", "Evidence": "risk-free + beta x premium"},
    ]), hide_index=True, width="stretch")


def _growth(d: Draft):
    if d.growth:
        st.dataframe(pd.DataFrame(d.growth), hide_index=True, width="stretch")
    if d.payout:
        p = d.payout
        st.caption(f"Payout in the year to {p['year']}: dividends {p['dividends']:.0%} of net income"
                   + (f", buybacks {p['buybacks']:.0%}, total {p['total']:.0%}." if p["buybacks_reported"] else
                      "; no buybacks reported.")
                   + (" A dividend-only model misses the buybacks." if p["buybacks"] > 0.05 else ""))
    st.caption("Shown as evidence only: growth rates are your judgement and are never brought in.")


def _check_card(k, body=None):
    with st.container(border=True):
        st.markdown(f":orange-badge[{k.id}] **{k.title}**")
        st.markdown(md(k.finding))
        if k.why:
            st.caption("Why it matters: " + k.why)
        if body:
            body()


def _passed(d: Draft):
    rest = [k for k in d.checks if k.status != FLAG]
    if rest:
        with st.expander(f"Passed or not checked ({len(rest)})", icon=":material/task_alt:"):
            for k in rest:
                badge = ":green-badge[passed]" if k.status == PASS else ":gray-badge[not checked]"
                st.markdown(f"{badge} **{k.id} {k.title}.** {md(k.finding)}")


# ---------------- live (not yet frozen) ----------------
def _connection_test():
    with st.expander("Connection test (do the sources answer this server?)", icon=":material/network_check:"):
        st.caption("A small request to each source. On the website, Yahoo refuses the shared server; use the app on "
                   "your computer, freeze and save the case, and open it here (decision D5 of doc 18).")
        if st.button("Test the connections", key="live_probe"):
            st_ = load_settings()
            rows = []
            for name, run in [("Yahoo (prices)", lambda: S.YahooClient(st_.user_agent, st_.timeout).chart("MSFT", "5d", "1d")),
                              ("FRED (bond yields)", lambda: S.fred_latest(
                                  "DGS10", lambda u: S.http_text(u, st_.user_agent, st_.timeout)))]:
                t = time.time()
                try:
                    run()
                    rows.append({"Source": name, "Result": "answered", "Seconds": round(time.time() - t, 1)})
                except Exception as e:  # noqa: BLE001
                    rows.append({"Source": name, "Result": f"failed: {type(e).__name__}: {str(e)[:120]}",
                                 "Seconds": round(time.time() - t, 1)})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def _live(c: CaseState):
    with st.form(wkey(c, "live_form")):
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        text = a.text_input("Ticker", value=st.session_state.get(CURRENT_KEY) or st.session_state.get(PREFILL_KEY, ""), placeholder="e.g. ITC.NS or MSFT",
                            help="Indian shares: add .NS (NSE) or .BO (BSE), for example ITC.NS. US shares: the plain "
                                 "ticker, for example MSFT.")
        go_ = b.form_submit_button("Fetch", type="primary", width="stretch")
    symbol = st.session_state.get(CURRENT_KEY)
    if go_:
        symbol = clean_ticker(text)
        if not symbol:
            st.error("That does not look like a ticker: letters, digits and . - = ^ only, up to 20 characters.")
            return
        st.session_state[CURRENT_KEY] = symbol
    if not symbol:
        _connection_test()
        return
    with st.spinner(f"Fetching {symbol} (10-20 seconds: one request at a time to each source)..."):
        d, at, raw = get_draft(symbol)
    if not d.ok:
        why = (d.sources[0]["detail"] if d.sources else "").lower()
        if "refused" in why or "limiting" in why:
            st.error(f"Yahoo refused this request for **{symbol}**. Yahoo limits shared cloud servers, such as the one "
                     "the website runs on, and the app does not get around a refusal.")
            st.info("**Use the app on your computer** (double-click `run_app.bat`): there, Yahoo answers. Freeze the "
                    "data into your case, save the case, and open it here on the website: the frozen data travels "
                    "with it (decision D5 of doc 18).", icon=":material/computer:")
        else:
            st.error(f"Could not fetch **{symbol}**. Check the ticker (Indian shares need .NS or .BO). Details below.")
        _sources(d)
        _connection_test()
        return
    name = next((v for k, v, _ in d.company if k == "Name"), symbol)
    st.header(f"{name} ({symbol})")
    age = int((time.time() - at) / 60)
    a, b = st.columns([4, 1], vertical_alignment="center")
    a.caption(f"Fetched {_when(d.fetched_at)} ({'just now' if age < 1 else f'{age} min ago'}). Yahoo figures are "
              "unofficial. In this session's memory only: not in your case yet.")
    if b.button("Fetch again", key=wkey(c, "live_refresh"), icon=":material/refresh:"):
        get_draft(symbol, refresh=True)
        st.rerun()
    with st.container(border=True):
        st.markdown("**Step 1. Freeze this data into your case**")
        st.caption("Freezing stores the data exactly as fetched in your case, so the valuation can be reproduced "
                   "later and the case can be opened on the website. It does not change any module yet.")
        ok = True
        if I.frozen(c):
            ld = c.live_data
            ok = st.checkbox(f"Replace the data frozen for {ld['symbol']} on {_when(ld['frozen_at'])}: its decisions "
                             "are cleared (anything already brought into the modules stays).", key=wkey(c, "refreeze"))
        if st.button("Freeze into my case", type="primary", key=wkey(c, "freeze"), disabled=not ok,
                     icon=":material/ac_unit:"):
            I.freeze(c, raw)
            st.session_state.pop(LIVE_MODE_KEY, None)
            st.rerun()
    with st.expander("Sources", icon=":material/dataset:", expanded=any(s["status"] != "fetched" for s in d.sources)):
        _sources(d)
    st.dataframe(pd.DataFrame(d.company, columns=["Item", "Value", "Source"]), hide_index=True, width="stretch")
    flags = d.flags
    st.subheader(f"Checks: {len(flags)} of {len(d.checks)} flagged")
    st.caption("After freezing, each flag asks for your decision and a reason.")
    for k in flags:
        _check_card(k)
    _passed(d)
    st.subheader("Proposals, with their evidence")
    if d.beta:
        _beta_table(d)
    if d.cost_of_equity:
        _capm_table(d)
    _growth(d)
    _history(d)
    _connection_test()


# ---------------- frozen: decisions and bringing figures in ----------------
def _decision_form(c: CaseState, cid: str, label: str, options: list, current: dict | None, store,
                   reason_label: str = "Your reason (required)"):
    keys = [o for o, _ in options]
    with st.form(wkey(c, "dec", cid)):
        pick = st.radio(label, keys, index=keys.index(current["choice"]) if current and current["choice"] in keys else 0,
                        format_func=lambda x: dict(options)[x], key=wkey(c, "dec_pick", cid))
        why = st.text_input(reason_label, value=(current or {}).get("reason", ""), key=wkey(c, "dec_why", cid))
        if st.form_submit_button("Save decision" if not current else "Change decision"):
            try:
                if reason_label.endswith("(required)") and not why.strip():
                    raise ValueError("Please give a reason: it goes into the report.")
                store(pick, why)
                st.rerun()
            except ValueError as err:
                st.error(str(err))
    if current:
        st.success(f"Decided: {dict(options).get(current['choice'], current['choice'])}."
                   + (f" Reason: {current['reason']}" if current.get("reason") else ""),
                   icon=":material/check_circle:")


def _checks_frozen(c: CaseState, d: Draft):
    flags = d.flags
    open_ = I.open_flags(c, d)
    st.subheader(f"Step 3. Your decisions: {len(flags) - len(open_)} of {len(flags)} flags decided")
    st.caption("Each decision needs a reason and goes into the report. An open flag stays visible there.")
    for k in flags:
        def body(k=k):
            if k.id in I.DECIDED_BY_PROPOSAL:
                dec = I.decision(c, k.id)
                st.caption("Decided with the " + ("beta" if k.id == "C2" else "D0") + " proposal in step 4.")
                if dec:
                    st.success(f"Decided: {I.choice_label(I.DECIDED_BY_PROPOSAL[k.id], dec['choice'])}. "
                               f"Reason: {dec['reason']}", icon=":material/check_circle:")
                return
            _decision_form(c, k.id, "Your decision", I.CHOICES[k.id], I.decision(c, k.id),
                           lambda ch, why, cid=k.id: I.decide(c, cid, ch, why))
        _check_card(k, body)
    _passed(d)


def _proposals_frozen(c: CaseState, d: Draft):
    st.subheader("Step 4. Proposals: choose, with a reason")
    props = c.live_data.get("proposals") or {}
    with st.container(border=True):
        st.markdown("**Beta** (calculated by the app from weekly prices)")
        if d.beta:
            _beta_table(d)
            opts = [o for o in I.PROPOSAL_CHOICES["beta"] if o[0] != "b2" or d.beta.get("short")]
            _decision_form(c, "beta", "Use", opts, props.get("beta"), lambda ch, why: I.choose(c, "beta", ch, why))
        else:
            st.write("Beta " + d.beta_note + ".")
    with st.container(border=True):
        st.markdown("**Required return on equity** (CAPM)")
        if d.cost_of_equity:
            _capm_table(d)
            r = I.chosen_r(c, d)
            if r:
                st.markdown(f"With your beta choice: **r = {r[0]:.2f}%**. It is brought into Module 7 with the "
                            "starting values (step 5), tagged *Calculated*.")
            else:
                st.caption("Choose a beta above to get the required return.")
        else:
            st.write("Required return " + d.cost_note + ".")
    with st.container(border=True):
        st.markdown("**Current dividend D0**")
        if d.d0 and d.d0["payments"]:
            st.dataframe(pd.DataFrame(d.d0["payments"], columns=["Date (ex-dividend)", "Per share"]), hide_index=True,
                         width="stretch")
            st.caption(f"Paid in the 12 months to {d.d0['to']}: {d.d0['total']:,.2f} {d.d0['currency']} per share.")
            _decision_form(c, "d0", "Use", I.PROPOSAL_CHOICES["d0"], props.get("d0"),
                           lambda ch, why: I.choose(c, "d0", ch, why))
        else:
            st.write("No dividends paid in the last 12 months (or the history could not be fetched): no D0 proposed.")
    with st.container(border=True):
        st.markdown("**WACC** (for the FCFF model)")
        _wacc(c, d, props.get("wacc"))
    with st.container(border=True):
        st.markdown("**Growth and payout history**")
        _growth(d)


def _wacc(c: CaseState, d: Draft, current: dict | None):
    p = I.wacc_proposal(c, d)
    if not p["ok"]:
        st.write("No WACC proposed: " + p["why"] + ".")
        return
    cur = p["currency"] or ""
    st.dataframe(pd.DataFrame([
        {"Part": "Cost of equity", "Value": f"{p['re']:.2f}%", "Evidence": "your beta choice: " + p["re_note"]},
        {"Part": "Pre-tax cost of debt", "Value": f"{p['rd']:.2f}%", "Evidence": p["rd_note"]},
        {"Part": "Tax rate", "Value": f"{p['tax']:.1f}%",
         "Evidence": f"income tax / pre-tax income, year to {p['year']} (the same as Module 7's)"},
        {"Part": "Equity weight", "Value": f"{p['we']:.1%}",
         "Evidence": f"market value: price {p['price']:,.2f} x {p['shares_m']:,.1f} m shares = {p['E']:,.0f} m {cur}"},
        {"Part": "Debt weight", "Value": f"{p['wd']:.1%}",
         "Evidence": f"book value {p['D']:,.0f} m {cur}: a proxy, as no market value of debt is fetched"},
        {"Part": "= WACC", "Value": f"{p['wacc']:.2f}%", "Evidence": "equity weight x cost of equity + debt weight x "
                                                                     "cost of debt x (1 - tax)"},
    ]), hide_index=True, width="stretch")
    for f in p["flags"]:
        st.warning(f, icon=":material/flag:")
    st.caption("Using it brings the WACC into the FCFF model with the starting values (step 5), tagged *Calculated*. "
               "To change one part, choose *my own* and use the WACC helper in Module 7 (the same formula).")
    _decision_form(c, "wacc", "Use", I.PROPOSAL_CHOICES["wacc"], current,
                   lambda ch, why: I.choose(c, "wacc", ch, why))


def _bring_in(p: ReadingPack, c: CaseState, d: Draft):
    st.subheader("Step 5. Bring figures into your case")
    st.caption("One button per group. Each tags what it brings: *External source (live)* for fetched figures, "
               "*Calculated* for figures derived from them. You can change anything afterwards in the module.")
    imp = c.live_data.get("imported") or {}

    def done(group):
        if group in imp:
            st.caption(f"Last brought in {_when(imp[group]['at'])}.")

    # 1 Module 1 facts
    with st.container(border=True):
        st.markdown("**Module 1: company, currency and share price**")
        fv = I.facts_values(c)
        st.dataframe(pd.DataFrame([(k.replace("_", " "), str(v)) for k, v in fv.items()], columns=["Fact", "Value"]),
                     hide_index=True, width="stretch")
        st.caption("Industry and the valuation date stay yours to enter (Yahoo's sector is refused to an honest client).")
        if st.button("Bring into Module 1", key=wkey(c, "imp_facts")):
            for k, v in fv.items():
                c.facts[k] = v
                st.session_state.pop(wkey(c, k), None)
            I.mark_imported(c, "facts")
            st.rerun()
        done("facts")
    # 2 page 11 history
    with st.container(border=True):
        st.markdown("**Page 11 and Module 7: the history table**")
        rows, units = I.history_values(c, d)
        st.caption(f"{len(d.years)} fiscal years, in {units}. Figures are copied as fetched"
                   + (" and converted at the fetched rate (your C1 decision)" if rows and "converted" in rows[0]["Note"]
                      else "")
                   + ". Years you mark under C5 or C6 are left out of page 11's ratios and trends.")
        has = any(any(v not in (None, "") for k, v in r.items() if k not in ("Line item", "Provenance", "Note"))
                  for r in c.historicals or [])
        ok = True
        if has and "history" not in imp:
            ok = st.checkbox("Replace the figures already in the history table", key=wkey(c, "imp_hist_ok"))
        if st.button("Bring into the history table", key=wkey(c, "imp_hist"), disabled=not ok):
            c.historicals = rows
            c.fundamentals = {**(c.fundamentals or {}), "units": I.HISTORY_UNITS}
            st.session_state.pop(wkey(c, "m11", "units"), None)
            replace_table(c, "historicals")
            I.mark_imported(c, "history")
            st.rerun()
        done("history")
    # 3 Module 7 starting values
    with st.container(border=True):
        st.markdown("**Module 7: starting values for your selected methods**")
        vals, skipped = I.starting_values(c, d)
        sel = selected_methods(c)
        labels = {}
        for m in R.CALCULATORS:
            for mode in R.CALCULATORS[m].modes:
                for s in R.CALCULATORS[m].specs(mode):
                    labels.setdefault(f"metric:{mode}" if s.key == "metric" else s.key, s.label)
        st.dataframe(pd.DataFrame([{"Input": labels.get(k, k), "Value": f"{v[0]:,.4f}", "Tag": v[1], "Source": v[2]}
                                   for k, v in vals.items()]), hide_index=True, width="stretch")
        for s in skipped:
            st.warning(s, icon=":material/block:")
        st.caption("Latest fiscal year only: amounts in millions, shares in millions, per-share figures in the share "
                   "price currency. Never brought in: growth rates, years of high growth, expected ROE; the WACC only "
                   "if you chose the proposal in step 4.")
        if not sel:
            st.info("Choose your methods in Module 6 first: the values go into the selected calculators only.")
            if st.button("Go to Module 6", key=wkey(c, "imp_to_m6")):
                go("m6")
                st.rerun()
        else:
            st.caption("Goes into: " + ", ".join(R.CALCULATORS[m].title for m in sel)
                       + ". Inputs already entered for these are replaced where a fetched value exists.")
            if st.button("Bring into Module 7", key=wkey(c, "imp_inputs"), type="primary"):
                written = I.apply_starting_values(c, vals, sel, lambda m, mode: R.CALCULATORS[m].specs(mode))
                for m, mode, _ in written:
                    st.session_state.pop(wkey(c, "params", m, mode), None)
                    st.session_state.pop(wkey(c, "params", m, mode) + ":base", None)
                I.mark_imported(c, "inputs", [f"{m}:{k}" for m, _, k in written])
                st.rerun()
        done("inputs")
        if "inputs" in imp and st.button("Open Module 7", key=wkey(c, "imp_to_m7"), icon=":material/arrow_forward:"):
            go("m7")
            st.rerun()


def _m(v, d=0):
    return "" if v is None else f"{v:,.{d}f}"


OFF_FIELDS = ("unit", "basis", "document", "pages", "link")


def _set_fields(c: CaseState, src: dict, sto):
    """Put the unit, basis, document, pages and link into their boxes (set in the session state: a box keeps what the
    browser last sent otherwise)."""
    st.session_state[wkey(c, "off_unit")] = src.get("unit") or sto.default_unit
    st.session_state[wkey(c, "off_basis")] = src.get("basis") or "consolidated"
    for f, k in (("document", "off_doc"), ("pages", "off_pages"), ("link", "off_link")):
        st.session_state[wkey(c, k)] = src.get(f) or ""
    st.session_state.pop(wkey(c, "off_tbl"), None)


def _read_pdf(c: CaseState, d: Draft):
    """Stage A2c-3: the app reads the report's PDF and proposes the figures; the analyst checks each line."""
    st.markdown("**Read them from the report's PDF (a draft you check)**")
    st.caption("Upload the financial-statements part of the annual report, or paste its link from the company's "
               "investor page. The app finds each line on the statement pages and fills the table below with the page "
               "it read. Nothing is used until you compare each figure with that page and tick *Checked*.")
    a, b = st.columns(2)
    up = a.file_uploader("The PDF", type=["pdf"], key=wkey(c, "off_pdf"))
    url = b.text_input("Or its link (https)", key=wkey(c, "off_pdf_url"),
                       placeholder="e.g. the consolidated financial statements on the company's site")
    if st.button("Read the PDF", key=wkey(c, "off_pdf_go"), icon=":material/plagiarism:",
                 disabled=up is None and not url.strip()):
        try:
            if up is not None:
                data, name, link = up.getvalue(), up.name, ""
            else:
                with st.spinner("Downloading the PDF..."):
                    data, name = PF.fetch_pdf(url)
                link = url.strip()
            with st.spinner("Reading the statements..."):
                rd = PF.read_statements(data)
        except ValueError as err:
            st.error(str(err))
            return
        except Exception as err:  # noqa: BLE001  (a network failure, said plainly)
            st.error(f"The PDF could not be fetched ({type(err).__name__}). Download it in your browser and upload it.")
            return
        ym = PF.match_years(rd, d.years)
        st.session_state[wkey(c, "off_draft")] = dr = {
            "rows": PF.to_rows(rd, d.years, list(O.load_settings().lines)), "unit": rd.unit, "basis": rd.basis,
            "document": name, "pages": rd.page_text, "link": link, "notes": rd.notes, "missing": rd.missing,
            "unmatched": [y for y in rd.year_ends if y not in ym], "found": len(rd.found)}
        _set_fields(c, {**O.official(c), **{k: v for k, v in dr.items() if k in OFF_FIELDS and v}}, O.load_settings())
        st.rerun()


def _official_entry(c: CaseState, d: Draft):
    sto, off = O.load_settings(), O.official(c)
    years = d.years
    _read_pdf(c, d)
    dr = st.session_state.get(wkey(c, "off_draft"))
    if dr:
        st.info(f"Read from {dr['document']} (file pages {dr['pages']}): {dr['found']} of {len(sto.lines)} lines "
                "found. **Compare each figure with the page shown, then tick Checked.**", icon=":material/fact_check:")
        for n in dr["notes"]:
            st.warning(n, icon=":material/warning:")
        if dr["missing"]:
            st.caption("Not found (type them, or leave them empty): " + ", ".join(dr["missing"]) + ".")
        if dr["unmatched"]:
            st.warning("Year ends in the PDF that the frozen data does not have, left out: " + ", ".join(dr["unmatched"])
                       + ".", icon=":material/event_busy:")
        if st.button("Discard the PDF draft", key=wkey(c, "off_pdf_drop"), icon=":material/close:"):
            st.session_state.pop(wkey(c, "off_draft"), None)
            _set_fields(c, off, sto)
            st.rerun()
    st.markdown("**Or type them**" if not dr else "**The figures read (check each line)**")
    if wkey(c, "off_doc") not in st.session_state:
        _set_fields(c, off, sto)
    a, b = st.columns(2)
    unit = a.selectbox("Unit used in the report", list(sto.units), key=wkey(c, "off_unit"),
                       help="Indian reports are usually in crore (1 crore = 10 million).")
    basis = b.radio("Basis", list(sto.bases), horizontal=True, format_func=lambda x: sto.bases[x],
                    key=wkey(c, "off_basis"))
    a, b, e = st.columns([2, 1, 2])
    doc = a.text_input("Document", placeholder="e.g. ITC Annual Report 2025-26", key=wkey(c, "off_doc"))
    pages = b.text_input("Pages", placeholder="e.g. 212-218", key=wkey(c, "off_pages"))
    link = e.text_input("Link (optional)", key=wkey(c, "off_link"))
    st.caption("Each figure as printed, in the unit chosen above. The latest year is required; one annual report "
               "gives two years. Outflows (capital expenditure, dividends) as positive amounts.")
    with st.form(wkey(c, "off_form")):
        df = pd.DataFrame(dr["rows"] if dr else O.entry_rows(c, years))
        cfg = {"Line item": st.column_config.TextColumn(disabled=True),
               "Where to find it": st.column_config.TextColumn(disabled=True)}
        for y in years:
            cfg[O.col(y)] = st.column_config.NumberColumn(O.col(y), format="%.2f")
        if dr:
            cfg["Where to find it"] = None
            cfg["Read from"] = st.column_config.TextColumn("Read from (page of the file)", disabled=True, width="large")
            cfg["Checked"] = st.column_config.CheckboxColumn("Checked", help="Tick after comparing with the page.")
        edited = st.data_editor(df.astype({O.col(y): "float64" for y in years}), key=wkey(c, "off_tbl"),
                                hide_index=True, column_config=cfg, width="stretch")
        if st.form_submit_button("Save official figures", type="primary"):
            try:
                n = O.save_figures(c, edited.to_dict("records"), years, unit=unit, basis=basis, document=doc,
                                   pages=pages, link=link, method="pdf" if dr else "typed", require_checked=bool(dr))
                st.session_state.pop(wkey(c, "off_draft"), None)
                st.session_state[wkey(c, "off_msg")] = f"{n} official figures saved."
                st.rerun()
            except ValueError as err:
                st.error(str(err))
    with st.expander("Or use the Excel template", icon=":material/table:"):
        st.download_button("Download the template", O.template_bytes(years), f"EVF_official_{d.symbol}.xlsx",
                           key=wkey(c, "off_tpl"))
        up = st.file_uploader("Upload the completed template (.xlsx)", type=["xlsx"], key=wkey(c, "off_up"))
        if up is not None and st.button("Use the uploaded figures", key=wkey(c, "off_use")):
            try:
                n = O.save_figures(c, O.read_template(up.getvalue(), years), years, unit=unit, basis=basis,
                                   document=doc, pages=pages, link=link, method="excel")
                st.session_state.pop(wkey(c, "off_tbl"), None)
                st.session_state[wkey(c, "off_msg")] = f"{n} official figures read from {up.name}."
                st.rerun()
            except ValueError as err:
                st.error(str(err))


def _official(c: CaseState, d: Draft):
    st.subheader("Step 2. Official check: compare with the annual report")
    st.caption("Yahoo's figures are a draft. Compare them with the company's official figures: for a US company "
               "fetched from its 10-K filings at SEC EDGAR; otherwise read from the annual report's PDF (you check "
               "each line) or typed. Differences above 1% are shown side by side and you choose; nothing is applied "
               "without your click.")
    off = O.official(c)
    msg = st.session_state.pop(wkey(c, "off_msg"), None)
    if msg:
        st.success(msg, icon=":material/check_circle:")
    _edgar(c, d)
    with st.expander("Enter the official figures" if not off else
                     f"Official figures: {O.source_text(c)} (saved {_when(off['saved_at'])}): change them",
                     expanded=not off, icon=":material/edit_note:"):
        _official_entry(c, d)
    if not off:
        st.info("No official check yet: the figures stay Yahoo's unofficial draft, and the report says so.",
                icon=":material/info:")
        return
    rows = O.compare(c)
    for w in O.warnings(c, rows):
        st.warning(w, icon=":material/warning:")
    cnt = {s: sum(r.status == s for r in rows) for s in O.STATUS_TEXT}
    open_ = O.open_rows(c, rows)
    cur = (c.live_data["snapshot"].get("statement_currency") or "")
    st.markdown(f"**{cnt[O.MATCH]}** match, **{cnt[O.DIFFERS]}** differ, **{cnt[O.DEFINITION]}** differ by "
                f"definition, **{cnt[O.OFFICIAL_ONLY]}** only official, **{cnt[O.NOT_ENTERED]}** not checked. "
                f"**{len(open_)}** need your choice.")
    st.dataframe(pd.DataFrame([{
        "Line": r.line, "Year to": r.year, f"Yahoo (m {cur})": _m(r.yahoo), f"Official (m {cur})": _m(r.official),
        "Gap": "" if r.gap is None else f"{r.gap:+.1%}", "Result": O.STATUS_TEXT[r.status],
        "Used": {None: ("-" if r.official is None else "Yahoo (within 1%)" if r.status == O.MATCH else
                        "Yahoo (not chosen yet)"), O.OFFICIAL: "official",
                 O.YAHOO: "Yahoo"}[(O.choice(c, r.line, r.year) or {}).get("choice")]} for r in rows]),
        hide_index=True, width="stretch")
    a, b = st.columns(2)
    if a.button("Use all official figures", key=wkey(c, "off_all"), icon=":material/done_all:",
                help="For every figure not yet decided; recorded for each, with the time. Figures where you kept "
                     "Yahoo stay as you decided."):
        O.accept_all(c, rows)
        st.rerun()
    if b.button("Remove the official figures", key=wkey(c, "off_clear"), icon=":material/delete:"):
        O.clear(c)
        st.session_state.pop(wkey(c, "off_tbl"), None)
        st.rerun()
    for r in [r for r in rows if r.status in O.NEEDS_CHOICE]:
        with st.container(border=True):
            gap = "" if r.gap is None else f" ({r.gap:+.1%})"
            st.markdown(f":orange-badge[{O.STATUS_TEXT[r.status]}] **{r.line}, year to {r.year}**: Yahoo "
                        f"{_m(r.yahoo) or 'none'}, official {_m(r.official)} (millions of {cur}){gap}")
            if r.note:
                st.caption(r.note.capitalize() + ".")
            keep = "Leave it empty, as Yahoo had it" if r.status == O.OFFICIAL_ONLY else f"Keep Yahoo's {_m(r.yahoo)}"
            _decision_form(c, "off_" + r.key, "Use", [(O.OFFICIAL, f"The official {_m(r.official)}"), (O.YAHOO, keep)],
                           O.choice(c, r.line, r.year), lambda ch, why, row=r: _choose_figure(c, row, ch, why),
                           reason_label="Your reason (required to keep Yahoo)")
    if any(r.status == O.MATCH for r in rows) and not O.applied(c):
        st.caption("Matching figures are within 1%. Use all official figures to replace Yahoo's with the exact "
                   "official ones.")
    if O.applied(c) and (c.live_data.get("imported") or {}):
        st.info("Official figures now feed the checks below. Press the step 5 buttons again to bring the corrected "
                "figures into the modules.", icon=":material/sync:")


def sec_contact() -> str | None:
    """The project's SEC contact address (decision E1), from the secrets file; never from the code."""
    try:
        v = st.secrets.get("sec_contact_email")
    except Exception:  # noqa: BLE001  (no secrets file at all)
        v = None
    v = v or os.environ.get("EVF_SEC_CONTACT")
    return v.strip() if E.valid_contact(v) else None


def _edgar(c: CaseState, d: Draft):
    sym = c.live_data["symbol"]
    if not E.is_us_symbol(sym):
        return
    with st.container(border=True):
        st.markdown("**SEC EDGAR: the figures filed in the 10-K** (US companies)")
        contact = sec_contact()
        if not contact:
            st.info("The SEC check is off: no contact address is set. The SEC asks every program for a contact "
                    "email; this project uses its own address (decision E1), kept in the secrets file and never in "
                    "the code. Until it is set, type the 10-K figures below.", icon=":material/mail_lock:")
            return
        st.caption("About 20 lines are checked: the latest filed figure for each fiscal year (a restatement in a later "
                   "10-K wins), with the filing shown. Two requests, one at a time; nothing is kept outside this case.")
        if st.button("Fetch the 10-K figures from SEC EDGAR", key=wkey(c, "off_sec"), icon=":material/account_balance:"):
            try:
                with st.spinner("Asking SEC EDGAR..."):
                    n, none = O.save_edgar(c, sym, contact, d.years, __version__)
                st.session_state.pop(wkey(c, "off_tbl"), None)
                st.session_state[wkey(c, "off_msg")] = (f"{n} official figures fetched from SEC EDGAR."
                                                        + (f" No official equivalent: {', '.join(none)}." if none else ""))
                st.rerun()
            except ValueError as err:
                st.error(str(err))
            except Exception as err:  # noqa: BLE001
                st.error(f"SEC EDGAR could not be reached ({type(err).__name__}). On the website this may mean the "
                         "SEC refuses its shared server: check on your computer, save the case, and open it here.")


def _choose_figure(c, row, pick, why):
    O.choose(c, row, pick, why)


def _frozen(p: ReadingPack, c: CaseState):
    ld = c.live_data
    d = I.case_draft(c)
    name = next((v for k, v, _ in d.company if k == "Name"), ld["symbol"])
    st.header(f"{name} ({ld['symbol']})")
    a, b = st.columns([4, 1], vertical_alignment="center")
    a.markdown(prov_badge("External source (live)") + f" Frozen in this case {_when(ld['frozen_at'])} (fetched "
               f"{_when(ld['fetched_at'])}, app {ld.get('app_version')}). Shown from the case: no new request is made.")
    if b.button("Fetch fresh data", key=wkey(c, "to_live"), icon=":material/refresh:"):
        st.session_state[LIVE_MODE_KEY] = True
        st.session_state[CURRENT_KEY] = ld["symbol"]
        st.rerun()
    with st.expander("Sources", icon=":material/dataset:"):
        _sources(d)
    st.dataframe(pd.DataFrame(d.company, columns=["Item", "Value", "Source"]), hide_index=True, width="stretch")
    _official(c, d)
    d = I.case_draft(c)                      # official figures chosen just now are used from here on
    _checks_frozen(c, d)
    _proposals_frozen(c, d)
    _bring_in(p, c, d)
    _history(d)


def render_company_data(p: ReadingPack, c: CaseState):
    st.caption("Supplementary · live company data")
    st.title(TITLE)
    st.markdown("Look up a real company, check its figures, decide on each flag and bring the figures into your "
                "case. **Nothing enters your case without a click.**")
    with st.expander("How this works (1-minute read)", icon=":material/info:"):
        for h in HOW:
            st.markdown("- " + h)
    if I.frozen(c) and not st.session_state.get(LIVE_MODE_KEY):
        _frozen(p, c)
    else:
        if I.frozen(c) and st.button("Back to the frozen data", key=wkey(c, "to_frozen"), icon=":material/ac_unit:"):
            st.session_state.pop(LIVE_MODE_KEY, None)
            st.rerun()
        _live(c)
    st.caption("Educational tool. Not investment advice.")
