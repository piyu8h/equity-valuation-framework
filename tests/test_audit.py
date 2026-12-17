"""Stage A9a: the Investment Thesis Auditor (docs/23, J1-J9). Offline: practice cases and invented data."""
from datetime import date

import pytest
import yaml
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.audit import auditor as A
from evf.config_loader import load_pack
from evf.data import importer as I
from evf.examples import build_case, load_examples
from evf.report.builder import build_report
from evf.scenarios import scenarios as S
from evf.session.state import load_case_bytes, save_case_bytes
from evf.track import call as K
from tests.test_live_data import ROOT
from tests.test_live_import import frozen_case, select
from tests.test_track_record import CLAIMS, TRIGS, answer_all

PACK = load_pack("reading17")
EX = load_examples("reading17")
TODAY = date(2026, 12, 17)


def concluded(sid, rationale="the primary model fits a mature dividend payer with steady growth", **facts):
    c = build_case(PACK, EX[sid])
    c.facts.update(facts)
    an = analyse(PACK, c)
    c.interpretation.update(approach="primary", approach_label="Rely on the primary method",
                            point_estimate=an.valued()[0].adjusted_value, approach_rationale=rationale)
    return c


def keys(c, **kw):
    return {ch.key for ch in A.challenges(c, pack=PACK, today=kw.pop("today", TODAY), **kw)}


def by_key(c, key, today=TODAY):
    return next(ch for ch in A.challenges(c, pack=PACK, today=today) if ch.key == key)


# ---------------- the rules file ----------------
def test_rules_file_is_complete_and_validated():
    r = A.load_rules()
    assert set(A.RULE_IDS) <= set(r.rules) and len(r.fingerprint) == 64
    assert r.limits == {"price_gap_pct": 5, "reason_min_words": 8, "price_max_age_days": 30,
                        "methods_spread_pct": 50, "rebuttal_min_words": 15}               # J3
    raw = yaml.safe_load(A.RULES_PATH.read_text(encoding="utf-8"))
    raw["rules"]["T3"]["level"] = "severe"
    with pytest.raises(ValueError, match="T3"):
        A.build_rules(raw)
    raw = yaml.safe_load(A.RULES_PATH.read_text(encoding="utf-8"))
    raw["limits"]["price_gap_pct"] = -1
    with pytest.raises(ValueError, match="price_gap_pct"):
        A.build_rules(raw)


# ---------------- each rule fires, with the case's own numbers ----------------
def test_t1_market_disagrees_quotes_the_implied_values():
    c = concluded("s6", market_price_date="2026-12-10")
    ch = by_key(c, "T1")
    assert "+26.4% against the price 62.00" in ch.text and "Near-term growth (% a year) 12.22% (you 18.00%" in ch.text
    c.interpretation["point_estimate"] = 63.0                                   # within 5% of 62
    assert "T1" not in keys(c)


def test_t2_t4_then_t3_follow_the_scenarios():
    c = concluded("s6", market_price_date="2026-12-10")
    assert {"T2|ddm", "T4|ddm"} <= keys(c) and "T3|ddm" not in keys(c)
    S.save(c, {"bear": {"growth": {"value": 7.0, "reason": "growth falls back to its own history of 6 to 9%"}}})
    assert "T3|ddm" in keys(c) and "T4|ddm" not in keys(c)


def test_t5_t6_from_the_scenario_checks_and_evidence():
    c = concluded("s6", market_price_date="2026-12-10")
    k = keys(c)
    assert "T5|funded|base|" in k and "T6|base|growth" in k
    assert by_key(c, "T6|base|growth").level == A.MATERIAL                       # Base of the primary method
    S.save(c, {"bull": {"long_growth": {"value": 9.5, "reason": "invented to break the ceiling for this test"}}})
    k = keys(c)
    assert "T5|ceiling|bull|ddm" in k and "T5|defined|bull|ddm" in k
    assert by_key(c, "T6|bull|long_growth").level == A.MINOR


