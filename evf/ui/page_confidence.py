"""Module 10 (supplementary): management confidence on an earnings call. Design: docs/09_management_confidence_design.md.

The transcript lives in CaseState.transcript (text, source, label, the user's role choices); every score is
recomputed from it on each run. Widget keys carry the case ID, so New analysis erases all of it.
"""
from __future__ import annotations

import html

import altair as alt
import pandas as pd
import streamlit as st

from evf.config_loader import ReadingPack
from evf.nlp.case_link import LIMITS, SAMPLE_SOURCE, analyse_transcript, sample_text
from evf.nlp.confidence import CATEGORY_LABELS, Score, language_notes
from evf.nlp.settings import load_config
from evf.nlp.tone import CATEGORY_LABELS as TONE_LABELS, ToneScore
from evf.nlp.transcript import ROLE_LABELS, ROLES, parse_transcript, read_transcript
from evf.session.state import CaseState
from evf.ui.common import wkey

MODULE_ID = "m10"
TITLE = "Management confidence (supplementary)"
INPUT_MODES = ["Paste the text", "Upload a file (.txt or .pdf)", "Use the fictional practice transcript"]
LABEL_TO_ROLE = {v: k for k, v in ROLE_LABELS.items()}
# Highlight tints: categorical slots 1-4 of the reference palette at low opacity (text keeps the normal ink),
# each with a letter tag so the category never depends on colour alone.
HIGHLIGHT = {"booster": ("rgba(37,125,224,0.22)", "B"), "hedge": ("rgba(244,114,48,0.24)", "H"),
             "negated": ("rgba(244,114,48,0.24)", "H"), "figure": ("rgba(0,184,148,0.22)", "F"),
             "nonanswer": ("rgba(242,166,0,0.34)", "N")}
TONE_HIGHLIGHT = {"positive": ("rgba(0,184,148,0.24)", "+"), "negative": ("rgba(232,62,90,0.22)", "−"),
                  "negated": ("rgba(232,62,90,0.22)", "−")}
SERIES = "#257de0"


def tone_text(t: ToneScore | None) -> str:
    if t is None:
        return "-"
    return t.label_text if not t.scored else f"{t.label_text} ({t.net:+.2f})"


def f1(x) -> str:
    return "-" if x is None else f"{x:.1f}"


def sgn(x) -> str:
    return "-" if x is None else f"{x:+.1f}"


# ---------------- input ----------------
def _input_form(c: CaseState, replacing: bool = False):
    t = c.transcript
    label = st.text_input("Call label (optional, e.g. 'Q3 2026 earnings call')", value=t.get("label", ""),
                          key=wkey(c, "m10", "label_new"))
    mode = st.radio("How do you want to provide the transcript?", INPUT_MODES, key=wkey(c, "m10", "mode"),
                    horizontal=True)
    text, source = None, None
    if mode == INPUT_MODES[0]:
        pasted = st.text_area("Paste the transcript", height=260, key=wkey(c, "m10", "paste"),
                              placeholder="Operator\nGood morning, and welcome to ...\n\nJane Doe -- Chief Executive Officer\n...")
        if st.button("Analyse this text", type="primary", key=wkey(c, "m10", "go_paste"), disabled=not pasted.strip()):
            text, source = pasted, "Pasted text"
    elif mode == INPUT_MODES[1]:
        up = st.file_uploader("Transcript file", type=["txt", "pdf"], key=wkey(c, "m10", "upload"))
        if st.button("Analyse this file", type="primary", key=wkey(c, "m10", "go_file"), disabled=up is None):
            try:
                text, source = read_transcript(up.getvalue(), up.name), f"File: {up.name}"
            except ValueError as exc:
                st.error(str(exc))
    else:
        st.info("An invented company, people and numbers, written for teaching. It shows the full layout: "
                "safe-harbour notice, prepared remarks, Q&A, and a mix of confident and cautious answers.",
                icon=":material/school:")
        if st.button("Load the practice transcript", type="primary", key=wkey(c, "m10", "go_sample")):
            text, source = sample_text(), SAMPLE_SOURCE
            label = label or "Q3 2026 earnings call (fictional)"
    if text is not None:
        parsed = parse_transcript(text, load_config())
        if not parsed.turns:
            st.error("No speakers could be found in this text. The app looks for speaker names on their own line "
                     "('Jane Doe -- Chief Executive Officer', 'Operator') or at the start of a line ('Jane Doe: ...'). "
                     "Check that the transcript keeps its speaker names, then try again.")
            return
        c.transcript = {"text": text, "source": source, "label": label.strip(), "roles": {}}
        for k in [k for k in st.session_state if k.startswith(wkey(c, "m10", "roles"))]:
            del st.session_state[k]
        st.rerun()
    if replacing:
        st.caption("Analysing a new transcript replaces the current one and your role choices.")


