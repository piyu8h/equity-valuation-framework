"""Module 10 (Stage S3): the transcript in the case, the screen, reset, save/load and the exports."""
import io
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.nlp.case_link import SAMPLE_SOURCE, analyse_transcript, sample_text
from evf.report.builder import build_report, to_markdown
from evf.report.export import _latin1, to_excel, to_pdf
from evf.session.state import load_case_bytes, new_case, save_case_bytes

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PACK = load_pack("reading17")
EX = load_examples("reading17")


def _sample(roles=None):
    return {"text": sample_text(), "source": SAMPLE_SOURCE, "label": "Q3 2026 (fictional)", "roles": roles or {}}


def _run(at):
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _at_on_m10(case=None):
    at = AppTest.from_file(APP, default_timeout=90)
    if case is not None:
        at.session_state["case"] = case
    _run(at)
    c = at.session_state["case"]
    c.nav = {"module": "m10", "step": {}}
    return _run(at), c


# ---------------- case storage ----------------
def test_transcript_counts_as_case_data_and_survives_save_and_load():
    c = new_case()
    assert c.is_empty()
    c.transcript = _sample({"Marcus Feld": "unknown"})
    assert not c.is_empty()
    back = load_case_bytes(save_case_bytes(c))
    assert back.transcript == c.transcript and back.case_id != c.case_id


def test_old_case_files_without_a_transcript_still_load():
    import json
    raw = json.loads(save_case_bytes(new_case()))
    del raw["case"]["transcript"]
    assert load_case_bytes(json.dumps(raw).encode()).transcript == {}


def test_user_roles_are_applied_and_unknown_names_ignored():
    ta = analyse_transcript(_sample({"Marcus Feld": "unknown", "Nobody Here": "analyst"}))
    assert ta.roles["Marcus Feld"] == "unknown" and "Nobody Here" not in ta.roles
    assert "Marcus Feld" not in [q.analyst for q in ta.call.pairs]
    assert analyse_transcript({}) is None and analyse_transcript({"text": "  "}) is None


# ---------------- the screen ----------------
def test_empty_module_10_offers_the_three_inputs_and_the_limits():
    at, c = _at_on_m10()
    assert at.title[0].value.startswith("10. Management confidence")
    assert any("what the score does and does not mean" in m.value for m in at.markdown)
    assert [o for o in at.radio(key=f"w:{c.case_id}:m10:mode").options] == [
        "Paste the text", "Upload a file (.txt or .pdf)", "Use the fictional practice transcript"]


def test_loading_the_practice_transcript_shows_the_scores():
    at, c = _at_on_m10()
    at.radio(key=f"w:{c.case_id}:m10:mode").set_value("Use the fictional practice transcript")
    _run(at)
    at.button(key=f"w:{c.case_id}:m10:go_sample").click()
    _run(at)
    assert at.session_state["case"].transcript["source"] == SAMPLE_SOURCE
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Prepared and closing remarks"] == "76.8"
    assert metrics["Q&A answers (average of 4)"] == "36.5"
    assert metrics["Gap: Q&A minus remarks"] == "-40.3"
    text = " ".join(m.value for m in at.markdown)
    assert "Answers to revisit" in text and "**Q3**" in text
    for word in ("evasive", "misleading", "hiding", "dishonest"):       # describes language, never intent
        assert word not in text.lower()


def test_pasted_text_without_speakers_is_refused_with_help():
    at, c = _at_on_m10()
    at.text_area(key=f"w:{c.case_id}:m10:paste").input("just some words without any speaker names at all")
    _run(at)
    at.button(key=f"w:{c.case_id}:m10:go_paste").click()
    _run(at)
    assert at.session_state["case"].transcript == {}
    assert any("No speakers could be found" in e.value for e in at.error)


def test_a_role_set_to_not_sure_is_flagged_and_left_out():
    case = new_case()
    case.transcript = _sample({"Marcus Feld": "unknown"})
    at, _ = _at_on_m10(case)
    assert any("Marcus Feld" in w.value for w in at.warning)
    assert {m.label: m.value for m in at.metric}["Q&A answers (average of 3)"]


def test_remove_needs_the_tick_box():
    case = new_case()
    case.transcript = _sample()
    at, c = _at_on_m10(case)
    assert at.button(key=f"w:{c.case_id}:m10:rm").disabled
    at.checkbox(key=f"w:{c.case_id}:m10:rm_ok").check()
    _run(at)
    at.button(key=f"w:{c.case_id}:m10:rm").click()
    _run(at)
    assert at.session_state["case"].transcript == {}


def test_new_analysis_erases_the_transcript_and_its_widgets():
    case = new_case()
    case.transcript = _sample()
    at, c = _at_on_m10(case)
    old_keys = [k for k in at.session_state if str(k).startswith(f"w:{c.case_id}:m10")]
    assert old_keys
    at.sidebar.button(key="btn_new").click()
    _run(at)
    at.sidebar.button(key="btn_confirm_reset").click()
    _run(at)
    new = at.session_state["case"]
    assert new.case_id != c.case_id and new.transcript == {} and new.is_empty()
    assert not any(k in at.session_state for k in old_keys)


def test_practice_case_screens_still_render_with_a_transcript():
    case = build_case(PACK, EX[sorted(EX)[0]])
    case.transcript = _sample()
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["case"] = case
    for m in ["m6", "m7", "m8", "m9", "m10"]:
        case.nav = {"module": m, "step": {}}
        _run(at)


# ---------------- report and workbook ----------------
def test_report_appendix_and_excel_sheets_only_with_a_transcript():
    case = build_case(PACK, EX[sorted(EX)[0]])
    an = analyse(PACK, case)
    rep = build_report(PACK, case, an)
    assert "Appendix: management language" not in to_markdown(rep)
    sheets = pd.ExcelFile(io.BytesIO(to_excel(PACK, case, an, rep))).sheet_names
    assert "Confidence answers" not in sheets

    case.transcript = _sample()
    an = analyse(PACK, case)
    rep = build_report(PACK, case, an)
    md = to_markdown(rep)
    assert "## 15. Appendix: management language on the earnings call (supplementary)" in md
    assert "do not change any value in this report" in md and "| 3 | Priya Nair |" in md
    # the valuation sections are unchanged by the transcript
    plain = build_case(PACK, EX[sorted(EX)[0]])
    assert md.split("## 15.")[0].rstrip() == to_markdown(build_report(PACK, plain, analyse(PACK, plain))).split("## 15.")[0].rstrip()
    xl = pd.ExcelFile(io.BytesIO(to_excel(PACK, case, an, rep)))
    assert {"Confidence summary", "Confidence answers"} <= set(xl.sheet_names)
    answers = pd.read_excel(xl, "Confidence answers")
    assert list(answers["Q"]) == [1, 2, 3, 4, 5] and answers.loc[2, "Index"] == 0
    assert to_pdf(rep)[:4] == b"%PDF"


def test_pdf_text_keeps_dashes_quotes_and_arrows_readable():
    assert _latin1("a – b — c − d “q” it’s → ±20") == \
        "a - b - c - d \"q\" it's -> +/-20"
