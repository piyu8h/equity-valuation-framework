"""Stage A3a: Bear / Base / Bull scenarios built on evidence (docs/21). Offline: practice cases and invented data."""
import copy

import pytest
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse, method_inputs
from evf.calcs import models
from evf.config_loader import load_pack
from evf.data import importer as I
from evf.examples import build_case, load_examples
from evf.fundamentals.ratios import analyse_history
from evf.report.builder import build_report, to_markdown
from evf.scenarios import scenarios as S
from evf.session.state import load_case_bytes, save_case_bytes
from evf.track import call as K
from evf.track import log as L
from tests.test_live_data import ROOT
from tests.test_live_import import frozen_case, select
from tests.test_track_record import CLAIMS, TRIGS, answer_all, concluded

PACK = load_pack("reading17")
EX = load_examples("reading17")


def case(sid):
    return build_case(PACK, EX[sid])


def entry(v, reason="evidence-based reason"):
    return {"value": v, "reason": reason}


# ---------------- drivers and evidence ----------------
def test_drivers_map_to_each_methods_own_inputs():
    used = S.drivers_in_use(case("s1"))
    assert list(used) == ["growth", "years", "long_growth", "r", "wacc", "roe"]
    # a single-stage growth rate applies forever, so it is the long-term driver
    assert {(u.method, u.key) for u in used["long_growth"]} == {("ddm", "g"), ("fcfe", "g2"), ("fcff", "g2"),
                                                                ("ri", "g")}
    assert [u.method for u in used["wacc"]] == ["fcff"] and [u.method for u in used["roe"]] == ["ri"]
    assert S.drivers_in_use(case("s4")) == {}            # asset-based and liquidation: no drivers

def test_growth_evidence_is_the_page11_history_range():
    c = case("s6")
    ev = S.evidence(c)["growth"]
    fa = analyse_history(c.historicals)
    vals = [x.value * 100 for rid in ("revenue_growth", "eps_growth", "dps_growth", "sustainable_growth")
            for x in fa.ratios[rid].cells if x.has_value]
    assert ev.low == pytest.approx(min(vals)) and ev.high == pytest.approx(max(vals))
    assert any("Revenue growth" in line and "page 11" in line for line in ev.lines)


def test_long_term_evidence_is_only_the_dated_ceiling():
    ev = S.evidence(case("s6"))["long_growth"]
    assert ev.low is None and ev.high == pytest.approx(4.9)
    assert "US 10-year Treasury yield" in ev.lines[0] and "none is invented" in ev.lines[0]


def test_no_history_and_no_beta_means_a_reason_only_never_a_made_up_range():
    ev = S.evidence(case("s1"))
    for did in ("growth", "years", "r", "wacc", "roe"):
        assert ev[did].low is None and ev[did].high is None
        assert ev[did].range_text == "no evidence on file: a reason only"


def test_capm_and_wacc_ranges_come_from_the_frozen_beta_data():
    c, d = frozen_case()
    I.choose(c, "beta", "b5", "five years of weekly prices")
    select(c, "fcff", "ddm")
    ev = S.evidence(c)
    k, b = d.cost_of_equity, d.beta
    rs = [k["rf"] + x * k["erp"] for x in (b["beta"], b["beta"] - b["se"], b["beta"] + b["se"], b["adjusted"])
          + ((b["short"]["beta"],) if b.get("short") else ())]
    assert ev["r"].low == pytest.approx(min(rs)) and ev["r"].high == pytest.approx(max(rs))
    p = I.wacc_proposal(c, d)
    assert ev["wacc"].low <= p["wacc"] <= ev["wacc"].high
    assert any("WACC proposal" in line for line in ev["wacc"].lines)


# ---------------- saving ----------------
def test_every_value_needs_a_reason_and_nothing_is_saved_without_one():
    c = case("s6")
    with pytest.raises(ValueError, match="Bear Near-term growth"):
        S.save(c, {"bear": {"growth": entry(4.0, "  "), "r": entry(10.0)}})
    assert not S.has_values(c)