def test_t7_thin_and_repeated_reasons():
    c = concluded("s6", rationale="cheap", market_price_date="2026-12-10")
    ch = by_key(c, "T7|Module 8 conclusion|Rely on the primary method")
    assert '"cheap" is 1 words' in ch.text and ch.level == A.MINOR
    S.save(c, {"bear": {"growth": {"value": 7.0, "reason": "same words for both choices here please"},
                        "r": {"value": 10.0, "reason": "same words for both choices here please"}}})
    assert any(x.startswith("T7|same|") for x in keys(c))


def test_t8_teaching_values_and_t11_one_method():
    k = keys(concluded("s6", market_price_date="2026-12-10"))
    assert "T8|ddm" in k and "T11|one" in k
    assert "T11|spread" in keys(concluded("s1", market_price_date="2026-12-10"))


def test_t9_unchecked_company_data():
    c, d = frozen_case()
    select(c, "ddm")
    assert "T9|official" in keys(c)                      # Yahoo only: never compared with the official figures


def test_t10_price_age_and_missing_date():
    c = concluded("s6", market_price_date=None)
    assert "no date" in by_key(c, "T10|price").text
    c.facts["market_price_date"] = "2026-10-01"
    assert "77 days" in by_key(c, "T10|price").text
    c.facts["market_price_date"] = "2026-12-01"
    assert "T10|price" not in keys(c)


def test_t10_look_ahead_in_a_recorded_call():
    c = concluded("s6", market_price_date="2026-12-10")
    answer_all(c)
    k = K.record_call(PACK, c, analyse(PACK, c), CLAIMS, TRIGS)
    k["price"]["date"] = "2099-01-01"                    # a price dated after the call
    assert "look-ahead" in by_key(c, f"T10|call|{k['number']}").text


def test_t12_currency():
    c = concluded("s6", market_price_date="2026-12-10")
    c.facts["currency"] = ""
    assert by_key(c, "T12|none").level == A.MINOR
    f, _ = frozen_case()
    f.facts["currency"] = "USD"                          # the invented company is priced in INR
    assert "T12|price" in keys(f)


def test_t13_basis_and_t14_disclosure():
    c = concluded("s6", rationale="", market_price_date="2026-12-10")
    assert "T13" in keys(c) and "T14" in keys(c)
    c.interpretation.update(approach_rationale="the model fits", conclusion="Undervalued, strong franchise.")
    assert "no figure" in by_key(c, "T13").text
    c.interpretation["conclusion"] = "Value 78.35 against price 62.00 (DDM, Module 7)."
    assert "T13" not in keys(c)


# ---------------- answers ----------------
def test_answers_need_evidence_and_source_or_a_change():
    c = concluded("s6", market_price_date="2026-12-10")
    ch = by_key(c, "T1")
    with pytest.raises(ValueError, match="15 words"):
        A.answer(c, ch, A.REBUT, evidence="market is wrong", source="my view")
    with pytest.raises(ValueError, match="15 words"):
        A.answer(c, ch, A.REBUT, evidence=" ".join(["word"] * 15), source="")
    with pytest.raises(ValueError, match="what you changed"):
        A.answer(c, ch, A.CONCEDE)
    with pytest.raises(ValueError):
        A.answer(c, by_key(c, "T14"), A.REBUT, evidence="x" * 50, source="y")
    assert A.answers(c) == []
    A.answer(c, ch, A.REBUT, evidence="order book up 31% year on year per the Q2 investor presentation and two "
             "new plants start in 2027", source="Q2 FY27 investor presentation, slide 9, 2026-11-05")
    assert A.latest(c, "T1")["kind"] == A.REBUT