def _manage(c: CaseState):
    t = c.transcript
    words = len(t["text"].split())
    st.markdown(f"**Transcript:** {html.escape(t.get('label') or 'no label')} · {t.get('source', '')} · "
                f"{words:,} words")
    with st.expander("Replace or remove this transcript", icon=":material/swap_horiz:"):
        _input_form(c, replacing=True)
        st.divider()
        sure = st.checkbox("I understand this removes the transcript and my role choices from this case",
                           key=wkey(c, "m10", "rm_ok"))
        if st.button("Remove the transcript", key=wkey(c, "m10", "rm"), disabled=not sure):
            c.transcript = {}
            st.rerun()


# ---------------- roles ----------------
def _roles_editor(c: CaseState, parsed) -> dict:
    """Editable role table (decision N3). Returns the user's choices that differ from detection."""
    t = c.transcript
    detected = parsed.detected_roles()
    ek = wkey(c, "m10", "roles")
    bk = ek + ":base"
    if ek not in st.session_state or bk not in st.session_state:
        rows = [{"Speaker": sp.name, "Role used": ROLE_LABELS[(t.get("roles") or {}).get(sp.name, sp.role)],
                 "Detected as": ROLE_LABELS[sp.role], "Why": sp.reason, "Turns": sp.turns, "Words": sp.words}
                for sp in parsed.speakers.values()]
        st.session_state[bk] = pd.DataFrame(rows, columns=["Speaker", "Role used", "Detected as", "Why", "Turns", "Words"])
    edited = st.data_editor(
        st.session_state[bk], key=ek, hide_index=True, num_rows="fixed",
        disabled=["Speaker", "Detected as", "Why", "Turns", "Words"],
        column_config={"Role used": st.column_config.SelectboxColumn(
            "Role used", options=[ROLE_LABELS[r] for r in ROLES], required=True,
            help="Change a role if the app got it wrong. 'Not sure' leaves that speaker out of the scores.")})
    chosen = {}
    for rec in edited.to_dict("records"):
        role = LABEL_TO_ROLE.get(rec["Role used"], "unknown")
        if role != detected.get(rec["Speaker"]):
            chosen[rec["Speaker"]] = role
    t["roles"] = chosen
    return chosen


