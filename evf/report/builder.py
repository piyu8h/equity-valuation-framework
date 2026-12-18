"""Builds the equity research report model from a case (FR-9.1 to 9.6).

Every block carries a label: Fact, Estimate, Assumption, Analyst judgement, or Note.
The app never writes the thesis or the conclusion: those come from the analyst.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from evf.data.importer import history_exclusions
from evf.analysis import CaseAnalysis, illustrative_inputs
from evf.calcs import registry as R
from evf.config_loader import ReadingPack
from evf.engine.engine import VERDICT_LABELS
from evf.interview.flow import FORCES, checklist_value
from evf.combined.view import build_combined
from evf.fundamentals.checks import checklist_links, forecast_check, history_text
from evf.fundamentals.ratios import analyse_history, is_financial_institution
from evf.fundamentals.ratios import load_settings as load_fa_settings
from evf.nlp.case_link import LIMITS, analyse_transcript
from evf.nlp.confidence import language_notes
from evf.session.state import CaseState

FACT, ESTIMATE, ASSUMPTION, JUDGEMENT, NOTE = "Fact", "Estimate", "Assumption", "Analyst judgement", "Note"
OPINION = "Opinion"            # the analyst's own words in the investment memo (A5, Standard V(B))


@dataclass
class Block:
    kind: str                 # para | bullets | table
    label: str | None
    content: object           # str | list[str] | {"columns": [...], "rows": [[...]]}


@dataclass
class Section:
    number: int
    title: str
    blocks: list = field(default_factory=list)

    def para(self, text, label=None):
        if text:
            self.blocks.append(Block("para", label, text))

    def bullets(self, items, label=None):
        items = [i for i in items if i]
        if items:
            self.blocks.append(Block("bullets", label, items))

    def table(self, columns, rows, label=None):
        if rows:
            self.blocks.append(Block("table", label, {"columns": columns, "rows": rows}))


@dataclass
class Report:
    title: str
    subtitle: str
    draft: bool
    draft_reasons: list
    sections: list
    front: list = field(default_factory=list)     # unnumbered pages before section 1: the investment memo (A5a)


def fmt(v, unit="money", currency=""):
    if v is None:
        return "-"
    if unit == "pct":
        return f"{v:.2%}"
    if unit == "multiple":
        return f"{v:,.2f}x"
    if unit in ("number", "count"):
        return f"{v:,.0f}"
    return f"{currency + ' ' if currency else ''}{v:,.2f}"


def _o(pack, case, fact):
    return pack.option_label(fact, case.facts.get(fact))


def build_report(pack: ReadingPack, case: CaseState, an: CaseAnalysis) -> Report:
    f, interp, cur = case.facts, case.interpretation or {}, case.facts.get("currency") or ""
    name = case.company_name or "(company name not entered)"
    critical_open = [u for u in an.unresolved if u["critical"]]
    draft_reasons = []
    if critical_open:
        draft_reasons.append("unresolved critical assumptions: " + ", ".join(u["label"] for u in critical_open))
    if not an.valued():
        draft_reasons.append("no valuation has been calculated yet")
    if not interp.get("conclusion"):
        draft_reasons.append("the analyst's conclusion has not been written")
    illus = illustrative_inputs(case)
    if illus:
        draft_reasons.append("illustrative (teaching) inputs are still used in: "
                             + ", ".join(R.CALCULATORS[m].title for m in illus))
    from evf.audit import auditor as AUD
    n_aud = len(AUD.open_material(AUD.review(case, an, pack=pack)))
    if n_aud:
        draft_reasons.append(f"{n_aud} material challenge{'s' if n_aud > 1 else ''} unanswered (Thesis audit)")
    sections: list[Section] = []
    price = f.get("market_price")

    # 1 Executive summary
    s = Section(1, "Executive summary")
    s.para(f"{name} ({f.get('ticker') or 'unlisted'}{', ' + f['exchange'] if f.get('exchange') else ''}) - "
           f"{f.get('industry') or 'industry not entered'}. Purpose: {_o(pack, case, 'purpose')}. "
           f"Valuation date: {f.get('valuation_date') or 'not entered'}.", FACT)
    vals = [f"{o.title} ({o.role}): {fmt(o.adjusted_value, currency=cur)} per share" for o in an.valued()]
    s.bullets(vals, ESTIMATE)
    if price:
        s.para(f"Market price: {fmt(price, currency=cur)} ({f.get('market_price_source') or 'source not stated'}, "
               f"{f.get('market_price_date') or 'date not stated'}).", FACT)
    if interp.get("point_estimate") is not None:
        s.para(f"Concluded value: {fmt(interp['point_estimate'], currency=cur)} per share "
               f"(approach: {interp.get('approach_label', 'not stated')}).", JUDGEMENT)
        if price:
            gap = interp["point_estimate"] / price - 1
            s.para(f"Potential mispricing: {gap:+.1%} versus the market price. This is perceived mispricing, which "
                   f"equals actual mispricing plus valuation error (R17 p1).", ESTIMATE)
    s.para(interp.get("recommendation"), JUDGEMENT)
    sections.append(s)

    # 2 Purpose and scope
    s = Section(2, "Purpose and scope of the valuation")
    s.table(["Item", "Answer"], [
        ["Purpose", _o(pack, case, "purpose")], ["Intended audience", _o(pack, case, "audience")],
        ["Interest valued", _o(pack, case, "interest")], ["Investment horizon", _o(pack, case, "horizon")],
        ["Valuation date", f.get("valuation_date") or "-"], ["Currency", cur or "-"],
    ], FACT)
    s.para("Framework: CFA Level II Reading 17, Equity Valuation: Applications and Processes "
           f"({pack.interview['reading']['source_edition']}).", NOTE)
    sections.append(s)

    # 3 Company overview
    s = Section(3, "Company overview")
    s.bullets([f"Business model: {f.get('profile_model')}" if f.get('profile_model') else None,
               f"Revenue sources: {f.get('profile_revenue')}" if f.get('profile_revenue') else None,
               f"Cost structure: {f.get('profile_costs')}" if f.get('profile_costs') else None,
               f"Growth drivers: {f.get('profile_growth')}" if f.get('profile_growth') else None,
               f"Geography: {f.get('profile_geography')}" if f.get('profile_geography') else None], FACT + " (analyst-provided)")
    chars = [["Segments", _o(pack, case, "segments_count")], ["Stage", _o(pack, case, "growth_stage")],
             ["Profitability", _o(pack, case, "profitability")], ["Earnings growth estimable", _o(pack, case, "earnings_growth_estimable")],
             ["Dividends", _o(pack, case, "dividends")], ["Free cash flow", _o(pack, case, "fcf_sign")],
             ["Leverage", _o(pack, case, "leverage")], ["Intangible assets", _o(pack, case, "intangibles")],
             ["Asset base", _o(pack, case, "asset_type")]]
    s.table(["Characteristic", "Assessment"], chars, JUDGEMENT)
    if isinstance(f.get("segments"), list) and f["segments"]:
        s.table(["Segment", "Industry", "% of revenue", "% of profit"],
                [[r.get("Segment"), r.get("Industry"), r.get("% of revenue"), r.get("% of profit")] for r in f["segments"]], FACT + " (analyst-provided)")
    sections.append(s)

    # 4 Industry analysis
    s = Section(4, "Industry analysis (Porter's five forces, R17 p4)")
    s.table(["Force", "Rating", "Evidence"],
            [[label, pack.option_label(fact, f.get(fact)), f.get(fact + "_ev") or "-"] for fact, label in FORCES], JUDGEMENT)
    s.para(f"Industry attractiveness: {an.industry['result']} (score {an.industry['score']:+d}; Low = +1, Medium = 0, High = -1 per force).", JUDGEMENT)
    sections.append(s)

    # 5 Competitive positioning
    s = Section(5, "Competitive positioning")
    s.para(f"Generic strategy: {_o(pack, case, 'strategy')}. Execution over time: {_o(pack, case, 'execution')}.", JUDGEMENT)
    s.para(f.get("execution_ev"), FACT + " (analyst-provided evidence)")
    s.para(f.get("profile_position"), JUDGEMENT)
    sections.append(s)

    # 6 Financial statement quality
    s = Section(6, "Financial statement quality assessment")
    c = an.quality["counts"]
    s.para(f"Overall: {an.quality['overall'].replace('_', ' ')}. No concern: {c['none']}; potential warning signs: {c['warning']}; "
           f"significant concerns: {c['significant']}; insufficient information: {c['insufficient']}. "
           "A warning sign is not evidence of wrongdoing.", JUDGEMENT)
    s.table(["Item", "Classification", "Evidence"],
            [[it["title"], checklist_value(f, it["id"]).replace("none", "no concern"), f.get(f"chk_{it['id']}_ev") or "-"]
             for it in an.quality["flagged_items"]], JUDGEMENT)
    sections.append(s)

    # 7 Valuation assumptions
    s = Section(7, "Valuation assumptions")
    s.table(["Assumption", "Choice"], [
        ["Going concern", _o(pack, case, "going_concern")], ["Definition of value", _o(pack, case, "value_definition")],
        ["Perspective", _o(pack, case, "perspective")], ["Synergies", _o(pack, case, "synergies")]], ASSUMPTION)
    rows = []
    for o in an.outcomes.values():
        calc = R.CALCULATORS[o.method_id]
        mode, raw, _ = _inputs(case, o.method_id)
        for spec in calc.specs(mode):
            e = raw.get(spec.key) or {}
            if e.get("value") is not None:
                unit = "%" if spec.unit == "pct" else ""
                rows.append([calc.title, spec.label, f"{e['value']}{unit}", e.get("provenance", "User-provided"), e.get("note") or ""])
    s.table(["Method", "Input", "Value", "Provenance", "Note"], rows, ASSUMPTION)
    s.bullets([f"{u['label']}: {u['status']}" for u in an.unresolved], "Unresolved")
    sections.append(s)

    # 8 Methodologies
    s = Section(8, "Selected valuation methodologies (R17 p7 criteria)")
    s.table(["Method", "Engine verdict", "Company", "Data", "Purpose", "Total", "Selected"],
            [[r.name, VERDICT_LABELS[r.verdict], r.dims["C"], r.dims["D"], r.dims["P"], r.total,
              (case.selection.get(m, {}).get("role", "").title() if case.selection.get(m, {}).get("selected") else "-")]
             for m, r in an.engine.methods.items()], ESTIMATE)
    overrides = [f"{an.engine.methods[m].name}: {sel.get('override_reason')}" for m, sel in case.selection.items()
                 if sel.get("selected") and sel.get("override_reason")]
    s.bullets(overrides, "Override rationale (Analyst judgement)")
    s.bullets([f"{a['text']} [{a['source']}]" for a in an.engine.advisories], NOTE)
    sections.append(s)

    # 9 Results
    s = Section(9, "Valuation results")
    res_rows = []
    for o in an.outcomes.values():
        r = o.result
        rng = f"{fmt(o.vrange[0])} - {fmt(o.vrange[1])}" if o.vrange else "-"
        res_rows.append([o.title, o.role.title(), fmt(r.value_per_share) if r.ok else "not calculated",
                         fmt(o.adjusted_value) if r.ok else "-", rng])
    s.table(["Method", "Role", "Value per share", "After adjustments", "Sensitivity range"], res_rows, ESTIMATE)
    for o in an.outcomes.values():
        if o.adjustment_steps:
            s.bullets([f"{o.title}: " + " -> ".join(f"{lbl} = {fmt(v)}" for lbl, v in o.adjustment_steps)], ASSUMPTION)
        if o.result.ok:
            s.bullets([f"{o.title}: {w}" for w in o.result.warnings], NOTE)
    s.para(interp.get("approach_rationale"), JUDGEMENT)
    for d in interp.get("differences", []) or []:
        s.para(f"{d.get('pair')}: {d.get('cause')} - {d.get('note') or ''}", JUDGEMENT)
    sections.append(s)

    # 10 Sensitivity
    s = Section(10, "Sensitivity analysis")
    for o in an.outcomes.values():
        if o.sens:
            sx = o.sens
            head = [f"{sx['y_key']} \\ {sx['x_key']}"] + [_axis(v, sx["x_kind"]) for v in sx["xs"]]
            body = [[_axis(y, sx["y_kind"])] + [fmt(v) for v in row] for y, row in zip(sx["ys"], sx["grid"])]
            s.table(head, body, f"{ESTIMATE}: {o.title}")
        if o.tornado:
            s.bullets([f"{o.title}: '{t['input']}' +/-10% moves value between {fmt(t['low'])} and {fmt(t['high'])}" for t in o.tornado[:3]], ESTIMATE)
    sections.append(s)

    # 11 Thesis (from the investment memo when it has content, A5a; otherwise Module 9's earlier free text)
    from evf.memo import memo as MEMO
    has_memo = MEMO.has_content(case)
    s = Section(11, "Investment thesis")
    if has_memo:
        opts = MEMO.driver_options(case)
        s.para("Set out in the investment memo at the front of this report; its claims, as structured there:", NOTE)
        s.bullets([MEMO.claim_line(case, cl, opts) + (f" {cl['text']}" if cl.get("text") else "")
                   for cl in MEMO.items(case, "claims")], OPINION)
        s.bullets([f"{k.get('event') or 'event not named'} ({k.get('date') or 'no date'}; date from "
                   f"{k.get('date_source') or 'not stated'})" for k in MEMO.items(case, "catalysts")], OPINION)
    else:
        s.para(interp.get("thesis") or "[To be written by the analyst.]", JUDGEMENT)
        s.para(interp.get("catalysts"), JUDGEMENT)
    sections.append(s)

    # 12 Risks
    s = Section(12, "Risks")
    if has_memo:
        bear = MEMO.bear_options(case)
        s.bullets([f"{r.get('text') or 'not described'} (through {bear.get(r.get('driver'), 'no Bear driver chosen')})"
                   for r in MEMO.items(case, "risks")] or ["[No risk in the memo yet.]"], OPINION)
    else:
        s.para(interp.get("risks") or "[To be written by the analyst.]", JUDGEMENT)
    auto = []
    if an.industry["result"] == "Unattractive":
        auto.append("Industry structure is unattractive: margins may face long-term pressure.")
    if an.quality["overall"] in ("significant", "some_warning"):
        auto.append("Financial statement quality warning signs were identified (Section 6).")
    auto += [f"Unresolved: {u['label']}" for u in critical_open]
    s.bullets(auto, NOTE)
    sections.append(s)

    # 13 Conclusion
    s = Section(13, "Conclusion")
    s.para(interp.get("conclusion") or "[To be written by the analyst.]", JUDGEMENT)
    sections.append(s)

    # 14 References
    s = Section(14, "References and data limitations")
    refs = [f"CFA Level II, Reading 17: Equity Valuation: Applications and Processes - {pack.interview['reading']['source_edition']}.",
            "Model formulas: CFA Level II equity valuation readings (supplementary to Reading 17)."]
    if price:
        refs.append(f"Market price: {f.get('market_price_source') or 'source not stated'} ({f.get('market_price_date') or 'date not stated'}).")
    s.bullets(refs, FACT)
    s.bullets(["Provenance tags: User-provided, External source, Calculated, Illustrative assumption, Unresolved.",
               "Illustrative assumptions are teaching values, not market data.",
               "This report was produced with an educational tool. It is not investment advice."], NOTE)
    sections.append(s)

    for s in (confidence_section(case), fundamentals_section(pack, case), combined_section(pack, case, an),
              scenarios_section(case), implied_section(case), comparables_section(case), audit_section(pack, case, an), live_data_section(case), calls_section(case), decision_log_section(pack, case)):
        if s:                                   # appendices are numbered after the last section present
            s.number = sections[-1].number + 1
            sections.append(s)

    subtitle = f"Equity valuation report - prepared {date.today().isoformat()}"
    front = [memo_section(case, an)] if has_memo else []
    return Report(f"{name}", subtitle, bool(draft_reasons), draft_reasons, sections, front)


def memo_section(case: CaseState, an: CaseAnalysis) -> Section:
    """The investment memo (A5a, docs/25) as the report's first, unnumbered page: facts by the app, opinions by the
    analyst in their fixed shapes, and the checker's open flags."""
    from evf.memo import memo as MEMO
    s = Section(None, "Investment memo")
    st = MEMO.load_settings()
    fl = MEMO.facts(case, an)
    s.table(["Item", "Value", "Label", "From"], [[f.item, f.value, f.label, f.source] for f in fl], FACT)
    opts = MEMO.driver_options(case)
    claims = MEMO.items(case, "claims")
    s.table(["#", "Claim", "In the analyst's words"],
            [[i, MEMO.claim_line(case, cl, opts), cl.get("text") or "-"] for i, cl in enumerate(claims, 1)],
            f"{OPINION}: thesis")
    views = [(i, cl, MEMO.model_view(case, cl)) for i, cl in enumerate(claims, 1)]
    s.table(["#", "The analyst's own model", "Agreement"],
            [[i, "; ".join(mv.lines()) or "-",
              (f"DIFFERS: {mv.differs}" + (f" Explained: {cl['why']}" if cl.get("why") else " Not explained."))
              if mv.differs else (mv.agrees or "not compared")] for i, cl, mv in views if mv.lines() or mv.differs],
            f"{ESTIMATE}: the claims checked against the case (scenarios, page 11, comparables)")
    d = MEMO.memo(case).get("difference") or {}
    if d.get("text"):
        s.para(MEMO.difference_options(case).get(d.get("driver"), "Driver not chosen") + ".", ESTIMATE)
        s.para(d["text"], f"{OPINION}: where the analyst differs from the market")
    s.table(["Catalyst", "Expected", "Date from", "Bears on"],
            [[k.get("event") or "-", k.get("date") or "-", k.get("date_source") or "-",
              f"Claim {k['claim']}" if k.get("claim") else "-"] for k in MEMO.items(case, "catalysts")],
            f"{OPINION}: catalysts")
    bear = MEMO.bear_options(case)
    s.table(["Risk", "Through the Bear case"],
            [[r.get("text") or "-", bear.get(r.get("driver"), "not tied")] for r in MEMO.items(case, "risks")],
            f"{OPINION}: risks")
    s.bullets([MEMO.trigger_line(t) for t in MEMO.items(case, "triggers")], f"{OPINION}: what would change the view")
    it = case.interpretation or {}
    s.para(it.get("conclusion"), f"{OPINION}: conclusion")
    s.para(it.get("recommendation"), f"{OPINION}: recommendation")
    flags = MEMO.check(case)
    s.bullets([f"{f.part}, {f.kind}: {f.text}" for f in flags] or None, NOTE)
    s.para(f"Every claim and trigger is meant to be checkable: a number, a date and where to check. Checker rules: "
           f"config/memo/memo.yaml (fingerprint {st.fingerprint[:16]}...); {len(flags)} open flag(s). The app wrote "
           "none of the analyst's words.", NOTE)
    return s


