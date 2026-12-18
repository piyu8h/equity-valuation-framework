"""The Investment memo page (stage A5a, docs/25): one page, facts printed by the app, opinions in fixed structured parts
written by you, and the checker's flags. The app never writes or suggests a sentence (J6)."""
from __future__ import annotations

import hashlib

import pandas as pd
import streamlit as st

from evf.analysis import CaseAnalysis
from evf.config_loader import ReadingPack
from evf.memo import memo as M
from evf.session.state import CaseState
from evf.ui.common import clean_value, go, typed_frame, wkey

NONE = "(choose)"


def _sig(*parts) -> str:
    return hashlib.sha1(repr(parts).encode()).hexdigest()[:10]


def _editor(c: CaseState, part: str, cols: list[tuple], max_rows: int, help_text: str = "") -> list[dict]:
    """A part of the memo as an editable table. cols: (column, store key, kind, options) where kind is text, number or
    select and options maps stored value -> label. Returns the rows in store keys; empty rows are dropped."""
    stored = M.items(c, part)
    opts = {key: o for _, key, kind, o in cols if kind == "select"}
    ek = wkey(c, "memo", part, _sig(opts))
    bk = ek + ":base"
    names = [col for col, *_ in cols]
    if ek not in st.session_state or bk not in st.session_state:
        rows = []
        for r in stored:
            row = {}
            for col, key, kind, o in cols:
                v = r.get(key)
                row[col] = (o.get(v) if v is not None else None) if kind == "select" else v
            rows.append(row)
        text = {col for col, _, kind, _ in cols if kind != "number"}
        st.session_state[bk] = typed_frame(pd.DataFrame(rows, columns=names), text)
    cfg = {}
    for col, key, kind, o in cols:
        if kind == "select":
            cfg[col] = st.column_config.SelectboxColumn(col, options=list(o.values()))
        elif kind == "number":
            cfg[col] = st.column_config.NumberColumn(col, format="%g")
        else:
            cfg[col] = st.column_config.TextColumn(col, width="large" if key in ("text", "event") else "medium")
    if help_text:
        st.caption(help_text)
    edited = st.data_editor(st.session_state[bk], key=ek, hide_index=True, num_rows="dynamic", column_config=cfg)
    out = []
    for rec in edited.to_dict("records"):
        rec = {k: clean_value(v) for k, v in rec.items()}
        if all(rec.get(col) in (None, "") for col in names):
            continue
        row = {}
        for col, key, kind, o in cols:
            v = rec.get(col)
            if kind == "select":
                back = {lbl: val for val, lbl in o.items()}
                v = back.get(v)
            elif kind == "text":
                v = (v or "").strip()
            row[key] = v
        out.append(row)
    if len(out) > max_rows:
        st.error(f"At most {max_rows:g} rows here: only the first {max_rows:g} are kept.")
        out = out[:max_rows]
    return out


