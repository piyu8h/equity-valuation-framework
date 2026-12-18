"""Sidebar: case header, New Analysis (with confirmation), progress, unresolved items, Save/Load."""
from __future__ import annotations

import streamlit as st

from evf.analysis import CaseAnalysis
from evf.config_loader import ReadingPack
from evf.examples import build_case, load_examples
from evf.interview import flow
from evf.session.state import (CaseState, install_loaded_case, load_case_bytes, reset_session, save_case_bytes)
from evf.ui.common import STATUS_ICON, go, wkey
from evf.ui.page_fundamentals import has_figures

CONFIRM_KEY = "confirm_reset"  # not case data; deleted by the reset itself


@st.cache_resource
def practice_examples() -> dict:
    return load_examples("reading17")


def _module_state(p: ReadingPack, c: CaseState, an: CaseAnalysis, mid: str) -> str:
    if mid in flow.INTERVIEW_MODULES:
        state = flow.module_status(p, mid, c.facts).state
        if mid == "m6":
            if an.stale_selection:
                return "stale"
            if state == "complete" and not c.selection:
                return "in_progress"
        return state
    if mid == "m7":
        if not an.outcomes:
            return "not_started"
        return "complete" if all(o.result.ok for o in an.outcomes.values()) else "in_progress"
    if mid == "m8":
        i = c.interpretation
        return "complete" if i.get("point_estimate") is not None and i.get("approach_rationale") else (
            "in_progress" if i else "not_started")
    if mid == "m9":
        i = c.interpretation
        return "complete" if i.get("conclusion") and i.get("thesis") else ("in_progress" if i.get("thesis") or i.get("conclusion") else "not_started")
    return "not_started"


def module_states(p: ReadingPack, c: CaseState, an: CaseAnalysis) -> dict:
    return {m["id"]: _module_state(p, c, an, m["id"]) for m in p.modules}