# ---------------- results ----------------
def _chart(ta):
    r = ta.result
    rows = [{"Question": f"Q{a.pair.number}", "n": a.pair.number, "Index": round(a.score.index, 1),
             "Band": a.score.band_label, "Analyst": a.pair.analyst, "Answered by": ", ".join(a.pair.answerers)}
            for a in r.scored_answers]
    if not rows:
        return
    df = pd.DataFrame(rows)
    x = alt.X("Question:N", sort=[d["Question"] for d in rows], title="Q&A answers in call order",
              axis=alt.Axis(labelAngle=0))
    # Band thresholds are named on the axis itself, so no text sits inside the plot to collide with the data.
    y = alt.Y("Index:Q", scale=alt.Scale(domain=[0, 100]), title="Confidence index",
              axis=alt.Axis(values=[0, 40, 70, 100], grid=False, labelExpr=(
                  "datum.value == 70 ? '70 confident' : datum.value == 40 ? '40 mixed' : datum.label")))
    bands = pd.DataFrame({"y": [40, 70]})
    layers = [
        alt.Chart(bands).mark_rule(color="#9c9c9c", strokeWidth=1, opacity=0.5).encode(y="y:Q"),
        alt.Chart(df).mark_line(color=SERIES, strokeWidth=2).encode(x=x, y=y),
        alt.Chart(df).mark_point(color=SERIES, filled=True, size=110, opacity=1).encode(
            x=x, y=y, tooltip=["Question", "Index", "Band", "Analyst", "Answered by"]),
    ]
    if r.remarks and r.remarks.scored:
        rm = pd.DataFrame({"y": [r.remarks.index], "t": [f"Prepared remarks: {r.remarks.index:.1f}"]})
        layers.append(alt.Chart(rm).mark_rule(color=SERIES, strokeDash=[6, 4], strokeWidth=1.5).encode(
            y="y:Q", tooltip=[alt.Tooltip("t:N", title="Dashed line")]))
    st.markdown("**Confidence index of each scored Q&A answer**")
    st.caption("Dashed line: the prepared remarks" + (f" ({r.remarks.index:.1f})" if r.remarks and r.remarks.scored
               else "") + ". Grey lines: band limits at 40 and 70. Hover a point for its details.")
    st.altair_chart(alt.layer(*layers).properties(height=240), width="stretch")


def _answer_table(ta):
    rows = []
    for a in ta.result.answers:
        s = a.score
        rows.append({"Q": a.pair.number, "Analyst": a.pair.analyst, "Answered by": ", ".join(a.pair.answerers) or "-",
                     "Words": s.words, "Index": None if s.index is None else round(s.index, 1),
                     "Band": s.band_label or s.note, "C1 certainty": round(s.c1, 1), "C2 specificity": round(s.c2, 1),
                     "C3 responsiveness": None if s.c3 is None else round(s.c3, 1), "C4 non-answers": round(s.c4, 1),
                     "Key words used": f"{len(s.keys_used)} of {len(s.key_words)}",
                     "Tone": tone_text(ta.tone.answers[len(rows)]) if ta.tone else "-"})
    df = pd.DataFrame(rows)
    for col in ("Index", "C3 responsiveness"):               # blank, not "None", where a part does not apply
        df[col] = pd.to_numeric(df[col], errors="coerce")
    st.dataframe(df, hide_index=True, width="stretch")


def highlighted(text: str, s, tone: bool = False) -> str:
    """HTML of the text with each matched word or phrase tinted and tagged (B, H, N, F; or + and − for tone).
    All text is escaped."""
    out, pos = [], 0
    colours, names = (TONE_HIGHLIGHT, TONE_LABELS) if tone else (HIGHLIGHT, CATEGORY_LABELS)
    for m in sorted(s.matches, key=lambda m: m.start):
        if m.start < pos:
            continue
        tint, tag = colours[m.category]
        out.append(html.escape(text[pos:m.start]))
        out.append(f'<span title="{html.escape(names[m.category])}" style="background:{tint};'
                   f'border-radius:3px;padding:0 2px">{html.escape(text[m.start:m.end])}'
                   f'<sup style="font-size:0.65em;opacity:0.75;margin-left:1px">{tag}</sup></span>')
        pos = m.end
    out.append(html.escape(text[pos:]))
    return "".join(out).replace("\n", "<br>")


