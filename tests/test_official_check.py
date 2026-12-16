"""Stage A2c-1: the official check (docs/19). Offline, invented data in ₹ crore (1 crore = 10 million).

The invented company (tests/test_live_data.py): revenue 1,000m growing 8% a year, pre-tax income 20% and tax 5% of
revenue, net income 15%, equity 120%, debt 40%, capex 6%, operating cash flow 18%.
"""
import io
import json
import time

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from evf.data import importer as I
from evf.data import official as O
from evf.data.draft import FLAG, PASS
from evf.report.builder import build_report
from evf.session.state import load_case_bytes, new_case, save_case_bytes
from tests.test_live_data import ROOT, YEARS5, check, fetch, statements

Y0, Y1 = "2026-03-31", "2025-03-31"
REV = {y: 1000 * 1.08 ** k for k, y in enumerate(YEARS5)}       # millions
SHARE = {"Revenue": 1.0, "Net income": 0.15, "Pre-tax income": 0.2, "Income tax expense": 0.05,
         "Total assets": 3.0, "Book value of equity": 1.2, "Total debt": 0.4, "Operating cash flow": 0.18,
         "Capital expenditure": 0.06, "Dividends paid": 0.075}


def frozen(**kw):
    c = new_case("reading17")
    I.freeze(c, fetch(**kw))
    return c, I.case_draft(c)


def report_rows(years=(Y0,), unit_div=10.0, change=None):
    """The ten lines as an analyst would type them from the report, in crore (Yahoo's own figures), with changes."""
    change = change or {}
    rows = []
    for ln, _ in O.load_settings().lines:
        r = {"Line item": ln}
        for y in years:
            v = SHARE[ln] * REV[y] / unit_div
            r[O.col(y)] = change.get((ln, y), v)
        rows.append(r)
    return rows


def save(c, d, rows=None, unit="crore", basis="consolidated", **kw):
    return O.save_figures(c, rows if rows is not None else report_rows(), d.years, unit=unit, basis=basis,
                          document="Invented Holdings Annual Report 2025-26", pages="120-130", **kw)


def row(rows, line, year=Y0):
    return next(r for r in rows if r.line == line and r.year == year)


# ---------------- settings and entry ----------------
def test_settings_list_ten_page11_lines_and_indian_units():
    st = O.load_settings()
    assert len(st.lines) == 10 and st.units["crore"] == 10 and st.units["lakh"] == 0.1 and st.threshold == 0.01
    with pytest.raises(ValueError):
        O.build_settings({"threshold": 0.01, "definition_differs": {}, "units": {"crore": 10}, "default_unit": "crore",
                          "unit_trap_tolerance": 0.15, "bases": {}, "standalone_note": "x",
                          "lines": [{"line": "Profit", "where": "x"}]})


def test_figures_are_converted_from_crore_to_millions():
    c, d = frozen()
    assert save(c, d) == 10
    off = O.official(c)
    assert off["figures"]["Revenue"][Y0] == pytest.approx(REV[Y0]) and off["entered"]["Revenue"][Y0] == pytest.approx(REV[Y0] / 10)
    assert "crore" in O.source_text(c) and "consolidated" in O.source_text(c)


def test_entry_needs_a_document_the_latest_year_and_numbers():
    c, d = frozen()
    with pytest.raises(ValueError, match="document"):
        O.save_figures(c, report_rows(), d.years, unit="crore", basis="consolidated", document=" ")
    with pytest.raises(ValueError, match="latest year"):
        save(c, d, report_rows((Y1,)))
    bad = report_rows()
    bad[0][O.col(Y0)] = "12a"
    with pytest.raises(ValueError, match="Revenue"):
        save(c, d, bad)
    assert O.official(c) == {}


