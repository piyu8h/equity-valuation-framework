"""Module 7: the Comparable companies panel inside the multiples method (stage A4a, docs/24).

You name every peer and give a reason; the figures are fetched (on your computer) or typed with a source; the app
computes each multiple from its parts, applies the stated rules, flags basis problems and shows the statistics. You
choose the benchmark and any premium or discount, each with a reason. Nothing enters the case without a click or an
edit of yours; nothing is ever filled in.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from evf.comparables import evidence as CE
from evf.comparables import fetch as CF
from evf.comparables import model as CM
from evf.data.fetch import clean_ticker
from evf.session.state import CaseState
from evf.track.log import stamped
from evf.ui.common import clean_value, typed_frame, wkey

ID_COLS = ["ID", "Name", "Ticker", "Kind", "Reason (8+ words: why this company is comparable)", "Source",
           "Accounting standard", "Basis", "Exclude: your reason"]
REASON, EXCL = ID_COLS[4], ID_COLS[8]


def _reset(c: CaseState, *names):
    for n in names:
        for k in [k for k in st.session_state if isinstance(k, str) and k.startswith(wkey(c, n))]:
            st.session_state.pop(k, None)


def _fmt(v, d=2):
    return "" if v is None else f"{v:,.{d}f}"


def comparables_panel(c: CaseState, mode: str):
    lim = CM.load_settings().limits
    st.markdown("**Comparable companies** (stage A4: named peers, each with a reason and a source)")
    st.caption(f"Name each peer and say why it is comparable. Figures are fetched from Yahoo (on your computer; the "
               f"website's server is refused) or typed from an annual report or exchange filing, with the source. The "
               f"app computes the {mode} multiple from the parts and never takes a ready-made ratio, unless you type "
               f"one with its source (labelled 'basis not checkable'). At most {lim['max_peers']:g} peers; at least "
               f"{lim['min_peers']:g} usable ones.")
    ps, legacy = CM.peers(c, mode)
    if legacy:
        st.warning(f"**{len(ps)} peers were typed before stage A4 as bare numbers**, with no reason, source or date. "
                   "They are used as before until you keep them as typed peers and complete them.",
                   icon=":material/history:")
        if st.button("Keep them as typed peers", key=wkey(c, "comp_adopt"), icon=":material/playlist_add_check:"):
            CM.adopt_legacy(c, mode)
            _reset(c, "comp_ids", "comp_figs")
            st.rerun()

    _company_settings(c)
    _fetch_form(c)
    if not legacy:
        _peer_editor(c, mode)
        _figures_editor(c, mode)
    _results(c, mode)


def _company_settings(c: CaseState):
    co = CM.company(c)
    a, b, d = st.columns(3)
    basis = a.selectbox("Basis of the company's metric", list(CM.BASES), index=list(CM.BASES).index(co.basis),
                        format_func=CM.BASES.get, key=wkey(c, "comp_basis"),
                        help="Fetched figures are the last financial year (trailing). A forward multiple needs "
                             "analysts' forecasts, which are typed with their source (K5). Peers on another basis are "
                             "not used.")
    CM.set_setting(c, "basis", basis)
    stds = ["(not stated)"] + list(CM.load_settings().standards)
    cur = co.standard if co.standard in stds else "(not stated)"
    std = b.selectbox("The company's accounting standard", stds, index=stds.index(cur), key=wkey(c, "comp_std"))
    CM.set_setting(c, "standard", None if std == "(not stated)" else std)
    if (c.live_data or {}).get("snapshot"):
        d.text_input("The company's financial year end", value=co.fy_end or "", disabled=True,
                     key=wkey(c, "comp_fy_frozen"), help=f"From {co.fy_source}.")
    else:
        fy = d.text_input("The company's financial year end (YYYY-MM-DD)", value=CM.setting(c, "company_fy_end") or "",
                          key=wkey(c, "comp_fy"))
        CM.set_setting(c, "company_fy_end", fy.strip() or None)
    if co.bank:
        st.info("This company is a bank or insurer (Module 2 or check C10): enterprise-value multiples are not used "
                "(F3). P/B and P/E are the usual choices.", icon=":material/account_balance:")


def _fetch_form(c: CaseState):
    with st.form(wkey(c, "comp_fetch_form"), clear_on_submit=True, border=False):
        a, b = st.columns([3, 1])
        text = a.text_input("Fetch peers from Yahoo: tickers separated by commas (for example HDFCBANK.NS, AXISBANK.NS)",
                            key=wkey(c, "comp_fetch_text"))
        go = b.form_submit_button("Fetch peers", icon=":material/cloud_download:")
    if not go:
        return
    tickers = [t for t in (clean_ticker(x) for x in (text or "").split(",")) if t]
    if not tickers:
        st.error("No valid ticker found.")
        return
    done, failed = [], []
    with st.spinner(f"Fetching {len(tickers)} peer(s), one request at a time..."):
        for t in tickers:
            try:
                raw = CF.fetch_peer(t)
            except Exception as e:  # noqa: BLE001  (for example the yfinance library missing on this machine)
                failed.append(f"{t}: {type(e).__name__}: {e}")
                continue
            if not CF.ok(raw):
                failed.append(f"{t}: " + "; ".join(CF.failures(raw)))
                continue
            if CM.add_fetched(c, CF.peer_from_raw(raw)):
                done.append(t)
            else:
                failed.append(f"{t}: the table already has {CM.load_settings().limits['max_peers']:g} peers")
    if done:
        _reset(c, "comp_ids", "comp_figs")
        st.session_state[wkey(c, "comp_msg")] = ("ok", f"Fetched and frozen: {', '.join(done)}. Give each a reason.")
    if failed:
        st.session_state[wkey(c, "comp_msg2")] = ("err", "Not fetched (type these peers instead): " + " | ".join(failed))
    st.rerun()


def _peer_editor(c: CaseState, mode: str):
    for k in ("comp_msg", "comp_msg2"):
        msg = st.session_state.pop(wkey(c, k), None)
        if msg:
            (st.success if msg[0] == "ok" else st.error)(msg[1])
    ps = CM.stored_peers(c)
    stds = list(CM.load_settings().standards)
    ek = wkey(c, "comp_ids")
    bk = ek + ":base"
    if ek not in st.session_state or bk not in st.session_state:
        df = pd.DataFrame([{"ID": p["id"], "Name": p.get("name"), "Ticker": p.get("ticker"),
                            "Kind": CM.KIND_LABEL.get(p.get("kind"), "typed"), REASON: p.get("reason"),
                            "Source": p.get("source"), "Accounting standard": p.get("standard"),
                            "Basis": p.get("basis"), EXCL: (p.get("excluded") or {}).get("reason")} for p in ps],
                          columns=ID_COLS)
        st.session_state[bk] = typed_frame(df, set(ID_COLS))
    st.markdown("**Peers** · add a row to type a peer; delete a row to remove one")
    edited = st.data_editor(
        st.session_state[bk], key=ek, hide_index=True, num_rows="dynamic", disabled=["ID", "Kind"],
        column_order=ID_COLS[1:],
        column_config={REASON: st.column_config.TextColumn(REASON, width="large"),
                       "Source": st.column_config.TextColumn("Source (document and page, or the fetch)", width="medium"),
                       "Accounting standard": st.column_config.SelectboxColumn("Accounting standard", options=stds),
                       "Basis": st.column_config.SelectboxColumn("Basis", options=list(CM.BASES)),
                       EXCL: st.column_config.TextColumn(EXCL, help="Leave empty to use the peer. Excluding needs a "
                                                                     "reason; it is logged.")})
    old = {p["id"]: p for p in ps}
    out, now = [], CM.now_iso()
    new_ids = st.session_state.setdefault(ek + ":new", [])     # ids of rows you added, kept across reruns by position
    k = 0
    for rec in edited.to_dict("records"):
        rec = {key: clean_value(v) for key, v in rec.items()}
        rid = rec.get("ID")
        if not rid:
            if k == len(new_ids):
                new_ids.append(CM.new_id(c, out + [{"id": i} for i in new_ids]))
            rid, k = new_ids[k], k + 1
            if not any(rec.get(x) for x in ("Name", "Ticker", REASON, "Source")):
                continue
        prev = old.get(rid) or {}
        if not prev:
            if len(out) >= CM.load_settings().limits["max_peers"]:
                st.error(f"At most {CM.load_settings().limits['max_peers']:g} peers (K3).")
                break
            prev = {"id": rid, "kind": "typed", "parts": {}, "multiples": {}, "added_at": now}
        new = {"name": (rec.get("Name") or "").strip(), "ticker": (rec.get("Ticker") or "").strip().upper(),
               "reason": (rec.get(REASON) or "").strip(),
               "source": (rec.get("Source") or "").strip() if prev.get("kind") != "fetched" else prev.get("source", ""),
               "standard": rec.get("Accounting standard") or None,
               "basis": rec.get("Basis") or None if prev.get("kind") != "fetched" else "trailing"}
        excl_reason = (rec.get(EXCL) or "").strip()
        prev_ex = prev.get("excluded") or {}
        if excl_reason:
            new["excluded"] = {"reason": excl_reason,
                               "at": prev_ex.get("at", now) if prev_ex.get("reason") == excl_reason else now}
        else:
            new["excluded"] = None
        at = stamped(prev, new, ("name", "ticker", "reason", "source", "standard", "basis"))
        out.append({**prev, **new, "at": at})
    CM.part(c)["peers"] = out


def _figures_editor(c: CaseState, mode: str):
    typed = [p for p in CM.stored_peers(c) if p.get("kind") == "typed"]
    if not typed:
        return
    mcol = f"Typed {mode} (only if no figures)"
    cols = ["ID", "Name"] + [lbl for _, lbl, _ in CM.PARTS] + [mcol]
    sig = "|".join(f"{p['id']}:{p.get('name')}" for p in typed)
    ek = wkey(c, "comp_figs", mode, abs(hash(sig)) % 10**8)
    bk = ek + ":base"
    if ek not in st.session_state or bk not in st.session_state:
        rows = []
        for p in typed:
            parts = p.get("parts") or {}
            rows.append({"ID": p["id"], "Name": p.get("name"), **{lbl: parts.get(k) for k, lbl, _ in CM.PARTS},
                         mcol: (p.get("multiples") or {}).get(mode)})
        text = {"ID", "Name"} | {lbl for _, lbl, kind in CM.PARTS if kind == "text"}
        st.session_state[bk] = typed_frame(pd.DataFrame(rows, columns=cols), text)
    st.markdown("**Figures of typed peers** · amounts and shares in millions, in the share-price currency")
    edited = st.data_editor(st.session_state[bk], key=ek, hide_index=True, num_rows="fixed",
                            disabled=["ID", "Name"], column_order=cols[1:])
    by_id = {p["id"]: p for p in CM.stored_peers(c)}
    for rec in edited.to_dict("records"):
        rec = {k: clean_value(v) for k, v in rec.items()}
        p = by_id.get(rec["ID"])
        if not p:
            continue
        parts = {k: (rec.get(lbl) if kind == "number" else ((rec.get(lbl) or "").strip() or None))
                 for k, lbl, kind in CM.PARTS}
        mult = dict(p.get("multiples") or {})
        mult[mode] = rec.get(mcol)
        if parts != {k: (p.get("parts") or {}).get(k) for k, _, _ in CM.PARTS} or mult != (p.get("multiples") or {}):
            p["parts"], p["multiples"], p["at"] = parts, mult, CM.now_iso()


def _results(c: CaseState, mode: str):
    rows = CM.table(c, mode)
    if not rows:
        return
    by_id = {p.get("id"): p for p in CM.peers(c, mode)[0]}
    st.markdown(f"**{mode} for each peer** (computed by the app from the figures; the rules are applied, never by eye)")
    view = []
    for r in rows:
        parts = (by_id.get(r.id) or {}).get("parts") or {}
        mv = CM.market_value(parts)
        view.append({"Peer": r.name + (f" ({r.ticker})" if r.ticker else ""), "Kind": r.kind,
                     mode: CM.fmt_multiple(r.multiple) if r.multiple is not None else "-",
                     "Status": r.status + (f": {r.why}" if r.why else ""),
                     "Market value (m)": _fmt(mv, 0), "Year end": parts.get("fy_end") or "",
                     "Price date": r.date or "", "Flags": "; ".join(r.flags) or "-"})
    st.dataframe(pd.DataFrame(view), hide_index=True)
    s = CM.stats([r.multiple for r in CM.used_rows(rows)])
    if s.n:
        st.dataframe(pd.DataFrame([{"Usable peers": s.n, "Median": CM.fmt_multiple(s.median),
                                    "Arithmetic mean": CM.fmt_multiple(s.mean),
                                    "Harmonic mean": CM.fmt_multiple(s.harmonic),
                                    "25th percentile": CM.fmt_multiple(s.q1), "75th percentile": CM.fmt_multiple(s.q3),
                                    "Lowest": CM.fmt_multiple(s.low), "Highest": CM.fmt_multiple(s.high)}]),
                     hide_index=True)
        st.caption("The harmonic mean dampens the pull of very large multiples; the arithmetic mean is pulled up by "
                   "them; the median ignores both ends. These are statistics of the peers' multiples, not an average "
                   "of valuation methods.")
    _evidence(c, mode, s)
    _choices(c, s)
    for p in CM.problems(c, mode):
        st.warning("**Comparables:** " + p, icon=":material/rule:")


def _choices(c: CaseState, s):
    name, why, _ = CM.benchmark(c)
    a, b = st.columns([1, 3])
    names = list(CM.BENCHMARKS)
    new = a.selectbox("Benchmark", names, index=names.index(name), format_func=lambda n: CM.BENCHMARKS[n].capitalize(),
                      key=wkey(c, "comp_bench"))
    bwhy = b.text_input("Why this benchmark (needed unless the median)", value=why, key=wkey(c, "comp_bench_why"))
    CM.set_setting(c, "benchmark", new, reason=bwhy.strip())
    pct, pwhy, _ = CM.premium(c)
    a, b = st.columns([1, 3])
    newp = a.number_input("Your premium (+) or discount (-) to the benchmark, %", value=float(pct), step=1.0,
                          min_value=-90.0, max_value=300.0, key=wkey(c, "comp_prem"))
    newwhy = b.text_input("Why the company deserves it (growth, risk, margins, ROE against the peers)", value=pwhy,
                          key=wkey(c, "comp_prem_why"))
    CM.set_premium(c, newp, newwhy)
    if s.n and s.get(new) is not None:
        st.caption(f"Multiple applied: {CM.fmt_multiple(s.get(new))} x (1 {'+' if newp >= 0 else '-'} "
                   f"{abs(newp):g}%) = {CM.fmt_multiple(s.get(new) * (1 + newp / 100))}. Argue it from the evidence "
                   "above; a premium against every driver is challenged in the Thesis audit (T15).")


def _evidence(c: CaseState, mode: str, s):
    """A4b: the evidence for a premium or discount. Evidence only: nothing here changes a value."""
    with st.expander("Evidence for a premium or discount (side by side, justified multiple, regression, the peers' "
                     "history)", icon=":material/balance:", expanded=False):
        side = CE.side_by_side(c, mode)
        st.markdown("**The company against its peers** (page 11's ratio definitions; the company's figures from "
                    "page 11, the peers' from their figures)")
        view = []
        for r in side:
            row = {"Driver": r.driver.label, "Company": CE.fmt(r.company, r.driver.unit),
                   "Peer median": CE.fmt(r.median, r.driver.unit), "Company is": r.position,
                   f"Usually pushes {mode}": r.pushes}
            row.update({name: CE.fmt(v, r.driver.unit) for name, v in r.peers})
            view.append(row)
        st.dataframe(pd.DataFrame(view), hide_index=True)
        up, down = CE.direction_counts(side)
        st.caption(f"{up} driver(s) point towards a premium and {down} towards a discount. The app does not turn "
                   "these into a number: the premium is yours, with a reason. "
                   + " ".join(f"{d.label}: {d.note}." for d in CE.DRIVERS if d.note and mode in d.applies))

        j = CE.justified(c, mode)
        st.markdown("**Justified multiple from your own inputs** (the forecasted-fundamentals approach)")
        if j.value is not None:
            bench = s.get(CM.benchmark(c)[0]) if s.n else None
            gap = (f" The peers' benchmark {CM.fmt_multiple(bench)} is {bench / j.value - 1:+.0%} against it: either "
                   "the peers are priced high (or low), or your inputs are cautious (or bold)." if bench else "")
            st.info(f"{j.formula} = **{CM.fmt_multiple(j.value)}**.{gap}", icon=":material/function:")
        else:
            st.caption((j.formula + ": " if j.formula else "") + j.why + ".")
        if j.inputs:
            st.dataframe(pd.DataFrame(j.inputs, columns=["Input", "Value", "From"]), hide_index=True)

        reg = CE.regression(c, mode)
        st.markdown(f"**Regression of {mode} on {reg.driver.label.lower()}** (evidence, never the value; K7)")
        if reg.slope is None:
            st.caption(reg.why + ".")
        else:
            fitted = (f" The company's {CE.fmt(reg.company_x, reg.driver.unit)} gives a fitted {mode} of "
                      f"{CM.fmt_multiple(reg.fitted)}." if reg.fitted is not None else "")
            st.info(f"{reg.n} peers: {mode} = {reg.intercept:,.2f} + {reg.slope / 100:,.3f} x (driver in % points); "
                    f"R² {reg.r2:.2f}, t-statistic of the slope {reg.t:,.2f}." + fitted, icon=":material/scatter_plot:")
        st.caption(CE.CAUTIONS)

        h = CE.peers_history(c, mode)
        st.markdown("**Are the peers themselves expensive?** (fetched peers at their past year ends; K8)")
        if h is None:
            st.caption("Needs fetched peers: their frozen statements and prices give the past multiples.")
        else:
            hv = [{"Peer": name, **{p: CM.fmt_multiple(v) for p, v in zip(h.positions, vals)},
                   "Today": CM.fmt_multiple(t)} for name, vals, t in h.rows]
            hv.append({"Peer": "Median", **{p: CM.fmt_multiple(m) for p, m in zip(h.positions, h.medians)},
                       "Today": CM.fmt_multiple(h.today)})
            st.dataframe(pd.DataFrame(hv), hide_index=True)
            if h.above_all:
                st.warning("Today's peer median is above every past year end: the peer group may be priced high, so "
                           "a relative value may overstate the share (T18).", icon=":material/trending_up:")
            st.caption((h.why + ". " if h.why else "") + h.caveat)

        if mode == "P/E":
            _normalised(c)


def _normalised(c: CaseState):
    ne = CE.normalised_eps(c)
    if ne is None:
        return
    st.markdown("**Normalised EPS** (cyclical earnings, Module 2: one year's EPS misleads; K9)")
    st.caption(f"From page 11, in its units (per share when net income and shares are in the same units). Latest EPS "
               f"{_fmt(ne.latest_eps)}.")
    opts = []
    if ne.average_eps is not None:
        opts.append(("avg", f"Average EPS over {ne.years} year(s): {_fmt(ne.average_eps)}", ne.average_eps,
                     f"normalised EPS: average of {ne.years} years on page 11 (A4b)"))
    if ne.roe_eps is not None:
        opts.append(("roe", f"Average ROE {ne.average_roe:.1%} x current book value per share {_fmt(ne.bvps)} = "
                     f"{_fmt(ne.roe_eps)}", ne.roe_eps, "normalised EPS: average ROE x current BVPS, page 11 (A4b)"))
    if not opts:
        st.caption("Page 11 has no net income and shares to normalise from.")
        return
    for key, label, value, note in opts:
        a, b = st.columns([3, 1])
        a.write(label)
        if b.button("Use as the company's EPS", key=wkey(c, "comp_norm", key)):
            mode = "P/E"
            entry = c.inputs.setdefault("multiples", {"mode": mode, "params": {}, "rows": {}})
            entry.setdefault("params", {}).setdefault(mode, {})["metric"] = {
                "value": round(value, 4), "provenance": "Calculated", "note": note, "at": CM.now_iso()}
            for k in [k for k in st.session_state if isinstance(k, str)
                      and k.startswith(wkey(c, "params", "multiples", mode))]:
                st.session_state.pop(k, None)
            st.rerun()
