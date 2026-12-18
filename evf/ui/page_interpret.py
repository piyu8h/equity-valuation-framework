"""Module 8: interpretation dashboard. No mechanical averaging (FR-8.2)."""
from __future__ import annotations

import itertools

import altair as alt
import pandas as pd
import streamlit as st

from evf.analysis import CaseAnalysis, difference_hints, method_inputs
from evf.calcs import registry as R
from evf.config_loader import ReadingPack
from evf.session.state import CaseState
from evf.ui.common import as_float, go, learn_panel, money, wkey
from evf.ui.pages_interview import module_header
from evf.track.log import stamped

APPROACHES = {"primary": "Rely on the primary method", "range": "State a range and a point estimate",
              "weights": "Explicit weights (with rationale)"}


def football_field(an: CaseAnalysis, price: float | None, cur: str):
    rows = []
    for o in an.valued():
        lo, hi = o.vrange or (o.result.value_per_share, o.result.value_per_share)
        rows.append({"Method": f"{o.title} ({o.role})", "Low": lo, "High": hi, "Base": o.adjusted_value})
    if not rows:
        return
    df = pd.DataFrame(rows)
    bars = alt.Chart(df).mark_bar(height=18, opacity=0.55).encode(
        y=alt.Y("Method:N", sort=None, title=None), x=alt.X("Low:Q", title=f"Value per share {cur}"), x2="High:Q",
        tooltip=["Method", alt.Tooltip("Low:Q", format=",.2f"), alt.Tooltip("High:Q", format=",.2f"),
                 alt.Tooltip("Base:Q", format=",.2f")])
    pts = alt.Chart(df).mark_point(filled=True, size=90, shape="diamond").encode(y=alt.Y("Method:N", sort=None), x="Base:Q")
    layers = [bars, pts]
    if price:
        layers.append(alt.Chart(pd.DataFrame({"x": [price]})).mark_rule(strokeDash=[6, 4], strokeWidth=2).encode(x="x:Q"))
    st.altair_chart(alt.layer(*layers).properties(height=60 + 40 * len(rows)))
    st.caption("Bars: range across the sensitivity table (and forced-to-orderly or peer-quartile ranges). Diamond: base value "
               "after any adjustments." + (" Dashed line: market price." if price else ""))


