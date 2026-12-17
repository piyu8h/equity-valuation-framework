"""Module 7: valuation workspace (calculators, historical data, discount-rate helpers, adjustments)."""
from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from evf.analysis import method_inputs, selected_methods
from evf.calcs import registry as R
from evf.config_loader import ReadingPack
from evf.interview import flow
from evf.session.state import CaseState
from evf.ui.common import as_float, clean_value, go, money, prov_badge, replace_table, table_editor, typed_frame, wkey
from evf.fundamentals.ratios import load_settings, module7_summary, with_all_lines
from evf.ui.pages_interview import module_header
from evf.track.log import stamped
from evf.ui.page_scenarios import scenarios_panel
from evf.ui.page_comparables import comparables_panel

# The shared history table (Module 7 and page 11): lines and years come from config/fundamentals/ratios.yaml.
HIST_ITEMS = list(load_settings().lines)
HIST_YEARS = list(load_settings().years)

EXPLAIN = {
    "ddm": "This is the present value of the dividends you expect a minority shareholder to receive, discounted at the "
           "required return on equity. It is an estimate of intrinsic value per share, not a price forecast.",
    "fcfe": "This is the present value of all cash that could be paid to shareholders after reinvestment and debt flows, "
            "per share. It measures what equity holders are entitled to, not just what is paid out (R17 p5-p6).",
    "fcff": "This values the whole firm's operating cash flows at the WACC, then subtracts debt to reach equity. It suits "
            "control and enterprise perspectives (R17 p7).",
    "ri": "This is book value plus the present value of profits earned above the cost of equity. If ROE equals the cost "
          "of equity, the share is worth its book value.",
    "multiples": "This is a relative value: what the share would be worth at the peer group's typical multiple. It says "
                 "whether the stock is cheap or expensive versus peers, not whether it is cheap in absolute terms (R17 p6).",
    "asset_based": "This is the market value of what the company owns, less what it owes. It ignores value created by "
                   "operations and unrecorded intangibles.",
    "liquidation": "This is what shareholders would receive if the assets were sold and liabilities paid. The orderly "
                   "value assumes time to obtain better prices (R17 p2).",
    "sotp": "This values each division separately and adds them up. Compare it with the market value to see whether a "
            "conglomerate discount exists (R17 p6).",
}


def _param_editor(c: CaseState, method: str, mode: str, specs: list, raw: dict) -> dict:
    ek = wkey(c, "params", method, mode)
    bk = ek + ":base"
    if ek not in st.session_state or bk not in st.session_state:
        rows = []
        for s in specs:
            e = raw.get(s.key) or {}
            rows.append({"Input": s.label + ("" if s.required else ""), "Value": e.get("value"),
                         "Unit": {"pct": "%", "count": "years", "shares": "number", "multiple": "x"}.get(s.unit, "amount"),
                         "Provenance": e.get("provenance") or "User-provided", "Note": e.get("note")})
        st.session_state[bk] = typed_frame(pd.DataFrame(rows, columns=["Input", "Value", "Unit", "Provenance", "Note"]),
                                           {"Input", "Unit", "Provenance", "Note"})
    edited = st.data_editor(
        st.session_state[bk], key=ek, hide_index=True, num_rows="fixed", disabled=["Input", "Unit"],
        column_config={"Value": st.column_config.NumberColumn("Value", format="%.4f"),
                       "Provenance": st.column_config.SelectboxColumn("Provenance", options=R.PROVENANCE, required=True),
                       "Note": st.column_config.TextColumn("Note / source")})
    out = {}
    for s, rec in zip(specs, edited.to_dict("records")):
        v = clean_value(rec.get("Value"))
        new = {"value": None if v is None else float(v),
               "provenance": clean_value(rec.get("Provenance")) or "User-provided", "note": clean_value(rec.get("Note"))}
        at = stamped(raw.get(s.key), new, ("value", "provenance", "note"))   # decision log (A7a)
        out[s.key] = {**new, **({"at": at} if at else {})}
    return out


def _set_param(c: CaseState, method: str, mode: str, key: str, value: float, provenance: str, note: str):
    entry = c.inputs.setdefault(method, {"mode": mode, "params": {}, "rows": {}})
    from evf.data.importer import now_iso
    entry.setdefault("params", {}).setdefault(mode, {})[key] = {"value": value, "provenance": provenance, "note": note,
                                                               "at": now_iso()}
    st.session_state.pop(wkey(c, "params", method, mode), None)
    st.session_state.pop(wkey(c, "params", method, mode) + ":base", None)


