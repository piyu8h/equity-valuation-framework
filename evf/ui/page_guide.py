"""Stage A7c: the worked-case guide page. Reads the case; never sets or proposes a value."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from evf.analysis import CaseAnalysis
from evf.config_loader import ReadingPack
from evf.session.state import CaseState
from evf.track import guide as G
from evf.ui.common import go, wkey

ICON = {G.DONE: "✓ done", G.OPEN: "◑ open", G.TODO: "○ to do", G.YOURS: "→ your step"}


def _notes(n: dict):
    st.markdown(f"**Why it is a good worked case:** {n['why']}  \n**Methods it exercises:** {n['methods']}")
    st.markdown("**What to watch, and the judgement each asks of you:**")
    for w in n["watch"]:
        st.markdown(f"- {w}")
    st.markdown(f"**Official figures:** {n['official']}"
                + (f" [Where to find them]({n['official_link']})" if n.get("official_link") else ""))
    st.caption(n["publish"])


def render_guide(p: ReadingPack, c: CaseState, an: CaseAnalysis, states: dict):
    from evf.ui.page_company_data import PREFILL_KEY
    st.caption("Supplementary · worked cases (stage A7c)")
    st.title("Worked case guide")
    st.markdown("Every judgement a real case needs, in order, with where its evidence is. **Every value is yours:** "
                "the guide points at evidence and checks consistency; it never sets or proposes a value.")
    sym = (c.live_data or {}).get("symbol")
    n = G.notes_for(sym)
    if n:
        st.subheader(f"{n['name']}: notes for this case")
        _notes(n)
    else:
        st.subheader("The worked cases")
        if sym:
            st.info(f"This case is {sym}, not one of the worked cases: the checklist below still applies.",
                    icon=":material/info:")
        for s, cn in G.companies().items():
            with st.expander(f"{cn['name']} ({s})", icon=":material/menu_book:"):
                _notes(cn)
                if not sym and st.button(f"Start with {cn['name']}: open Company data", key=wkey(c, "guide_go", s),
                                         icon=":material/arrow_forward:"):
                    st.session_state[PREFILL_KEY] = s          # typed into the ticker box; you press Fetch
                    go("data")
                    st.rerun()
    st.subheader("Checklist")
    steps = G.checklist(p, c, states)
    st.dataframe(pd.DataFrame([{"Part": s.part, "Judgement or step": s.what, "Where": s.where_label,
                                "Status": ICON[s.status], "Detail": s.detail} for s in steps]),
                 hide_index=True, width="stretch",
                 column_config={"Judgement or step": st.column_config.TextColumn(width="large")})
    nxt = next((s for s in steps if s.status in (G.TODO, G.OPEN) and s.where), None)
    if nxt and st.button(f"Next: {nxt.where_label}", key=wkey(c, "guide_next"), type="primary",
                         icon=":material/arrow_forward:"):
        go(nxt.where)
        st.rerun()
    st.subheader("Consistency")
    issues = G.consistency(c)
    if not issues:
        st.success("Nothing inconsistent found between Module 7 and your Company data choices.",
                   icon=":material/check_circle:")
    for i in issues:
        st.warning(i, icon=":material/rule:")
    st.caption("These compare your inputs with your own earlier choices. A difference can be right: then the note "
               "should say why. The guide never changes a value.")
