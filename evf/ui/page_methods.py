"""Module 6: data inventory, transparent verdict board, selection and overrides."""
from __future__ import annotations

import streamlit as st

from evf.config_loader import ReadingPack
from evf.engine.engine import DIMS, VERDICT_ORDER, evaluate
from evf.interview import flow
from evf.session.state import CaseState
from evf.ui.common import go, source_badge, verdict_badge, wkey
from evf.ui.pages_interview import module_header
from evf.track.log import stamped
from evf.ui.widgets import render_step_body


def render_methods(p: ReadingPack, c: CaseState):
    module_header(p, "m6")
    inv = next(s for s in p.steps if s["id"] == "q6_0")
    status = flow.module_status(p, "m6", c.facts)
    with st.expander("Step 6.0: Data inventory (what information do you have?)",
                     expanded=status.state in ("not_started", "in_progress"), icon=":material/inventory_2:"):
        render_step_body(p, c, inv)

    eng = evaluate(p, c.facts)
    st.subheader("Step 6.1: The engine's assessment")
    st.caption("Each method is scored on the reading's three criteria (R17 p7): **C** company characteristics, "
               "**D** data availability and quality, **P** purpose and perspective. Every point comes from a visible rule.")

    if eng.collect_info:
        with st.container(border=True):
            unresolved_txt = (f"{len(eng.unresolved_critical)} critical facts are unresolved: "
                              + ", ".join(p.fact_labels.get(f, f) for f in eng.unresolved_critical) + "."
                              if eng.unresolved_critical else "")
            st.warning(no_primary_message(p, eng) + (" " + unresolved_txt if unresolved_txt else ""),
                       icon=":material/rule:" if eng.no_primary_reason == "quality" else ":material/search:")
            if eng.gaps:
                st.markdown("**Most valuable to find out** (the engine re-ran itself for every possible answer):")
                for g in eng.gaps[:6]:
                    mod = p.module(g["module"]) if g["module"] != "?" else None
                    where = f" (Module {mod['number']})" if mod else ""
                    impact = "changes the primary method" if g["changes_primary"] else (
                        f"changes {len(g['methods_affected'])} verdict(s)" if g["methods_affected"] else "no change")
                    with st.expander(f"{g['label']}{where} - {impact}"):
                        for sc in g["scenarios"]:
                            prim = ", ".join(p.method(m)["name"] for m in sc["primary"]) or "none"
                            ch = "; ".join(f"{p.method(m)['name']} -> {v.replace('_', ' ')}" for m, v in sc["changes"].items())
                            st.markdown(f"- If **{sc['answer']}**: primary = {prim}" + (f"; changes: {ch}" if ch else ""))
                        if mod and st.button(f"Go to Module {mod['number']}", key=wkey(c, "gapgo", g["fact"])):
                            go(g["module"], 0)
                            st.rerun()

    ordered = sorted(eng.methods.values(), key=lambda r: (VERDICT_ORDER.index(r.verdict), -r.total))
    col_a, col_b = st.columns([1, 1])
    if col_a.button("Select the engine's recommendation", key=wkey(c, "select_rec"), icon=":material/done_all:",
                    disabled=not eng.primary):
        c.selection = {}
        for r in ordered:
            if r.verdict in ("primary", "supporting"):
                c.selection[r.method_id] = {"selected": True, "role": "primary" if r.verdict == "primary" else "supporting"}
        _drop_selection_widgets(c)
        st.rerun()
    if col_b.button("Clear selection", key=wkey(c, "clear_sel"), icon=":material/clear_all:"):
        c.selection = {}
        _drop_selection_widgets(c)
        st.rerun()

    meth_text = p.content["methods"]
    for r in ordered:
        sel = c.selection.get(r.method_id, {})
        with st.container(border=True):
            top = st.columns([3, 1, 1, 1, 1])
            top[0].markdown(f"#### {r.name}\n{verdict_badge(r.verdict, r.verdict_label)} · _{r.family}_")
            for i, d in enumerate(["C", "D", "P"]):
                top[i + 1].metric(DIMS[d].split(" ")[0], f"{r.dims[d]:+d}", help=DIMS[d])
            top[4].metric("Total", f"{r.total:+d}" if r.verdict not in ("not_appropriate", "need_info") else "-")
            st.write(r.explanation)
            with st.expander("Why? Rule trace"):
                if not r.fired:
                    st.write("No rule fired for this case.")
                for fr in r.fired:
                    eff = "BLOCK" if fr.effect == "BLOCK" else f"{int(fr.effect):+d}"
                    st.markdown(f"- `{fr.id}` **{eff}** ({fr.dim}) {fr.reason} {source_badge(fr.source)}")
                if r.missing_gates:
                    st.markdown("**Missing facts:** " + ", ".join(p.fact_labels.get(g, g) for g in r.missing_gates))
            with st.expander("About this method"):
                t = meth_text[r.method_id]
                st.markdown(f"**Why it can be suitable:** {t['suitable']}\n\n**Supporting characteristics:** {t['characteristics']}\n\n"
                            f"**Required inputs:** {t['inputs']}\n\n**Key assumptions:** {t['assumptions']}\n\n"
                            f"**Weaknesses:** {t['weaknesses']}\n\n**Inappropriate when:** {t['inappropriate']}")
            cc = st.columns([1, 2])
            chosen = cc[0].checkbox("Use this method", value=bool(sel.get("selected")), key=wkey(c, "sel", r.method_id))
            if chosen:
                role = cc[1].radio("Role", ["primary", "supporting"], index=0 if sel.get("role") == "primary" else 1,
                                   format_func=str.title, horizontal=True, key=wkey(c, "role", r.method_id))
                entry = {"selected": True, "role": role}
                if r.verdict in ("caution", "not_appropriate", "need_info") or (role == "primary" and r.verdict != "primary"):
                    reason = st.text_area("Override rationale (required): why use this method despite the engine's verdict?",
                                          value=sel.get("override_reason", ""), key=wkey(c, "ovr", r.method_id), height=70)
                    entry["override_reason"] = reason.strip()
                    at = stamped(sel, entry, ("override_reason", "role"), "override_at") if reason.strip() else ""
                    if at:
                        entry["override_at"] = at
                    if not reason.strip():
                        st.error("Please document your rationale. It will appear in the report.")
                c.selection[r.method_id] = entry
            else:
                c.selection.pop(r.method_id, None)

    c.selection_basis = {m: eng.methods[m].verdict for m in c.selection}

    if eng.advisories:
        st.subheader("Advisories")
        for a in eng.advisories:
            st.markdown(f"- {a['text']} {source_badge(a['source'])}")

    chosen = [m for m, s in c.selection.items() if s.get("selected")]
    if chosen and not any(c.selection[m].get("role") == "primary" for m in chosen):
        st.warning("Select at least one method as primary.")
    if chosen:
        if st.button("Continue to valuation execution", type="primary", icon=":material/arrow_forward:", key=wkey(c, "to_m7")):
            go("m7")
            st.rerun()


