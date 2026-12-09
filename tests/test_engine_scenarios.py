"""Engine tests: the five scenarios and the seven sensitivity checks from design doc Part C."""
import pytest

from evf.config_loader import load_pack
from evf.engine.engine import evaluate
from tests.scenarios import (EXPECTED, SCENARIO_1_MATURE_DIVIDEND, SCENARIO_2_HIGH_GROWTH,
                             SCENARIO_3_CONGLOMERATE, SCENARIO_4_DISTRESSED)

PACK = load_pack("reading17")


@pytest.mark.parametrize("scenario", sorted(EXPECTED))
def test_scenario_verdicts_and_points(scenario):
    facts, expected = EXPECTED[scenario]
    result = evaluate(PACK, facts)
    for method, (verdict, dims) in expected.items():
        r = result.methods[method]
        trace = [(f.id, f.dim, f.effect) for f in r.fired]
        assert r.verdict == verdict, f"{scenario}/{method}: got {r.verdict}, trace={trace}"
        if dims is not None:
            assert (r.dims["C"], r.dims["D"], r.dims["P"]) == dims, f"{scenario}/{method}: dims {r.dims}, trace={trace}"


def test_t1_purpose_change_to_control_moves_ddm_and_fcff():
    facts = dict(SCENARIO_1_MATURE_DIVIDEND, purpose="ma", interest="controlling", buyer_type="strategic",
                 perspective="controlling")
    r = evaluate(PACK, facts)
    assert r.methods["ddm"].verdict == "not_appropriate"
    assert any(f.id == "D-P2" for f in r.methods["ddm"].fired)
    assert r.methods["fcff"].verdict == "primary" and r.methods["fcff"].total == 7
    assert r.methods["fcfe"].verdict == "supporting" and r.methods["fcfe"].total == 6


def test_t2_unknown_comparables_need_info():
    r = evaluate(PACK, dict(SCENARIO_1_MATURE_DIVIDEND, data_comps="unknown"))
    assert r.methods["multiples"].verdict == "need_info"


def test_t3_no_comparables_not_appropriate():
    r = evaluate(PACK, dict(SCENARIO_1_MATURE_DIVIDEND, data_comps="none"))
    assert r.methods["multiples"].verdict == "not_appropriate"


def test_t4_no_segment_data_demotes_sotp():
    r = evaluate(PACK, dict(SCENARIO_3_CONGLOMERATE, data_segments="no"))
    assert r.methods["sotp"].verdict == "caution"
    assert r.primary == ["ddm"]
    gap_facts = [g["fact"] for g in r.gaps]
    assert "data_segments" not in gap_facts  # answered "no" is a fact, not a gap


def test_t5_liquidation_premise_blocks_going_concern_models():
    r = evaluate(PACK, dict(SCENARIO_4_DISTRESSED, going_concern="liquidation"))
    for m in ["ddm", "fcfe", "fcff", "ri", "multiples"]:
        assert r.methods[m].verdict == "not_appropriate", m
    assert r.methods["liquidation"].verdict == "primary" and r.methods["liquidation"].total == 7


def test_t6_minor_intangibles_makes_ri_co_primary():
    r = evaluate(PACK, dict(SCENARIO_2_HIGH_GROWTH, intangibles="minor"))
    assert set(r.primary) == {"fcff", "ri"}
    assert r.methods["asset_based"].verdict == "caution"


def test_distressed_case_triggers_collect_info_and_ranks_going_concern_first():
    r = evaluate(PACK, SCENARIO_4_DISTRESSED)
    assert "going_concern" in r.unresolved_critical
    assert r.gaps[0]["fact"] == "going_concern"
    # Liquidation stays primary either way, but the answer changes several other verdicts
    assert len(r.gaps[0]["methods_affected"]) >= 3


def test_empty_case_recommends_collecting_information():
    r = evaluate(PACK, {})
    assert r.collect_info is True
    assert r.primary == []


def test_every_rule_references_known_methods_and_dims():
    method_ids = {m["id"] for m in PACK.rules["methods"]}
    for rule in PACK.rules["rules"]:
        assert set(rule["methods"]) <= method_ids, rule["id"]
        assert rule["dim"] in ("C", "D", "P"), rule["id"]
        assert rule["effect"] == "BLOCK" or isinstance(rule["effect"], int), rule["id"]