def test_invalid_values_are_refused():
    c = case("s6")
    for bad in ({"years": entry(2.5)}, {"growth": entry(200.0)}, {"wacc": entry(8.0)}, {"growth": entry("x")}):
        with pytest.raises(ValueError, match="Not valid"):
            S.save(c, {"bear": bad})


def test_values_outside_the_evidence_are_kept_and_labelled():
    c = case("s6")
    assert S.save(c, {"bear": {"growth": entry(4.0, "new excise regime; no past year had it")},
                      "bull": {"growth": entry(12.0)}}) == 2
    bear, bull = c.scenarios["bear"]["growth"], c.scenarios["bull"]["growth"]
    assert bear["beyond"] and bear["value"] == 4.0 and not bull["beyond"]
    assert bear["evidence"].startswith("6.11%") and bear["at"]


def test_the_time_is_kept_until_the_value_or_reason_changes():
    c = case("s6")
    S.save(c, {"bear": {"growth": entry(7.0)}})
    at = c.scenarios["bear"]["growth"]["at"]
    S.save(c, {"bear": {"growth": entry(7.0)}})
    assert c.scenarios["bear"]["growth"]["at"] == at


def test_base_is_module7_and_never_changed():
    c = case("s6")
    before = copy.deepcopy(c.inputs)
    S.save(c, {"bear": {"growth": entry(7.0), "r": entry(10.0)}, "bull": {"growth": entry(12.0)}})
    assert c.inputs == before
    base = {mv.method: mv.values["base"] for mv in S.values(c)}
    assert base["ddm"] == pytest.approx(analyse(PACK, c).outcomes["ddm"].adjusted_value)


def test_scenario_values_reproduce_the_model_directly():
    c = case("s6")
    S.save(c, {"bear": {"growth": entry(7.0), "r": entry(10.0), "long_growth": entry(3.0)}})
    mode, raw, rows = method_inputs(c, "ddm")
    p = {k: (v["value"] / 100 if k in ("g1", "g2", "r") else v["value"]) for k, v in raw.items()
         if isinstance(v, dict) and "value" in v}
    p.update(g1=0.07, r=0.10, g2=0.03)
    direct = models.ddm(p, rows, mode).value_per_share
    assert {mv.method: mv.values for mv in S.values(c)}["ddm"]["bear"] == pytest.approx(direct)


def test_methods_without_drivers_show_base_only():
    v = {mv.method: mv for mv in S.values(case("s1"))}
    assert v["multiples"].values["bear"] is None and "Comparable companies" in v["multiples"].note
    assert v["multiples"].values["base"] is not None


# ---------------- checks (flag only) ----------------
def kinds(c, scn=None):
    return {f.kind for f in S.checks(c) if scn is None or f.scenario == scn}


def test_checks_fire_on_invented_bad_inputs_and_change_nothing():
    c = case("s6")
    S.save(c, {"bear": {"r": entry(8.0, "a recession with falling rates")},
               "bull": {"long_growth": entry(9.0, "invented to break the ceiling")}})
    before = copy.deepcopy(c.scenarios)
    flags = S.checks(c)
    assert kinds(c, "bull") >= {"ceiling", "defined"}
    assert kinds(c, "bear") >= {"direction", "net"}
    assert any("a recession with falling rates" in f.text for f in flags if f.kind == "direction")
    assert kinds(c, "base") >= {"funded", "base_beyond"}          # Base growth 18% is above both
    assert c.scenarios == before


def test_a_coherent_scenario_raises_no_scenario_flags():
    c = case("s6")
    S.save(c, {"bear": {"growth": entry(7.0), "r": entry(10.0), "long_growth": entry(3.0)},
               "bull": {"r": entry(8.5), "long_growth": entry(4.5)}})      # Base growth is already 18%
    assert kinds(c, "bear") == set() and kinds(c, "bull") == set()
    S.save(c, {"bull": {"growth": entry(11.0)}})                           # below the Base: flagged, both ways
    assert kinds(c, "bull") == {"direction", "net"}


