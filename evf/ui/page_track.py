"""Track record (A7b, docs/20 F5): recorded calls, their fingerprints, and reviews at 3, 6 and 12 months."""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from evf.config_loader import ReadingPack
from evf.session.state import CaseState
from evf.track import call as K
from evf.ui.common import go, money, wkey


def _t(iso: str) -> str:
    return iso[:16].replace("T", " ") + " UTC"


def render_track_record(p: ReadingPack, c: CaseState):
    st.title("Track record")
    st.caption("Calls recorded in Module 8, each frozen with a fingerprint, and their reviews. Reviews are added, never "
               "edited, so the misses stay visible. Judgement is shown by reasoning others can inspect and calls checked "
               "later; one call proves nothing either way. Nothing here changes a value.")
    if not c.calls:
        st.info("No call recorded in this case yet. Record one at the end of Module 8, once your conclusion is written.")
        if st.button("Go to Module 8", key=wkey(c, "calls_to_m8")):
            go("m8")
            st.rerun()
    for call in reversed(c.calls):
        _call(c, call)
    _summary(c)


def _call(c: CaseState, call: dict):
    cur = call.get("currency") or ""
    head = (f"Call {call['number']}: {call['company']}, {call['recorded_at'][:10]}"
            + (" (practice)" if call.get("practice") else ""))
    with st.container(border=True):
        st.subheader(head)
        if K.intact(call):
            st.success("Unchanged since recording: the fingerprint matches.", icon=":material/verified:")
        else:
            st.error("Edited after recording: the fingerprint no longer matches what was recorded.",
                     icon=":material/gpp_bad:")
        v, px = call["conclusion"]["value"], call["price"]["value"]
        st.markdown(f"Concluded value **{money(v, cur)}** ({call['conclusion']['approach']}) against price "
                    f"**{money(px, cur)}** on {call['price']['date'] or 'date not stated'}: value "
                    f"**{v / px - 1:+.1%}** against price.")
        st.dataframe(pd.DataFrame([[m["title"], m["role"], money(m["value"], cur), money(m["after_adjustments"], cur)]
                                   for m in call["methods"]],
                                  columns=["Method", "Role", "Value per share", "After adjustments"]),
                     hide_index=True, width="stretch")
        a, b = st.columns(2)
        a.markdown("**Claims**\n" + ("\n".join(f"{i + 1}. {K.item_text(x)}" for i, x in enumerate(call["claims"]))
                                     or "\nnone written"))
        b.markdown("**Triggers**\n" + ("\n".join(f"{i + 1}. {K.item_text(x)}" for i, x in enumerate(call["triggers"]))
                                       or "\nnone written"))
        if call.get("memo"):
            st.caption(f"Claims and triggers taken from the investment memo, with every field; "
                       f"{len(call['memo'].get('flags') or [])} memo flag(s) were open when recorded.")
        if call.get("draft_reasons"):
            st.caption("When recorded, the report was a draft: " + "; ".join(call["draft_reasons"]) + ".")
        st.markdown("**Fingerprint** (SHA-256 of everything recorded):")
        st.code(call["fingerprint"], language=None)
        st.caption(f"Recorded {_t(call['recorded_at'])}, app version {call['app_version']}. To prove later that this "
                   "call existed unchanged, publish this fingerprint and date; the call itself can stay private "
                   "(docs/20 F7).")
        _schedule(call)
        for r in call.get("reviews") or []:
            _review(call, r, cur)
        _add_review(c, call, cur)


def _schedule(call: dict):
    done = {r["milestone"]: r for r in call.get("reviews") or [] if r["milestone"] != "interim"}
    today = date.today()
    rows = []
    for k, d in K.due_dates(call).items():
        r = done.get(k)
        rows.append([K.MILESTONES[k][0], d.isoformat(),
                     f"done {r['at'][:10]}" + (" (early)" if r.get("early") else "") if r else
                     ("due now" if d <= today else "not yet due")])
    st.dataframe(pd.DataFrame(rows, columns=["Review", "Due", "Status"]), hide_index=True, width="stretch")


