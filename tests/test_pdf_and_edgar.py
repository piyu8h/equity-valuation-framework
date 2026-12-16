"""Stages A2c-3 (reading the official figures from an annual report's PDF, as a draft the analyst checks line by line)
and A2c-2 (SEC EDGAR company facts for a US company). Offline: an invented PDF and an invented SEC answer."""
from __future__ import annotations

import os
from pathlib import Path

import pytest
from fpdf import FPDF

from evf.data import edgar as E
from evf.data import official as O
from evf.data import pdf_figures as P
from tests.test_official_check import REV, SHARE, Y0, Y1, frozen, row, run_page

AUDIT_PDF = Path(__file__).resolve().parents[1] / "audit" / "pdf" / "itc_cfs_2026.pdf"


# ---------------- an invented report, in crore ----------------
def cr(line, y):
    return SHARE[line] * REV[y] / 10


def invented_pdf(*, drop=(), revenue_typo=None, standalone=False) -> bytes:
    basis = "Standalone" if standalone else "Consolidated"
    pdf = FPDF()
    pdf.set_font("Helvetica", size=9)

    def page(lines):
        pdf.add_page()
        for ln in lines:
            pdf.cell(0, 5, ln, new_x="LMARGIN", new_y="NEXT")

    def amt(v, neg=False):
        return f"({v:.2f})" if neg else f"{v:.2f}"

    page(["Invented Holdings Limited", "Contents", "Balance Sheet 120", "Statement of Profit and Loss 121"])
    filler = [f"Other item {i} {7 + i}.10 {6 + i}.20" for i in range(10)]
    bs = [f"{basis} Balance Sheet as at 31st March, 2026", "As at 31st March, 2026 (Rs. in Crores)",
          "As at 31st March, 2025 (Rs. in Crores)"] + filler + [
        f"TOTAL ASSETS {amt(cr('Total assets', Y0))} {amt(cr('Total assets', Y1))}",
        f"Attributable to owners of the parent {amt(cr('Book value of equity', Y0))} "
        f"{amt(cr('Book value of equity', Y1))}",
        f"Non-controlling interests 5.00 {amt(cr('Book value of equity', Y0) + 5)} 4.00 "
        f"{amt(cr('Book value of equity', Y1) + 4)}",
        f"(i) Borrowings 16 {amt(cr('Total debt', Y0) - 10)} {amt(cr('Total debt', Y1) - 10)}",
        "(ii) Lease liabilities 17 3.00 2.00",
        f"(i) Borrowings 16 10.00 10.00"]
    rev0 = revenue_typo if revenue_typo is not None else cr("Revenue", Y0)
    pl = [f"{basis} Statement of Profit and Loss for the year ended 31st March, 2026",
          "For the year ended 31st March, 2026", "For the year ended 31st March, 2025"] + filler + [
        f"I Revenue From Operations 23A,23B {amt(rev0)} {amt(cr('Revenue', Y1))}",
        f"VIII Profit before tax (VI+VII) {amt(cr('Pre-tax income', Y0))} {amt(cr('Pre-tax income', Y1))}",
        f"Current Tax 29 {amt(cr('Income tax expense', Y0) - 1)} {amt(cr('Income tax expense', Y1) - 1)}",
        "Deferred Tax 29 1.00 1.00",
        f"XV Profit for the year (X+XIV) {amt(cr('Net income', Y0) + 2)} {amt(cr('Net income', Y1) + 2)}",
        "Profit for the year attributable to:",
        f"Owners of the parent {amt(cr('Net income', Y0))} {amt(cr('Net income', Y1))}",
        "Non-controlling interests 2.00 2.00",
        "Kolkata, May 21, 2026"]
    cf = [f"{basis} Statement of Cash Flows for the year ended 31st March, 2026"] + filler + [
        f"NET CASH FROM OPERATING ACTIVITIES {amt(cr('Operating cash flow', Y0))} {amt(cr('Operating cash flow', Y1))}",
        f"Purchase of property, plant and equipment {amt(cr('Capital expenditure', Y0), True)} "
        f"{amt(cr('Capital expenditure', Y1), True)}",
        f"Dividend paid {amt(cr('Dividends paid', Y0), True)} {amt(cr('Dividends paid', Y1), True)}",
        "Dividend distribution tax (paid) 0.00 -"]
    for drop_line in drop:
        for part in (bs, pl, cf):
            part[:] = [x for x in part if not x.lower().startswith(drop_line.lower())]
    page(bs)
    page(pl)
    page(cf)
    page(["Notes to the Consolidated Financial Statements", "1. Material Accounting Policies"])
    return bytes(pdf.output())