def memo_report(pack: ReadingPack, case: CaseState, an: CaseAnalysis) -> Report:
    """The memo alone, for its one-page download."""
    name = case.company_name or "(company name not entered)"
    return Report(f"{name}: investment memo", f"Prepared {date.today().isoformat()} - the analyst's words; facts "
                  "from the case", False, [], [], [memo_section(case, an)])


def confidence_section(case: CaseState) -> Section | None:
    """Appendix from Module 10 (supplementary). Only when a transcript was analysed; never affects any value."""
    ta = analyse_transcript(case.transcript)
    if ta is None:
        return None
    t, r = case.transcript, ta.result
    s = Section(15, "Appendix: management language on the earnings call (supplementary)")
    s.para(f"Transcript: {t.get('label') or 'no label'} ({t.get('source') or 'source not stated'}). Scores come from "
           "a transparent word-and-rule model (Module 10) and describe language only. They are not part of the "
           "Reading 17 valuation and do not change any value in this report.", NOTE)
    rm = r.remarks
    s.bullets([f"Prepared and closing remarks: {rm.index:.1f} ({rm.band_label})" if rm and rm.scored else
               "Prepared and closing remarks: not scored",
               f"Q&A, average of {len(r.scored_answers)} scored answers: "
               + (f"{r.qa_index:.1f}" if r.qa_index is not None else "-"),
               "Gap (Q&A minus remarks): " + (f"{r.gap:+.1f} points" if r.gap is not None else "-")]
              + ([f"Tone of the remarks: {ta.tone.remarks.summary() if ta.tone.remarks else '-'}",
                  f"Tone of the Q&A answers (all words together): {ta.tone.qa.summary() if ta.tone.qa else '-'}"]
                 if ta.tone else []), ESTIMATE)
    tones = ta.tone.answers if ta.tone else [None] * len(r.answers)
    s.table(["Q", "Analyst", "Answered by", "Index", "Band", "Tone", "What drove it"],
            [[a.pair.number, a.pair.analyst, ", ".join(a.pair.answerers) or "-",
              "-" if a.score.index is None else f"{a.score.index:.1f}", a.score.band_label or "not scored",
              "-" if t is None else (f"{t.label_text} ({t.net:+.2f})" if t.scored else "too few words"),
              "; ".join(language_notes(a.score))] for a, t in zip(r.answers, tones)], ESTIMATE)
    s.bullets([x.replace("**", "") for x in LIMITS], NOTE)
    return s


