"""Company data (live), stage A2a: fetch a real company, run the checks, show proposals with their evidence.

READ-ONLY: nothing on this page changes the case (bringing figures in is stage A2b). Fetched data is held in this
browser session's memory only (protocol P3): never written to disk, never shared between users, and erased by
New analysis like everything else. Design: docs/18_a2_live_data_design.md.
"""
from __future__ import annotations

import time

import pandas as pd
import streamlit as st

from evf.config_loader import ReadingPack
from evf.data import sources as S
from evf.data.draft import FLAG, PASS, Draft, build_draft
from evf.data.fetch import clean_ticker, fetch_company
from evf.data.settings import load_settings
from evf.session.state import CaseState
from evf.ui.common import wkey
from evf.ui.page_combined import md

TITLE = "Company data (live)"
MEMORY_KEY = "live_data"          # {symbol: {"at": epoch seconds, "raw": dict}}; not case data, erased by reset
CURRENT_KEY = "live_data_current"
HOW = [
    "**Read-only for now (stage A2a).** Nothing on this page enters your case. Bringing figures into the case, with "
    "a button for each group, comes in the next stage (A2b).",
    "**Sources.** Prices, statements and dividends from Yahoo Finance through the yfinance library: *unofficial*, "
    "free, and sometimes wrong, which is why the checks exist. 10-year government bond yields from FRED (US Federal "
    "Reserve data). Equity risk premiums from Damodaran's annual table, stored with its date.",
    "**Honest requests.** The app names itself to every source and never disguises itself as a web browser. Yahoo "
    "refuses its company-summary figures (its own beta, book value per share, sector) to such a client, and the app "
    "accepts that: it calculates beta itself and works from the statements.",
    "**On the website, Yahoo refuses.** Yahoo limits shared cloud servers like the website's, so live company data "
    "works with the app on your computer (`run_app.bat`). Bond yields (FRED) work on both.",
    "**Checks flag, never correct.** Ten checks built from the real-data audit (doc 16) show what needs your decision. "
    "No number is changed or filled in.",
    "**Proposals, not defaults.** Beta, the required return, the current dividend and growth history are shown with "
    "their evidence. You decide what to use.",
    "**Nothing is stored.** Fetched data is kept in this browser session's memory for up to an hour, never written to "
    "disk and never shared with other users. *New analysis* erases it.",
    "Educational tool. Not investment advice.",
]


def memory() -> dict:
    return st.session_state.setdefault(MEMORY_KEY, {})


def get_draft(symbol: str, refresh: bool = False, fetcher=None) -> tuple[Draft, float]:
    """The draft for a ticker: from this session's memory if fetched within keep_minutes, else fetched now."""
    st_ = load_settings()
    mem = memory()
    hit = mem.get(symbol)
    if refresh or not hit or time.time() - hit["at"] > st_.keep_minutes * 60:
        raw = (fetcher or fetch_company)(symbol, st_)
        hit = mem[symbol] = {"at": time.time(), "raw": raw}
    return build_draft(hit["raw"], st_), hit["at"]


def _fmt(v, d=2):
    return "-" if v is None else f"{v:,.{d}f}"


def _sources(d: Draft):
    df = pd.DataFrame([{"Source": s["Source"], "Status": s["status"], "Detail": s["detail"], "Link": s["link"] or None}
                       for s in d.sources])
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")})


def _checks(c: CaseState, d: Draft):
    flags = d.flags
    st.subheader(f"Checks: {len(flags)} of {len(d.checks)} need your decision")
    st.caption("Each flag will need your answer when figures are brought into the case (next stage), or it stays "
               "visible in the report. Checks never change a number.")
    for k in flags:
        with st.container(border=True):
            st.markdown(f":orange-badge[{k.id}] **{k.title}**")
            st.markdown(md(k.finding))
            if k.why:
                st.caption("Why it matters: " + k.why)
            if k.then:
                st.caption("Your choice in the next stage: " + k.then)
    rest = [k for k in d.checks if k.status != FLAG]
    if rest:
        with st.expander(f"Passed or not checked ({len(rest)})", icon=":material/task_alt:"):
            for k in rest:
                badge = ":green-badge[passed]" if k.status == PASS else ":gray-badge[not checked]"
                st.markdown(f"{badge} **{k.id} {k.title}.** {md(k.finding)}")


def _history(d: Draft):
    st.subheader("Statements: draft for the page 11 history table")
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