def _review(call: dict, r: dict, cur: str):
    g, ret = K.gaps(call, r["price"]), K.returns(call, r)
    with st.expander(f"{K.MILESTONES[r['milestone']][0]} review, {r['at'][:10]}"
                     + (" (before its due date)" if r.get("early") else ""), expanded=False):
        if not K.review_intact(call, r):
            st.error("This review was edited after it was added: its fingerprint no longer matches.")
        st.markdown(f"Price **{money(r['price'], cur)}** on {r['price_date']} ({r['price_source']}). Price return "
                    f"**{ret['price']:+.1%}**; with dividends of {money(r['dividends'], cur)} per share"
                    + (f" ({r['dividends_source']})" if r.get("dividends_source") else "")
                    + f", total return **{ret['total']:+.1%}**.")
        st.markdown(f"Value against price: **{g['at_call']:+.1%}** at the call, **{g['now']:+.1%}** now. The price moved "
                    f"**{g['moved']}**.")
        rows = [[f"Claim {i + 1}", K.item_text(call["claims"][i]), K.CLAIM_STATUS[x["status"]], x["evidence"] or "-"]
                for i, x in enumerate(r["claims"])]
        rows += [[f"Trigger {i + 1}", K.item_text(call["triggers"][i]), K.TRIGGER_STATUS[x["status"]]
                  + (f"; view changed: {x['view_changed']}" if x["status"] == "hit" else ""), x["evidence"] or "-"]
                 for i, x in enumerate(r["triggers"])]
        if rows:
            st.dataframe(pd.DataFrame(rows, columns=["", "Text at the call", "Result", "Evidence"]), hide_index=True,
                         width="stretch")
        if r.get("note"):
            st.markdown(f"Note: {r['note']}")


