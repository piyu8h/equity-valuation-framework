"""Page 12 (supplementary): the combined view. Design: docs/12_combined_view_design.md (C1-C8).

Everything shown is rebuilt from the case by evf.combined.view on each run. The page stores only the user's own
choices in CaseState.combined: topic moves and readings. It never writes to Modules 1-11.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from evf.analysis import CaseAnalysis
from evf.combined.view import OTHER, CombinedView, Pointer, build_combined, load_combined_settings, place_question
from evf.config_loader import ReadingPack
from evf.fundamentals.checks import history_text
from evf.session.state import CaseState
from evf.ui.common import go, money, wkey
from evf.ui.page_fundamentals import fmt

TITLE = "Combined view (supplementary)"
HEADLINE = ["revenue_growth", "ebit_margin", "roe", "ocf_to_net_income", "net_debt_to_ebitda"]
READINGS = {"": "Not answered", "consistent": "Consistent", "in tension": "In tension",
            "not relevant": "Not relevant"}
LIMITS = [
    "The three parts measure different things: your valuation, the company's past figures, and the words used on "
    "one call. Agreement between them is not proof, and disagreement is not an error.",
    "Pointers describe a pattern and ask a question. They never say that a value is wrong, that a stock is cheap or "
    "dear, or anything about management's intent.",
    "There is **no combined score**, and nothing on this page changes a value. Your readings are your own words and "
    "go into the report as such.",
    "Language scores are rough (see the limits in Module 10). This is a learning tool, not investment advice.",
]


def md(text: str) -> str:
    """Plain text made safe for st.markdown: '$' would otherwise start a formula, '*' and '_' change the style."""
    return (text or "").replace("\\", "\\\\").replace("$", "\\$").replace("*", "\\*").replace("_", "\\_")


def conf_text(v) -> str:
    return "-" if v is None else f"{v:.0f}"


def _nav(label: str, module: str, c: CaseState, key: str):
    if st.button(label, key=wkey(c, "m12", "go", key), icon=":material/arrow_forward:"):
        go(module)
        st.rerun()


# ---------------- the three cards ----------------
def _cards(c: CaseState, v: CombinedView):
    cur = c.facts.get("currency") or ""
    a, b, d = st.columns(3)
    with a.container(border=True):
        st.markdown("**Your conclusion** (Modules 7-8)")
        val = v.valuation
        if not val.present:
            st.caption("No valuation yet: select methods in Module 6 and enter inputs in Module 7.")
        elif val.has_conclusion:
            st.metric("Concluded value per share", money(val.point, cur))
            st.caption(val.approach or "")
            st.markdown(f"Market price: **{money(val.price, cur)}**" if val.price else "No market price (Module 1).")
            if val.mispricing is not None:
                st.markdown(f"Perceived mispricing: **{val.mispricing:+.1%}**")
        else:
            st.markdown("No conclusion yet. Method values:")
            st.markdown("\n".join(f"- {t}: {money(x, cur)}" for _, t, _, x in val.methods))
            st.caption("Pointer P7 needs your Module 8 conclusion.")
            _nav("Module 8", "m8", c, "m8")
    with b.container(border=True):
        st.markdown("**The figures** (page 11)")
        fa = v.figures
        if not fa.has_data:
            st.caption("No figures yet.")
            _nav("Page 11", "m11", c, "m11")
        else:
            lines = []
            for rid in HEADLINE:
                r = fa.ratios[rid]
                latest = r.latest
                lines.append(f"- {r.label}: {fmt(latest, r.unit) if latest else '-'}"
                             + (f" ({r.trend})" if r.trend else ""))
            st.markdown("\n".join(lines))
            pos = [f.position for f in v.forecast if f.position]
            if pos:
                st.caption(f"Forecast check: {pos.count('above')} above, {pos.count('within')} within, "
                           f"{pos.count('below')} below the history.")
    with d.container(border=True):
        st.markdown("**Management's language** (Module 10)")
        ta = v.language
        if ta is None or not v.parts["language"]:
            st.caption("No transcript analysed yet.")
            _nav("Module 10", "m10", c, "m10")
        else:
            r, t = ta.result, ta.tone
            rm = r.remarks
            st.markdown(
                f"- Remarks: confidence **{conf_text(rm.index if rm and rm.scored else None)}**, tone "
                f"{t.remarks.label_text.lower() if t and t.remarks else '-'}\n"
                f"- Q&A: confidence **{conf_text(r.qa_index)}**, tone {t.qa.label_text.lower() if t and t.qa else '-'}\n"
                f"- Gap (Q&A minus remarks): **{'-' if r.gap is None else f'{r.gap:+.1f}'}**")
            st.caption("Confidence: how certain the words are (0-100). Tone: whether the news is told as good or bad.")


# ---------------- readings ----------------
def _reading(c: CaseState, p: Pointer):
    store = c.combined.setdefault("readings", {})
    cur = store.get(p.key, {})
    opts = list(READINGS)
    choice = st.radio("Your reading", opts, format_func=READINGS.get, horizontal=True,
                      index=opts.index(cur.get("choice", "")) if cur.get("choice", "") in opts else 0,
                      key=wkey(c, "m12", "rd", p.key))
    note = st.text_input("Your note (optional, one line)", value=cur.get("note", ""), key=wkey(c, "m12", "nt", p.key))
    if choice or note.strip():
        store[p.key] = {"choice": choice, "note": note.strip()}
    else:
        store.pop(p.key, None)


def _pointer(c: CaseState, p: Pointer):
    with st.container(border=True):
        st.markdown(f":material/lightbulb: **{p.id}** · {md(p.text)}")
        _reading(c, p)


# ---------------- topics ----------------
def _overview(v: CombinedView):
    rows = []
    for t in v.topics:
        tone = t.tone
        rows.append({
            "Topic": t.label,
            "Questions": ", ".join(f"Q{a.number}" for a in t.answers) or "-",
            "Confidence": conf_text(t.confidence),
            "Tone": "-" if tone is None else tone.label_text if not tone.scored else f"{tone.label_text} ({tone.net:+.2f})",
            "Pointers": ", ".join(p.id for p in t.pointers) or "-",
            "Your assumptions": "; ".join(sorted({f"{a.assumption.split(' (')[0]} {a.position}"
                                                  for a in t.assumptions if a.position})) or "-",
            "Figures": "; ".join(f"{r.label}: {r.trend}" for r in t.ratios[:2] if r.trend) or "-"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def _topic(c: CaseState, v: CombinedView, t):
    head = f"{t.label} ({len(t.answers)} question{'s' if len(t.answers) != 1 else ''})" + \
        (f" · pointers {', '.join(p.id for p in t.pointers)}" if t.pointers else "")
    with st.expander(head, expanded=bool(t.pointers)):
        st.markdown("**What management said**")
        if not t.answers:
            st.caption("No analyst question on this topic.")
        for a in t.answers:
            by = {"question": "question words", "answer": "answer words", "you": "your choice",
                  "none": "no topic words"}[a.placed_by]
            tone = "-" if a.tone is None else a.tone.summary()
            st.markdown(f"**Q{a.number}** ({md(a.analyst)}; placed by {by}"
                        + (f": {', '.join(a.words)}" if a.words else "") + f"): _{md(' '.join(a.question.split()))}_  \n"
                        f"Confidence {conf_text(a.confidence.index)}"
                        + (f" ({a.confidence.band_label.lower()})" if a.confidence.scored else " (too short to score)")
                        + f" · tone: {tone}")
            st.caption(md(" ".join(a.answer.split())) or "No answer recorded.")
        if t.id == OTHER:
            return
        st.markdown("**What the figures show**")
        if t.ratios:
            years = v.figures.years
            st.dataframe(pd.DataFrame([{"Ratio": r.label, **{y: fmt(cell, r.unit) for y, cell in zip(years, r.cells)},
                                        "Trend": r.trend or ""} for r in t.ratios]),
                         hide_index=True, width="stretch")
        else:
            st.caption("No figures (page 11).")
        st.markdown("**What you assumed** (Module 7, against this topic's history)")
        if t.assumptions:
            st.dataframe(pd.DataFrame([{"Assumption": a.assumption.split(" (")[0], "Value": f"{a.value:.1%}",
                                        "Position": a.position or "-", "Compared with": a.compared_with,
                                        "History": history_text(a), "Method": a.method} for a in t.assumptions]),
                         hide_index=True, width="stretch")
        else:
            st.caption("No Module 7 assumption is compared with this topic's ratios.")
        for p in t.pointers:
            _pointer(c, p)


def _moves(c: CaseState, v: CombinedView):
    ta = v.language
    if ta is None or not ta.result.answers:
        return
    st_ = load_combined_settings()
    ids = [t.id for t in st_.topics] + [OTHER]
    moves = c.combined.setdefault("topics", {})
    before = dict(moves)
    with st.expander("Move a question to another topic", icon=":material/swap_horiz:"):
        st.caption("The app places each question by its words (the question first, then the answer). If it got one "
                   "wrong, choose the topics here. Leave it empty to put a question under Other questions.")
        for ar in ta.result.answers:
            pr = ar.pair
            auto = place_question(pr.question, pr.answer, st_)[0]
            now = moves.get(str(pr.number), auto)
            got = st.multiselect(f"Q{pr.number}: {' '.join(pr.question.split())[:90]}", ids, default=now,
                                 format_func=st_.label, key=wkey(c, "m12", "mv", pr.number))
            if sorted(got or [OTHER]) == sorted(auto):
                moves.pop(str(pr.number), None)
            else:
                moves[str(pr.number)] = list(got)
        if moves and st.button("Use the automatic placement for all questions", key=wkey(c, "m12", "mv_reset")):
            moves.clear()
            for k in [k for k in st.session_state if k.startswith(wkey(c, "m12", "mv"))]:
                del st.session_state[k]
            st.rerun()
    if not moves:
        c.combined.pop("topics", None)
    if moves != before:
        st.rerun()                      # the topic table above was drawn with the old placement


# ---------------- page ----------------
def render_combined(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    st.caption("Supplementary page: lines up the valuation, the figures and management's language. It never changes "
               "a value.")
    st.title(f"12. {TITLE}")
    st.write("Your conclusion, the company's own figures and how management talked, side by side and **topic by "
             "topic**. Where a listed pattern appears, a pointer names its evidence and asks you a question. Your "
             "answers are optional and go into the report as your words.")
    with st.container(border=True):
        st.markdown("**How to read this page**")
        st.markdown("\n".join(f"- {x}" for x in LIMITS))

    v = build_combined(p, c, an)
    _cards(c, v)
    if not v.ready:
        st.info("This page needs at least two of the three parts. Still missing: " + "; ".join(v.missing) + ".",
                icon=":material/info:")
        return
    c.combined["seen"] = True

    st.subheader("1. Topic by topic")
    _overview(v)
    for t in v.topics:
        _topic(c, v, t)
    _moves(c, v)

    st.subheader("2. The whole call and the valuation")
    if v.call_pointers:
        for ptr in v.call_pointers:
            _pointer(c, ptr)
    else:
        st.caption("No whole-call or valuation pointer applies"
                   + ("" if v.valuation.has_conclusion else " (P7 needs your Module 8 conclusion)") + ".")
    if not c.combined.get("readings"):
        c.combined.pop("readings", None)