# ---------------- comparing ----------------
def test_figures_typed_from_the_report_match_and_a_typo_is_flagged():
    c, d = frozen()
    save(c, d, report_rows(change={("Revenue", Y0): 140.0, ("Total debt", Y0): 50.0}))
    rows = O.compare(c)
    assert row(rows, "Revenue").status == O.DIFFERS and row(rows, "Revenue").gap == pytest.approx(REV[Y0] / 1400 - 1)
    assert row(rows, "Total debt").status == O.DEFINITION and "lease" in row(rows, "Total debt").note
    assert row(rows, "Net income").status == O.MATCH
    assert {r.line for r in O.open_rows(c, rows)} == {"Revenue", "Total debt"}


def test_a_line_left_empty_is_not_checked_and_a_figure_yahoo_lacks_is_offered():
    raw = fetch()
    del raw["statements"]["cashflow"]["Cash Dividends Paid"][Y0]
    c = new_case("reading17")
    I.freeze(c, raw)
    d = I.case_draft(c)
    rows_in = report_rows()
    next(r for r in rows_in if r["Line item"] == "Capital expenditure")[O.col(Y0)] = None
    save(c, d, rows_in)
    rows = O.compare(c)
    assert row(rows, "Capital expenditure").status == O.NOT_ENTERED
    assert row(rows, "Dividends paid").status == O.OFFICIAL_ONLY
    O.choose(c, row(rows, "Dividends paid"), O.OFFICIAL)
    hist = {r["Line item"]: r for r in I.history_values(c, I.case_draft(c))[0]}
    assert hist["Dividends paid"]["Y0 (latest)"] == pytest.approx(0.075 * REV[Y0])


def test_a_unit_mistake_is_named():
    c, d = frozen()
    save(c, d, unit="millions")              # crore figures saved as millions: every figure 10x too small
    w = O.warnings(c, O.compare(c))
    assert w and "about 10 times" in w[0] and "'millions'" in w[0]
    c2, d2 = frozen()
    save(c2, d2)
    assert O.warnings(c2, O.compare(c2)) == []


def test_standalone_figures_explain_the_differences():
    c, d = frozen()
    save(c, d, basis="standalone")
    assert any("standalone" in w for w in O.warnings(c, O.compare(c)))


# ---------------- choosing and applying ----------------
def test_keeping_yahoo_against_a_different_official_figure_needs_a_reason():
    c, d = frozen()
    save(c, d, report_rows(change={("Revenue", Y0): 140.0}))
    r = row(O.compare(c), "Revenue")
    with pytest.raises(ValueError, match="reason"):
        O.choose(c, r, O.YAHOO, "")
    O.choose(c, r, O.YAHOO, "the report figure includes excise duty")
    assert O.choice(c, "Revenue", Y0)["reason"].startswith("the report") and O.applied(c) == {}


def test_official_figures_flow_into_history_and_module7_but_not_the_snapshot():
    c, d = frozen()
    save(c, d, report_rows(change={("Net income", Y0): 150.0}))
    before = json.dumps(c.live_data["snapshot"], sort_keys=True)
    assert I.starting_values(c, I.case_draft(c))[0]["ni"][0] == pytest.approx(0.15 * REV[Y0])   # nothing chosen yet
    O.accept_all(c, O.compare(c))
    d2 = I.case_draft(c)
    assert I.starting_values(c, d2)[0]["ni"][0] == pytest.approx(1500.0)
    assert json.dumps(c.live_data["snapshot"], sort_keys=True) == before
    hist = {r["Line item"]: r for r in I.history_values(c, d2)[0]}
    assert hist["Net income"]["Provenance"] == I.LIVE                    # earlier years are still Yahoo's
    assert "official figures for the years to 2026-03-31" in hist["Net income"]["Note"]
    assert hist["Gross profit"]["Provenance"] == I.LIVE and "official figures" not in hist["Gross profit"]["Note"]


def test_a_line_official_in_every_year_is_tagged_external_source():
    c, d = frozen()
    save(c, d, report_rows(tuple(d.years)))
    O.accept_all(c, O.compare(c))
    hist = {r["Line item"]: r for r in I.history_values(c, I.case_draft(c))[0]}
    assert hist["Revenue"]["Provenance"] == "External source" and "Annual Report" in hist["Revenue"]["Note"]


