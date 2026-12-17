"""Stage S5b: page 12, practice case 6, tone on Module 10, report appendix and workbook sheet."""
import io
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.fundamentals.ratios import sample_rows
from evf.nlp.case_link import sample_text
from evf.report.builder import build_report, to_markdown
from evf.report.export import to_excel
from evf.session.state import new_case
from evf.ui.page_combined import md

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")
PACK = load_pack("reading17")
EX = load_examples("reading17")


def _run(at):
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def s6(conclude=False):
    c = build_case(PACK, EX["s6"])
    if conclude:
        an = analyse(PACK, c)
        c.interpretation = {"approach": "primary", "approach_label": "Rely on the primary method",
                            "point_estimate": an.outcomes["ddm"].adjusted_value, "approach_rationale": "teaching"}
    return c


def at_on(case, module="m12"):
    case.nav = {"module": module, "step": {}}
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state["case"] = case
    return _run(at)


def pointer_ids(at):
    return [m.value.split("**")[1] for m in at.markdown if m.value.startswith(":material/lightbulb: **P")]


# ---------------- practice case 6 ----------------
def test_practice_case_6_brings_all_three_parts_and_opens_page_12():
    c = s6()
    assert c.nav["module"] == "m12" and c.fundamentals == {"units": "millions"}
    assert c.transcript["text"] == sample_text() and c.historicals == sample_rows()[0]
    assert list(c.selection) == ["ddm"] and c.inputs["ddm"]["params"]["two_stage"]["g1"]["value"] == 18
    assert c.inputs["ddm"]["params"]["two_stage"]["g1"]["provenance"] == "Illustrative assumption"
    assert "practice case" in c.facts["company_name"]


# ---------------- page 12 ----------------
def test_page_12_worked_example_without_conclusion():
    at = at_on(s6())
    assert at.title[0].value == "12. Combined view (supplementary)"
    overview = at.dataframe[0].value
    assert list(overview["Topic"]) == ["Growth and demand", "Margins and costs", "Cash flow and working capital",
                                       "Debt and financing", "Shareholder returns", "Other questions"]
    assert list(overview["Pointers"]) == ["P2", "-", "P4", "-", "-", "-"]
    assert pointer_ids(at) == ["P2", "P4", "P5"]
    assert any("P7 needs your Module 8 conclusion" in x.value for x in at.caption)
    assert at.session_state["case"].combined.get("seen") is True


def test_page_12_with_conclusion_shows_p7_and_mispricing():
    at = at_on(s6(conclude=True))
    assert pointer_ids(at) == ["P2", "P4", "P5", "P7"]
    assert any("+26.4%" in m.value for m in at.markdown)
    assert any("64.80 per share" in m.value for m in at.markdown)


def test_reading_is_stored_and_cleared():
    at = at_on(s6())
    c = at.session_state["case"]
    rk = f"w:{c.case_id}:m12:rd:growth:P2"
    at.radio(key=rk).set_value("in tension")
    at.text_input(key=f"w:{c.case_id}:m12:nt:growth:P2").input("Plant adds about 3.7% of revenue.")
    _run(at)
    assert at.session_state["case"].combined["readings"] == {
        "growth:P2": {"choice": "in tension", "note": "Plant adds about 3.7% of revenue."}}
    at.radio(key=rk).set_value("")
    at.text_input(key=f"w:{c.case_id}:m12:nt:growth:P2").input("")
    _run(at)
    assert "readings" not in at.session_state["case"].combined


def test_moving_a_question_changes_the_topic_table():
    at = at_on(s6())
    c = at.session_state["case"]
    at.multiselect(key=f"w:{c.case_id}:m12:mv:3").set_value(["margins"])
    _run(at)
    assert at.session_state["case"].combined["topics"] == {"3": ["margins"]}
    assert at.dataframe[0].value.loc[1, "Questions"] == "Q2, Q3"
    at.button(key=f"w:{c.case_id}:m12:mv_reset").click()
    _run(at)
    assert "topics" not in at.session_state["case"].combined
    assert at.dataframe[0].value.loc[1, "Questions"] == "Q2"


def test_needs_two_parts():
    c = new_case()
    c.historicals = sample_rows()[0]
    at = at_on(c)
    assert any("needs at least two of the three parts" in i.value and "transcript" in i.value for i in at.info)
    assert "seen" not in at.session_state["case"].combined


def test_dollar_signs_in_answers_do_not_become_formulas():
    assert md("roughly $180 million and $1.24 billion") == "roughly \\$180 million and \\$1.24 billion"
    at = at_on(s6())
    assert any("\\$180 million" in x.value for x in at.caption)