def test_unfunded_growth_uses_the_scenarios_own_roe():
    c = case("s1")
    c.historicals = case("s6").historicals
    S.save(c, {"bull": {"growth": entry(15.0), "roe": entry(30.0)}})
    f = [x for x in S.checks(c) if x.kind == "funded" and x.scenario == "bull"]
    assert not f                                                  # 60% retention x 30% = 18% covers 15%
    S.save(c, {"bull": {"growth": entry(15.0), "roe": entry(20.0)}})
    assert any("Bull ROE 20.00%" in x.text for x in S.checks(c) if x.kind == "funded")


def test_different_bases_for_one_driver_are_flagged():
    assert "same_base" in kinds(case("s1"))


# ---------------- reproducible and traceable ----------------
def test_scenarios_survive_save_and_load():
    c = case("s6")
    S.save(c, {"bear": {"growth": entry(7.0)}})
    c2 = load_case_bytes(save_case_bytes(c))
    assert c2.scenarios == c.scenarios
    assert [m.values for m in S.values(c2)] == [m.values for m in S.values(c)]


def test_decision_log_has_each_value_and_the_flags_without_inventing_dates():
    c = case("s6")
    S.save(c, {"bear": {"growth": entry(4.0, "new excise regime")}})
    e = L.decision_log(PACK, c)
    val = [x for x in e if x.area == "Scenario (A3)"]
    assert len(val) == 1 and val[0].at and "beyond the evidence" in val[0].decision
    fl = [x for x in e if x.area == "Scenario check"]
    assert fl and all(x.decision.startswith(L.FLAG) and not x.at for x in fl)
    assert L.undated_count(fl) == 0 and L.open_count(fl) == 0


def test_report_appendix_only_with_values():
    c = case("s6")
    titles = lambda: [s.title for s in build_report(PACK, c, analyse(PACK, c)).sections]
    assert "Appendix: scenarios (Bear, Base, Bull)" not in titles()
    S.save(c, {"bear": {"growth": entry(4.0, "new excise regime")}})
    assert "Appendix: scenarios (Bear, Base, Bull)" in titles()
    md = to_markdown(build_report(PACK, c, analyse(PACK, c)))
    assert "new excise regime" in md and "beyond the evidence" in md and "stage A4" in md


def test_a_recorded_call_keeps_the_scenarios_in_its_fingerprint():
    c, an = concluded("s6")
    S.save(c, {"bear": {"growth": entry(7.0)}, "bull": {"growth": entry(11.0)}})
    answer_all(c, an)                      # saving scenarios raises new challenges (A9a); answer them first
    k = K.record_call(PACK, c, an, CLAIMS, TRIGS)
    assert k["scenarios"]["drivers"]["bear"]["growth"]["value"] == 7.0 and K.intact(k)
    k["scenarios"]["drivers"]["bear"]["growth"]["value"] = 9.0
    assert not K.intact(k)


def test_a_call_without_scenarios_keeps_its_old_shape():
    c, an = concluded("s6")
    assert "scenarios" not in K.record_call(PACK, c, an, CLAIMS, TRIGS)


# ---------------- the page ----------------
def test_module7_shows_the_scenarios_section():
    c = case("s6")
    S.save(c, {"bear": {"growth": entry(4.0, "new excise regime")}})
    c.nav = {"module": "m7", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = c
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Scenarios" in s.value for s in at.subheader)
    assert any(b.label == "Save scenarios" for b in at.button)
    assert any("beyond the evidence" in w.value for w in at.warning)
    next(b for b in at.button if b.label == "Save scenarios").click().run()
    assert not at.exception and at.session_state["case"].scenarios["bear"]["growth"]["value"] == 4.0