# ---------------- reading ----------------
def test_split_line_takes_the_trailing_figures_and_drops_the_note_number():
    assert P.split_line("I Revenue From Operations 23A,23B 89913.33 81612.78") == (
        "I Revenue From Operations", [89913.33, 81612.78])
    assert P.split_line("(i) Borrowings 16 60.00 �") == ("(i) Borrowings", [60.0, 0.0])
    assert P.split_line("Dividend paid (18271.44) (17782.22)")[1] == [-18271.44, -17782.22]
    label, nums = P.split_line("(iii) Others 6 343.22 12437.64 1611.13 15339.27")
    assert P.columns(nums)[0] == [343.22, 1611.13]            # the item's figures, not the subtotals
    assert P.split_line("Foreign currency translations and transactions - Net")[1] == []


def test_the_reader_finds_the_ten_lines_with_their_pages_years_unit_and_basis():
    rd = P.read_statements(invented_pdf())
    assert rd.unit == "crore" and rd.basis == "consolidated" and rd.year_ends == [Y0, Y1]   # not the signing date
    assert rd.pages == {"balance_sheet": [2], "profit_loss": [3], "cash_flow": [4]} and not rd.missing
    for ln in SHARE:
        assert rd.found[ln].values == [pytest.approx(cr(ln, Y0), abs=0.011), pytest.approx(cr(ln, Y1), abs=0.011)], ln
    assert rd.found["Revenue"].page == 3 and rd.found["Net income"].label == "Owners of the parent"
    assert "added up" in rd.found["Total debt"].note and "Current Tax" in rd.found["Income tax expense"].note
    assert rd.found["Capital expenditure"].values[0] > 0         # outflows as positive amounts, as typed


def test_a_line_not_in_the_pdf_is_left_empty_never_invented():
    rd = P.read_statements(invented_pdf(drop=("Dividend paid",)))
    assert "Dividends paid" in rd.missing and "Dividends paid" not in rd.found
    c, d = frozen()
    rows = P.to_rows(rd, d.years, list(O.load_settings().lines))
    div = next(r for r in rows if r["Line item"] == "Dividends paid")
    assert div[O.col(Y0)] is None and div["Read from"].startswith("not found")


def test_a_file_without_statements_is_refused_plainly():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=9)
    pdf.cell(0, 5, "Chairman's letter")
    with pytest.raises(ValueError, match="No balance sheet"):
        P.read_statements(bytes(pdf.output()))
    with pytest.raises(ValueError, match="PDF"):
        P.read_statements(b"not a pdf")


def test_pdf_figures_need_every_line_ticked_then_compare_with_yahoo():
    c, d = frozen()
    rd = P.read_statements(invented_pdf(revenue_typo=cr("Revenue", Y0) * 0.9))
    rows = P.to_rows(rd, d.years, list(O.load_settings().lines))
    kw = dict(unit=rd.unit, basis=rd.basis, document="invented.pdf", pages=rd.page_text, method="pdf",
              require_checked=True)
    with pytest.raises(ValueError, match="tick 'Checked'"):
        O.save_figures(c, rows, d.years, **kw)
    for r in rows:
        r["Checked"] = True
    assert O.save_figures(c, rows, d.years, **kw) == 20
    cmp = O.compare(c)
    assert row(cmp, "Revenue").status == O.DIFFERS and row(cmp, "Net income").status == O.MATCH
    assert row(cmp, "Total assets", Y1).status == O.MATCH
    assert "file page 3" in O.official(c)["read_from"]["Revenue"]
    assert "read from the PDF" in O.source_text(c)