@pytest.mark.parametrize("sid", sorted(EX))
def test_page_12_renders_for_every_practice_case_with_all_parts(sid):
    c = build_case(PACK, EX[sid])
    c.historicals = sample_rows()[0]
    c.transcript = {"text": sample_text(), "source": "x", "label": "", "roles": {}}
    at_on(c)


def test_module_8_links_to_page_12_and_sidebar_status():
    at = at_on(s6(conclude=True), "m8")
    c = at.session_state["case"]
    assert at.sidebar.button(key=f"w:{c.case_id}:nav:m12").label.startswith("◐")
    at.button(key=f"w:{c.case_id}:to_m12").click()
    _run(at)
    assert at.title[0].value.startswith("12.")
    assert at.sidebar.button(key=f"w:{c.case_id}:nav:m12").label.startswith("●")


def test_new_analysis_erases_page_12_choices():
    c = s6()
    c.combined = {"seen": True, "topics": {"3": ["margins"]}, "readings": {"growth:P2": {"choice": "consistent",
                                                                                          "note": ""}}}
    at = at_on(c)
    at.sidebar.button(key="btn_new").click()
    _run(at)
    at.sidebar.button(key="btn_confirm_reset").click()
    _run(at)
    new = at.session_state["case"]
    assert new.case_id != c.case_id and new.combined == {} and new.transcript == {} and new.is_empty()


# ---------------- tone on Module 10 ----------------
def test_module_10_shows_tone_beside_confidence():
    at = at_on(s6(), "m10")
    c = at.session_state["case"]
    assert any(m.value.startswith("**Tone:** positive (+1.00: 6 positive, 0 negative)") for m in at.markdown)
    table = next(d.value for d in at.dataframe if "Tone" in d.value.columns)
    assert list(table["Tone"]) == ["Too few tone words", "Positive (+1.00)", "Too few tone words",
                                   "Negative (-0.33)", "Too few tone words"]
    at.radio(key=f"w:{c.case_id}:m10:hl").set_value("Tone words")
    _run(at)
    assert any("Net tone = (positive − negative)" in m.value for m in at.markdown)


# ---------------- report and workbook ----------------
def test_report_appendix_only_after_the_page_was_opened_and_valuation_unchanged():
    c = s6(conclude=True)
    an = analyse(PACK, c)
    before = to_markdown(build_report(PACK, c, an))
    assert "combined view" not in before
    c.combined = {"seen": True, "readings": {"growth:P2": {"choice": "in tension", "note": "Plant is 3.7%."}}}
    after = to_markdown(build_report(PACK, c, an))
    assert after.split("## 17.")[0].rstrip() == before.split("## 17.")[0].rstrip()
    assert "## 19. Appendix: decision log" in before and "## 20. Appendix: decision log" in after
    assert "## 17. Appendix: combined view (supplementary)" in after
    assert "Analyst's reading: in tension. Plant is 3.7%." in after
    assert "| Growth and demand | Q1 | 86 | too few tone words |" in after
    assert "(perceived mispricing +26.4%)" in after


def test_report_tone_lines_in_module_10_appendix():
    c = s6()
    md_ = to_markdown(build_report(PACK, c, analyse(PACK, c)))
    assert "Tone of the remarks: positive (+1.00: 6 positive, 0 negative)" in md_
    assert "| Tone |" in md_


def test_workbook_sheet_only_when_seen():
    c = s6(conclude=True)
    an = analyse(PACK, c)
    names = pd.ExcelFile(io.BytesIO(to_excel(PACK, c, an, build_report(PACK, c, an)))).sheet_names
    assert "Combined view" not in names
    c.combined = {"seen": True}
    xl = pd.ExcelFile(io.BytesIO(to_excel(PACK, c, an, build_report(PACK, c, an))))
    sheet = pd.read_excel(xl, "Combined view")
    assert list(sheet[sheet["Kind"] == "Pointer"]["Pointer"]) == ["P2", "P4", "P5", "P7"]
    answers = pd.read_excel(xl, "Confidence answers")
    assert list(answers["Tone"]) == ["Too few tone words", "Positive", "Too few tone words", "Negative",
                                     "Too few tone words"]


def test_ui_page_has_no_logic_of_its_own():
    """Pointers and topics come from evf.combined (tested without a browser); the page only shows them."""
    text = (ROOT / "evf" / "ui" / "page_combined.py").read_text(encoding="utf-8")
    assert "def _topic_pointers" not in text and "find_phrases" not in text