def test_checks_run_again_on_the_confirmed_figures():
    c, d = frozen(stmts=statements(YEARS5, one_off=Y1))
    assert check(d, "C5").status == FLAG
    clean = {("Net income", Y1): 0.15 * REV[Y1] / 10}
    save(c, d, report_rows((Y0, Y1), change=clean))
    O.choose(c, row(O.compare(c), "Net income", Y1), O.OFFICIAL)
    assert check(I.case_draft(c), "C5").status == PASS


def test_changing_a_figure_drops_only_its_own_choice_and_the_case_saves():
    c, d = frozen()
    save(c, d)
    O.accept_all(c, O.compare(c))
    save(c, d, report_rows(change={("Revenue", Y0): 140.0}))
    assert O.choice(c, "Revenue", Y0) is None and O.choice(c, "Net income", Y0)["choice"] == O.OFFICIAL
    c2 = load_case_bytes(save_case_bytes(c))
    assert O.official(c2) == O.official(c) and [r.status for r in O.compare(c2)] == [r.status for r in O.compare(c)]


def test_excel_template_round_trip():
    c, d = frozen()
    data = O.template_bytes(d.years)
    df = pd.read_excel(io.BytesIO(data), sheet_name="Official figures")
    assert list(df["Line item"]) == [ln for ln, _ in O.load_settings().lines] and O.col(Y0) in df.columns
    df[O.col(Y0)] = [SHARE[ln] * REV[Y0] / 10 for ln in df["Line item"]]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="Official figures", index=False)
    assert save(c, d, O.read_template(buf.getvalue(), d.years), method="excel") == 10
    assert all(r.status == O.MATCH for r in O.compare(c) if r.year == Y0)
    with pytest.raises(ValueError):
        O.read_template(b"not an excel file", d.years)


# ---------------- report ----------------
def test_report_lists_the_official_check_and_open_choices():
    from evf.analysis import analyse
    from evf.config_loader import load_pack
    pack = load_pack("reading17")
    c, d = frozen()
    sec = lambda case: next(x for x in build_report(pack, case, analyse(pack, case)).sections  # noqa: E731
                            if x.title.startswith("Appendix: live"))
    assert "No official check" in json.dumps([b.content for b in sec(c).blocks])
    save(c, d, report_rows(change={("Revenue", Y0): 140.0}))
    text = json.dumps([b.content for b in sec(c).blocks])
    assert "Official check against Invented Holdings Annual Report 2025-26" in text
    assert "OPEN: Yahoo used, no choice made" in text and "matches" in text


# ---------------- page ----------------
def run_page(case):
    case.nav = {"module": "data", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = case
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_page_shows_the_check_and_uses_all_official_figures():
    c, d = frozen()
    at = run_page(c)
    assert any(s.value.startswith("Step 2. Official check") for s in at.subheader)
    assert any("No official check yet" in i.value for i in at.info)
    case = at.session_state["case"]
    save(case, d, report_rows(change={("Revenue", Y0): 140.0}))
    at.run()
    assert not at.exception and any("need your choice" in m.value for m in at.markdown)
    next(b for b in at.button if b.label == "Use all official figures").click().run()
    assert not at.exception and O.applied(at.session_state["case"])["Revenue"] == [Y0]


def test_use_all_does_not_overrule_a_decision_to_keep_yahoo():
    c, d = frozen()
    save(c, d, report_rows(change={("Revenue", Y0): 140.0}))
    rows = O.compare(c)
    O.choose(c, row(rows, "Revenue"), O.YAHOO, "my typing error")
    assert O.accept_all(c, rows) == 9                  # the other nine lines
    assert O.choice(c, "Revenue", Y0)["choice"] == O.YAHOO and "Revenue" not in O.applied(c)
