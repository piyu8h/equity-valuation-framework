"""Modules 1-5: the guided interview, one question per screen."""
from __future__ import annotations

import streamlit as st

from evf.config_loader import ReadingPack
from evf.interview import flow
from evf.session.state import CaseState
from evf.ui.common import go, wkey
from evf.ui.widgets import render_step_body

ORDER = ["m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8", "m9"]


def module_header(p: ReadingPack, module_id: str):
    m = p.module(module_id)
    step_name = p.interview["process_steps"][m["process_step"]]
    st.caption(f"Valuation process step {m['process_step']}: {step_name} (R17 p2-p3)")
    st.title(f"{m['number']}. {m['title']}")
    st.write(p.content["module_intros"].get(module_id, ""))


def next_module(module_id: str) -> str | None:
    i = ORDER.index(module_id)
    return ORDER[i + 1] if i + 1 < len(ORDER) else None


def render_interview_module(p: ReadingPack, c: CaseState, module_id: str):
    module_header(p, module_id)
    alerts = [a for a in flow.consistency_alerts(p, c.facts)]
    if alerts and module_id in ("m1", "m3"):
        for a in alerts:
            st.warning(f"**Consistency check {a['id']}:** {a['text']}", icon=":material/rule:")

    steps = flow.visible_steps(p, module_id, c.facts)
    idx = min(c.nav.get("step", {}).get(module_id, 0), len(steps) - 1)
    step = steps[idx]
    if module_id == "m1" and idx == 0:
        welcome(p, expanded=c.is_empty())
    st.progress((idx + 1) / len(steps), text=f"Question {idx + 1} of {len(steps)} in this module")
    st.subheader(step["title"])
    render_step_body(p, c, step)

    missing_req = [f["label"] for f in flow.visible_fields(step, c.facts, p)
                   if f.get("required") and f["type"] not in ("multiselect",) and not c.facts.get(f["fact"])]
    if missing_req:
        st.caption("Still missing (you can continue and come back): " + ", ".join(missing_req))

    nxt_title = steps[idx + 1]["title"] if idx + 1 < len(steps) else (
        f"Module {p.module(next_module(module_id))['number']}: {p.module(next_module(module_id))['title']}"
        if next_module(module_id) else "")
    b1, b2, _ = st.columns([1, 1, 3])
    if b1.button("Back", key=wkey(c, "back", module_id, idx), disabled=(idx == 0 and module_id == "m1"),
                 icon=":material/arrow_back:"):
        if idx > 0:
            go(module_id, idx - 1)
        else:
            prev = ORDER[ORDER.index(module_id) - 1]
            go(prev, max(0, len(flow.visible_steps(p, prev, c.facts)) - 1))
        st.rerun()
    if b2.button("Next", key=wkey(c, "next", module_id, idx), type="primary", icon=":material/arrow_forward:"):
        if idx + 1 < len(steps):
            go(module_id, idx + 1)
        else:
            go(next_module(module_id), 0)
        st.rerun()
    if nxt_title:
        st.caption(f"Next: {nxt_title}")

    summary = {"m2": business_profile, "m3": assumptions_summary, "m4": industry_summary, "m5": quality_summary}.get(module_id)
    if summary:
        st.divider()
        summary(p, c)


def welcome(p: ReadingPack, expanded: bool):
    w = p.content.get("welcome")
    if not w:
        return
    with st.expander(w["title"], expanded=expanded, icon=":material/waving_hand:"):
        st.markdown("\n".join(f"- {pt}" for pt in w["points"]))
        st.caption(w.get("footer", ""))