def _ratio_text(cell, unit):
    if not cell.has_value:
        return "-"
    v = cell.value
    return f"{v:.1%}" if unit == "pct" else f"{v:,.1f}" if unit == "days" else f"{v:,.0f}" if unit == "money" \
        else f"{v:,.2f}"


def fundamentals_section(pack: ReadingPack, case: CaseState) -> Section | None:
    """Appendix from page 11 (supplementary). Only when figures were entered; never affects any value."""
    fa = analyse_history(case.historicals, financial_institution=is_financial_institution(case.facts),
                         excluded=history_exclusions(case))
    if not fa.has_data:
        return None
    units = (case.fundamentals or {}).get("units")
    s = Section(16, "Appendix: fundamental analysis (supplementary)")
    s.para("Ratios calculated from the historical figures in the case"
           + (f" ({case.facts.get('currency') or 'currency not stated'}, {units})" if units else "")
           + ". Standard CFA financial-analysis definitions; balance-sheet figures are averaged over the year where an "
             "opening balance exists. Nothing was estimated: a ratio without its inputs is shown as '-'. This appendix "
             "does not change any value in this report.", NOTE)
    if is_financial_institution(case.facts):
        s.para(load_fa_settings().fi_note, NOTE)
    rows = []
    for r in fa.ratios.values():
        latest = next(((y, c) for y, c in zip(reversed(fa.years), reversed(r.cells)) if c.has_value), None)
        nm = not latest and any(c.status == "not_meaningful" for c in r.cells)
        rows.append([r.label, latest[0] if latest else "-", _ratio_text(latest[1], r.unit) if latest else
                     ("n/m" if nm else "-"), r.trend or "-",
                     ("needs " + ", ".join(r.needs)) if r.needs and not latest else ""])
    s.table(["Ratio", "Latest year", "Value", "Trend", "Note"], rows, ESTIMATE)
    dp = fa.dupont()
    if dp:
        d = dp[-1]
        s.para(f"DuPont ({d['year']}): ROE {d['roe']:.1%} = tax burden {d['tax_burden']:.3f} x interest burden "
               f"{d['interest_burden']:.3f} x EBIT margin {d['ebit_margin']:.1%} x asset turnover "
               f"{d['asset_turnover']:.3f} x equity multiplier {d['equity_multiplier']:.3f}.", ESTIMATE)
    fc = forecast_check(case, fa)
    if fc:
        s.table(["Method", "Assumption", "Value", "Compared with", "History", "Position"],
                [[r.method, r.assumption, f"{r.value:.1%}", r.compared_with, history_text(r), r.position or "-"]
                 for r in fc], NOTE)
        s.para("'Above' or 'below' describes the gap between an assumption and the history only; the explanation "
               "belongs in the analyst's interpretation (Module 8).", NOTE)
    s.bullets([f"Module 5 check {lk.check_id} ({lk.title}): {lk.pattern}"
               for lk in checklist_links(fa, pack.content["checklist"])], NOTE)
    return s