def _add_review(c: CaseState, call: dict, cur: str):
    n = call["number"]
    k = lambda *a: wkey(c, "rev", n, *a)  # noqa: E731
    left = [m for m in K.MILESTONES if m == "interim" or m not in K.done_milestones(call)]
    nxt = K.next_due(call)
    with st.expander("Add a review", icon=":material/add_task:"):
        if call.get("ticker") and not call.get("practice"):
            if st.button("Fetch today's price and dividends since the call (works on your computer)", key=k("fetch")):
                try:
                    f = K.fetch_since(call["ticker"], call["recorded_at"])
                    if f["currency"] and call.get("currency") and f["currency"] != call["currency"]:
                        st.error(f"Yahoo quotes {call['ticker']} in {f['currency']}, the call in {call['currency']}: "
                                 "type the price instead.")
                    else:
                        st.session_state[k("px")], st.session_state[k("pxd")] = float(f["price"]), f["date"]
                        st.session_state[k("pxs")] = f["source"]
                        st.session_state[k("dv")] = float(f["dividends"])
                        st.session_state[k("dvs")] = (f"Yahoo (unofficial): {len(f['payments'])} payments with an "
                                                      f"ex-date after {call['recorded_at'][:10]}")
                        st.rerun()
                except Exception as e:  # noqa: BLE001
                    st.error(f"Could not fetch ({type(e).__name__}). On the website Yahoo refuses; type the price "
                             "and its source below.")
        with st.form(k("form")):
            ms = st.selectbox("Which review", left, index=left.index(nxt[0]) if nxt and nxt[0] in left else 0,
                              format_func=lambda m: K.MILESTONES[m][0]
                              + (f" (due {K.due_dates(call)[m].isoformat()})" if m in K.due_dates(call) else ""),
                              key=k("ms"))
            a, b, d = st.columns(3)
            unset = lambda key: {} if key in st.session_state else {"value": None}  # noqa: E731  (fetched values)
            px = a.number_input(f"Price today ({cur})", min_value=0.0, key=k("px"), **unset(k("px")))
            pxd = b.text_input("Price date", key=k("pxd"), placeholder="YYYY-MM-DD")
            pxs = d.text_input("Price source", key=k("pxs"), placeholder="e.g. NSE closing price")
            a, b = st.columns([1, 2])
            dv = a.number_input(f"Dividends per share since the call ({cur})", min_value=0.0, key=k("dv"),
                                **unset(k("dv")))
            dvs = b.text_input("Dividends source", key=k("dvs"))
            claims, trigs = [], []
            for i, item in enumerate(call["claims"]):
                early = K.not_due(item)
                st.markdown(f"**Claim {i + 1}:** {K.item_text(item)}"
                            + (f" *Its date ({item.get('by')}) has not come: marked too early; change it if the "
                               "outcome is already known.*" if early else ""))
                x, y = st.columns([1, 2])
                s = x.radio("Result", list(K.CLAIM_STATUS), format_func=K.CLAIM_STATUS.get,
                            index=list(K.CLAIM_STATUS).index("too_early") if early else None,
                            key=k("cl", i), horizontal=True)
                e = y.text_input("Evidence: a figure and its source (needed for held or failed)", key=k("cle", i))
                claims.append({"status": s, "evidence": e})
            for i, item in enumerate(call["triggers"]):
                st.markdown(f"**Trigger {i + 1}:** {K.item_text(item)}")
                x, y, z = st.columns([1, 2, 1])
                s = x.radio("Result", list(K.TRIGGER_STATUS), format_func=K.TRIGGER_STATUS.get, index=None,
                            key=k("tr", i), horizontal=True)
                e = y.text_input("Evidence (needed if hit)", key=k("tre", i))
                v = z.radio("Did your view change?", ["yes", "no"], index=None, key=k("trv", i), horizontal=True)
                trigs.append({"status": s, "evidence": e, "view_changed": v})
            note = st.text_area("Note (optional)", key=k("note"), height=70)
            if st.form_submit_button("Add this review (it cannot be edited later)", type="primary"):
                try:
                    K.add_review(c, call, milestone=ms, price=px, price_date=pxd, price_source=pxs, dividends=dv,
                                 dividends_source=dvs, claims=claims, triggers=trigs, note=note)
                    prefix = k("")                            # "w:<case>:rev:<n>:"
                    for key in [x for x in st.session_state if isinstance(x, str) and x.startswith(prefix)]:
                        del st.session_state[key]                 # a fresh form for the next review
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))


def _summary(c: CaseState):
    st.subheader("Across calls")
    st.caption("Counts from the latest review of each real call (practice calls and edited calls are left out). "
               f"Shown only from {K.SUMMARY_AFTER} reviewed calls: before that it would mean nothing. Add other saved "
               "case files to include their calls; they are only read, never loaded or kept.")
    ups = st.file_uploader("Other saved cases (.json)", type=["json"], accept_multiple_files=True, key=wkey(c, "trk_up"))
    others, bad = K.calls_from_files([u.getvalue() for u in ups or []])
    if bad:
        st.warning("Could not read file(s) " + ", ".join(bad) + " as saved cases.")
    seen, calls = set(), []
    for x in c.calls + others:
        if x.get("fingerprint") not in seen:
            seen.add(x.get("fingerprint"))
            calls.append(x)
    s = K.summary(calls)
    if not s["ready"]:
        st.info(f"{s['reviewed_calls']} reviewed call{'s' if s['reviewed_calls'] != 1 else ''} so far: the summary "
                f"appears from {K.SUMMARY_AFTER}.")
        return
    st.dataframe(pd.DataFrame(
        [["Reviewed calls", s["reviewed_calls"]]]
        + [[f"Claims {lab}", s["claims"][k]] for k, lab in K.CLAIM_STATUS.items()]
        + [["Triggers hit", s["triggers_hit"]]]
        + [[f"Price moved {k}", v] for k, v in s["moved"].items()],
        columns=["", "Count"]), hide_index=True)
    if s["left_out"]:
        st.caption(f"{s['left_out']} call(s) left out: practice, not yet reviewed, or edited after recording.")