def calculator_panel(p: ReadingPack, c: CaseState, method: str):
    calc = R.CALCULATORS[method]
    role = c.selection[method].get("role", "supporting")
    entry = c.inputs.setdefault(method, {"mode": R.default_mode(method), "params": {}, "rows": {}})
    with st.expander(f"{calc.title} ({role})", expanded=True, icon=":material/calculate:"):
        modes = list(calc.modes)
        if len(modes) > 1:
            mode = st.radio("Model variant", modes, index=modes.index(entry.get("mode", modes[0])),
                            format_func=lambda m: calc.modes[m][0], horizontal=True, key=wkey(c, "mode", method))
        else:
            mode = modes[0]
        entry["mode"] = mode
        specs = calc.specs(mode)
        raw = entry.setdefault("params", {}).get(mode, {})
        st.caption("Enter percentages as numbers (8 means 8%). Optional inputs can be left blank. Set the provenance of every value.")
        entry["params"][mode] = _param_editor(c, method, mode, specs, raw)
        cols = calc.table_columns(mode)
        if method == "multiples":
            comparables_panel(c, mode)              # stage A4a (docs/24): named, sourced peers
        elif cols:
            st.markdown("**Table inputs**")
            rows = entry.setdefault("rows", {}).get(mode, [])
            entry["rows"][mode] = table_editor(c, f"{method}:{mode}", cols, rows)

        _, raw_now, rows_now = method_inputs(c, method)
        res = R.run(method, mode, raw_now, rows_now, c.facts.get("currency"))
        st.markdown("**Formula**")
        st.code(res.formula, language=None, wrap_lines=True)
        if res.missing:
            st.warning("**Cannot calculate yet: missing** " + "; ".join(R_label(specs, m) for m in res.missing) +
                       ". The app does not fill gaps with made-up numbers.", icon=":material/block:")
        for e in res.errors:
            st.error(e)
        if res.ok:
            cur = c.facts.get("currency") or ""
            m1, m2 = st.columns(2)
            m1.metric("Value per share", money(res.value_per_share, cur))
            if res.equity_value is not None:
                m2.metric("Equity value", money(res.equity_value, cur))
            df = pd.DataFrame([(lbl, (f"{v:,.2f}x" if unit == "multiple" else f"{v:,.2f}")) for lbl, v, unit in res.lines],
                              columns=["Calculated line", "Value"])
            st.dataframe(df, hide_index=True)
            st.markdown(prov_badge("Calculated") + " values above are calculated from your inputs.")
            illus = [s.label for s in specs if (raw_now.get(s.key) or {}).get("provenance") == "Illustrative assumption"
                     and (raw_now.get(s.key) or {}).get("value") is not None]
            if illus:
                st.markdown(prov_badge("Illustrative assumption") + " used for: " + ", ".join(illus))
            for w in res.warnings:
                st.warning(w, icon=":material/warning:")
            st.info("**What this means:** " + EXPLAIN[method], icon=":material/lightbulb:")
        forecast_checks(p, c, method, mode, raw_now)


def R_label(specs, key):
    for s in specs:
        if s.key == key:
            return s.label
    return key


def forecast_checks(p: ReadingPack, c: CaseState, method: str, mode: str, raw: dict):
    """FR-4.5: challenge growth assumptions against the industry and competitive analysis."""
    ind = flow.industry_assessment(c.facts)
    growth = [(k, (raw.get(k) or {}).get("value")) for k in ("g", "g1", "g2")]
    high = [(k, v) for k, v in growth if v is not None and v > 8]
    issues = []
    if high and (ind["result"] == "Unattractive" or c.facts.get("force_rivalry") == "high"):
        issues.append(f"Growth of {max(v for _, v in high):.1f}% looks optimistic for an industry rated "
                      f"{ind['result'].lower()} / rivalry {c.facts.get('force_rivalry', 'not rated')} (Module 4).")
    if high and c.facts.get("execution") == "weak":
        issues.append("Module 4 rates the company's strategic execution as weak; high growth needs strong execution.")
    for i in issues:
        st.warning("**Forecast check:** " + i, icon=":material/query_stats:")