def _used(case, r, O) -> str:
    ch = O.choice(case, r.line, r.year)
    if r.official is None:
        return "Yahoo (no official figure)"
    if not ch:
        return "OPEN: Yahoo used, no choice made" if r.status in O.NEEDS_CHOICE else "Yahoo (within the threshold)"
    return ("official" if ch["choice"] == O.OFFICIAL else "Yahoo") + (f": {ch['reason']}" if ch.get("reason") else "")


def live_data_section(case: CaseState) -> Section | None:
    """Appendix from Company data (live): the reproducibility stamp, the checks and the analyst's decisions."""
    from evf.data import importer as I
    stp = I.stamp(case)
    if not stp:
        return None
    ld, d = case.live_data, I.case_draft(case)
    s = Section(18, "Appendix: live company data, checks and decisions")
    s.para(f"Data for {stp['symbol']} fetched {stp['fetched_at'][:16].replace('T', ' ')} UTC and frozen in this case "
           f"{stp['frozen_at'][:16].replace('T', ' ')} UTC, with app version {stp['app_version']}"
           + (f" (this report: {stp['app_version_now']})" if stp['app_version_now'] != stp['app_version'] else "")
           + ". The same inputs, the same frozen data and the same app version give the same values. Yahoo figures "
             "are unofficial.", FACT)
    s.table(["Source", "Status", "Detail"], [list(x) for x in stp["sources"]], FACT)
    from evf.data import official as O
    orows = O.compare(case)
    if orows:
        s.para(f"Official check against {stp['official']}. Differences above "
               f"{O.load_settings().threshold:.0%} need the analyst's choice; amounts in millions.", FACT)
        s.table(["Line", "Year to", "Yahoo", "Official", "Gap", "Result", "Used, and why"],
                [[r.line, r.year, "-" if r.yahoo is None else f"{r.yahoo:,.0f}",
                  "-" if r.official is None else f"{r.official:,.0f}", "-" if r.gap is None else f"{r.gap:+.1%}",
                  O.STATUS_TEXT[r.status], _used(case, r, O)] for r in orows], FACT)
        rf = O.official(case).get("read_from") or {}
        if rf:
            s.table(["Line", "Where each official figure was read"], [[k, v] for k, v in rf.items()], FACT)
        latest = d.years[-1] if d.years else None
        if latest and not any(r.year == latest and r.official is not None for r in orows):
            s.para(f"The latest year ({latest}) has no official figure: its figures are Yahoo's draft.", NOTE)
    else:
        s.para("No official check: every figure from this data is Yahoo's unofficial draft, not compared with the "
               "company's filed figures.", NOTE)
    rows = []
    for k in d.checks:
        dec = I.decision(case, k.id)
        key = I.DECIDED_BY_PROPOSAL.get(k.id, k.id)
        rows.append([k.id, k.title, {"flag": "flagged", "pass": "passed", "not_checked": "not checked"}[k.status],
                     k.finding, (I.choice_label(key, dec["choice"]) + ": " + dec["reason"]) if dec else
                     ("OPEN: no decision" if k.status == "flag" else "-")])
    s.table(["Check", "Topic", "Result", "Finding", "Analyst's decision and reason"], rows, NOTE)
    open_ = I.open_flags(case, d)
    if open_:
        s.para("Flags without a decision: " + ", ".join(f"{k.id} {k.title}" for k in open_)
               + ". They stay open here until decided on the Company data page.", NOTE)
    props = ld.get("proposals") or {}
    lines = []
    if props.get("beta") and I.chosen_beta(case, d):
        b = I.chosen_beta(case, d)
        lines.append(f"Beta: {b[1]} {b[0]:.2f} (reason: {props['beta']['reason']})")
    r = I.chosen_r(case, d)
    if r:
        lines.append(f"Required return proposal: {r[0]:.2f}% ({r[1]})")
    if props.get("d0"):
        lines.append(f"D0: {I.choice_label('d0', props['d0']['choice'])} (reason: {props['d0']['reason']})")
    if props.get("wacc"):
        w = I.chosen_wacc(case, d)
        lines.append(f"WACC: {I.choice_label('wacc', props['wacc']['choice'])}" + (f" {w[0]:.2f}% ({w[1]})" if w else "")
                     + f" (reason: {props['wacc']['reason']})")
    s.bullets(lines, JUDGEMENT)
    imp = ld.get("imported") or {}
    names = {"facts": "Module 1 facts", "history": "page 11 history table", "inputs": "Module 7 starting values"}
    s.bullets([f"Brought into the case: {names[g]} ({v['at'][:16].replace('T', ' ')} UTC)" for g, v in imp.items()
               if g in names] or ["Nothing has been brought into the case from this data yet."], FACT)
    return s


