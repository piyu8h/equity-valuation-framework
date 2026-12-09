"""Regression tests for the 2026-12-09 use-case audit findings F1-F5 (docs/08_use_case_audit.md).
Each test fails on the code as it was before the fix."""
import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.calcs import registry as R
from evf.conditions import matches
from evf.config_loader import load_pack
from evf.engine.engine import evaluate
from evf.examples import build_case
from evf.interview import flow
from evf.session.state import load_case_bytes, save_case_bytes
from tools.audit_use_cases import load_use_cases, prepare

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PACK = load_pack("reading17")
UC = load_use_cases()


# ---------- F1: the liquidation headline follows the going-concern premise ----------
ROWS = [{"Asset": "Plant", "Book value": 100, "Forced recovery %": 50, "Orderly recovery %": 80}]


@pytest.mark.parametrize("premise, headline, per_share", [
    ("liquidation", "forced", 0.5),          # forced sale: (50 - 5 - 40) / 10
    ("uncertain", "forced", 0.5),            # uncertain: the forced figure is the downside
    ("orderly_liquidation", "orderly", 3.5),  # (80 - 5 - 40) / 10
    ("going_concern", "orderly", 3.5),
    (None, "orderly", 3.5),
])
def test_liquidation_headline_follows_premise(premise, headline, per_share):
    raw = {k: {"value": v} for k, v in dict(liabilities=40, liq_costs=5, shares=10).items()}
    raw["_premise"] = {"value": premise}
    r = R.run("liquidation", "standard", raw, ROWS)
    assert r.ok and r.extra["headline"] == headline
    assert r.value_per_share == pytest.approx(per_share)
    assert r.extra["range"] == (pytest.approx(0.5), pytest.approx(3.5))   # both figures always reported


def test_uc09_forced_liquidation_headline_is_forced_value():
    case, _ = prepare(UC["uc09"])
    out = analyse(PACK, case).outcomes["liquidation"]
    assert out.result.extra["headline"] == "forced"
    assert out.result.value_per_share == pytest.approx(3.80, abs=0.005)


# ---------- F2: no leverage bonus for FCFF when the company is a bank ----------
def test_none_of_condition():
    cond = {"asset_type": {"none_of": ["financial_institution"]}}
    assert matches(cond, {"asset_type": "industrial"})
    assert matches(cond, {})                                   # unanswered counts as "not a bank"
    assert not matches(cond, {"asset_type": "financial_institution"})


def test_bank_fcff_gets_no_leverage_point():
    res = evaluate(PACK, UC["uc01"]["facts"]).methods["fcff"]
    assert "F-C3" not in [f.id for f in res.fired]
    assert res.verdict in ("caution", "not_appropriate")


# ---------- F3 (option a): the banner names the cause when quality concerns remove the primary ----------
def test_quality_flag_is_named_as_the_reason_for_no_primary():
    eng = evaluate(PACK, UC["uc08"]["facts"])
    assert not eng.primary and eng.collect_info
    assert eng.no_primary_reason == "quality" and eng.leaders == ["ddm"]


def test_quality_banner_text_in_module_6():
    case = build_case(PACK, UC["uc08"])
    case.nav = {"module": "m6", "step": {}}
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["case"] = case
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    text = " ".join(w.value for w in at.warning)
    assert "Adjust the reported figures first" in text and "Statement-quality" in text
    assert "No method clearly fits yet" not in text


# ---------- F4: a perspective of "other" is listed as unresolved, but gates still pass ----------
def test_perspective_other_is_unresolved_but_not_blocking():
    facts = UC["uc10"]["facts"]
    items = {i["fact"]: i for i in flow.unresolved_items(PACK, facts)}
    assert "perspective" in items and "describe the perspective" in items["perspective"]["status"]
    eng = evaluate(PACK, facts)
    assert "perspective" not in eng.unresolved_critical          # the method gates are unaffected
    assert eng.primary


def test_specific_perspective_is_not_listed():
    facts = dict(UC["uc10"]["facts"], perspective="minority")
    assert "perspective" not in {i["fact"] for i in flow.unresolved_items(PACK, facts)}


# ---------- F5: a whole-number adjustment no longer crashes Module 7 ----------
def test_load_turns_whole_number_percentages_into_decimals():
    case = build_case(PACK, UC["uc02"])
    case.adjustments = {"dlom": {"pct": 25.0, "rationale": "r"}, "apply_to": ["fcfe"]}
    payload = json.loads(save_case_bytes(case))
    payload["case"]["adjustments"]["dlom"]["pct"] = 25          # as if the file had been hand-edited
    loaded = load_case_bytes(json.dumps(payload).encode())
    assert loaded.adjustments["dlom"]["pct"] == 25.0 and isinstance(loaded.adjustments["dlom"]["pct"], float)


def test_module_7_renders_with_whole_number_adjustment():
    case, _ = prepare(UC["uc02"])
    case.adjustments = {"dlom": {"pct": 25, "rationale": "Minority block"}, "apply_to": ["fcfe"]}
    case.nav = {"module": "m7", "step": {}}
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["case"] = case
    at.run()
    assert not at.exception, [e.value for e in at.exception]
