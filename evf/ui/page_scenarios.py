"""Module 7, section "Scenarios" (stage A3a, docs/21): Bear / Base / Bull with the evidence beside each driver."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from evf.scenarios import scenarios as S
from evf.session.state import CaseState
from evf.ui.common import money, wkey

COLS = ["Driver", "Base (Module 7)", "Evidence", "Bear", "Bear reason", "Bull", "Bull reason"]


def _frame(c: CaseState, used: dict, ev: dict) -> pd.DataFrame:
    st_ = S.stored(c)
    rows = []
    for did, uses in used.items():
        d = S.BY_ID[did]
        row = {"Driver": d.label, "Base (Module 7)": S.base_text(d, uses), "Evidence": ev[did].range_text}
        for scn in S.SCENARIOS:
            e = (st_.get(scn) or {}).get(did) or {}
            row[S.NAMES[scn]] = e.get("value")
            row[f"{S.NAMES[scn]} reason"] = e.get("reason", "")
        rows.append(row)
    return pd.DataFrame(rows, columns=COLS)


def scenarios_panel(c: CaseState):
    st.subheader("Scenarios: Bear, Base and Bull")
    st.caption("One Bear and one Bull for the whole case, shared by every method, so 'Bear' means the same world in "
               "each model. Base is your inputs above, unchanged. Type a Bear and a Bull value for each driver with a "
               "reason; the evidence is shown beside it, never filled in. A value outside the evidence is allowed and "
               f"is labelled '{S.BEYOND}'. Leave a box empty to keep the Base value.")
    used = S.drivers_in_use(c)
    if not used:
        st.info("None of the selected methods has a growth, duration, required return, WACC or ROE input, so there "
                "is nothing to put in a scenario. Multiples get scenarios with stage A4.", icon=":material/info:")
        return
    ev = S.evidence(c)
    with st.expander("The evidence for each driver", icon=":material/fact_check:"):
        for did, e in ev.items():
            st.markdown(f"**{S.BY_ID[did].label}**: {e.range_text}")
            for line in e.lines:
                st.markdown(f"- {line}")
        st.markdown("**Not yet available**")
        for g in S.GAPS:
            st.markdown(f"- {g}")

    key = wkey(c, "scen", "tbl")
    df = _frame(c, used, ev)
    edited = st.data_editor(
        df, key=key, hide_index=True, use_container_width=True, num_rows="fixed",
        disabled=["Driver", "Base (Module 7)", "Evidence"],
        column_config={"Bear": st.column_config.NumberColumn("Bear", help="Percent as typed (8 = 8%); years as a "
                                                             "whole number", format="%.2f"),
                       "Bull": st.column_config.NumberColumn("Bull", format="%.2f"),
                       "Bear reason": st.column_config.TextColumn("Bear reason", width="large"),
                       "Bull reason": st.column_config.TextColumn("Bull reason", width="large")})
    if st.button("Save scenarios", key=wkey(c, "scen", "save"), icon=":material/save:"):
        ids = list(used)
        entries = {scn: {} for scn in S.SCENARIOS}
        for i, row in edited.reset_index(drop=True).iterrows():
            for scn in S.SCENARIOS:
                v = row[S.NAMES[scn]]
                entries[scn][ids[i]] = {"value": None if pd.isna(v) else float(v),
                                        "reason": row[f"{S.NAMES[scn]} reason"] or ""}
        try:
            n = S.save(c, entries)
        except ValueError as e:
            st.error(str(e), icon=":material/error:")
        else:
            st.session_state.pop(key, None)
            st.session_state[wkey(c, "scen", "msg")] = f"{n} scenario values saved."
            st.rerun()
    msg = st.session_state.pop(wkey(c, "scen", "msg"), None)
    if msg:
        st.success(msg, icon=":material/check:")

    stored = S.stored(c)
    beyond = [f"{S.NAMES[scn]} {S.BY_ID[did].label}" for scn in S.SCENARIOS
              for did, e in (stored.get(scn) or {}).items() if e.get("beyond")]
    if beyond:
        st.warning(f"Saved {S.BEYOND}: " + ", ".join(beyond) + ". Each is printed with its reason in the report.",
                   icon=":material/report:")

    cur = c.facts.get("currency") or ""
    rows = []
    for mv in S.values(c):
        rows.append([mv.title + (f" ({mv.note})" if mv.note else "")]
                    + [money(mv.values[k], cur) if mv.values[k] is not None else (mv.errors[k] or "-")
                       for k in ("bear", "base", "bull")])
    st.markdown("**Value per share in each scenario** (after the adjustments above, where they apply; never averaged "
                "across methods)")
    st.dataframe(pd.DataFrame(rows, columns=["Method", "Bear", "Base", "Bull"]), hide_index=True,
                 use_container_width=True)
    if c.facts.get("market_price"):
        st.caption(f"Market price: {money(c.facts['market_price'], cur)}"
                   + (f" on {c.facts['market_price_date']}" if c.facts.get("market_price_date") else ""))
    flags = S.checks(c)
    if flags:
        st.markdown(f"**Checks** ({len(flags)} flags; they never change a number)")
        for f in flags:
            st.warning(f"**{S.KIND_LABELS[f.kind]}.** {f.text}", icon=":material/flag:")
    else:
        st.caption("Checks: no flags.")