def calls_section(case: CaseState) -> Section | None:
    """Appendix: recorded calls and their reviews (A7b). Value against price only: no recommendation wording."""
    from evf.track import call as K
    if not case.calls:
        return None
    s = Section(20, "Appendix: recorded calls and reviews")
    s.para("Each call was frozen when recorded, with a SHA-256 fingerprint of its content; reviews are added, never "
           "edited. A call records value against price; it is not a recommendation.", NOTE)
    for k in case.calls:
        cur = k.get("currency") or ""
        v, px = k["conclusion"]["value"], k["price"]["value"]
        s.para(f"Call {k['number']}{' (practice case)' if k.get('practice') else ''}, recorded "
               f"{k['recorded_at'][:16].replace('T', ' ')} UTC: concluded value {fmt(v, currency=cur)} "
               f"({k['conclusion']['approach']}) against price {fmt(px, currency=cur)} on "
               f"{k['price']['date'] or 'date not stated'} ({v / px - 1:+.1%}). Fingerprint {k['fingerprint']}: "
               + ("unchanged since recording." if K.intact(k) else "EDITED AFTER RECORDING (fingerprint does not match)."),
               FACT)
        s.bullets([f"Claim {i + 1}: {K.item_text(x)}" for i, x in enumerate(k["claims"])]
                  + [f"Trigger {i + 1}: {K.item_text(x)}" for i, x in enumerate(k["triggers"])], JUDGEMENT)
        if k.get("memo"):
            s.para(f"Taken from the investment memo; {len(k['memo'].get('flags') or [])} memo flag(s) open when "
                   "recorded. The whole memo is inside the fingerprint.", NOTE)
        rows = []
        for r in k.get("reviews") or []:
            g, ret = K.gaps(k, r["price"]), K.returns(k, r)
            rows.append([K.MILESTONES[r["milestone"]][0] + (" (early)" if r.get("early") else ""), r["at"][:10],
                         f"{fmt(r['price'], currency=cur)} ({r['price_date']})", f"{ret['price']:+.1%}",
                         f"{ret['total']:+.1%}", f"{g['now']:+.1%} ({g['moved']})",
                         "; ".join(f"{i + 1} {K.CLAIM_STATUS[x['status']]}" for i, x in enumerate(r["claims"])) or "-",
                         "; ".join(f"{i + 1} {K.TRIGGER_STATUS[x['status']]}" for i, x in enumerate(r["triggers"]))
                         or "-"])
        s.table(["Review", "Added", "Price", "Price return", "Total return", "Value vs price now", "Claims",
                 "Triggers"], rows, FACT)
        if not rows:
            due = ", ".join(f"{K.MILESTONES[m][0]} {d.isoformat()}" for m, d in K.due_dates(k).items())
            s.para(f"No review yet. Due: {due}.", NOTE)
    return s