def test_a_figure_cleared_by_the_analyst_needs_no_tick():
    c, d = frozen()
    rows = P.to_rows(P.read_statements(invented_pdf()), d.years, list(O.load_settings().lines))
    for r in rows:
        r["Checked"] = r["Line item"] != "Total debt"
        if r["Line item"] == "Total debt":
            r[O.col(Y0)] = r[O.col(Y1)] = None
    O.save_figures(c, rows, d.years, unit="crore", basis="consolidated", document="x.pdf", method="pdf",
                   require_checked=True)
    assert "Total debt" not in O.official(c)["figures"]


def test_report_names_where_each_figure_was_read():
    import json
    from evf.analysis import analyse
    from evf.config_loader import load_pack
    from evf.report.builder import build_report
    pack = load_pack("reading17")
    c, d = frozen()
    rows = P.to_rows(P.read_statements(invented_pdf()), d.years, list(O.load_settings().lines))
    for r in rows:
        r["Checked"] = True
    O.save_figures(c, rows, d.years, unit="crore", basis="consolidated", document="x.pdf", method="pdf",
                   require_checked=True)
    sec = next(x for x in build_report(pack, c, analyse(pack, c)).sections if x.title.startswith("Appendix: live"))
    text = json.dumps([b.content for b in sec.blocks])
    assert "Where each official figure was read" in text and "file page 3: I Revenue From Operations" in text


def test_fetching_a_pdf_link_is_https_and_public_only():
    with pytest.raises(ValueError, match="https"):
        P.fetch_pdf("http://example.com/a.pdf")
    with pytest.raises(ValueError, match="public"):
        P.fetch_pdf("https://localhost/a.pdf")


@pytest.mark.skipif(not AUDIT_PDF.exists(), reason="ITC's real PDF is kept only on the developer's computer (audit/)")
def test_itc_real_statements_are_read_correctly():
    rd = P.read_statements(AUDIT_PDF.read_bytes())
    assert rd.unit == "crore" and rd.year_ends == ["2026-03-31", "2025-03-31"] and not rd.missing
    assert rd.found["Revenue"].values == [89913.33, 81612.78]
    assert rd.found["Net income"].values == [20689.47, 34746.63]
    assert rd.found["Total debt"].values == [2186.22, 91.26]
    assert rd.found["Dividends paid"].values == [18271.44, 17782.22]


# ---------------- SEC EDGAR ----------------
def fact(val, end, start=None, form="10-K", filed="2026-05-01", accn="0000000000-26-000001"):
    f = {"val": val, "end": end, "form": form, "filed": filed, "accn": accn, "fy": int(end[:4]), "fp": "FY"}
    if start:
        f["start"] = start
    return f


def start_of(y):
    return f"{int(y[:4]) - 1}{y[4:]}".replace("-03-31", "-04-01")


def company_facts(restated=None):
    us = {}

    def add(tag, vals, duration=True):
        us.setdefault(tag, {"units": {"USD": []}})["units"]["USD"].extend(
            fact(v, y, start_of(y) if duration else None) for y, v in vals.items())
    for line, tag, dur in [("Revenue", "Revenues", True), ("Net income", "NetIncomeLoss", True),
                           ("Pre-tax income", "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItems"
                                              "NoncontrollingInterest", True),
                           ("Income tax expense", "IncomeTaxExpenseBenefit", True),
                           ("Total assets", "Assets", False), ("Book value of equity", "StockholdersEquity", False),
                           ("Operating cash flow", "NetCashProvidedByUsedInOperatingActivities", True),
                           ("Capital expenditure", "PaymentsToAcquirePropertyPlantAndEquipment", True),
                           ("Dividends paid", "PaymentsOfDividends", True)]:
        add(tag, {y: SHARE[line] * REV[y] * 1e6 for y in (Y0, Y1)}, dur)
    add("LongTermDebtNoncurrent", {y: SHARE["Total debt"] * REV[y] * 1e6 * 0.75 for y in (Y0, Y1)}, False)
    add("LongTermDebtCurrent", {y: SHARE["Total debt"] * REV[y] * 1e6 * 0.25 for y in (Y0, Y1)}, False)
    rv = us["Revenues"]["units"]["USD"]
    rv.append(fact(123e6, Y0, "2026-01-01", form="10-Q"))                     # a quarter: ignored
    rv.append(fact(5e6, Y0, "2025-12-31", form="10-K"))                       # a 3-month figure in a 10-K: ignored
    if restated:
        rv.append(fact(restated * 1e6, Y1, start_of(Y1), filed="2026-05-01", accn="0000000000-26-000009"))
        for f in rv:
            if f["end"] == Y1 and f["val"] != restated * 1e6 and f["form"] == "10-K" and f.get("start") == start_of(Y1):
                f["filed"] = "2025-05-01"
    return {"cik": 1234, "entityName": "Invented Holdings Inc.", "facts": {"us-gaap": us}}