def discount_rate_helper(c: CaseState):
    with st.expander("Discount-rate helpers (CAPM and WACC; CFA, supplementary to Reading 17)", icon=":material/percent:"):
        st.caption("These formulas come from other CFA Level II readings. Results are tagged 'Calculated'.")
        a, b, d = st.columns(3)
        rf = a.number_input("Risk-free rate (%)", value=None, key=wkey(c, "capm_rf"))
        beta = b.number_input("Beta", value=None, key=wkey(c, "capm_beta"))
        use_illus = st.toggle("Use the illustrative equity risk premium (5%)", key=wkey(c, "capm_illus"),
                              help="Teaching default only. It will be badged 'Illustrative assumption'.")
        erp = 5.0 if use_illus else d.number_input("Equity risk premium (%)", value=None, key=wkey(c, "capm_erp"))
        if rf is not None and beta is not None and erp is not None:
            r = R.capm(rf, beta, erp)
            note = f"CAPM: {rf}% + {beta} x {erp}%" + (" (ERP illustrative)" if use_illus else "")
            st.success(f"Required return on equity r = {r:.2f}%  ({note})")
            if st.button("Use this r in all selected equity models", key=wkey(c, "capm_apply")):
                prov = "Illustrative assumption" if use_illus else "Calculated"
                for m in selected_methods(c):
                    mode = (c.inputs.get(m) or {}).get("mode") or R.default_mode(m)
                    if any(s.key == "r" for s in R.CALCULATORS[m].specs(mode)):
                        _set_param(c, m, mode, "r", round(r, 4), prov, note)
                st.rerun()
        st.divider()
        cols = st.columns(5)
        we = cols[0].number_input("Equity weight (%)", value=None, key=wkey(c, "w_we"))
        re_ = cols[1].number_input("Cost of equity (%)", value=None, key=wkey(c, "w_re"))
        wd = cols[2].number_input("Debt weight (%)", value=None, key=wkey(c, "w_wd"))
        rd = cols[3].number_input("Pre-tax cost of debt (%)", value=None, key=wkey(c, "w_rd"))
        tax = cols[4].number_input("Tax rate (%)", value=None, key=wkey(c, "w_tax"))
        if None not in (we, re_, wd, rd, tax):
            if abs(we + wd - 100) > 0.01:
                st.warning("Weights should add up to 100%.")
            w = R.wacc(we / 100, re_, wd / 100, rd, tax / 100)
            st.success(f"WACC = {w:.2f}%")
            if "fcff" in selected_methods(c) and st.button("Use this WACC in the FCFF model", key=wkey(c, "wacc_apply")):
                mode = (c.inputs.get("fcff") or {}).get("mode") or R.default_mode("fcff")
                _set_param(c, "fcff", mode, "wacc", round(w, 4), "Calculated", "WACC helper")
                st.rerun()


def _template_bytes() -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame({"Line item": HIST_ITEMS, **{y: [None] * len(HIST_ITEMS) for y in HIST_YEARS}}).to_excel(
            xw, sheet_name="Historical", index=False)
        pd.DataFrame({"Company": [None] * 5, "Multiple": [None] * 5}).to_excel(xw, sheet_name="Comparables", index=False)
        pd.DataFrame({"Instructions": [
            "Fill in the 'Historical' sheet (amounts in your reporting currency, consistent units). Leave a cell "
            "blank if you do not have the figure: it is never estimated.",
            "Enter every amount as a positive number, including capital expenditure, dividends and interest. Only "
            "EBIT, pre-tax income, income tax, net income, operating cash flow and book equity may be negative.",
            "Optionally list peer multiples in the 'Comparables' sheet (one multiple type at a time). They become "
            "typed peers labelled 'basis not checkable': give each a reason and its figures in Module 7.",
            "Upload the file in Module 7. Values are tagged 'External source' - add the source in the Note column after upload.",
            "Nothing is stored on any server; the file is read in memory only."]}).to_excel(xw, sheet_name="Read me", index=False)
    return buf.getvalue()