def test_answers_are_added_never_replaced_and_states_follow():
    c = concluded("s6", market_price_date="2026-12-10")
    items = {i.challenge.key: i for i in A.review(c, pack=PACK, today=TODAY)}
    assert items["T8|ddm"].state == A.UNANSWERED and items["T8|ddm"].open
    A.answer(c, items["T8|ddm"].challenge, A.CONCEDE, change="will replace D0 with the reported dividend")
    A.answer(c, items["T8|ddm"].challenge, A.CONCEDE, change="replaced D0 and growth with sourced values")
    assert len(A.answers(c)) == 2 and A.answers(c)[0]["change"].startswith("will replace")
    items = {i.challenge.key: i for i in A.review(c, pack=PACK, today=TODAY)}
    assert items["T8|ddm"].state == "Conceded" and not items["T8|ddm"].open


def test_changed_numbers_ask_again_and_resolved_challenges_stay_on_record():
    c = concluded("s6", market_price_date="2026-12-10")
    A.answer(c, by_key(c, "T1"), A.CONCEDE, change="lowered the conclusion towards the market's view")
    c.facts["market_price"] = 60.0                        # the numbers move
    item = next(i for i in A.review(c, pack=PACK, today=TODAY) if i.challenge.key == "T1")
    assert item.state == A.EARLIER and item.open
    c.interpretation["point_estimate"] = 61.0             # within 5%: T1 no longer fires
    items = A.review(c, pack=PACK, today=TODAY)
    assert "T1" not in {i.challenge.key for i in items}
    assert A.past(c, items)[0]["state"] == "resolved by the change"


def test_answers_survive_save_and_load_and_challenges_reproduce():
    c = concluded("s6", market_price_date="2026-12-10")
    A.answer(c, by_key(c, "T14"), A.ANSWER, evidence="No holdings; no trading in the last 12 months.")
    c2 = load_case_bytes(save_case_bytes(c))
    assert c2.audit == c.audit
    assert [x.fingerprint for x in A.challenges(c2, pack=PACK, today=TODAY)] == \
           [x.fingerprint for x in A.challenges(c, pack=PACK, today=TODAY)]


# ---------------- what it holds back (J4, J5) ----------------
def test_report_stays_draft_and_call_is_blocked_until_material_answers():
    c = concluded("s6", market_price_date="2026-12-10")
    an = analyse(PACK, c)
    assert any("material challenge" in r and "Thesis audit" in r for r in build_report(PACK, c, an).draft_reasons)
    with pytest.raises(ValueError, match="Thesis audit"):
        K.record_call(PACK, c, an, CLAIMS, TRIGS)
    answer_all(c, an)
    assert not any("Thesis audit" in r for r in build_report(PACK, c, an).draft_reasons)
    assert K.record_call(PACK, c, an, CLAIMS, TRIGS)["number"] == 1


def test_minor_challenges_never_block():
    c = concluded("s1", market_price_date="2026-12-10")
    an = analyse(PACK, c)
    answer_all(c, an)
    items = A.review(c, an, pack=PACK)
    assert any(i.open and i.challenge.level == A.MINOR for i in items) and not A.open_material(items)
    assert not any("Thesis audit" in b for b in K.blockers(c, an, PACK))


def test_nothing_changes_a_number():
    c = concluded("s6", market_price_date="2026-12-10")
    before = (repr(c.inputs), repr(c.facts), repr(c.interpretation), repr(c.scenarios))
    A.review(c, pack=PACK)
    assert before == (repr(c.inputs), repr(c.facts), repr(c.interpretation), repr(c.scenarios))


