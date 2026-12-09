"""UI tests with Streamlit's headless AppTest: every screen renders, and New Analysis wipes the UI state."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.interview import flow

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PACK = load_pack("reading17")
EX = load_examples("reading17")


def _run(at):
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_first_screen_is_module_1():
    at = _run(AppTest.from_file(APP, default_timeout=60))
    assert at.title[0].value.startswith("1. Valuation objective")


@pytest.mark.parametrize("sid", sorted(EX))
def test_every_screen_renders_for_practice_case(sid):
    at = AppTest.from_file(APP, default_timeout=90)
    case = build_case(PACK, EX[sid])
    at.session_state["case"] = case
    for m in ["m1", "m2", "m3", "m4", "m5"]:
        for i in range(len(flow.visible_steps(PACK, m, case.facts))):
            case.nav = {"module": m, "step": {m: i}}
            _run(at)
    for m in ["m6", "m7", "m8", "m9"]:
        case.nav = {"module": m, "step": {}}
        _run(at)
    # the case must still hold its facts after a full walk-through (no answers lost by rendering)
    assert at.session_state["case"].facts["company_name"] == EX[sid]["facts"]["company_name"]


def test_new_analysis_with_confirmation_wipes_case_and_widgets():
    at = _run(AppTest.from_file(APP, default_timeout=60))
    old = at.session_state["case"]
    key = f"w:{old.case_id}:company_name"
    at.text_input(key=key).input("Acme Testing Corp").run()
    assert at.session_state["case"].facts["company_name"] == "Acme Testing Corp"

    at.sidebar.button(key="btn_new").click().run()          # asks for confirmation (case not empty)
    assert at.session_state["case"].case_id == old.case_id
    assert any("Erase" in w.value for w in at.sidebar.warning)
    at.sidebar.button(key="btn_confirm_reset").click().run()

    new = at.session_state["case"]
    assert new.case_id != old.case_id and new.is_empty()
    assert key not in at.session_state
    assert at.text_input(key=f"w:{new.case_id}:company_name").value == ""
    assert at.title[0].value.startswith("1. Valuation objective")


def test_cancel_keeps_the_case():
    at = _run(AppTest.from_file(APP, default_timeout=60))
    old = at.session_state["case"]
    at.text_input(key=f"w:{old.case_id}:company_name").input("Keep Me Ltd").run()
    at.sidebar.button(key="btn_new").click().run()
    at.sidebar.button(key="btn_cancel_reset").click().run()
    assert at.session_state["case"].facts["company_name"] == "Keep Me Ltd"