def scenarios_section(case: CaseState) -> Section | None:
    """Appendix: Bear, Base and Bull (A3a, docs/21). Only when the analyst saved at least one Bear or Bull value."""
    from evf.scenarios import scenarios as S
    if not S.has_values(case):
        return None
    cur = case.facts.get("currency") or ""
    s = Section(21, "Appendix: scenarios (Bear, Base, Bull)")
    s.para("Each scenario is one set of drivers shared by every method. Base is the Module 7 inputs. Bear and Bull "
           "values were typed by the analyst, each with a reason; the evidence was computed from the case's data and "
           f"shown beside them, never filled in. '{S.BEYOND}' marks a value outside that evidence. The checks flag; "
           "they change nothing. Values across methods are never averaged.", NOTE)
    used, ev, st = S.drivers_in_use(case), S.evidence(case), S.stored(case)

    def cell(scn, did):
        e = (st.get(scn) or {}).get(did)
        if not e:
            return "as Base", "-"
        return S.fmt(e["value"], S.BY_ID[did].unit) + (f" ({S.BEYOND})" if e.get("beyond") else ""), e["reason"]
    rows = []
    for did, uses in used.items():
        d = S.BY_ID[did]
        (bv, br), (uv, ur) = cell("bear", did), cell("bull", did)
        rows.append([d.label, ev[did].range_text, bv, br, S.base_text(d, uses), uv, ur])
    s.table(["Driver", "Evidence", "Bear", "Bear reason", "Base (Module 7)", "Bull", "Bull reason"], rows, JUDGEMENT)
    s.bullets([f"{S.BY_ID[did].label}: " + " | ".join(e.lines) for did, e in ev.items()] + S.GAPS, FACT)
    vrows = []
    for mv in S.values(case):
        vrows.append([mv.title + (f" ({mv.note})" if mv.note else "")]
                     + [fmt(mv.values[k], currency=cur) if mv.values[k] is not None else
                        (mv.errors[k] or "-") for k in ("bear", "base", "bull")])
    s.table(["Method", "Bear", "Base", "Bull"], vrows, FACT,)
    px = case.facts.get("market_price")
    if px:
        s.para(f"Market price {fmt(px, currency=cur)} on {case.facts.get('market_price_date') or 'date not stated'}. "
               "Values per share after Module 7's adjustments where they apply.", NOTE)
    s.bullets([f"{S.KIND_LABELS[f.kind]}: {f.text}" for f in S.checks(case)], "Flags")
    return s


def implied_section(case: CaseState) -> Section | None:
    """Appendix: what the price implies and the break-even values (A3b). Only with a market price and a method that
    has scenario drivers."""
    from evf.scenarios import implied as IM
    from evf.scenarios.scenarios import fmt as sfmt
    rows = IM.implied(case)
    if not rows:
        return None
    s = Section(22, "Appendix: what the price implies, and break-even values")
    px = case.facts.get("market_price")
    s.para(f"Market price {fmt(px, currency=case.facts.get('currency') or '')} on "
           f"{case.facts.get('market_price_date') or 'date not stated'}. " + IM.ONE_AT_A_TIME + " Each value is also "
           "the method's break-even: where its verdict (above or below the price) flips, found as a reverse stress "
           "test.", NOTE)
    s.table(["Method", "Driver", "Your Base", "Implied by the price (break-even)", "Base minus break-even",
             "Against the evidence", "Your scenarios"],
            [[f"{r.title} ({r.role})", r.label, sfmt(r.base, r.unit),
              sfmt(r.implied, r.unit) if r.implied is not None else r.note, IM.margin_text(r), r.evidence or "-",
              r.scenario_text or "-"] for r in rows], ESTIMATE)
    s.bullets(IM.conclusion_lines(case, rows) + IM.premium_lines(case, rows), "Challenge")
    return s


