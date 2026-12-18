"""PDF and Excel export, built entirely in memory (no temporary files: FR-R.5)."""
from __future__ import annotations

import io

import pandas as pd
from fpdf import FPDF
from fpdf.fonts import FontFace

from evf.data.importer import history_exclusions
from evf.analysis import CaseAnalysis
from evf.calcs import registry as R
from evf.config_loader import ReadingPack
from evf.engine.engine import VERDICT_LABELS
from evf.interview.flow import FORCES, checklist_value
from evf.combined.view import build_combined
from evf.fundamentals.checks import forecast_check
from evf.fundamentals.ratios import analyse_history, load_settings, is_financial_institution
from evf.nlp.case_link import LIMITS, analyse_transcript
from evf.nlp.transcript import ROLE_LABELS
from evf.report.builder import Report, _inputs
from evf.session.state import CaseState

_REPL = {"\u2212": "-", "\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
         "\u2192": "->", "\u2264": "<=", "\u2265": ">=", "\u2260": "!=", "\u00d7": "x", "\u03a3": "Sum",
         "\u2026": "...", "\u2022": "-", "\u00a0": " ", "\u00b1": "+/-"}  # fonts in the PDF are Latin-1 only


def _latin1(text) -> str:
    s = "" if text is None else str(text)
    for k, v in _REPL.items():
        s = s.replace(k, v)
    return s.encode("latin-1", "replace").decode("latin-1")


LABEL_COLOURS = {"Fact": (33, 102, 172), "Estimate": (27, 120, 55), "Assumption": (178, 104, 0),
                 "Analyst judgement": (118, 42, 131), "Note": (90, 90, 90), "Unresolved": (190, 30, 45),
                 "Opinion": (118, 42, 131)}


def _mc(pdf: FPDF, h: float, text: str, **kw):
    """Full-width paragraph that always starts at the left margin and moves to the next line."""
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(pdf.epw, h, text, new_x="LMARGIN", new_y="NEXT", **kw)


class _PDF(FPDF):
    title_text = ""

    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(110)
            self.cell(0, 6, _latin1(self.title_text), align="R")
            self.ln(8)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110)
        self.cell(0, 6, f"Page {self.page_no()} - educational tool output, not investment advice", align="C")


def to_pdf(rep: Report) -> bytes:
    pdf = _PDF(format="A4")
    pdf.title_text = rep.title
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    _mc(pdf, 9, _latin1(rep.title))
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(90)
    _mc(pdf, 6, _latin1(rep.subtitle))
    pdf.ln(2)
    if rep.draft:
        pdf.set_fill_color(253, 236, 234)
        pdf.set_text_color(160, 20, 20)
        pdf.set_font("Helvetica", "B", 10)
        _mc(pdf, 6, _latin1("DRAFT - " + "; ".join(rep.draft_reasons)), fill=True)
        pdf.ln(2)
    for k, s in enumerate(list(rep.front) + list(rep.sections)):
        if rep.front and k == len(rep.front) and rep.sections:
            pdf.add_page()                       # the memo stands on its own first page (A5a)
        pdf.set_text_color(20)
        pdf.set_font("Helvetica", "B", 13)
        pdf.ln(2)
        _mc(pdf, 7, _latin1(f"{s.number}. {s.title}" if s.number is not None else s.title))
        for b in s.blocks:
            if b.label:
                base = b.label.split(" (")[0].split(":")[0]
                pdf.set_text_color(*LABEL_COLOURS.get(base, (90, 90, 90)))
                pdf.set_font("Helvetica", "B", 7.5)
                _mc(pdf, 4.5, _latin1(f"[{b.label.upper()}]"))
            pdf.set_text_color(30)
            pdf.set_font("Helvetica", "", 9.5)
            if b.kind == "para":
                _mc(pdf, 5, _latin1(b.content))
                pdf.ln(1)
            elif b.kind == "bullets":
                for item in b.content:
                    _mc(pdf, 5, _latin1(f"  - {item}"))
                pdf.ln(1)
            elif b.kind == "table":
                cols = b.content["columns"]
                pdf.set_font("Helvetica", "", 7.5 if len(cols) > 5 else 8.5)
                with pdf.table(headings_style=FontFace(emphasis="BOLD", fill_color=(235, 238, 242)),
                               line_height=4.5, text_align="LEFT") as t:
                    t.row([_latin1(c) for c in cols])
                    for row in b.content["rows"]:
                        t.row([_latin1(c) for c in row])
                pdf.ln(2)
    return bytes(pdf.output())


