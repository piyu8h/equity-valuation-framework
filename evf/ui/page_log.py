"""The decision log (A7a, docs/20 F6): every judgement, override, assumption and choice in one dated table."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from evf.config_loader import ReadingPack
from evf.session.state import CaseState
from evf.track import log as L
from evf.ui.common import go, wkey


def render_decision_log(p: ReadingPack, c: CaseState):
    st.title("Decision log")
    st.caption("Every judgement, override, assumption and choice in this case, with its reason and when it was made. "
               "Built from what the case records; nothing here changes a value. It also appears in the report.")
    entries = L.decision_log(p, c)
    if not entries:
        st.info("No decisions recorded yet. They appear here as you answer, choose methods, enter judgements "
                "(growth, required return, WACC) and conclude.")
        return
    n_open, n_undated = L.open_count(entries), L.undated_count(entries)
    st.markdown(f"**{len(entries)}** entries: **{n_open}** open (no answer or no reason yet)"
                + (f", {n_undated} without a recorded date" if n_undated else "") + ".")
    areas = sorted({e.area.split(" (")[0] for e in entries})
    pick = st.multiselect("Show", areas, default=areas, key=wkey(c, "log_areas"))
    only_open = st.toggle("Only open entries", key=wkey(c, "log_open"))
    rows = [e.row() for e in entries if e.area.split(" (")[0] in pick
            and (not only_open or e.decision.startswith("OPEN") or e.reason.startswith("OPEN"))]
    st.dataframe(pd.DataFrame(rows, columns=L.COLUMNS), hide_index=True, width="stretch",
                 column_config={"Area": st.column_config.TextColumn(width=165),
                                "Item": st.column_config.TextColumn(width=250),
                                "Decision": st.column_config.TextColumn(width=175),
                                "When": st.column_config.TextColumn(width=125)})
    st.caption("Long text is cut to fit: hover over a cell, or use the table's full-screen button, to read it all.")
    if n_undated:
        st.caption(f"'{L.NO_DATE}': entered before dates were kept (16 December 2026), or loaded from a practice case. "
                   "No date is invented; the entry gets one the next time it is changed.")
    if any(e.reason.startswith("no note") for e in entries):
        st.caption("A judgement with 'no note' has no stated reason: add one in Module 7's Note / source column.")
    if st.button("Open the report (Module 9)", key=wkey(c, "log_to_m9"), icon=":material/arrow_forward:"):
        go("m9")
        st.rerun()