def comparables_section(case: CaseState) -> Section | None:
    """Appendix: comparable companies (A4a, docs/24). Every peer with its reason, source, date, figures and the rule
    applied; the statistics; the benchmark and premium with their reasons. Old bare-number peers are shown as such."""
    from evf.comparables import model as CM
    if not CM.in_use(case):
        return None
    mode = CM.mode_of(case)
    rows = CM.table(case, mode)
    if not rows:
        return None
    st, co = CM.load_settings(), CM.company(case)
    lim = st.limits
    ps, legacy = CM.peers(case, mode)
    by_id = {p.get("id"): p for p in ps}
    s = Section(23, "Appendix: comparable companies")
    s.para(f"Multiple: {mode}, basis {co.basis}. Each multiple is computed from its parts (price x shares, plus debt "
           "less cash for enterprise value, over the earnings, book value, sales or EBITDA), never taken ready-made, "
           "unless typed with its source and labelled 'basis not checkable'. Rules (config/comparables/comparables.yaml, "
           f"fingerprint {st.fingerprint[:16]}...): a zero or negative denominator is not meaningful (NM); a peer on "
           "another basis is not used; enterprise-value multiples are not used for a bank or insurer. Flags: year ends "
           f"more than {lim['fy_gap_months']:g} months apart, a price older than {lim['price_max_age_days']:g} days, a "
           f"different accounting standard, an outlier beyond {lim['outlier_factor']:g}x the median either way, a reason "
           f"under {lim['reason_min_words']:g} words. Flags never remove a peer; only the analyst does, with a reason.",
           NOTE)
    if legacy:
        s.para(f"These {len(rows)} peers were typed before stage A4 as bare multiples, with no reason and no recorded "
               "source or date. They are used as typed then; the analyst has not yet named and sourced them.",
               NOTE)
    s.table(["Peer", "Kind", "Why comparable (analyst)", mode, "Status", "Source", "Price date", "Flags"],
            [[r.name + (f" ({r.ticker})" if r.ticker else ""), r.kind, r.reason or "-", CM.fmt_multiple(r.multiple),
              r.status + (f": {r.why}" if r.why else ""), r.source or "-", r.date or "-", "; ".join(r.flags) or "-"]
             for r in rows], JUDGEMENT)
    figs = []
    for r in rows:
        p = (by_id.get(r.id) or {}).get("parts") or {}
        if any(p.get(k) is not None for k, _, _ in CM.PARTS):
            figs.append([r.name] + [fmt(p.get(k)) if kind == "number" and p.get(k) is not None else (p.get(k) or "-")
                                    for k, _, kind in CM.PARTS])
    if figs:
        s.table(["Peer"] + [lbl for _, lbl, _ in CM.PARTS], figs, FACT)
    stt = CM.stats([r.multiple for r in CM.used_rows(rows)])
    if stt.n:
        s.table(["Usable peers", "Median", "Arithmetic mean", "Harmonic mean", "25th percentile", "75th percentile"],
                [[stt.n] + [CM.fmt_multiple(v) for v in (stt.median, stt.mean, stt.harmonic, stt.q1, stt.q3)]], ESTIMATE)
    name, bwhy, _ = CM.benchmark(case)
    pct, pwhy, _ = CM.premium(case)
    s.bullets([f"Benchmark: {CM.BENCHMARKS[name]}" + (f". Reason: {bwhy}" if bwhy else ""),
               f"Premium (+) or discount (-) to the benchmark: {pct:+g}%" + (f". Reason: {pwhy}" if pwhy else
                                                                             (". No reason written" if pct else ""))],
              JUDGEMENT)
    _comparables_evidence(s, case, mode, stt)
    probs = CM.problems(case, mode)
    if probs:
        s.bullets(probs, "Open")
    return s


def _comparables_evidence(s: Section, case: CaseState, mode: str, stt) -> None:
    """A4b: the evidence for the premium or discount, printed as computed. Evidence only."""
    from evf.comparables import evidence as CE
    from evf.comparables import model as CM
    side = CE.side_by_side(case, mode)
    if any(r.company is not None or r.median is not None for r in side):
        s.table(["Driver", "Company", "Peer median", "Company is", f"Usually pushes {mode}"],
                [[r.driver.label, CE.fmt(r.company, r.driver.unit), CE.fmt(r.median, r.driver.unit), r.position,
                  r.pushes] for r in side], ESTIMATE)
    j = CE.justified(case, mode)
    lines = []
    if j.value is not None:
        bench = stt.get(CM.benchmark(case)[0]) if stt.n else None
        lines.append(f"Justified multiple from the case's own inputs: {j.formula} = {CM.fmt_multiple(j.value)} ("
                     + "; ".join(f"{a} {b}, {c}" for a, b, c in j.inputs) + ")"
                     + (f". The peers' benchmark {CM.fmt_multiple(bench)} is {bench / j.value - 1:+.0%} against it"
                        if bench else ""))
    else:
        lines.append(f"Justified multiple: {j.why}")
    reg = CE.regression(case, mode)
    if reg.slope is not None:
        lines.append(f"Regression of {mode} on {reg.driver.label.lower()} across {reg.n} peers: intercept "
                     f"{reg.intercept:,.2f}, slope {reg.slope / 100:,.3f} per percentage point, R² {reg.r2:.2f}, "
                     f"t {reg.t:,.2f}" + (f"; fitted for the company {CM.fmt_multiple(reg.fitted)}"
                                          if reg.fitted is not None else "") + ". " + CE.CAUTIONS)
    else:
        lines.append(f"Regression: {reg.why}")
    h = CE.peers_history(case, mode)
    if h:
        past = ", ".join(f"{p} {CM.fmt_multiple(m)}" for p, m in zip(h.positions, h.medians))
        lines.append(f"Fetched peers' median {mode}: today {CM.fmt_multiple(h.today)}; {past}"
                     + (" (today is above every past year end)" if h.above_all else "") + f". {h.caveat}")
    ne = CE.normalised_eps(case) if mode == "P/E" else None
    if ne:
        lines.append(f"Cyclical earnings: average EPS over {ne.years} year(s) {fmt(ne.average_eps)}; average ROE x "
                     f"current book value per share {fmt(ne.roe_eps)}; latest EPS {fmt(ne.latest_eps)} (page 11 units)")
    s.bullets(lines, ESTIMATE)


def audit_section(pack: ReadingPack, case: CaseState, an: CaseAnalysis) -> Section | None:
    """Appendix: the Thesis audit (A9b, docs/23). Every challenge the rules raise, its state and answer, conceded
    ones included, and the answers to challenges no longer raised."""
    from evf.audit import auditor as A
    rules = A.load_rules()
    items = A.review(case, an, pack=pack)
    if not items:
        return None
    s = Section(23, "Appendix: Thesis audit")
    lim = rules.limits
    s.para("Before this report was final, an auditor tried to disprove its conclusion. Each challenge comes from a "
           "written rule (config/audit/rules.yaml, fingerprint " + rules.fingerprint[:16] + "...) applied to this "
           "case's own numbers, so anyone can rerun it on the saved case. Limits: conclusion vs price "
           f"{lim['price_gap_pct']:g}%, reasons {lim['reason_min_words']:g} words, price age "
           f"{lim['price_max_age_days']:g} days, method spread {lim['methods_spread_pct']:g}%, rebuttals "
           f"{lim['rebuttal_min_words']:g} words with a source. The analyst rebutted each challenge with evidence or "
           "conceded it. The auditor changes no number and makes no recommendation.", NOTE)
    om = A.open_material(items)
    s.para(f"{len(items)} challenges: {sum(1 for i in items if i.challenge.level == A.MATERIAL)} material, "
           f"{sum(1 for i in items if i.challenge.level == A.MINOR)} minor; {len(om)} material unanswered.", FACT)
    s.table(["Rule", "Level", "Challenge", "State", "Answer", "When"],
            [[f"{i.challenge.rule} {i.challenge.title}", i.challenge.level, i.challenge.text, i.state,
              A.answer_text(i.answer), (i.answer or {}).get("at", "")[:16].replace("T", " ") or "-"] for i in items],
            JUDGEMENT)
    gone = A.past(case, items)
    if gone:
        s.table(["Earlier challenge", "State", "Answer", "When"],
                [[f"{a['rule']}: {a['challenge']}", a["state"], A.answer_text(a), a["at"][:16].replace("T", " ")]
                 for a in gone], JUDGEMENT)
    return s