class FakeSec:
    def __init__(self, facts):
        self.facts, self.seen = facts, []

    def get(self, url, headers=None, timeout=None):
        self.seen.append((url, headers))

        class R:
            status_code = 200

            def json(_s):
                if url.endswith("company_tickers.json"):
                    return {"0": {"cik_str": 1234, "ticker": "INVENT", "title": "Invented Holdings Inc."}}
                return self.facts
        return R()


def test_us_symbols_and_the_contact_address():
    assert E.is_us_symbol("MSFT") and not E.is_us_symbol("ITC.NS") and not E.is_us_symbol("^GSPC")
    assert E.valid_contact("evf.project@example.org") and not E.valid_contact("") and not E.valid_contact("nobody")
    assert E.user_agent("evf.project@example.org", "0.1.0") == "EquityValuationFramework/0.1.0 evf.project@example.org"
    with pytest.raises(ValueError, match="contact"):
        E.user_agent("", "0.1.0")


def test_edgar_figures_become_the_official_check_with_their_filings():
    c, d = frozen(symbol="INVENT")
    sec = FakeSec(company_facts(restated=SHARE["Revenue"] * REV[Y1] * 1.05))
    n, none = O.save_edgar(c, "INVENT", "evf.project@example.org", d.years, "0.1.0", session=sec)
    assert n == 20 and "Gross profit" in none
    assert all(h["User-Agent"].endswith("evf.project@example.org") for _, h in sec.seen) and len(sec.seen) == 2
    cmp = O.compare(c)
    assert row(cmp, "Revenue").status == O.MATCH and row(cmp, "Net income").status == O.MATCH
    assert row(cmp, "Revenue", Y1).status == O.DIFFERS                 # the restated figure (latest filing) wins
    assert row(cmp, "Total debt").official == pytest.approx(SHARE["Total debt"] * REV[Y0])
    off = O.official(c)
    assert off["method"] == "edgar" and "10-K filed" in off["read_from"]["Revenue"]
    assert "0000000000-26-000009" in off["read_from"]["Revenue"] and "fetched from SEC EDGAR" in O.source_text(c)


def test_edgar_refuses_an_unknown_ticker_and_needs_a_contact():
    c, d = frozen(symbol="INVENT")
    with pytest.raises(ValueError, match="not in the SEC"):
        O.save_edgar(c, "ZZZZ", "evf.project@example.org", d.years, "0.1.0", session=FakeSec(company_facts()))
    with pytest.raises(ValueError, match="contact"):
        O.save_edgar(c, "INVENT", "", d.years, "0.1.0", session=FakeSec(company_facts()))


def test_page_says_the_sec_check_is_off_without_a_contact(monkeypatch):
    monkeypatch.delenv("EVF_SEC_CONTACT", raising=False)
    c, _ = frozen(symbol="INVENT")
    at = run_page(c)
    assert any("SEC check is off" in i.value for i in at.info)
    c2, _ = frozen()
    at = run_page(c2)                                                 # an Indian company: no SEC box
    assert not any("SEC check" in i.value for i in at.info)
    assert any(b.label == "Read the PDF" for b in at.button)


def test_page_offers_the_sec_fetch_with_a_contact(monkeypatch):
    monkeypatch.setenv("EVF_SEC_CONTACT", "evf.project@example.org")
    c, _ = frozen(symbol="INVENT")
    at = run_page(c)
    assert any(b.label == "Fetch the 10-K figures from SEC EDGAR" for b in at.button)
    assert os.environ["EVF_SEC_CONTACT"] not in " ".join(m.value for m in at.markdown)