def render_interpretation(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    module_header(p, "m8")
    cur = c.facts.get("currency") or ""
    price = c.facts.get("market_price")
    interp = c.interpretation
    valued = an.valued()
    if not valued:
        st.info("No valuation has been calculated yet. Complete at least one calculator in Module 7.")
        if st.button("Go to Module 7", key=wkey(c, "to_m7b")):
            go("m7")
            st.rerun()
        return
    if an.stale_selection:
        st.warning("Your answers changed after you selected methods: some engine verdicts are now different. Revisit Module 6.",
                   icon=":material/update:")

    st.subheader("Valuation estimates by method")
    tbl = [[o.title, o.role.title(), money(o.result.value_per_share, cur), money(o.adjusted_value, cur),
            f"{money(o.vrange[0])} - {money(o.vrange[1])}" if o.vrange else "-"] for o in valued]
    st.dataframe(pd.DataFrame(tbl, columns=["Method", "Role", "Value per share", "After adjustments", "Sensitivity range"]),
                 hide_index=True)
    not_done = [o.title for o in an.outcomes.values() if not o.result.ok]
    if not_done:
        st.caption("Not calculated (missing inputs): " + ", ".join(not_done))
    football_field(an, price, cur)

    # ---- conclusion approach (FR-8.2)
    st.subheader("Your conclusion: no mechanical averaging")
    st.caption("The reading's point is to understand why the estimates differ (R17 p7), not to average them.")
    before = {k: interp.get(k) for k in ("approach", "approach_rationale", "approach_at")}
    approach = st.radio("How will you conclude?", list(APPROACHES), format_func=APPROACHES.get, horizontal=True,
                        index=list(APPROACHES).index(interp.get("approach", "primary")), key=wkey(c, "approach"))
    interp["approach"], interp["approach_label"] = approach, APPROACHES[approach]
    point = None
    if approach == "primary":
        prims = [o for o in valued if o.role == "primary"] or valued
        pick = st.selectbox("Method to rely on", [o.method_id for o in prims],
                            format_func=lambda m: an.outcomes[m].title, key=wkey(c, "concl_method"))
        point = an.outcomes[pick].adjusted_value
    elif approach == "range":
        a, b, d = st.columns(3)
        lo = a.number_input("Low", value=as_float(interp.get("range_low")), key=wkey(c, "rng_lo"))
        hi = b.number_input("High", value=as_float(interp.get("range_high")), key=wkey(c, "rng_hi"))
        point = d.number_input("Point estimate", value=as_float(interp.get("point_estimate")), key=wkey(c, "rng_pt"))
        interp["range_low"], interp["range_high"] = lo, hi
    else:
        weights, total = {}, 0.0
        cols = st.columns(len(valued))
        for col, o in zip(cols, valued):
            w = col.number_input(f"{o.title} weight (%)", min_value=0.0, max_value=100.0,
                                 value=as_float((interp.get("weights") or {}).get(o.method_id)) or 0.0, key=wkey(c, "wt", o.method_id))
            weights[o.method_id], total = w, total + w
        interp["weights"] = weights
        if abs(total - 100) > 0.01:
            st.warning(f"Weights add up to {total:.0f}%, not 100%.")
        else:
            point = sum(an.outcomes[m].adjusted_value * w / 100 for m, w in weights.items())
    interp["point_estimate"] = point
    why = st.text_area("Rationale for this conclusion (required)", value=interp.get("approach_rationale", ""),
                       key=wkey(c, "concl_why"), height=80)
    interp["approach_rationale"] = why.strip()
    at = stamped(before, interp, ("approach", "approach_rationale"), "approach_at") if why.strip() else ""
    if at:
        interp["approach_at"] = at                                      # decision log (A7a)
    if point is not None:
        st.metric("Concluded value per share (analyst judgement)", money(point, cur))
    if not why.strip():
        st.caption("Write a rationale: it appears in the report.")

    # ---- difference analysis (FR-8.3)
    st.subheader("Why do the methods differ?")
    diffs = []
    stored = {d["pair"]: d for d in interp.get("differences", []) or []}
    for a, b in itertools.combinations(valued, 2):
        va, vb = a.adjusted_value, b.adjusted_value
        mean = (abs(va) + abs(vb)) / 2 or 1
        gap = abs(va - vb) / mean
        if gap < 0.15:
            continue
        pair = f"{a.title} vs {b.title}"
        with st.container(border=True):
            st.markdown(f"**{pair}**: {money(va, cur)} vs {money(vb, cur)} (gap {gap:.0%})")
            for h in difference_hints(a, b, an, p):
                st.markdown(f"- {h}")
            opts = ["Assumptions", "Methodology / perspective", "Data quality", "A combination"]
            prev = stored.get(pair, {})
            cause = st.radio("Main cause (your judgement)", opts, horizontal=True,
                             index=opts.index(prev["cause"]) if prev.get("cause") in opts else None, key=wkey(c, "dcause", pair))
            note = st.text_input("Explanation", value=prev.get("note", ""), key=wkey(c, "dnote", pair))
            diffs.append({"pair": pair, "cause": cause, "note": note})
    interp["differences"] = diffs
    if not diffs and len(valued) > 1:
        st.success("The estimates are within 15% of each other.")

    # ---- sensitivity (FR-8.4)
    st.subheader("Sensitivity analysis")
    with_sens = [o for o in valued if o.sens]
    if with_sens:
        pick = st.selectbox("Method", [o.method_id for o in with_sens], format_func=lambda m: an.outcomes[m].title,
                            key=wkey(c, "sens_pick"))
        o = an.outcomes[pick]
        sx = o.sens
        fmt_axis = lambda v, k: f"{v:.2%}" if k == "pct" else (f"x{v:.1f}" if k == "scale" else f"{v:,.2f}")
        grid = pd.DataFrame([[None if v is None else round(v, 2) for v in row] for row in sx["grid"]],
                            index=[f"{sx['y_key']} = {fmt_axis(y, sx['y_kind'])}" for y in sx["ys"]],
                            columns=[f"{sx['x_key']} = {fmt_axis(x, sx['x_kind'])}" for x in sx["xs"]])
        st.dataframe(grid)
        st.caption("Value per share. Centre cell = your base case. Blank cells are invalid combinations (e.g., growth >= discount rate).")
        if o.tornado:
            tdf = pd.DataFrame(o.tornado)
            chart = alt.Chart(tdf).mark_bar().encode(
                y=alt.Y("input:N", sort=None, title=None), x=alt.X("low:Q", title="Value per share (input +/-10%)"), x2="high:Q",
                tooltip=["input", alt.Tooltip("low:Q", format=",.2f"), alt.Tooltip("high:Q", format=",.2f")])
            st.altair_chart(chart.properties(height=40 + 28 * len(tdf), title="Tornado: which inputs matter most"))

    # ---- mispricing (FR-8.5)
    st.subheader("Potential mispricing")
    if price and point:
        gap = point / price - 1
        st.metric("Concluded value vs market price", f"{gap:+.1%}", help="Perceived mispricing")
        st.markdown("Perceived mispricing = actual mispricing + valuation error: "
                    "IV(analyst) - price = [IV(actual) - price] + [IV(analyst) - IV(actual)] (R17 p1). "
                    "Before acting, ask where *your* estimate could be wrong.")
        interp["error_sources"] = st.text_area("Main possible sources of valuation error in this analysis",
                                               value=interp.get("error_sources", ""), key=wkey(c, "errsrc"), height=80)
    elif not price:
        st.caption("No market price entered (Module 1), so mispricing cannot be assessed.")
    learn_panel(p, ["mispricing", "price_vs_value"])

    # ---- reading the market (FR-8.7)
    reading_the_market(p, c, an, price)

    # ---- SOTP conglomerate discount (FR-8.8)
    sotp = an.outcomes.get("sotp")
    if sotp and sotp.result.ok and price:
        shares = (method_inputs(c, "sotp")[1].get("shares") or {}).get("value")
        if shares:
            mcap = price * shares
            disc = 1 - mcap / sotp.result.equity_value if sotp.result.equity_value else None
            st.subheader("Conglomerate discount (R17 p6)")
            st.markdown(f"Market value of equity {money(mcap, cur)} vs SOTP equity {money(sotp.result.equity_value, cur)}: "
                        f"**{'discount' if disc and disc > 0 else 'premium'} of {abs(disc):.1%}**." if disc is not None else "")
            opts = ["Internal capital inefficiency", "Endogenous (internal) factors", "Research measurement error",
                    "No discount / not applicable"]
            prev = interp.get("conglomerate_reason")
            interp["conglomerate_reason"] = st.radio("Most likely explanation (your judgement)", opts,
                                                     index=opts.index(prev) if prev in opts else None, key=wkey(c, "cong"))
            interp["conglomerate_evidence"] = st.text_input("Evidence", value=interp.get("conglomerate_evidence", ""),
                                                            key=wkey(c, "cong_ev"))
            learn_panel(p, ["conglomerate_discount"])

    # ---- uncertainty
    st.subheader("Key sources of uncertainty")
    auto = [f"{u['label']}: {u['status']}" for u in an.unresolved]
    for o in valued:
        auto += [f"{o.title}: {w}" for w in o.result.warnings if "Relative value" not in w]
    if auto:
        st.markdown("\n".join(f"- {a}" for a in auto))
    interp["uncertainty"] = st.text_area("Your notes on uncertainty", value=interp.get("uncertainty", ""),
                                         key=wkey(c, "uncert"), height=70)
    record_call_panel(p, c, an)
    if st.button("Continue to the report", type="primary", icon=":material/arrow_forward:", key=wkey(c, "to_m9")):
        go("m9")
        st.rerun()
    if st.button("Optional: see this next to the figures and the earnings call (12. Combined view)",
                 key=wkey(c, "to_m12"), icon=":material/compare_arrows:"):
        go("m12")
        st.rerun()


def audit_summary(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    """Module 8's line on the Thesis audit (A9b): the counts, and a button to the page."""
    from evf.audit import auditor as AUD
    items = AUD.review(c, an, pack=p)
    om = AUD.open_material(items)
    text = (f"**Thesis audit:** {len(items)} challenges to this conclusion, {len(om)} material unanswered. "
            + ("Until they are answered the report stays DRAFT and the call cannot be recorded." if om else
               "Every material challenge has an answer; all are printed in the report."))
    (st.warning if om else st.info)(text, icon=":material/gavel:")
    if st.button("Open the Thesis audit", key=wkey(c, "to_audit"), icon=":material/gavel:"):
        go("audit")
        st.rerun()


def record_call_panel(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    """Record this call (A7b, docs/20 F4): freeze value, price, inputs, decisions, claims and triggers."""
    from evf.track import call as K
    st.subheader("Record this call (optional)")
    st.caption("Freezes today's conclusion so it can be checked later: the price, every method's value, your concluded "
               "value, every input with its source, the decision log, and the claims and triggers from your Investment "
               "memo, with every field. A fingerprint (SHA-256) shows any later edit. A call is kept in the case only (*Save case* "
               "writes it to your file); it is never changed or removed, and recording again adds a new call. It "
               "records value against price: no buy or sell wording.")
    if K.is_practice(c):
        st.info("Practice case: you can record a call to try the track record. It is marked *practice* and never "
                "counted in a summary.", icon=":material/school:")
    audit_summary(p, c, an)
    from evf.memo import memo as MEMO
    use_memo = MEMO.has_content(c) or not K.is_practice(c)      # L8: real calls take claims and triggers from the memo
    missing = K.blockers(c, an, p) + (K.memo_blockers(c) if use_memo else [])
    if missing:
        st.caption("To record a call, first complete: " + "; ".join(missing) + ".")
    else:
        it, cur = c.interpretation, c.facts.get("currency") or ""
        v, px = it["point_estimate"], c.facts["market_price"]
        st.markdown(f"Will be recorded: concluded value **{money(v, cur)}** against price **{money(px, cur)}** "
                    f"({c.facts.get('market_price_date') or 'date not stated'}): value {v / px - 1:+.1%} against "
                    "price.")
        with st.form(wkey(c, "call_form")):           # not cleared on submit: a refusal keeps what was typed
            if use_memo:
                opts = MEMO.driver_options(c)
                st.markdown("**From your Investment memo** (change them there):\n"
                            + "\n".join(f"- Claim {i}: {MEMO.claim_line(c, x, opts)}"
                                        for i, x in enumerate(MEMO.items(c, "claims"), 1))
                            + "\n" + "\n".join(f"- Trigger {i}: {MEMO.trigger_line(x)}"
                                                for i, x in enumerate(MEMO.items(c, "triggers"), 1)))
                nf = len(MEMO.check(c))
                if nf:
                    st.caption(f"The memo has {nf} open flag(s); they are recorded with the call.")
                claims = trig = None
            else:
                st.markdown("**Claims** (practice case with no memo: typed here): what must be true for your value "
                            "to hold, with a number and a date (for example *operating margin stays above 35% in "
                            "FY2027*).")
                claims = [st.text_input(f"Claim {i + 1}", key=wkey(c, "call_claim", i)) for i in range(K.MAX_ITEMS)]
                st.markdown("**Triggers**: what would change your view (for example *two quarters of volume "
                            "decline*).")
                trig = [st.text_input(f"Trigger {i + 1}", key=wkey(c, "call_trig", i)) for i in range(K.MAX_ITEMS)]
            sure = st.checkbox("I understand a recorded call is never changed or removed.", key=wkey(c, "call_ok"))
            if st.form_submit_button("Record this call", type="primary", icon=":material/lock:"):
                if not sure:
                    st.error("Tick the box first: a recorded call cannot be changed.")
                else:
                    try:
                        K.record_call(p, c, an, claims, trig)
                        for i in range(K.MAX_ITEMS):
                            for name in ("call_claim", "call_trig"):
                                st.session_state.pop(wkey(c, name, i), None)
                        st.session_state.pop(wkey(c, "call_ok"), None)
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
    if c.calls:
        last = c.calls[-1]
        st.success(f"{len(c.calls)} call{'s' if len(c.calls) > 1 else ''} recorded in this case. Latest: call "
                   f"{last['number']}, {last['recorded_at'][:16].replace('T', ' ')} UTC, fingerprint "
                   f"`{last['fingerprint'][:16]}...`", icon=":material/lock:")
        if st.button("Open the track record", key=wkey(c, "to_calls"), icon=":material/timeline:"):
            go("calls")
            st.rerun()


def reading_the_market(p: ReadingPack, c: CaseState, an: CaseAnalysis, price):
    """What the price implies, one driver at a time, and where each method's verdict flips (A3b, docs/21 section 6;
    docs/22 M4-M5). Nothing here changes an input."""
    from evf.scenarios import implied as IM
    if not price:
        return
    rows = IM.implied(c)
    if not rows:
        return
    st.subheader("Reading the market (R17 p3): what the price implies")
    st.caption(IM.ONE_AT_A_TIME + " The same value is where that method's verdict flips: its break-even, found as a "
               "reverse stress test (start from 'the conclusion fails', find what causes it).")
    table = [[f"{r.title} ({r.role})", r.label, _sfmt(r.base, r.unit),
              _sfmt(r.implied, r.unit) if r.implied is not None else r.note, IM.margin_text(r),
              r.evidence or "-", r.scenario_text or "-"] for r in rows]
    st.dataframe(pd.DataFrame(table, columns=["Method", "Driver", "Your Base", "Implied by the price (break-even)",
                                              "Your Base minus break-even", "Against the evidence",
                                              "Your scenarios"]), hide_index=True, use_container_width=True)
    for line in IM.conclusion_lines(c, rows) + IM.premium_lines(c, rows):
        st.markdown(f"- {line}")
    learn_panel(p, ["reading_the_market"])


def _sfmt(v, unit):
    from evf.scenarios.scenarios import fmt
    return fmt(v, unit)