def render_sidebar(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    sb = st.sidebar
    sb.markdown("### Equity Valuation Framework")
    sb.caption("CFA L2 Reading 17 · Applications and Processes")
    sb.markdown(f"**Case:** {c.company_name or '_new case_'}  \n<small>Case ID {c.case_id}</small>", unsafe_allow_html=True)

    # ---- New Analysis (FR-R.1, R.2)
    if not st.session_state.get(CONFIRM_KEY):
        if sb.button("New analysis", type="primary", icon=":material/restart_alt:", width="stretch", key="btn_new"):
            if c.is_empty():
                reset_session(st.session_state)
            else:
                st.session_state[CONFIRM_KEY] = True
            st.rerun()
    else:
        sb.warning(f"Erase **all** data for **{c.company_name or 'the current case'}** (answers, assumptions, inputs, "
                   "results, report, transcript and uploaded files) and start a new analysis? This cannot be undone unless you saved the case.")
        sb.download_button("Save this case first (optional)", save_case_bytes(c), f"EVF_case_{c.case_id}.json",
                           "application/json", key="btn_save_before_reset", icon=":material/save:", width="stretch")
        a, b = sb.columns(2)
        if a.button("Yes, erase", type="primary", key="btn_confirm_reset"):
            reset_session(st.session_state)
            st.rerun()
        if b.button("Cancel", key="btn_cancel_reset"):
            st.session_state.pop(CONFIRM_KEY, None)
            st.rerun()

    # ---- Progress (FR-0.6)
    sb.markdown("#### Progress")
    current_step = None
    for m in p.modules:
        ps = m["process_step"]
        if ps != current_step:
            sb.caption(f"Step {ps}: {p.interview['process_steps'][ps]}" + (" + 2: forecast" if m["id"] == "m7" else ""))
            current_step = ps
        state = _module_state(p, c, an, m["id"])
        label = f"{STATUS_ICON[state]}  {m['number']}. {m['title']}"
        if sb.button(label, key=wkey(c, "nav", m["id"]), width="stretch",
                     type="primary" if c.nav.get("module") == m["id"] else "secondary"):
            go(m["id"])
            st.rerun()
    sb.caption("Supplementary (not part of Reading 17; never changes the valuation)")
    m10_state = "complete" if (c.transcript.get("text") or "").strip() else "not_started"
    if sb.button(f"{STATUS_ICON[m10_state]}  10. Management confidence", key=wkey(c, "nav", "m10"), width="stretch",
                 type="primary" if c.nav.get("module") == "m10" else "secondary"):
        go("m10")
        st.rerun()
    m11_state = "complete" if has_figures(c) else "not_started"
    if sb.button(f"{STATUS_ICON[m11_state]}  11. Fundamental analysis", key=wkey(c, "nav", "m11"), width="stretch",
                 type="primary" if c.nav.get("module") == "m11" else "secondary"):
        go("m11")
        st.rerun()
    parts = sum([any(o.result.ok for o in an.outcomes.values()), has_figures(c),
                 bool((c.transcript.get("text") or "").strip())])
    m12_state = "complete" if parts >= 2 and c.combined.get("seen") else "in_progress" if parts >= 2 else "not_started"
    if sb.button(f"{STATUS_ICON[m12_state]}  12. Combined view", key=wkey(c, "nav", "m12"), width="stretch",
                 type="primary" if c.nav.get("module") == "m12" else "secondary"):
        go("m12")
        st.rerun()
    sb.caption("○ not started · ◐ in progress · ● complete · ◑ has open items · ⚠ needs revisiting")

    # ---- Unresolved (FR-0.3)
    unresolved = an.unresolved
    with sb.expander(f"Unresolved assumptions ({len(unresolved)})", icon=":material/help:"):
        if not unresolved:
            st.write("None.")
        for u in unresolved:
            mod = p.module(u["module"]) if u["module"] != "?" else None
            st.markdown(f"- {'**' if u['critical'] else ''}{u['label']}{'**' if u['critical'] else ''}: {u['status']}"
                        + (f" (Module {mod['number']})" if mod else ""))
    from evf.memo import memo as MEMO
    n_flags = len(MEMO.check(c)) if MEMO.has_content(c) else 0      # an empty memo is "to do", not flags
    if sb.button(f"Investment memo ({n_flags} flags)" if n_flags else "Investment memo", key=wkey(c, "nav", "memo"),
                 width="stretch", icon=":material/article:",
                 type="primary" if c.nav.get("module") == "memo" else "secondary",
                 help="One page: your claims, catalysts, risks and triggers, each with a number and a date"):
        go("memo")
        st.rerun()
    from evf.audit import auditor as AUD
    n_open = len(AUD.open_material(AUD.review(c, an, pack=p)))
    if sb.button(f"Thesis audit ({n_open} open)" if n_open else "Thesis audit", key=wkey(c, "nav", "audit"),
                 width="stretch", icon=":material/gavel:",
                 type="primary" if c.nav.get("module") == "audit" else "secondary",
                 help="Challenges to your conclusion, each from a written rule; answer each before the report is final"):
        go("audit")
        st.rerun()
    if sb.button("Worked case guide", key=wkey(c, "nav", "guide"), width="stretch", icon=":material/checklist:",
                 type="primary" if c.nav.get("module") == "guide" else "secondary",
                 help="Every judgement a real case needs, with its evidence (ITC, Microsoft, HDFC Bank)"):
        go("guide")
        st.rerun()
    if sb.button("Decision log", key=wkey(c, "nav", "log"), width="stretch", icon=":material/history_edu:",
                 type="primary" if c.nav.get("module") == "log" else "secondary",
                 help="Every judgement, override and choice, with its reason and date"):
        go("log")
        st.rerun()
    if sb.button(f"Track record ({len(c.calls)})", key=wkey(c, "nav", "calls"), width="stretch",
                 icon=":material/timeline:", type="primary" if c.nav.get("module") == "calls" else "secondary",
                 help="Recorded calls and their reviews at 3, 6 and 12 months"):
        go("calls")
        st.rerun()
    if an.alerts:
        with sb.expander(f"Consistency checks ({len(an.alerts)})", icon=":material/rule:"):
            for a in an.alerts:
                st.markdown(f"- {a['text']}")

    # ---- Practice cases (fictional; always loaded into a fresh case)
    with sb.expander("Practice cases (fictional)", icon=":material/school:"):
        exs = practice_examples()
        pick = st.selectbox("Choose a practice case", list(exs), format_func=lambda k: exs[k]["title"], key=wkey(c, "ex_pick"))
        ok = True
        if not c.is_empty():
            ok = st.checkbox(f"I understand this erases the current case ({c.company_name or 'unnamed'})", key=wkey(c, "ex_ok"))
        if st.button("Load practice case", key=wkey(c, "ex_load"), disabled=not ok, width="stretch"):
            install_loaded_case(st.session_state, build_case(p, exs[pick]))
            st.rerun()
        opens = {"m12": "page 12 (combined view), with the practice call and figures loaded"}.get(
            (exs[pick].get("extras") or {}).get("open_at"), "Module 6")
        st.caption(f"Invented companies and numbers, tagged 'Illustrative assumption'. Opens at {opens}.")

    # ---- Real company (live data), stages A2a-A2b
    with sb.expander("Real company (live data)", icon=":material/travel_explore:"):
        st.caption("Look up a real company (for example ITC.NS or MSFT): figures fetched, checked and shown with their "
                   "sources. Nothing enters your case without a click.")
        if st.button("Open Company data", key=wkey(c, "nav", "data"), width="stretch",
                     type="primary" if c.nav.get("module") == "data" else "secondary"):
            go("data")
            st.rerun()

    # ---- Save / Load (FR-R.7)
    with sb.expander("Save or load a case", icon=":material/save:"):
        st.caption("Nothing is stored by the app. 'Save' downloads a file to your computer; 'Load' replaces the current case.")
        st.download_button("Save case to file", save_case_bytes(c), f"EVF_case_{c.case_id}.json", "application/json",
                           key=wkey(c, "save"), icon=":material/download:", width="stretch")
        up = st.file_uploader("Load a saved case (.json)", type=["json"], key=wkey(c, "load"))
        if up is not None:
            try:
                loaded = load_case_bytes(up.getvalue())
                if st.button("Replace the current case with this file", key=wkey(c, "load_go"), type="primary"):
                    install_loaded_case(st.session_state, loaded)
                    st.rerun()
            except ValueError as exc:
                st.error(str(exc))
            except Exception:  # noqa: BLE001
                st.error("This file could not be read as a saved case.")
    sb.caption("Educational tool. Not investment advice.")
