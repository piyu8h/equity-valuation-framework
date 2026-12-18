"""Module 9: analyst's writing, report preview and exports."""
from __future__ import annotations

import re

import streamlit as st

from evf.analysis import CaseAnalysis
from evf.config_loader import ReadingPack
from evf.report.builder import build_report, to_markdown
from evf.report.export import to_excel, to_pdf
from evf.session.state import CaseState
from evf.ui.common import go, wkey
from evf.ui.pages_interview import module_header


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text or "case").strip("_")[:40] or "case"


def render_report(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    module_header(p, "m9")
    interp = c.interpretation
    st.subheader("Your analysis (analyst judgement)")
    st.caption("The app assembles facts, estimates and assumptions. These sections are yours: it will not invent a thesis.")
    for key, label, h in (("recommendation", "Recommendation (yours, labelled Opinion: e.g. Buy / Hold / Sell, or the "
                                             "answer to the case question)", 60),
                          ("conclusion", "Conclusion", 100)):
        interp[key] = st.text_area(label, value=interp.get(key, ""), key=wkey(c, "rep", key), height=h).strip()
    from evf.memo import memo as MEMO
    st.info("The thesis, catalysts and risks are now written in the **Investment memo** (stage A5): each claim with a "
            "number and a date, each risk tied to your Bear case. The memo is the report's first page.",
            icon=":material/article:")
    if st.button("Open the Investment memo", key=wkey(c, "rep_to_memo"), icon=":material/arrow_forward:"):
        go("memo")
        st.rerun()
    old = MEMO.earlier_text(c)
    if old:
        with st.expander("Your earlier free text (kept; printed in the report until the memo has content)",
                         icon=":material/history:"):
            for k, v in old.items():
                st.markdown(f"**{k.capitalize()}:** {v}")

    rep = build_report(p, c, an)
    if rep.draft:
        st.warning("**Draft:** " + "; ".join(rep.draft_reasons) + ".", icon=":material/edit_note:")
    name = _slug(c.company_name)
    d1, d2, d3 = st.columns(3)
    try:
        d1.download_button("Download PDF report", to_pdf(rep), f"{name}_valuation_report.pdf", "application/pdf",
                           key=wkey(c, "dl_pdf"), type="primary", icon=":material/picture_as_pdf:")
    except Exception as exc:  # noqa: BLE001
        d1.error(f"PDF could not be built: {exc}")
    try:
        d2.download_button("Download Excel workbook", to_excel(p, c, an, rep), f"{name}_valuation_workbook.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=wkey(c, "dl_xlsx"),
                           icon=":material/table_view:")
    except Exception as exc:  # noqa: BLE001
        d2.error(f"Excel could not be built: {exc}")
    d3.download_button("Download Markdown", to_markdown(rep).encode("utf-8"), f"{name}_valuation_report.md", "text/markdown",
                       key=wkey(c, "dl_md"), icon=":material/description:")
    st.caption("Labels in the report: Fact · Estimate · Assumption · Analyst judgement · Note.")
    st.subheader("Report preview")
    with st.container(border=True):
        st.markdown(to_markdown(rep))