def _proposals(d: Draft):
    st.subheader("Proposals, with their evidence")
    st.caption("Proposals, never defaults: in the next stage you accept, change or reject each one, with a reason.")
    with st.container(border=True):
        st.markdown("**Beta** (calculated by the app)")
        if d.beta:
            sh = d.beta.get("short")
            st.dataframe(pd.DataFrame([
                {"Measure": "5-year weekly beta", "Value": _fmt(d.beta["beta"]),
                 "Evidence": f"{d.beta['n']} weeks against the {d.beta['index']}, {d.beta['from']} to {d.beta['to']}"},
                {"Measure": "Standard error", "Value": _fmt(d.beta["se"]),
                 "Evidence": "about 95% range: " + f"{d.beta['beta'] - 2 * d.beta['se']:.2f} to "
                             f"{d.beta['beta'] + 2 * d.beta['se']:.2f}"},
                {"Measure": "R²", "Value": _fmt(d.beta["r2"]), "Evidence": "share of weekly moves the index explains"},
                {"Measure": "2-year weekly beta", "Value": _fmt(sh["beta"]) if sh else "-",
                 "Evidence": "recent period, for comparison"},
                {"Measure": "Adjusted beta (Blume)", "Value": _fmt(d.beta["adjusted"]),
                 "Evidence": "0.67 x 5-year beta + 0.33: pulls towards 1"}]), hide_index=True, width="stretch")
        else:
            st.write("Beta " + d.beta_note + ".")
    with st.container(border=True):
        st.markdown("**Required return on equity** (CAPM)")
        k = d.cost_of_equity
        if k:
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
        else:
            st.write("Required return " + d.cost_note + ".")
    a, b = st.columns(2)
    with a.container(border=True):
        st.markdown("**Current dividend D0** (paid in the last 12 months)")
        if d.d0 and d.d0["payments"]:
            st.markdown(f"**{d.d0['total']:,.2f} {d.d0['currency']}** per share, from {len(d.d0['payments'])} "
                        f"payment(s) in the 12 months to {d.d0['to']}:")
            st.dataframe(pd.DataFrame(d.d0["payments"], columns=["Date (ex-dividend)", "Per share"]), hide_index=True,
                         width="stretch")
        else:
            st.write("No dividends paid in the last 12 months.")
    with b.container(border=True):
        st.markdown("**Growth and payout history**")
        if d.growth:
            st.dataframe(pd.DataFrame(d.growth), hide_index=True, width="stretch")
        if d.payout:
            p = d.payout
            st.caption(f"Payout in the year to {p['year']}: dividends {p['dividends']:.0%} of net income"
                       + (f", buybacks {p['buybacks']:.0%}, total {p['total']:.0%}." if p["buybacks_reported"] else
                          "; no buybacks reported.")
                       + (" A dividend-only model misses the buybacks." if p["buybacks"] > 0.05 else ""))


def _connection_test():
    with st.expander("Connection test (do the sources answer this server?)", icon=":material/network_check:"):
        st.caption("A small request to each source. On the website, Yahoo may refuse the shared server; if so, use "
                   "the app on your computer, save the case and load it here (decision D5 of doc 18).")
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


def render_company_data(p: ReadingPack, c: CaseState):
    st.caption("Supplementary · stage A2a · read-only")
    st.title(TITLE)
    st.markdown("Look up a real company: the app fetches its figures, checks them and proposes inputs with their "
                "evidence. **Nothing here changes your case yet.**")
    with st.expander("How this works (1-minute read)", icon=":material/info:"):
        for h in HOW:
            st.markdown("- " + h)
    with st.form(wkey(c, "live_form")):
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        text = a.text_input("Ticker", value=st.session_state.get(CURRENT_KEY, ""), placeholder="e.g. ITC.NS or MSFT",
                            help="Indian shares: add .NS (NSE) or .BO (BSE), for example ITC.NS. US shares: the plain "
                                 "ticker, for example MSFT.")
        go_ = b.form_submit_button("Fetch", type="primary", width="stretch")
    symbol = st.session_state.get(CURRENT_KEY)
    refresh = False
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
        d, at = get_draft(symbol, refresh=refresh)
    if not d.ok:
        why = (d.sources[0]["detail"] if d.sources else "").lower()
        if "refused" in why or "limiting" in why:
            st.error(f"Yahoo refused this request for **{symbol}**. Yahoo limits shared cloud servers, such as the one "
                     "the website runs on, and the app does not get around a refusal.")
            st.info("**Use the app on your computer** (double-click `run_app.bat`): there, Yahoo answers. From the next "
                    "stage (A2b), a case saved on your computer carries its fetched figures, so you can open it here on "
                    "the website (decision D5 of doc 18).", icon=":material/computer:")
        else:
            st.error(f"Could not fetch **{symbol}**. Check the ticker (Indian shares need .NS or .BO). Details below.")
        _sources(d)
        _connection_test()
        return
    name = next((v for k, v, _ in d.company if k == "Name"), symbol)
    st.header(f"{name} ({symbol})")
    age = int((time.time() - at) / 60)
    a, b = st.columns([4, 1], vertical_alignment="center")
    a.caption(f"Fetched {d.fetched_at[:16].replace('T', ' ')} UTC ({'just now' if age < 1 else f'{age} min ago'}). "
              "Yahoo figures are unofficial. Kept in this session's memory only.")
    if b.button("Fetch again", key=wkey(c, "live_refresh"), icon=":material/refresh:"):
        get_draft(symbol, refresh=True)
        st.rerun()
    with st.expander("Sources", icon=":material/dataset:", expanded=any(s["status"] != "fetched" for s in d.sources)):
        _sources(d)
    st.dataframe(pd.DataFrame(d.company, columns=["Item", "Value", "Source"]), hide_index=True, width="stretch")
    _checks(c, d)
    _history(d)
    _proposals(d)
    _connection_test()
    st.caption("Educational tool. Not investment advice.")
