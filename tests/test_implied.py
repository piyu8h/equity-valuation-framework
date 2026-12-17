"""Stage A3b: what the price implies, and break-even values (docs/21 section 6, docs/22 M1, M4, M5). Offline."""
import pytest
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse, method_inputs
from evf.calcs import registry as R
from evf.config_loader import load_pack
from evf.data import importer as I
from evf.examples import build_case, load_examples
from evf.report.builder import build_report, to_markdown
from evf.scenarios import implied as IM
from evf.scenarios import scenarios as S
from tests.test_live_data import ROOT
from tests.test_live_import import frozen_case, select

PACK = load_pack("reading17")
EX = load_examples("reading17")


def case(sid):
    return build_case(PACK, EX[sid])


def rows_of(c):
    return {(r.method, r.driver): r for r in IM.implied(c)}


def value_with(c, m, key, value_as_typed):
    mode, raw, rows = method_inputs(c, m)
    raw = dict(raw)
    raw[key] = {**(raw.get(key) or {}), "value": value_as_typed}
    res = R.run(m, mode, raw, rows, c.facts.get("currency"))
    return res.value_per_share if res.ok else None


def test_gordon_implied_growth_matches_the_hand_calculation():
    # s1: D0 2.00, r 8.5%, price 52: 2(1+g)/(0.085-g) = 52, so g = 2.42/54
    r = rows_of(case("s1"))[("ddm", "long_growth")]
    assert r.implied == pytest.approx(2.42 / 54 * 100, abs=1e-6)
    assert r.evidence.startswith("inside the evidence")


@pytest.mark.parametrize("sid", ["s1", "s2", "s3", "s5", "s6"])
def test_every_implied_value_reproduces_the_price(sid):
    c = case(sid)
    px = c.facts["market_price"]
    rows = IM.implied(c)
    assert rows
    for r in rows:
        if r.implied is None or r.unit == "count":
            continue
        mode, _, _ = method_inputs(c, r.method)
        v = value_with(c, r.method, S.BY_ID[r.driver].key(r.method, mode), r.implied)
        assert v == pytest.approx(px, rel=1e-6), (sid, r.method, r.driver)


def test_years_break_even_is_the_first_whole_year_that_crosses_the_price():
    c = case("s6")
    r = rows_of(c)[("ddm", "years")]
    px = c.facts["market_price"]
    n = int(r.implied)
    before, at = value_with(c, "ddm", "n", n - 1), value_with(c, "ddm", "n", n)
    assert (before - px) * (at - px) <= 0


def test_no_solution_is_said_plainly_and_never_invented():
    r = rows_of(case("s2"))[("ri", "long_growth")]
    assert r.implied is None and "no value" in r.note


def test_break_even_against_the_scenarios():
    c = case("s6")                                       # DDM is above the price at Base
    assert "no Bear case saved" in rows_of(c)[("ddm", "growth")].scenario_text
    S.save(c, {"bear": {"growth": {"value": 7.0, "reason": "growth back to its history"}}})
    assert "already crosses the price" in rows_of(c)[("ddm", "growth")].scenario_text
    S.save(c, {"bear": {"growth": {"value": 16.0, "reason": "slower but still high"}}})
    assert "stays above the price" in rows_of(c)[("ddm", "growth")].scenario_text


def test_conclusion_lines_name_break_evens_inside_the_evidence():
    c = case("s6")
    lines = IM.conclusion_lines(c, IM.implied(c))
    assert any("Dividend discount model (primary)" in x and "flips at" in x for x in lines)
    assert any("Break-evens inside the evidence" in x and "Near-term growth" in x for x in lines)


def test_adjustments_are_respected():
    c = case("s6")
    c.adjustments = {"apply_to": ["ddm"], "dlom": {"pct": 10.0}}
    r = rows_of(c)[("ddm", "growth")]
    mode, _, _ = method_inputs(c, "ddm")
    v = value_with(c, "ddm", "g1", r.implied)
    assert v * 0.9 == pytest.approx(c.facts["market_price"], rel=1e-6)


def test_nothing_without_a_price_and_inputs_unchanged():
    c = case("s6")
    before = repr(c.inputs)
    IM.implied(c)
    assert repr(c.inputs) == before
    c.facts["market_price"] = None
    assert IM.implied(c) == []


def test_implied_equity_risk_premium_needs_a_chosen_beta():
    c, d = frozen_case()
    select(c, "ddm")
    c.inputs = {"ddm": {"mode": "gordon", "params": {"gordon": {"d0": {"value": 3.0}, "g": {"value": 5.0},
                                                                 "r": {"value": 9.0}}}}}
    c.facts["market_price"] = 120.0
    rows = IM.implied(c)
    assert IM.premium_lines(c, rows) == []               # no beta chosen yet: nothing assumed
    I.choose(c, "beta", "b5", "five years of weekly prices")
    b, k = I.chosen_beta(c, I.case_draft(c)), I.case_draft(c).cost_of_equity
    r_impl = rows_of(c)[("ddm", "r")].implied
    line = IM.premium_lines(c, IM.implied(c))[0]
    assert f"{(r_impl - k['rf']) / b[0]:.2f}%" in line and f"{k['erp']:.2f}%" in line


def test_report_appendix_and_module8_panel():
    c = case("s6")
    md = to_markdown(build_report(PACK, c, analyse(PACK, c)))
    assert "what the price implies, and break-even values" in md and "reverse stress test" in md
    c.nav = {"module": "m8", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = c
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("what the price implies" in s.value for s in at.subheader)
