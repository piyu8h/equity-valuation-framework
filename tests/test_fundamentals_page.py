"""Page 11 (stage FA3): forecast check, checklist links, the screen, reset, save/load, report and workbook."""
import io
import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.fundamentals.checks import checklist_links, forecast_check, history_text
from evf.fundamentals.ratios import analyse_history, load_settings, sample_rows
from evf.report.builder import build_report, to_markdown
from evf.report.export import to_excel
from evf.session.state import load_case_bytes, new_case, save_case_bytes

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")
PACK = load_pack("reading17")
EX = load_examples("reading17")
Y = list(load_settings().years)
SAMPLE = sample_rows()[0]
FA = analyse_history(SAMPLE)


def _case_with_assumptions():
    """The design's worked example (section 5): DDM g1 18%, g_L 4%; residual income ROE 25%."""
    c = new_case()
    c.selection = {"ddm": {"selected": True}, "ri": {"selected": True}, "fcff": {"selected": False}}
    c.inputs = {
        "ddm": {"mode": "two_stage", "params": {"two_stage": {"d0": {"value": 2.1}, "g1": {"value": 18},
                                                              "n": {"value": 5}, "g2": {"value": 4},
                                                              "r": {"value": 9}}}},
        "ri": {"mode": "single", "params": {"single": {"roe": {"value": 25}, "g": {"value": None}}}},
        "fcff": {"mode": "direct", "params": {"direct": {"g1": {"value": 50}}}},     # not selected: ignored
    }
    c.historicals = [dict(r) for r in SAMPLE]
    return c


# ---------------- forecast check (FA7) ----------------
def test_forecast_check_reproduces_the_design_example():
    rows = forecast_check(_case_with_assumptions(), FA)
    got = {(r.method, r.assumption.split(" (")[0], r.compared_with): r for r in rows}
    g1 = [r for r in rows if r.assumption.startswith("High-growth rate g1")]
    assert {r.compared_with for r in g1} == {"Dividend per share growth", "Sustainable growth (g = b x ROE)",
                                             "Revenue growth"}
    assert all(r.position == "above" and "Module 8" in r.note for r in g1)
    sg = next(r for r in g1 if r.compared_with.startswith("Sustainable"))
    assert sg.value == pytest.approx(0.18) and sg.high == pytest.approx((1 - 210 / 559) * 559 / 2625)
    ri = got[("Residual income", "Expected ROE", "Return on equity (ROE)")]
    assert ri.position == "above" and ri.high == pytest.approx(559 / 2625)
    gl = [r for r in rows if r.assumption.startswith("Long-term growth rate g_L")]
    assert gl and all(r.position == "below" and "normal for a long-term rate" in r.note for r in gl)
    assert not any(r.method == "Free cash flow to the firm" for r in rows)       # unselected method
    assert not any("residual income g" in r.assumption for r in rows)            # blank input skipped


def test_forecast_check_never_changes_module_7():
    c = _case_with_assumptions()
    before = json.dumps(c.inputs, sort_keys=True)
    forecast_check(c, FA)
    assert json.dumps(c.inputs, sort_keys=True) == before


def test_forecast_check_without_history_says_what_is_needed():
    c = _case_with_assumptions()
    c.historicals = [{"Line item": "Revenue", **dict(zip(Y, [100, 110, 120, 130, 140]))}]
    rows = forecast_check(c, analyse_history(c.historicals))
    roe = next(r for r in rows if r.compared_with == "Return on equity (ROE)")
    assert roe.position is None and "Net income" in roe.note and history_text(roe) == "-"
    rev = next(r for r in rows if r.compared_with == "Revenue growth")
    assert rev.position is not None


def test_history_text_single_year():
    one = [r for r in forecast_check(_case_with_assumptions(), FA) if r.compared_with.startswith("Revenue growth, av")]
    assert all(history_text(r) == "7.5% (1 yr)" for r in one)


# ---------------- links to Module 5 ----------------
def test_checklist_links_describe_without_concluding():
    lines = {r["Line item"]: [r[y] for y in Y] for r in SAMPLE}
    lines["Operating cash flow"] = [300, 330, 400, 420, 610]              # below net income in 4 years
    lines["Trade receivables"] = [600, 700, 820, 950, 1100]               # DSO rising
    lines["Gross profit"] = [1300, 1300, 1330, 1350, 1400]                # gross margin falling
    fa = analyse_history([{"Line item": k, **dict(zip(Y, v))} for k, v in lines.items()])
    links = checklist_links(fa, PACK.content["checklist"])
    assert [lk.check_id for lk in links] == ["C1", "C2", "B9"]
    assert "4 of the 5 years" in links[0].pattern and links[1].pattern.startswith("Days sales outstanding rose")
    text = " ".join(lk.pattern for lk in links).lower()
    for word in ("manipulat", "fraud", "misstat", "aggressive"):
        assert word not in text
    assert checklist_links(FA, PACK.content["checklist"]) == []                # healthy sample: no links


# ---------------- the screen ----------------
def _run(at):
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _at_on_m11(case):
    case.nav = {"module": "m11", "step": {}}
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["case"] = case
    return _run(at)


