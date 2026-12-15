"""Page 11 (supplementary): fundamental analysis. Design: docs/11_fundamental_analysis_design.md (FA1-FA8).

The figures are the shared history table (CaseState.historicals, also shown in Module 7). Every ratio is recomputed
on each run from those figures; nothing is stored, estimated or fetched.
"""
from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from evf.data.importer import history_exclusions
from evf.config_loader import ReadingPack
from evf.fundamentals.checks import checklist_links, classification, forecast_check, history_text
from evf.fundamentals.ratios import CLOSING, MISSING, NA, NM, analyse_history, load_settings, sample_rows, is_financial_institution
from evf.session.state import CaseState
from evf.ui.common import replace_table, wkey
from evf.ui.page_valuation import historical_panel

TITLE = "Fundamental analysis (supplementary)"
UNITS = ["not stated", "units", "thousands", "millions", "billions"]
SERIES = "#257de0"
DUPONT = [("roe", "ROE (%)", True), ("tax_burden", "Tax burden", False), ("interest_burden", "Interest burden", False),
          ("ebit_margin", "EBIT margin (%)", True), ("asset_turnover", "Asset turnover", False),
          ("equity_multiplier", "Equity multiplier", False)]
LIMITS = [
    "Only the figures in the table are used. A ratio whose inputs are missing says what it needs; nothing is "
    "estimated, filled in or fetched.",
    "Ratios are described, not judged: 'rising', 'stable' or 'falling'. Whether a change is good depends on the ratio "
    "and the company, which is your judgement.",
    "Nothing here changes Module 7. The forecast check only shows how your assumptions compare with the history.",
]


def fmt(cell, unit: str) -> str:
    if cell.status == NA:
        return ""
    if cell.status == MISSING:
        return "–"
    if cell.status == NM:
        return "n/m"
    v = cell.value
    s = (f"{v:.1%}" if unit == "pct" else f"{v:,.1f}" if unit == "days" else f"{v:,.0f}" if unit == "money"
         else f"{v:,.2f}")
    return s + ("*" if cell.status == CLOSING else "")


def fmt_value(v, unit: str) -> str:
    return "-" if v is None else f"{v:.1%}" if unit == "pct" else f"{v:,.2f}"


def has_figures(c: CaseState) -> bool:
    years = load_settings().years
    return any(isinstance(r.get(y), (int, float)) and not isinstance(r.get(y), bool)
               for r in c.historicals or [] for y in years)


def _data_section(c: CaseState):
    cur = (c.facts.get("currency") or "").strip()
    a, b = st.columns([1, 2])
    units = a.selectbox("Units of the figures", UNITS, index=UNITS.index(c.fundamentals.get("units", "not stated"))
                        if c.fundamentals.get("units", "not stated") in UNITS else 0,
                        key=wkey(c, "m11", "units"))
    if units == "not stated":
        c.fundamentals.pop("units", None)
    else:
        c.fundamentals["units"] = units
    b.caption(f"Amounts in: {cur or 'currency not entered (Module 1)'}"
              + (f", {units}" if units not in ("not stated", "units") else "")
              + ". Ratios do not depend on the units, but figures such as free cash flow are shown in them.")
    historical_panel(c, expanded=True, summary=False)
    with st.expander("Load the fictional practice figures", icon=":material/school:"):
        st.caption("Kestrel Ridge Industrial Corp.: an invented company (the same one as the Module 10 practice call), "
                   "five years in USD millions, tagged 'Illustrative assumption'.")
        ok = True
        if has_figures(c):
            ok = st.checkbox("I understand this replaces the figures in the table (shared with Module 7)",
                             key=wkey(c, "m11", "sample_ok"))
        if st.button("Load practice figures", key=wkey(c, "m11", "sample"), disabled=not ok):
            c.historicals = sample_rows()[0]
            c.fundamentals["units"] = "millions"
            replace_table(c, "historicals")
            st.session_state.pop(wkey(c, "m11", "units"), None)
            st.rerun()


def _ratio_tables(fa):
    st.caption("\\* closing balance only (no opening balance to average) · – needs a missing figure · n/m not "
               "meaningful (the note says why). Trend compares the first and last year calculated.")
    tabs = st.tabs([label for _, label in load_settings().families])
    for tab, (fid, _) in zip(tabs, load_settings().families):
        with tab:
            rows = []
            for r in fa.family(fid):
                notes = list(dict.fromkeys(
                    [f"needs {', '.join(r.needs)}"] if r.needs else []) | dict.fromkeys(
                    f"{y}: {c.note}" for y, c in zip(fa.years, r.cells) if c.status == NM))
                rows.append({"Ratio": r.label, **{y: fmt(c, r.unit) for y, c in zip(fa.years, r.cells)},
                             "Trend": r.trend or "", "Note": "; ".join(notes)})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            with st.expander("How each ratio is calculated", icon=":material/function:"):
                st.markdown("\n".join(f"- **{r.label}** = {r.formula}. {r.meaning}" for r in fa.family(fid)))


