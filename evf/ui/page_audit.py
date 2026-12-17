"""The Thesis audit page (stage A9a, docs/23): challenges to the conclusion, and the analyst's answers."""
from __future__ import annotations

import streamlit as st

from evf.analysis import CaseAnalysis
from evf.audit import auditor as A
from evf.config_loader import ReadingPack
from evf.session.state import CaseState
from evf.ui.common import go, wkey

ICON = {A.UNANSWERED: ":material/help:", A.EARLIER: ":material/update:", "Rebutted": ":material/gavel:",
        "Conceded": ":material/handshake:", "Answered": ":material/check:"}


def render_audit(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    st.header("Thesis audit")
    rules = A.load_rules()
    st.caption("The auditor tries to disprove your conclusion. Each challenge comes from a written rule "
               "(config/audit/rules.yaml) applied to this case's own numbers, so the same case always gives the same "
               "challenges. Answer each one: **rebut** it with evidence and its source, or **concede** it and say "
               "what you changed. Every challenge and answer is printed in the report, conceded ones included. The "
               "auditor never changes a number and never says buy or sell.")
    items = A.review(c, an, pack=p)
    om = A.open_material(items)
    answered = [i for i in items if not i.open]
    st.markdown(f"**{len(items)} challenges:** {len(om)} material unanswered, "
                f"{sum(1 for i in items if i.open and i.challenge.level == A.MINOR)} minor unanswered, "
                f"{len(answered)} answered.")
    if om:
        st.warning(f"While {len(om)} material challenge{'s remain' if len(om) > 1 else ' remains'} unanswered, the "
                   "report stays marked DRAFT and a call cannot be recorded.", icon=":material/gavel:")
    else:
        st.success("Every material challenge has an answer.", icon=":material/verified:")
    msg = st.session_state.pop(wkey(c, "aud", "msg"), None)
    if msg:
        st.success(msg, icon=":material/check:")

    for i in sorted(items, key=lambda x: (not x.open, x.challenge.level != A.MATERIAL)):
        _challenge(c, i, rules)

    gone = A.past(c, items)
    if gone:
        with st.expander(f"Earlier challenges no longer raised ({len(gone)})", icon=":material/history:"):
            for a in gone:
                st.markdown(f"- **{a['key']}** ({a['state']}, {a['at'][:16].replace('T', ' ')} UTC): "
                            f"{a['challenge']}  \n  Your answer: {a['evidence'] or a['change']}")
    if st.button("Back to Module 8", key=wkey(c, "aud", "m8"), icon=":material/arrow_back:"):
        go("m8")
        st.rerun()


def _challenge(c: CaseState, i: A.Item, rules: A.Rules):
    ch = i.challenge
    label = f"{ch.rule} {ch.title} · {ch.level} · {i.state}"
    with st.expander(label, expanded=i.open and ch.level == A.MATERIAL, icon=ICON.get(i.state)):
        st.markdown(ch.text)
        st.markdown(f"**Question:** {ch.question}")
        st.caption(f"From: {ch.source}. Rule {ch.rule} in config/audit/rules.yaml.")
        if i.answer:
            a = i.answer
            when = a["at"][:16].replace("T", " ") + " UTC"
            if i.state == A.EARLIER:
                st.info(f"Answered on {when} for earlier numbers: \"{a['challenge']}\". The numbers have moved, so "
                        "answer again; the earlier answer stays on record.", icon=":material/update:")
            st.markdown(f"**Latest answer ({A.KINDS[a['kind']].lower()}, {when}):** "
                        + (a["evidence"] + (f" *Source: {a['source']}*" if a["source"] else "") if a["kind"] != A.CONCEDE
                           else f"Changed: {a['change']}"))
        with st.form(wkey(c, "aud", "f", ch.key), clear_on_submit=True):
            if ch.rule == "T14":
                kind = A.ANSWER
                ev = st.text_input("Your disclosure", placeholder="No holdings; no trading in the last 12 months.")
                src = chg = ""
            else:
                kind = st.radio("Your answer", [A.REBUT, A.CONCEDE], horizontal=True,
                                format_func={A.REBUT: "Rebut: it does not apply, and here is why",
                                             A.CONCEDE: "Concede: it applies, and this is what I changed"}.get)
                ev = st.text_area(f"Evidence (for a rebuttal, at least {rules.limits['rebuttal_min_words']:g} words)",
                                  height=80)
                src = st.text_input("Source of the evidence (document, page, link or dataset, with its date)")
                chg = st.text_input("What you changed, or will change, in the case (for a concession)")
            if st.form_submit_button("Add this answer" if i.answer else "Save answer", icon=":material/save:"):
                try:
                    A.answer(c, ch, kind, evidence=ev or "", source=src or "", change=chg or "", rules=rules)
                except ValueError as e:
                    st.error(str(e), icon=":material/error:")
                else:
                    st.session_state[wkey(c, "aud", "msg")] = f"Answer to {ch.rule} ({ch.title}) saved."
                    st.rerun()