def test_empty_page_and_loading_the_practice_figures():
    at = _at_on_m11(new_case())
    c = at.session_state["case"]
    assert at.title[0].value.startswith("11. Fundamental analysis")
    assert any("load the fictional practice figures" in i.value for i in at.info)
    at.button(key=f"w:{c.case_id}:m11:sample").click()
    _run(at)
    c = at.session_state["case"]
    assert c.fundamentals == {"units": "millions"} and len(c.historicals) == 21
    heads = [s.value for s in at.subheader]
    assert heads[1:] == ["2. Ratios by family", "3. DuPont: why ROE moved",
                         "4. Forecast check: your Module 7 assumptions against the history",
                         "5. Links to the quality checklist"]
    growth = at.dataframe[1].value                                          # first family tab: growth
    assert list(growth["Ratio"])[:2] == ["Revenue growth", "Revenue growth, average a year (CAGR)"]
    assert growth.iloc[1]["Y0 (latest)"] == "7.5%"


def test_replacing_existing_figures_needs_the_tick_box():
    case = new_case()
    case.historicals = [{"Line item": "Revenue", "Y0 (latest)": 999.0}]
    at = _at_on_m11(case)
    assert at.button(key=f"w:{case.case_id}:m11:sample").disabled


def test_forecast_section_shows_on_screen():
    at = _at_on_m11(_case_with_assumptions())
    fc = next(d.value for d in at.dataframe if "Compared with" in d.value.columns)
    assert "above" in set(fc["Position"]) and "below" in set(fc["Position"])


@pytest.mark.parametrize("sid", sorted(EX))
def test_page_renders_for_every_practice_case(sid):
    case = build_case(PACK, EX[sid])
    case.historicals = [dict(r) for r in SAMPLE]
    _at_on_m11(case)


def test_new_analysis_erases_the_figures_and_units():
    case = _case_with_assumptions()
    case.fundamentals = {"units": "millions"}
    at = _at_on_m11(case)
    at.sidebar.button(key="btn_new").click()
    _run(at)
    at.sidebar.button(key="btn_confirm_reset").click()
    _run(at)
    new = at.session_state["case"]
    assert new.case_id != case.case_id and new.historicals == [] and new.fundamentals == {} and new.is_empty()


def test_save_and_load_keep_units_and_old_files_still_load():
    c = _case_with_assumptions()
    c.fundamentals = {"units": "thousands"}
    back = load_case_bytes(save_case_bytes(c))
    assert back.fundamentals == {"units": "thousands"} and back.historicals == c.historicals
    raw = json.loads(save_case_bytes(new_case()))
    del raw["case"]["fundamentals"]
    assert load_case_bytes(json.dumps(raw).encode()).fundamentals == {}


# ---------------- report and workbook ----------------
def test_report_appendix_numbering_and_valuation_unchanged():
    plain = build_case(PACK, EX["s2"])
    base_md = to_markdown(build_report(PACK, plain, analyse(PACK, plain))).split("## 15.")[0].rstrip()
    case = build_case(PACK, EX["s2"])
    case.historicals = [dict(r) for r in SAMPLE]
    md = to_markdown(build_report(PACK, case, analyse(PACK, case)))
    assert "## 15. Appendix: fundamental analysis (supplementary)" in md          # no transcript: comes 15th
    assert md.split("## 15.")[0].rstrip() == base_md
    assert "## 16. Appendix: what the price implies, and break-even values" in md  # A3b
    assert "## 17. Appendix: comparable companies" in md                          # A4a: s2 uses multiples
    assert "## 18. Appendix: Thesis audit" in md                                  # A9b
    assert "## 19. Appendix: decision log" in md                                  # A7a: the log comes last
    assert "| Return on equity (ROE) | Y0 (latest) | 21.3% | rising |" in md
    assert "DuPont (Y0 (latest)): ROE 21.3%" in md
    from evf.nlp.case_link import sample_text
    case.transcript = {"text": sample_text(), "source": "x", "label": "", "roles": {}}
    md = to_markdown(build_report(PACK, case, analyse(PACK, case)))
    assert "## 15. Appendix: management language" in md and "## 16. Appendix: fundamental analysis" in md


def test_workbook_sheets_only_with_figures():
    case = _case_with_assumptions()
    for k, v in build_case(PACK, EX["s1"]).facts.items():
        case.facts.setdefault(k, v)
    an = analyse(PACK, case)
    xl = pd.ExcelFile(io.BytesIO(to_excel(PACK, case, an, build_report(PACK, case, an))))
    assert {"Fundamental ratios", "Forecast check"} <= set(xl.sheet_names)
    ratios = pd.read_excel(xl, "Fundamental ratios")
    assert len(ratios) == 32
    roe = ratios[ratios["Ratio"] == "Return on equity (ROE)"].iloc[0]
    assert roe["Y0 (latest)"] == pytest.approx(559 / 2625) and roe["Trend"] == "rising"
    case.historicals = []
    an = analyse(PACK, case)
    xl = pd.ExcelFile(io.BytesIO(to_excel(PACK, case, an, build_report(PACK, case, an))))
    assert "Fundamental ratios" not in xl.sheet_names