def _points(s: Score, has_question: bool):
    cfg = load_config()
    w = cfg.weights
    if not s.scored:
        st.info(s.note or "Not scored.")
        return
    per = 100 / s.words
    rows = [("Starting point", "", f"{w['base']:.0f}"),
            ("C1 Certainty", f"{w['certainty_multiplier']:g} x ({s.boosters} boosters - {s.hedges} hedges) per 100 words "
             f"= {w['certainty_multiplier'] * (s.boosters - s.hedges) * per:+.1f}, kept within ±{w['certainty_cap']:g}", sgn(s.c1)),
            ("C2 Specificity", f"{w['specificity_multiplier']:g} x {s.figures} figures/periods per 100 words "
             f"= {w['specificity_multiplier'] * s.figures * per:+.1f}, kept within 0..{w['specificity_cap']:g}", sgn(s.c2))]
    if has_question:
        rows.append(("C3 Responsiveness", f"used {len(s.keys_used)} of {len(s.key_words)} key words of the question"
                     + (f" ({', '.join(s.keys_used)})" if s.keys_used else ""), sgn(s.c3)))
    else:
        rows.append(("C3 Responsiveness", "not applicable to remarks (no question)", "-"))
    rows.append(("C4 Non-answers", f"{s.nonanswers} non-answer phrase(s), {w['nonanswer_points']:g} points each, "
                 f"at most {w['nonanswer_cap']:g}", sgn(s.c4)))
    rows.append(("Index", "kept within 0..100", f"{s.index:.1f} ({s.band_label})"))
    st.dataframe(pd.DataFrame(rows, columns=["Part", "How it was worked out", "Points"]), hide_index=True,
                 width="stretch")


def _answer_view(c: CaseState, ta):
    r = ta.result
    options = (["remarks"] if r.remarks else []) + [a.pair.number for a in r.answers]
    if not options:
        return
    default = r.revisit[0].pair.number if r.revisit else options[0]

    by_no = {a.pair.number: a for a in r.answers}

    def label(o):
        if o == "remarks":
            return "Prepared and closing remarks"
        a = by_no[o]
        return f"Q{o}: {a.pair.analyst} -> {', '.join(a.pair.answerers) or 'no answer'} ({f1(a.score.index)})"
    pick = st.selectbox("Choose what to read", options, index=options.index(default), format_func=label,
                        key=wkey(c, "m10", "view"))
    show_tone = st.radio("Highlight", ["Confidence words", "Tone words"], horizontal=True,
                         key=wkey(c, "m10", "hl")) == "Tone words"
    if show_tone:
        pairs = (("positive", "Positive word"), ("negative", "Negative word (incl. negated positive)"))
        legend = " ".join(f'<span style="background:{TONE_HIGHLIGHT[k][0]};border-radius:3px;padding:0 4px">'
                          f'{html.escape(name)} <sup>{TONE_HIGHLIGHT[k][1]}</sup></span>' for k, name in pairs)
    else:
        legend = " ".join(f'<span style="background:{HIGHLIGHT[k][0]};border-radius:3px;padding:0 4px">'
                          f'{html.escape(name)} <sup>{HIGHLIGHT[k][1]}</sup></span>'
                          for k, name in (("booster", "Booster"), ("hedge", "Hedge (incl. negated booster)"),
                                          ("nonanswer", "Non-answer phrase"), ("figure", "Figure or period")))
    st.markdown(legend, unsafe_allow_html=True)
    if pick == "remarks":
        s, text, q = r.remarks, ta.call.remarks_text, None
        ts = ta.tone.remarks if ta.tone else None
    else:
        a = by_no[pick]
        s, text, q = a.score, a.pair.answer, a.pair.question
        ts = ta.tone.answers[r.answers.index(a)] if ta.tone else None
        st.markdown(f"**Question ({html.escape(a.pair.analyst)}):**")
        st.markdown(f"<blockquote>{html.escape(q).replace(chr(10), '<br>')}</blockquote>", unsafe_allow_html=True)
        st.markdown(f"**Answer ({html.escape(', '.join(a.pair.answerers) or 'none recorded')}):**")
    with st.container(border=True, height=320 if len(text) > 1500 else "content"):
        st.markdown(highlighted(text, ts if show_tone and ts else s, tone=show_tone and ts is not None)
                    if text else "_No text._", unsafe_allow_html=True)
    if show_tone:
        if ts is not None:
            st.markdown(f"**Tone:** {ts.summary()}. Net tone = (positive − negative) / (positive + negative); "
                        "above +0.2 reads positive, below −0.2 negative.")
    else:
        _points(s, q is not None)