# ---------------- the page ----------------
def test_audit_page_saves_an_answer():
    c = concluded("s6", market_price_date="2026-12-10")
    c.nav = {"module": "audit", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = c
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any(h.value == "Thesis audit" for h in at.header)
    assert any("report stays marked DRAFT" in w.value for w in at.warning)
    t14 = next(t for t in at.text_input if t.label == "Your disclosure")
    t14.set_value("No holdings; no trading in the last 12 months.")
    # s6 raises material challenges only, and T14 comes last among them, so its form's button is the last one
    [b for b in at.button if b.label == "Save answer"][-1].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert A.latest(at.session_state["case"], "T14") is not None


# ---------------- A9b: log, report, call, guide, Module 8 ----------------
from evf.report.builder import to_markdown  # noqa: E402
from evf.track import guide as GD  # noqa: E402
from evf.track import log as L  # noqa: E402


def test_log_shows_every_answer_open_material_and_minor_flags():
    c = concluded("s1", rationale="cheap", market_price_date="2026-12-10")
    entries = [e for e in L.decision_log(PACK, c) if e.area == "Thesis audit"]
    assert any(e.decision.startswith("OPEN: material") for e in entries)
    assert any(e.decision.startswith(L.FLAG) for e in entries)                  # T7, T11 spread: minor
    ch = by_key(c, "T8|ddm")
    A.answer(c, ch, A.CONCEDE, change="will replace D0 with the reported dividend")
    A.answer(c, ch, A.CONCEDE, change="replaced D0 with the reported dividend")
    rows = [e for e in L.decision_log(PACK, c) if e.area == "Thesis audit" and e.item.startswith("T8")]
    states = [e.decision for e in rows if e.at]
    assert states == ["conceded (superseded by a later answer)", "conceded (current)"]
    assert L.undated_count(L.decision_log(PACK, c)) == L.undated_count(L.decision_log(PACK, c, with_audit=False))


def test_report_appendix_lists_every_challenge_and_answer():
    c = concluded("s6", market_price_date="2026-12-10")
    A.answer(c, by_key(c, "T1"), A.REBUT, evidence="order book up 31% year on year per the Q2 investor "
             "presentation and two new plants start in 2027", source="Q2 FY27 investor presentation, slide 9")
    md = to_markdown(build_report(PACK, c, analyse(PACK, c)))
    assert "Appendix: Thesis audit" in md and A.load_rules().fingerprint[:16] in md
    assert "Rebutted. order book up 31%" in md and "Source: Q2 FY27 investor presentation, slide 9." in md
    assert "unanswered" in md and "T14 Disclosure" in md


def test_resolved_challenges_stay_in_the_report():
    c = concluded("s6", market_price_date="2026-12-10")
    A.answer(c, by_key(c, "T1"), A.CONCEDE, change="lowered the conclusion to the market's view")
    c.interpretation["point_estimate"] = 62.5
    md = to_markdown(build_report(PACK, c, analyse(PACK, c)))
    assert "Earlier challenge" in md and "resolved by the change" in md


def test_a_recorded_call_keeps_the_audit_in_its_fingerprint():
    c = concluded("s6", market_price_date="2026-12-10")
    an = analyse(PACK, c)
    answer_all(c, an)
    k = K.record_call(PACK, c, an, CLAIMS, TRIGS)
    au = k["audit"]
    assert au["rules_fingerprint"] == A.load_rules().fingerprint and au["limits"]["price_gap_pct"] == 5
    assert {x["key"] for x in au["challenges"]} >= {"T1", "T14"} and K.intact(k)
    next(x for x in au["challenges"] if x["key"] == "T14")["answer"]["evidence"] = "edited later"
    assert not K.intact(k)


def test_guide_step_and_module8_summary():
    c = concluded("s6", market_price_date="2026-12-10")
    step = next(s for s in GD.checklist(PACK, c, {}) if s.where == "audit")
    assert step.status == GD.OPEN and "material unanswered" in step.detail
    answer_all(c)
    assert next(s for s in GD.checklist(PACK, c, {}) if s.where == "audit").status == GD.DONE
    c2 = concluded("s6", market_price_date="2026-12-10")
    c2.nav = {"module": "m8", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = c2
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Thesis audit:" in w.value and "material unanswered" in w.value for w in at.warning)
    next(b for b in at.button if b.label == "Open the Thesis audit").click().run()
    assert at.session_state["case"].nav["module"] == "audit"