def no_primary_message(p: ReadingPack, eng) -> str:
    """Banner text that names WHY no method is primary (audit finding F3, option a)."""
    if eng.primary:
        return "**Collect more information first.**"
    leaders = ", ".join(p.method(m)["name"] for m in eng.leaders)
    if eng.no_primary_reason == "quality":
        return ("**Adjust the reported figures first.** Statement-quality concerns from Module 5 lowered the data score of "
                f"the best-fitting method(s) ({leaders}) below the level needed for a primary recommendation (rule G3/R-D3). "
                "Collecting more information will not change this. Instead: (1) adjust the flagged items, e.g. normalise "
                "earnings or add off-balance-sheet obligations to debt (see the advisories below); then (2) either re-classify "
                "the item in Module 5 if the adjustment resolves the concern, or tick the best-fitting method as primary "
                "yourself and record why in the override rationale.")
    if eng.no_primary_reason == "weak_data":
        return (f"**Improve the data first.** The best-fitting method(s) ({leaders}) fit the company, but their data score "
                "is too weak for a primary recommendation. Review the data inventory (Step 6.0), or tick a method as "
                "primary yourself and record why.")
    return "**Collect more information first.** No method clearly fits yet."


def _drop_selection_widgets(c: CaseState):
    prefix = wkey(c, "")
    for k in list(st.session_state.keys()):
        if isinstance(k, str) and any(k.startswith(prefix + t) for t in ("sel:", "role:", "ovr:")):
            del st.session_state[k]