def render_confidence(p: ReadingPack, c: CaseState):
    st.caption("Supplementary module: not part of the Reading 17 valuation process, and it never changes the valuation.")
    st.title(f"10. {TITLE}")
    st.write("Provide an earnings-call transcript. The app splits it into management's prepared remarks and the Q&A, "
             "then scores how **confident management's language** is in each answer: how certain, specific and "
             "direct the words are. Every point of the score comes from a listed word or rule that you can see. "
             "Separately, it reads the **tone**: whether the news is told as good or bad.")
    with st.container(border=True):
        st.markdown("**Read this first: what the score does and does not mean**")
        st.markdown("\n".join(f"- {x}" for x in LIMITS))

    if not (c.transcript.get("text") or "").strip():
        st.subheader("Provide a transcript")
        st.caption("Use only transcripts you have access to. The text is held in this browser session only. It is "
                   "erased by New analysis, and included in a saved case file only if you choose Save.")
        _input_form(c)
        return

    _manage(c)
    cfg = load_config()
    parsed = parse_transcript(c.transcript["text"], cfg)

    st.subheader("1. Who is speaking")
    st.caption("Roles were detected automatically. Check them: a wrong role changes the scores. Change any role in "
               "the 'Role used' column.")
    _roles_editor(c, parsed)
    ta = analyse_transcript(c.transcript, cfg)
    unknown = [n for n, r in ta.roles.items() if r == "unknown"]
    if unknown:
        st.warning(f"Not scored until you choose a role: {', '.join(unknown)}.", icon=":material/help:")
    for wmsg in ta.parsed.warnings + ta.call.warnings:
        st.warning(wmsg)

    r = ta.result
    st.subheader("2. Summary")
    m1, m2, m3 = st.columns(3)
    rm = r.remarks
    m1.metric("Prepared and closing remarks", f1(rm.index) if rm and rm.scored else "-",
              help="Scripted text read by management. Responsiveness (C3) does not apply.")
    m1.caption(rm.band_label if rm and rm.scored else "no remarks to score")
    m2.metric(f"Q&A answers (average of {len(r.scored_answers)})", f1(r.qa_index),
              help="Each scored answer counts equally.")
    m2.caption(f"{len(r.answers)} question(s) found")
    m3.metric("Gap: Q&A minus remarks", sgn(r.gap), help="Negative = the unscripted answers use less confident "
              "language than the scripted remarks.")
    m3.caption("compare with this company's earlier calls")
    if ta.tone:
        t1, t2, t3 = st.columns(3)
        t1.markdown(f"**Tone:** {ta.tone.remarks.summary() if ta.tone.remarks else '-'}")
        t2.markdown(f"**Tone:** {ta.tone.qa.summary() if ta.tone.qa else '-'}")
        t3.caption("Tone (good or bad news) is separate from confidence (how certain the words are): "
                   "'margins will fall to 11%' is confident and negative.")
    if r.gap is not None and r.gap <= -15:
        st.info("The answers use noticeably less confident language than the prepared remarks. That is common, "
                "because scripted text is polished in advance, but a large gap is worth comparing with earlier calls "
                "and following up on the answers listed below.", icon=":material/lightbulb:")
    for n in r.notes:
        st.caption(n)

    if r.answers:
        st.subheader("3. Answer by answer")
        _chart(ta)
        _answer_table(ta)
        if r.revisit:
            st.markdown("**Answers to revisit** (lowest scores first; these describe wording, not intent):")
            st.markdown("\n".join(
                f"- **Q{a.pair.number}** ({a.pair.analyst} -> {', '.join(a.pair.answerers)}): {f1(a.score.index)}, "
                f"{a.score.band_label.lower()}; " + "; ".join(language_notes(a.score)) for a in r.revisit))
    st.subheader("4. Read an answer with its words highlighted")
    _answer_view(c, ta)
