"""Generic question renderer: one config 'step' = one screen."""
from __future__ import annotations

from datetime import date

import streamlit as st

from evf.config_loader import ReadingPack
from evf.interview import flow
from evf.session.state import CaseState
from evf.ui.common import as_float, learn_panel, source_badge, table_editor, wkey


def _set(c: CaseState, fact: str, value):
    if value is None or (isinstance(value, str) and value.strip() == "") or (isinstance(value, list) and not value):
        c.facts.pop(fact, None)
    else:
        c.facts[fact] = value.strip() if isinstance(value, str) else value


def render_field(p: ReadingPack, c: CaseState, step: dict, f: dict):
    fact, label, kind = f["fact"], f.get("label", f["fact"]), f["type"]
    if f.get("required"):
        label += " *"
    k = wkey(c, fact)
    cur = c.facts.get(fact)
    if kind == "text":
        _set(c, fact, st.text_input(label, value=cur or "", key=k, help=f.get("help")))
    elif kind == "textarea":
        _set(c, fact, st.text_area(label, value=cur or "", key=k, height=90, help=f.get("help")))
    elif kind == "number":
        v = st.number_input(label, value=as_float(cur), key=k, format="%.4f", placeholder="Leave empty if not applicable")
        _set(c, fact, v)
    elif kind == "date":
        d = date.fromisoformat(cur) if isinstance(cur, str) and cur else None
        v = st.date_input(label, value=d, key=k, format="YYYY-MM-DD")
        _set(c, fact, v.isoformat() if v else None)
    elif kind == "radio":
        options = [o["value"] for o in f["options"]] + (["unknown"] if f.get("dk") else [])
        labels = {o["value"]: o["label"] for o in f["options"]}
        labels["unknown"] = "I don't know"
        idx = options.index(cur) if cur in options else None
        v = st.radio(label, options, index=idx, format_func=lambda x: labels.get(x, x), key=k)
        _set(c, fact, v)
        if v == "unknown":
            st.warning("Recorded as an **unresolved assumption**. Read the explanation below, then answer if you can, "
                       "or continue and come back later.", icon=":material/help:")
            learn_panel(p, step.get("learn", []), expanded=True, title="Explanation of the concept")
    elif kind == "multiselect":
        options = [o["value"] for o in f["options"]]
        labels = {o["value"]: o["label"] for o in f["options"]}
        v = st.multiselect(label, options, default=[x for x in (cur or []) if x in options],
                           format_func=lambda x: labels.get(x, x), key=k)
        _set(c, fact, v)
        if "none" in (v or []) and len(v) > 1:
            st.error("'None of these' cannot be combined with other answers.")
        if "unknown" in (v or []):
            learn_panel(p, step.get("learn", []), expanded=True, title="Explanation of the concept")
    elif kind == "table":
        cols = [(col, "text" if i < 2 else "money") for i, col in enumerate(f["columns"])]
        rows = table_editor(c, fact, cols, cur if isinstance(cur, list) else [], with_provenance=False)
        _set(c, fact, rows)


def render_checklist(p: ReadingPack, c: CaseState, step: dict):
    part = step["checklist_part"]
    items = [it for it in p.content["checklist"] if it["part"] == part]
    classes = p.content["checklist_classes"]
    values = [x["value"] for x in classes]
    labels = {x["value"]: x["label"] for x in classes}
    missing_evidence = []
    for it in items:
        with st.container(border=True):
            st.markdown(f"**{it['id']}. {it['title']}** {source_badge(it['source'])}")
            with st.expander("What to look for, where, and why it matters"):
                st.markdown(f"**Look for:** {it['look_for']}\n\n**Where:** {it['where']}\n\n**Why it matters:** {it['why']}")
            cur = flow.checklist_value(c.facts, it["id"])
            v = st.radio("Classification", values, index=values.index(cur), format_func=lambda x: labels[x],
                         key=wkey(c, "chk", it["id"]), horizontal=True, label_visibility="collapsed")
            c.facts[f"chk_{it['id']}"] = v
            if v in ("warning", "significant"):
                ev = st.text_area("Evidence (required for a warning or concern)", value=c.facts.get(f"chk_{it['id']}_ev", ""),
                                  key=wkey(c, "chk_ev", it["id"]), height=70)
                _set(c, f"chk_{it['id']}_ev", ev)
                if not ev.strip():
                    missing_evidence.append(it["title"])
            else:
                c.facts.pop(f"chk_{it['id']}_ev", None)
    done = c.facts.get(f"chk_part_{part}") == "done"
    if missing_evidence:
        st.error("Evidence is required before this part can be confirmed: " + "; ".join(missing_evidence) +
                 ". The app never records a concern without evidence.")
        if done:
            c.facts.pop(f"chk_part_{part}", None)
    elif not done:
        if st.button(f"Confirm Part {part} reviewed", key=wkey(c, "chk_confirm", part), type="primary"):
            c.facts[f"chk_part_{part}"] = "done"
            st.rerun()
    else:
        st.success(f"Part {part} confirmed. You can still change any classification.", icon=":material/check:")


def render_step_body(p: ReadingPack, c: CaseState, step: dict, show_context: bool = True):
    if show_context:
        with st.container(border=True):
            st.markdown(f"**Why we ask** {source_badge(step.get('source', 'D'))}")
            st.write(step.get("why", ""))
            st.markdown(f"**How it affects the valuation:** {step.get('affects', '')}")
        if step.get("guiding"):
            st.markdown("**Guiding questions** " + source_badge("S"))
            st.markdown("\n".join(f"- {g}" for g in step["guiding"]))
    if step.get("suggest"):
        val, why = flow.suggestion(step["suggest"], flow.effective_facts(p, c.facts))
        if val:
            st.info(f"**Suggested:** {p.option_label(step['suggest'], val)}. {why} You must still confirm your choice.",
                    icon=":material/lightbulb:")
        elif why:
            st.caption(why)
    if step.get("type") == "checklist":
        render_checklist(p, c, step)
    else:
        for f in flow.visible_fields(step, c.facts, p):
            render_field(p, c, step, f)
    if show_context:
        learn_panel(p, step.get("learn", []))