def historical_panel(c: CaseState, expanded: bool = False, summary: bool = True):
    """The shared history table (Module 7 and page 11): template, upload, editable table."""
    with st.expander("Historical financial data (optional; upload or type)", icon=":material/table_chart:",
                     expanded=expanded):
        st.download_button("Download the Excel input template", _template_bytes(), "EVF_input_template.xlsx",
                           key=wkey(c, "tpl"), icon=":material/download:")
        up = st.file_uploader("Upload a completed template (.xlsx)", type=["xlsx"], key=wkey(c, "upload_hist"))
        if up is not None and st.session_state.get(wkey(c, "upload_done")) != up.file_id:
            try:
                xl = pd.ExcelFile(io.BytesIO(up.getvalue()))
                hist = xl.parse("Historical")
                c.historicals = [{k: (None if (isinstance(v, float) and v != v) else v) for k, v in r.items()}
                                 for r in hist.to_dict("records")]
                for r in c.historicals:
                    r["Provenance"], r["Note"] = "External source", f"uploaded file {up.name}"
                if "Comparables" in xl.sheet_names and "multiples" in selected_methods(c):
                    comps = xl.parse("Comparables").dropna(how="all")
                    mode = (c.inputs.get("multiples") or {}).get("mode") or R.default_mode("multiples")
                    from evf.comparables import model as CM     # stage A4a: typed peers, multiple only (K4)
                    CM.adopt_legacy(c, mode)
                    for r in comps.to_dict("records"):
                        CM.add_typed(c, r.get("Company"), mode, r.get("Multiple"), f"uploaded file {up.name}")
                    for k in [k for k in st.session_state if isinstance(k, str)
                              and k.startswith((wkey(c, "comp_ids"), wkey(c, "comp_figs")))]:
                        st.session_state.pop(k, None)
                replace_table(c, "historicals")
                st.session_state[wkey(c, "upload_done")] = up.file_id
                st.success("File read in memory. Values are tagged 'External source'.")
                st.rerun()
            except Exception as exc:  # noqa: BLE001 - show any parsing problem to the user
                st.error(f"Could not read this file: {exc}")
        st.caption("Enter amounts as positive numbers (capital expenditure, dividends and interest too). Blank = not "
                   "available; nothing is estimated. The same table feeds page 11, Fundamental analysis.")
        rows = with_all_lines(c.historicals)
        c.historicals = table_editor(c, "historicals", [("Line item", "text")] + [(y, "money") for y in HIST_YEARS], rows)
        ratios = module7_summary(c.historicals) if summary else []
        if ratios:
            st.markdown("**Calculated ratios** " + prov_badge("Calculated"))
            st.dataframe(pd.DataFrame(ratios, columns=["Ratio", "Value", "Meaning"]), hide_index=True)
            if st.button("See all 32 ratios: 11. Fundamental analysis", key=wkey(c, "to_m11"),
                         icon=":material/arrow_forward:"):
                go("m11")
                st.rerun()


def adjustments_panel(c: CaseState):
    adj = c.adjustments
    with st.expander("Adjustments: control premium and discounts (CFA, supplementary)", icon=":material/tune:"):
        st.caption("Applied in sequence to the methods you choose. Each needs a rationale; each step is shown separately in the results.")
        eff = c.facts
        if eff.get("perspective") in ("controlling", "enterprise"):
            st.info("Control perspective: consider a control premium (advisory AV1). Avoid double counting if the model already "
                    "reflects the controlling owner's cash flows.")
        for key, label in (("control_premium", "Control premium (%)"), ("dlom", "Discount for lack of marketability (%)"),
                           ("illiquidity", "Illiquidity discount (%)")):
            cols = st.columns([1, 3])
            cur = adj.get(key) or {}
            pct = cols[0].number_input(label, value=as_float(cur.get("pct")), min_value=0.0, max_value=100.0, key=wkey(c, "adj", key))
            why = cols[1].text_input("Rationale", value=cur.get("rationale", ""), key=wkey(c, "adjwhy", key))
            if pct:
                new = {"pct": pct, "rationale": why}
                at = stamped(cur, new, ("pct", "rationale"))
                adj[key] = {**new, **({"at": at} if at else {})}
                if not why.strip():
                    cols[1].error("Rationale required.")
            else:
                adj.pop(key, None)
        sel = selected_methods(c)
        adj["apply_to"] = st.multiselect("Apply the adjustments to", sel, default=[m for m in adj.get("apply_to", []) if m in sel],
                                         format_func=lambda m: R.CALCULATORS[m].title, key=wkey(c, "adj_apply"))


def render_valuation(p: ReadingPack, c: CaseState):
    module_header(p, "m7")
    sel = selected_methods(c)
    if not sel:
        st.info("No methods selected yet. Choose methods in Module 6 first.")
        if st.button("Go to Module 6", key=wkey(c, "to_m6")):
            go("m6")
            st.rerun()
        return
    ind = flow.industry_assessment(c.facts)
    st.caption(f"Context from earlier modules: industry {ind['result'].lower()} · strategy "
               f"{p.option_label('strategy', c.facts.get('strategy'))} · statement quality "
               f"{flow.quality_summary(p, c.facts)['overall'].replace('_', ' ')}")
    historical_panel(c)
    discount_rate_helper(c)
    order = sorted(sel, key=lambda m: 0 if c.selection[m].get("role") == "primary" else 1)
    for m in order:
        calculator_panel(p, c, m)
    adjustments_panel(c)
    scenarios_panel(c)
    if st.button("Continue to interpretation", type="primary", icon=":material/arrow_forward:", key=wkey(c, "to_m8")):
        go("m8")
        st.rerun()