def to_excel(pack: ReadingPack, case: CaseState, an: CaseAnalysis, rep: Report) -> bytes:
    buf = io.BytesIO()
    f = case.facts
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        summary = [("Company", case.company_name), ("Case ID", case.case_id), ("Report status", "DRAFT" if rep.draft else "Final"),
                   ("Draft reasons", "; ".join(rep.draft_reasons))]
        summary += [(pack.fact_labels.get(k, k), pack.option_label(k, v) if not isinstance(v, (int, float)) else v)
                    for k, v in f.items() if not k.startswith("chk_") and not k.endswith("_ev") and not isinstance(v, list)]
        pd.DataFrame(summary, columns=["Item", "Value"]).to_excel(xw, sheet_name="Summary", index=False)

        eng_rows = []
        for m, r in an.engine.methods.items():
            for fr in r.fired:
                eng_rows.append([r.name, VERDICT_LABELS[r.verdict], fr.id, fr.dim, fr.effect, fr.reason, fr.source])
            if not r.fired:
                eng_rows.append([r.name, VERDICT_LABELS[r.verdict], "-", "-", "-", "No rule fired", "-"])
        pd.DataFrame(eng_rows, columns=["Method", "Verdict", "Rule", "Dimension", "Effect", "Reason", "Source"]).to_excel(xw, sheet_name="Engine trace", index=False)

        inp_rows, tbl_rows = [], []
        for o in an.outcomes.values():
            calc = R.CALCULATORS[o.method_id]
            mode, raw, rows = _inputs(case, o.method_id)
            for spec in calc.specs(mode):
                e = raw.get(spec.key) or {}
                inp_rows.append([calc.title, mode, spec.label, e.get("value"), "%" if spec.unit == "pct" else spec.unit,
                                 e.get("provenance") if e.get("value") is not None else "Unresolved", e.get("note")])
            for r in rows:
                tbl_rows.append({"Method": calc.title, **{k: v for k, v in r.items()}})
        pd.DataFrame(inp_rows, columns=["Method", "Mode", "Input", "Value", "Unit", "Provenance", "Note"]).to_excel(xw, sheet_name="Inputs", index=False)
        if tbl_rows:
            pd.DataFrame(tbl_rows).to_excel(xw, sheet_name="Input tables", index=False)
        if case.historicals:
            pd.DataFrame(case.historicals).to_excel(xw, sheet_name="Historical data", index=False)

        res_rows = []
        for o in an.outcomes.values():
            for lbl, v, unit in (o.result.lines or []):
                res_rows.append([o.title, lbl, v, "Calculated"])
            if o.adjusted_value is not None:
                res_rows.append([o.title, "Value after adjustments", o.adjusted_value, "Calculated"])
            for e in o.result.errors:
                res_rows.append([o.title, "Not calculated", e, "-"])
            if o.result.missing:
                res_rows.append([o.title, "Not calculated: missing inputs",
                                 "; ".join(R.input_label(o.method_id, o.mode, k) for k in o.result.missing), "-"])
        pd.DataFrame(res_rows, columns=["Method", "Line", "Value", "Provenance"]).to_excel(xw, sheet_name="Results", index=False)

        start = 0
        wrote = False
        for o in an.outcomes.values():
            if not o.sens:
                continue
            sx = o.sens
            df = pd.DataFrame(sx["grid"], index=[round(y, 6) for y in sx["ys"]], columns=[round(x, 6) for x in sx["xs"]])
            df.index.name = f"{o.title}: {sx['y_key']} (rows) x {sx['x_key']} (columns)"
            df.to_excel(xw, sheet_name="Sensitivity", startrow=start)
            start += len(df) + 3
            wrote = True
        if not wrote:
            pd.DataFrame([["No sensitivity tables yet"]]).to_excel(xw, sheet_name="Sensitivity", index=False, header=False)

        q_rows = [[it["part"], it["id"], it["title"], checklist_value(f, it["id"]), f.get(f"chk_{it['id']}_ev") or "", it["source"]]
                  for it in pack.content["checklist"]]
        pd.DataFrame(q_rows, columns=["Part", "ID", "Item", "Classification", "Evidence", "Source"]).to_excel(xw, sheet_name="Statement quality", index=False)
        ind = [[label, f.get(fact), f.get(fact + "_ev")] for fact, label in FORCES]
        ind.append(["Attractiveness", an.industry["result"], f"score {an.industry['score']}"])
        pd.DataFrame(ind, columns=["Force", "Rating", "Evidence"]).to_excel(xw, sheet_name="Industry", index=False)
        pd.DataFrame([[u["label"], u["status"], u["module"], u["critical"]] for u in an.unresolved],
                     columns=["Item", "Status", "Module", "Critical"]).to_excel(xw, sheet_name="Unresolved", index=False)
        _confidence_sheets(case, xw)
        _fundamental_sheets(pack, case, xw)
        _combined_sheet(pack, case, an, xw)
    return buf.getvalue()