def decision_log_section(pack: ReadingPack, case: CaseState) -> Section | None:
    """Appendix: the decision log (A7a). Every judgement, override, assumption and choice, with reason and date."""
    from evf.track import log as L
    entries = L.decision_log(pack, case)
    if not entries:
        return None
    s = Section(19, "Appendix: decision log")
    s.para(f"{len(entries)} entries, {L.open_count(entries)} open. Each judgement, override, assumption and choice in "
           f"this case with the analyst's reason and when it was made (UTC). '{L.NO_DATE}' marks entries made before "
           "dates were kept or loaded from a practice case: no date is invented.", NOTE)
    s.table(L.COLUMNS, [e.row() for e in entries], JUDGEMENT)
    return s


READING_LABELS = {"consistent": "consistent", "in tension": "in tension", "not relevant": "not relevant"}


def combined_section(pack: ReadingPack, case: CaseState, an: CaseAnalysis) -> Section | None:
    """Appendix from page 12 (supplementary). Only when the page had at least two parts and was opened."""
    if not (case.combined or {}).get("seen"):
        return None
    v = build_combined(pack, case, an)
    if not v.ready:
        return None
    s = Section(17, "Appendix: combined view (supplementary)")
    s.para("The valuation, the company's figures and management's language on the earnings call, lined up topic by "
           "topic (page 12). There is no combined score and nothing here changes a value. Pointers describe "
           "patterns and ask questions; the readings are the analyst's own words.", NOTE)
    val, cur = v.valuation, case.facts.get("currency") or ""
    parts = []
    if val.has_conclusion:
        parts.append(f"Concluded value {cur} {val.point:,.2f}" + (f" against a market price of {cur} {val.price:,.2f} "
                     f"(perceived mispricing {val.mispricing:+.1%})" if val.mispricing is not None else ""))
    elif val.present:
        parts.append("No Module 8 conclusion; method values: " +
                     ", ".join(f"{t} {cur} {x:,.2f}" for _, t, _, x in val.methods))
    if v.language is not None and v.parts["language"]:
        r, t = v.language.result, v.language.tone
        parts.append("Language: remarks confidence "
                     + (f"{r.remarks.index:.1f}" if r.remarks and r.remarks.scored else "-")
                     + f", Q&A confidence {'-' if r.qa_index is None else f'{r.qa_index:.1f}'}"
                     + (f"; tone of remarks {t.remarks.label_text.lower()}, of Q&A {t.qa.label_text.lower()}"
                        if t and t.remarks and t.qa else ""))
    if v.figures.has_data:
        pos = [f.position for f in v.forecast if f.position]
        parts.append(f"Figures: {len(v.figures.years)} years; forecast check {pos.count('above')} above, "
                     f"{pos.count('within')} within, {pos.count('below')} below the history")
    s.bullets(parts, ESTIMATE)
    rows = []
    for t in v.topics:
        tone = t.tone
        rows.append([t.label, ", ".join(f"Q{a.number}" for a in t.answers) or "-",
                     "-" if t.confidence is None else f"{t.confidence:.0f}",
                     "-" if tone is None else tone.label_text.lower(),
                     "; ".join(sorted({f"{a.assumption.split(' (')[0]} {a.position}" for a in t.assumptions
                                       if a.position})) or "-",
                     ", ".join(p.id for p in t.pointers) or "-"])
    s.table(["Topic", "Questions", "Confidence", "Tone", "Assumptions vs history", "Pointers"], rows, ESTIMATE)
    readings = (case.combined or {}).get("readings") or {}
    lines = []
    for p in v.pointers:
        where = next((t.label for t in v.topics if t.id == p.topic), "Whole call and valuation")
        r = readings.get(p.key) or {}
        mine = READING_LABELS.get(r.get("choice", ""), "")
        lines.append(f"{p.id} ({where}): {p.text} Analyst's reading: "
                     + (f"{mine}" if mine else "not given") + (f". {r['note']}" if r.get("note") else ""))
    if lines:
        s.bullets(lines, NOTE)
    else:
        s.para("No pointer applied.", NOTE)
    return s


def _inputs(case, method_id):
    entry = case.inputs.get(method_id) or {}
    mode = entry.get("mode") or R.default_mode(method_id)
    return mode, entry.get("params", {}).get(mode, {}), entry.get("rows", {}).get(mode, [])


def _axis(v, kind):
    if kind == "pct":
        return f"{v:.2%}"
    if kind == "scale":
        return f"x{v:.1f}"
    return f"{v:,.2f}"


def to_markdown(rep: Report) -> str:
    out = [f"# {rep.title}", f"*{rep.subtitle}*", ""]
    if rep.draft:
        out += [f"> **DRAFT: {'; '.join(rep.draft_reasons)}.**", ""]
    for s in list(rep.front) + list(rep.sections):
        out.append(f"## {s.number}. {s.title}" if s.number is not None else f"## {s.title}")
        for b in s.blocks:
            tag = f"`{b.label}` " if b.label else ""
            if b.kind == "para":
                out.append(f"{tag}{b.content}\n")
            elif b.kind == "bullets":
                if tag:
                    out.append(tag)
                out += [f"- {i}" for i in b.content]
                out.append("")
            elif b.kind == "table":
                if tag:
                    out.append(tag)
                cols = b.content["columns"]
                out.append("| " + " | ".join(str(c) for c in cols) + " |")
                out.append("|" + "---|" * len(cols))
                for row in b.content["rows"]:
                    out.append("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in row) + " |")
                out.append("")
    return "\n".join(out)
