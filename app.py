"""Equity Valuation Intelligence Framework - Streamlit entry point.

Run with:  streamlit run app.py   (or double-click run_app.bat on Windows)
"""
from __future__ import annotations

import streamlit as st

from evf.analysis import analyse
from evf.interview import flow
from evf.ui.common import case, pack
from evf.ui.page_confidence import render_confidence
from evf.ui.page_fundamentals import render_fundamentals
from evf.ui.page_combined import render_combined
from evf.ui.page_company_data import render_company_data
from evf.ui.page_interpret import render_interpretation
from evf.ui.page_log import render_decision_log
from evf.ui.page_track import render_track_record
from evf.ui.page_guide import render_guide
from evf.ui.page_methods import render_methods
from evf.ui.page_report import render_report
from evf.ui.page_valuation import render_valuation
from evf.ui.pages_interview import render_interview_module
from evf.ui.sidebar import render_sidebar

st.set_page_config(page_title="Equity Valuation Framework", page_icon=":material/query_stats:", layout="wide")


def main():
    p = pack()
    c = case()
    module = c.nav.get("module", "m1")

    # Render the current page first so this run's answers are captured, then the sidebar reflects them.
    main_area = st.container()
    with main_area:
        if module in ("m1", "m2", "m3", "m4", "m5"):
            render_interview_module(p, c, module)
        elif module == "m6":
            render_methods(p, c)
        elif module == "m7":
            render_valuation(p, c)
        elif module in ("m8", "m9"):
            an = analyse(p, c)
            (render_interpretation if module == "m8" else render_report)(p, c, an)
        elif module == "m10":
            render_confidence(p, c)          # supplementary; outside the Reading 17 modules list
        elif module == "m11":
            render_fundamentals(p, c)        # supplementary; shares the history table with Module 7
        elif module == "m12":
            render_combined(p, c, analyse(p, c, with_sensitivity=False))   # supplementary; reads all of the above
        elif module == "data":
            render_company_data(p, c)        # live company data (A2a): read-only, never changes the case
        elif module == "log":
            render_decision_log(p, c)        # decision log (A7a): reads the case, never changes a value
        elif module == "calls":
            render_track_record(p, c)        # recorded calls and reviews (A7b): never changes a value
        elif module == "memo":
            from evf.ui.page_memo import render_memo
            render_memo(p, c, analyse(p, c, with_sensitivity=False))     # Investment memo (A5a): your words, checked
        elif module == "audit":
            from evf.ui.page_audit import render_audit
            render_audit(p, c, analyse(p, c, with_sensitivity=False))   # Thesis audit (A9a): answers only
        elif module == "guide":
            from evf.ui.sidebar import module_states
            an = analyse(p, c, with_sensitivity=False)
            render_guide(p, c, an, module_states(p, c, an))   # worked-case guide (A7c): never changes a value
    flow.prune_hidden(p, c.facts)
    render_sidebar(p, c, analyse(p, c, with_sensitivity=False))


main()
