"""Stage A7c: the worked-case guide reads the case, points at evidence and never sets a value."""
from __future__ import annotations

import copy

from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.config_loader import load_pack
from evf.data import importer as I
from evf.session.state import new_case
from evf.track import guide as G
from tests.test_live_data import ROOT, YEARS5, fetch, statements

PACK = load_pack("reading17")


def states(c):
    from evf.ui.sidebar import module_states
    return module_states(PACK, c, analyse(PACK, c, with_sensitivity=False))


def test_the_three_worked_cases_have_notes_and_no_values_to_copy():
    cs = G.companies()
    assert set(cs) == {"ITC.NS", "MSFT", "HDFCBANK.NS"}
    for s, n in cs.items():
        assert n["why"] and n["methods"] and len(n["watch"]) >= 3 and "F7" in n["publish"]
        assert "Module 6 recommends; the choice is yours" in n["methods"]
    assert G.notes_for("itc.ns")["name"] == "ITC" and G.notes_for("INFY.NS") is None


def test_checklist_of_an_empty_case_starts_with_company_data():
    c = new_case("reading17")
    steps = G.checklist(PACK, c, states(c))
    assert steps[0].where == "data" and steps[0].status == G.TODO
    assert any(s.what.startswith("Publish the fingerprint") and s.status == G.YOURS for s in steps)


def test_checklist_follows_the_frozen_data_and_the_open_flags():
    c = new_case("reading17")
    I.freeze(c, fetch(stmts=statements(YEARS5, one_off="2026-03-31", merger="2024-03-31")))
    before = copy.deepcopy(c.live_data)
    steps = G.checklist(PACK, c, states(c))
    by = {s.what.split(":")[0].split(" (")[0]: s for s in steps}
    assert steps[0].status == G.DONE and by["Official check"].status == G.TODO
    assert by["Decide on each flagged check"].status == G.OPEN
    assert c.live_data == before                                         # the guide only reads


def test_consistency_flags_an_input_that_differs_from_the_company_data_choice():
    c = new_case("reading17")
    I.freeze(c, fetch())
    d = I.case_draft(c)
    I.choose(c, "beta", "b5", "five-year weekly beta")
    r = I.chosen_r(c, d)[0]
    c.selection = {"ddm": {"role": "primary"}}
    c.inputs = {"ddm": {"mode": "gordon", "params": {"gordon": {"r": {"value": r + 1.0, "note": ""},
                                                                  "g": {"value": r + 2.0}}}}}
    out = G.consistency(c)
    assert any("Required return" in x or "required return" in x for x in out)
    assert any("not below the required return" in x for x in out)
    c.inputs["ddm"]["params"]["gordon"]["r"]["value"] = r
    c.inputs["ddm"]["params"]["gordon"]["g"]["value"] = 3.0
    assert G.consistency(c) == []


def test_guide_page_renders_and_starts_a_worked_case():
    c = new_case("reading17")
    c.nav = {"module": "guide", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = c
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.title[0].value == "Worked case guide" and at.dataframe
    next(b for b in at.button if b.label.startswith("Start with ITC")).click().run()
    assert not at.exception and at.session_state["case"].nav["module"] == "data"
    assert at.session_state["live_data_prefill"] == "ITC.NS" and "live_data_current" not in at.session_state
    assert any(t.label == "Ticker" and t.value == "ITC.NS" for t in at.text_input)