def _fundamental_sheets(pack: ReadingPack, case: CaseState, xw):
    """Page 11 (supplementary): every ratio for every year, and the forecast check. Only when figures exist."""
    fa = analyse_history(case.historicals, financial_institution=is_financial_institution(case.facts),
                         excluded=history_exclusions(case))
    if not fa.has_data:
        return
    rows = []
    for r in fa.ratios.values():
        rows.append([fa_family_label(r.family), r.label, r.unit,
                     *[c.value if c.has_value else (c.note or c.status) for c in r.cells],
                     r.trend or "", r.formula])
    pd.DataFrame(rows, columns=["Family", "Ratio", "Unit", *fa.years, "Trend", "Formula"]).to_excel(
        xw, sheet_name="Fundamental ratios", index=False)
    fc = forecast_check(case, fa)
    if fc:
        pd.DataFrame([[r.method, r.assumption, r.value, r.compared_with, r.low, r.high, r.years, r.position, r.note]
                      for r in fc], columns=["Method", "Assumption", "Value", "Compared with", "History low",
                                             "History high", "Years", "Position", "Note"]).to_excel(
            xw, sheet_name="Forecast check", index=False)


def _combined_sheet(pack: ReadingPack, case: CaseState, an: CaseAnalysis, xw):
    """Page 12 (supplementary): topic rows and pointers with the analyst's readings. Same condition as the report."""
    if not (case.combined or {}).get("seen"):
        return
    v = build_combined(pack, case, an)
    if not v.ready:
        return
    readings = (case.combined or {}).get("readings") or {}
    rows = []
    for t in v.topics:
        tone = t.tone
        rows.append(["Topic", t.label, ", ".join(f"Q{a.number}" for a in t.answers),
                     None if t.confidence is None else round(t.confidence, 1),
                     None if tone is None else tone.label_text, None if tone is None or not tone.scored else round(tone.net, 3),
                     "; ".join(f"{a.method_id} {a.key} {a.value:.1%} vs {a.compared_with}: {a.position}"
                               for a in t.assumptions if a.position), "", "", "", ""])
    for p in v.pointers:
        r = readings.get(p.key) or {}
        rows.append(["Pointer", next((t.label for t in v.topics if t.id == p.topic), "Whole call and valuation"),
                     "", None, None, None, "", p.id, p.text, r.get("choice", ""), r.get("note", "")])
    pd.DataFrame(rows, columns=["Kind", "Topic", "Questions", "Confidence", "Tone", "Net tone",
                                "Assumptions vs history", "Pointer", "Text", "Your reading", "Your note"]).to_excel(
        xw, sheet_name="Combined view", index=False)


def fa_family_label(fid: str) -> str:
    return dict(load_settings().families).get(fid, fid)


def _confidence_sheets(case: CaseState, xw):
    """Module 10 (supplementary): only when a transcript was analysed."""
    ta = analyse_transcript(case.transcript)
    if ta is None:
        return
    r, t = ta.result, case.transcript
    rm = r.remarks
    summary = [("Transcript", t.get("label") or ""), ("Source", t.get("source") or ""),
               ("Prepared and closing remarks index", round(rm.index, 1) if rm and rm.scored else None),
               ("Q&A average index", None if r.qa_index is None else round(r.qa_index, 1)),
               ("Scored answers", len(r.scored_answers)),
               ("Gap (Q&A minus remarks)", None if r.gap is None else round(r.gap, 1))]
    if ta.tone:
        for name, ts in (("remarks", ta.tone.remarks), ("Q&A answers, pooled", ta.tone.qa)):
            summary.append((f"Tone of the {name}", ts.summary() if ts else None))
            summary.append((f"Net tone of the {name}", None if ts is None or not ts.scored else round(ts.net, 3)))
    summary += [(f"Role: {n}", ROLE_LABELS[v]) for n, v in ta.roles.items()]
    summary += [("Note", n) for n in r.notes] + [("Limit", x.replace("**", "")) for x in LIMITS]
    pd.DataFrame(summary, columns=["Item", "Value"]).to_excel(xw, sheet_name="Confidence summary", index=False)
    rows = []
    tones = ta.tone.answers if ta.tone else [None] * len(r.answers)
    for a, ts in zip(r.answers, tones):
        s = a.score
        tone = [None, None, None, None, ""] if ts is None else [
            ts.label_text, None if not ts.scored else round(ts.net, 3), ts.positive, ts.negative,
            "; ".join(f"{m.category}: {m.text}" for m in ts.matches)]
        rows.append([a.pair.number, a.pair.analyst, ", ".join(a.pair.answerers), s.words,
                     None if s.index is None else round(s.index, 2), s.band_label or s.note, round(s.c1, 2),
                     round(s.c2, 2), None if s.c3 is None else round(s.c3, 2), round(s.c4, 2), s.boosters, s.hedges,
                     s.nonanswers, s.figures, f"{len(s.keys_used)} of {len(s.key_words)}",
                     "; ".join(f"{m.category}: {m.text}" for m in s.matches), *tone, a.pair.question,
                     a.pair.answer])
    pd.DataFrame(rows, columns=["Q", "Analyst", "Answered by", "Words", "Index", "Band", "C1 certainty",
                                "C2 specificity", "C3 responsiveness", "C4 non-answers", "Boosters", "Hedges",
                                "Non-answers", "Figures", "Key words used", "Words found", "Tone", "Net tone",
                                "Positive words", "Negative words", "Tone words found", "Question", "Answer"]
                 ).to_excel(xw, sheet_name="Confidence answers", index=False)