def business_profile(p: ReadingPack, c: CaseState):
    f = c.facts
    eff = flow.effective_facts(p, f)
    with st.expander("Preliminary business profile (built from your answers)", expanded=False, icon=":material/business:"):
        name = c.company_name or "The company"
        lines = [f"**{name}** operates in **{f.get('industry') or 'an industry not yet entered'}**."]
        if f.get("profile_model"):
            lines.append(f"Business model: {f['profile_model']}")
        traits = []
        for fact in ["segments_count", "growth_stage", "profitability", "earnings_growth_estimable", "earnings_stability",
                     "dividends", "fcf_sign", "leverage", "intangibles", "asset_type"]:
            if f.get(fact):
                traits.append(f"- {p.fact_labels.get(fact, fact)}: **{p.option_label(fact, f.get(fact))}**")
        st.markdown("\n\n".join(lines))
        if traits:
            st.markdown("\n".join(traits))
        st.markdown("**Characteristic flags used by the method engine** (you can change any answer above to override a flag):")
        flags = {"Going-concern doubt": eff.get("going_concern_doubt"), "Diverse multi-segment": eff.get("multi_diverse"),
                 "Pays dividends": None if not f.get("dividends") else ("no" if f["dividends"] == "none" else "yes"),
                 "Significant intangibles": None if not f.get("intangibles") else ("yes" if f["intangibles"] == "significant" else "no")}
        st.markdown("  ·  ".join(f"{k}: **{v or 'not known yet'}**" for k, v in flags.items()))
        open_q = [s["title"] for s in flow.visible_steps(p, "m2", f)
                  if any(fl["type"] in ("radio", "multiselect") and not f.get(fl["fact"]) for fl in flow.visible_fields(s, f, p))]
        if open_q:
            st.markdown("**Unanswered questions:** " + "; ".join(open_q))


def assumptions_summary(p: ReadingPack, c: CaseState):
    with st.expander("Assumption summary", expanded=False, icon=":material/fact_check:"):
        for fact in ["going_concern", "value_definition", "synergies", "perspective"]:
            if fact in p.fact_labels:
                st.markdown(f"- {p.fact_labels[fact]}: **{p.option_label(fact, c.facts.get(fact))}**")
        st.info("Market price is not intrinsic value. Prices diverge from intrinsic value when markets are not fully "
                "efficient, and they tend towards fair market value only if investors trust management (R17 p1-p2).")


def industry_summary(p: ReadingPack, c: CaseState):
    a = flow.industry_assessment(c.facts)
    with st.container(border=True):
        st.markdown(f"**Industry attractiveness: {a['result']}** (score {a['score']:+d}) · rule: Low = +1, Medium = 0, "
                    "High = -1 per force; +2 or more Attractive, -2 or less Unattractive (design rule)")
        st.markdown("\n".join(f"- {lbl}: {p.option_label('force_entrants', v) if v in ('low', 'medium', 'high') else v}"
                              f"{'' if pts is None else f' ({pts:+d})'}" for lbl, v, pts in a["detail"]))
        if a["result"] == "Unattractive":
            st.warning("A structurally unattractive industry tends to compress long-term margins and returns. "
                       "Module 7 will flag optimistic growth assumptions.")
        elif a["result"] == "Attractive":
            st.success("An attractive industry structure supports sustained profitability, provided the company executes its strategy.")
        st.caption("Industry analysis challenges your forecasts; it does not change the method recommendations (design decision E4).")


def quality_summary(p: ReadingPack, c: CaseState):
    q = flow.quality_summary(p, c.facts)
    cnt = q["counts"]
    with st.container(border=True):
        st.markdown(f"**Statement-quality summary: {q['overall'].replace('_', ' ')}**")
        cols = st.columns(4)
        cols[0].metric("No concern", cnt["none"])
        cols[1].metric("Potential warning", cnt["warning"])
        cols[2].metric("Significant", cnt["significant"])
        cols[3].metric("Insufficient info", cnt["insufficient"])
        if q["flagged_items"]:
            st.markdown("Items affecting the valuation: " + "; ".join(i["title"] for i in q["flagged_items"]))
            st.caption("Suggested adjustments (CFA): normalise earnings for non-recurring items; treat off-balance-sheet "
                       "obligations as debt; prefer cash-flow models over models that rely on reported earnings or book value.")