def _dupont(fa):
    rows = fa.dupont()
    if not rows:
        st.info("The DuPont breakdown needs net income, pre-tax income, EBIT, revenue, total assets and book equity "
                "for at least one year.")
        return
    years = [r["year"] for r in rows]
    panels = []
    for k, label, pct in DUPONT:
        df = pd.DataFrame([{"Year": r["year"], "Value": r[k] * 100 if pct else r[k],
                            "Shown": f"{r[k]:.1%}" if pct else f"{r[k]:.3f}"} for r in rows])
        lo, hi = df["Value"].min(), df["Value"].max()
        # Each panel spans at least 10% of its level, so a tiny move (e.g. a tax burden of 0.7696 -> 0.7700)
        # looks flat instead of being stretched to fill the panel.
        mid, half = (lo + hi) / 2, max((hi - lo) / 2, abs((lo + hi) / 2) * 0.05) * 1.15
        base = alt.Chart(df).encode(
            x=alt.X("Year:N", sort=years, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Value:Q", scale=alt.Scale(domain=[mid - half, mid + half], zero=False, nice=False), title=None,
                    axis=alt.Axis(tickCount=4, format=".1f" if pct else ".2f")),
            tooltip=["Year", alt.Tooltip("Shown:N", title=label)])
        panels.append(alt.layer(base.mark_line(color=SERIES, strokeWidth=2),
                                base.mark_point(color=SERIES, filled=True, size=70))
                      .properties(width=210, height=130, title=label))
    chart = alt.concat(*panels, columns=3)
    st.markdown("**ROE and its five DuPont factors, year by year**")
    st.caption("ROE = tax burden × interest burden × EBIT margin × asset turnover × equity multiplier. Each panel "
               "has its own scale (spanning at least 10% of its level), so read the direction of each line, not "
               "its height against the others.")
    st.altair_chart(chart)
    table = [{"Year": r["year"], **{label: (f"{r[k]:.1%}" if pct else f"{r[k]:.3f}") for k, label, pct in DUPONT},
              "Check: product of factors": f"{r['five_step']:.1%}"} for r in rows]
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")


def _forecast(c: CaseState, fa):
    rows = forecast_check(c, fa)
    if not rows:
        st.info("No growth, ROE or tax-rate assumptions are entered in Module 7 for the selected methods yet. When "
                "they are, this section compares each one with the history above.")
        return
    st.dataframe(pd.DataFrame([{
        "Method": r.method, "Your assumption": r.assumption, "Value": f"{r.value:.1%}",
        "Compared with": r.compared_with,
        "History": history_text(r),
        "Position": r.position or "-", "Note": r.note} for r in rows]), hide_index=True, width="stretch")
    st.caption("'Above' or 'below' describes the gap only. A forecast can depart from history for good reasons (a new "
               "plant, a disposal); the explanation belongs in Module 8. Module 7 is never changed from here.")


def _links(p: ReadingPack, c: CaseState, fa):
    links = checklist_links(fa, p.content["checklist"])
    if not links:
        st.caption("No pattern here relates to the Module 5 checklist items C1, C2 or B9.")
        return
    st.markdown("**Patterns that relate to the Module 5 quality checklist** (descriptions, not conclusions):")
    st.markdown("\n".join(
        f"- **Check {lk.check_id}, {lk.title}:** {lk.pattern} Your Module 5 classification: "
        f"_{classification(p.content, c.facts, lk.check_id)}_." for lk in links))


def render_fundamentals(p: ReadingPack, c: CaseState):
    st.caption("Supplementary page: CFA financial-analysis ratios. It never changes the valuation.")
    st.title(f"11. {TITLE}")
    st.write("Turn the company's own figures into 32 standard ratios in eight families, see how each moved over the "
             "years, and compare your Module 7 forecast assumptions with that history.")
    with st.container(border=True):
        st.markdown("**How to read this page**")
        st.markdown("\n".join(f"- {x}" for x in LIMITS))

    st.subheader("1. The figures")
    _data_section(c)
    fa = analyse_history(c.historicals, financial_institution=is_financial_institution(c.facts),
                         excluded=history_exclusions(c))
    for i, why in sorted(history_exclusions(c).items()):
        st.info(f"{fa.years[i]}: left out of the ratios and trends, {why}. The figures stay in the table.",
                icon=":material/event_busy:")
    for w in fa.warnings:
        if w == load_settings().fi_note:
            st.info(w, icon=":material/account_balance:")
        else:
            st.warning(w, icon=":material/warning:")
    if not fa.has_data:
        st.info("Type figures into the table, upload the Excel template, or load the fictional practice figures.")
        return

    st.subheader("2. Ratios by family")
    _ratio_tables(fa)
    st.subheader("3. DuPont: why ROE moved")
    _dupont(fa)
    st.subheader("4. Forecast check: your Module 7 assumptions against the history")
    _forecast(c, fa)
    st.subheader("5. Links to the quality checklist")
    _links(p, c, fa)