def render_memo(p: ReadingPack, c: CaseState, an: CaseAnalysis):
    st.title("Investment memo")
    st.caption("One page. The app prints the facts from your case; you write the opinions, each in a fixed shape so it "
               "can be checked now against your model and later against what happens. The app never writes or "
               "suggests a sentence. Facts are labelled Fact or Estimate, your parts Opinion (Standard V(B)).")
    st_ = M.load_settings()
    lim = st_.limits

    st.subheader("0. Facts (printed by the app)")
    fl = M.facts(c, an)
    if fl:
        st.dataframe(pd.DataFrame([{"Item": f.item, "Value": f.value, "Label": f.label, "From": f.source} for f in fl]),
                     hide_index=True)
    else:
        st.info("No facts yet: conclude a value in Module 8 and enter the price in Module 1.")

    units = {u: u for u in st_.units}
    st.subheader(f"1. Thesis: your claims (1 to {lim['max_claims']:g})")
    st.caption("Each claim names a driver, a target number, the date it should be true by, and where a reviewer will "
               "find the outcome; then one sentence in your words. Example: Page 11: Operating margin · 17 · % · "
               "FY2028 · annual report, segment note · 'Margin recovers as input costs normalise'.")
    rows = _editor(c, "claims", [("Driver", "driver", "select", M.driver_options(c)),
                                 ("Measure (only for Other)", "measure", "text", None),
                                 ("Target", "target", "number", None), ("Unit", "unit", "select", units),
                                 ("By (with the year)", "by", "text", None),
                                 ("Checked against", "checked", "text", None),
                                 ("Your sentence", "text", "text", None),
                                 ("If it differs from your model: why", "why", "text", None)], lim["max_claims"])
    M.save_part(c, "claims", rows, M.CLAIM_KEYS)
    opts = M.driver_options(c)
    for i, cl in enumerate(M.items(c, "claims"), 1):
        st.markdown(f"**Claim {i}:** {M.claim_line(c, cl, opts)}" + (f" *{cl['text']}*" if cl.get("text") else ""))
        mv = M.model_view(c, cl)
        if mv.lines() or mv.differs or mv.agrees:
            msg = "Your model: " + ("; ".join(mv.lines()) or "no value on file") + ". "
            if mv.differs:
                msg += ("**Differs:** " + mv.differs + (f" Your explanation: *{cl['why']}*" if cl.get("why") else
                                                        " Explain it in the last column, or change the claim or "
                                                        "your model."))
            elif mv.agrees:
                msg += "Agrees: " + mv.agrees + "."
            (st.warning if mv.differs and not cl.get("why") else st.caption)(msg)

    st.subheader("2. Where you differ from the market")
    dopts = M.difference_options(c)
    diff = M.memo(c).get("difference") or {}
    if dopts:
        keys = [NONE] + list(dopts)
        cur = diff.get("driver") if diff.get("driver") in dopts else NONE
        drv = st.selectbox("The driver you disagree with the market on", keys, index=keys.index(cur),
                           format_func=lambda k: dopts.get(k, k), key=wkey(c, "memo_diff_drv", _sig(keys)))
        text = st.text_area("Why the market is wrong about it (your words)", value=diff.get("text", ""),
                            key=wkey(c, "memo_diff_text"), height=80)
        M.save_difference(c, None if drv == NONE else drv, text)
    else:
        st.caption("Nothing to compare yet: the price implies a driver value once a method with a growth or rate input "
                   "is calculated and the price is entered (A3b).")

    st.subheader(f"3. Catalysts (up to {lim['max_items']:g})")
    claims_n = {i: f"Claim {i}" for i in range(1, len(M.items(c, "claims")) + 1)}
    rows = _editor(c, "catalysts", [("Event", "event", "text", None),
                                    ("Expected date (month or quarter, with the year)", "date", "text", None),
                                    ("Source of the date", "date_source", "text", None),
                                    ("Proves or disproves", "claim", "select", claims_n)], lim["max_items"])
    M.save_part(c, "catalysts", rows, M.CATALYST_KEYS)

    st.subheader(f"4. Risks, tied to your Bear case (up to {lim['max_items']:g})")
    bear = M.bear_options(c)
    if not bear:
        st.caption("Save a Bear case in Module 7 (Scenarios) first: each risk is tied to a Bear number (L5).")
    rows = _editor(c, "risks", [("Bear driver", "driver", "select", bear),
                                ("How the risk happens (your words)", "text", "text", None)], lim["max_items"])
    M.save_part(c, "risks", rows, M.RISK_KEYS)

    st.subheader(f"5. What would change your mind (up to {lim['max_items']:g})")
    rows = _editor(c, "triggers", [("Measure", "measure", "text", None),
                                   ("Direction", "direction", "select", M.DIRECTIONS),
                                   ("Threshold", "threshold", "number", None), ("Unit", "unit", "select", units),
                                   ("By (with the year)", "by", "text", None),
                                   ("Source to watch", "source", "text", None)], lim["max_items"])
    M.save_part(c, "triggers", rows, M.TRIGGER_KEYS)
    for i, t in enumerate(M.items(c, "triggers"), 1):
        st.markdown(f"**Trigger {i}:** {M.trigger_line(t)}")

    st.subheader("6. Conclusion and recommendation")
    it = c.interpretation or {}
    st.markdown(f"**Conclusion:** {it.get('conclusion') or '_not written yet_'}")
    st.markdown(f"**Recommendation (yours, Opinion):** {it.get('recommendation') or '_not written_'}")
    if st.button("Edit them in Module 9", key=wkey(c, "memo_to_m9"), icon=":material/edit:"):
        go("m9")
        st.rerun()

    st.subheader("Checker")
    flags = M.check(c)
    n = M.user_words(c)
    st.caption(f"{n} of {lim['total_words']:g} words of your text. The checker flags; it never rewrites. Rules and "
               "word lists: config/memo/memo.yaml. In the Thesis audit, 'not checkable' (T19) and 'differs from your "
               "model' (T20) are material challenges: the report stays DRAFT and a call cannot be recorded until each "
               "is answered; the other flags are minor (T21, T22).")
    if flags:
        for f in flags:
            st.warning(f"**{f.part}, {f.kind}:** {f.text}", icon=":material/rule:")
    else:
        st.success("No flags: every claim and trigger has a number and a date, every risk a Bear number.",
                   icon=":material/check_circle:")

    old = M.earlier_text(c)
    if old:
        with st.expander("Your earlier free text from Module 9 (kept, for copying)", icon=":material/history:"):
            for k, v in old.items():
                st.markdown(f"**{k.capitalize()}:** {v}")

    from evf.report.builder import memo_report
    from evf.report.export import to_pdf
    try:
        st.download_button("Download the memo (one-page PDF)", to_pdf(memo_report(p, c, an)),
                           f"{(c.company_name or 'case').replace(' ', '_')}_memo.pdf", "application/pdf",
                           key=wkey(c, "memo_pdf"), icon=":material/picture_as_pdf:")
    except Exception as exc:  # noqa: BLE001
        st.error(f"The PDF could not be built: {exc}")
