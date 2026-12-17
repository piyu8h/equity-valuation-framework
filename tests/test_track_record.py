"""Stage A7b: recorded calls, fingerprints, reviews and the track record (docs/20 F4, F5). Offline."""
import json
from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.report.builder import build_report, to_markdown
from evf.session.state import load_case_bytes, new_case, save_case_bytes
from evf.track import call as K
from evf.track import log as L
from tests.test_live_data import ROOT

PACK = load_pack("reading17")
EX = load_examples("reading17")
CLAIMS = ["Operating margin stays above 20% in FY2027", "Dividend grows at least 5% a year"]
TRIGS = ["Two quarters of volume decline"]


def answer_all(c, an=None):
    """Answer every open material challenge in the Thesis audit (A9a): recording a call needs it (docs/23 J5)."""
    from evf.audit import auditor as A
    for i in A.open_material(A.review(c, an, pack=PACK)):
        if i.challenge.rule == "T14":
            A.answer(c, i.challenge, A.ANSWER, evidence="No holdings; no trading in the last 12 months.")
        else:
            A.answer(c, i.challenge, A.CONCEDE, change="noted for the test: the case is a practice case")


def concluded(sid="s1", value=None):
    c = build_case(PACK, EX[sid])
    an = analyse(PACK, c)
    v = value if value is not None else an.valued()[0].adjusted_value
    c.interpretation.update(approach="primary", approach_label="Rely on the primary method", point_estimate=v,
                            approach_rationale="the primary model fits a mature dividend payer")
    an = analyse(PACK, c)
    answer_all(c, an)
    return c, an


def recorded(**kw):
    c, an = concluded(**kw)
    return c, K.record_call(PACK, c, an, CLAIMS, TRIGS)


def review(c, call, ms="3m", price=None, claims=None, trigs=None, **kw):
    price = price if price is not None else call["price"]["value"] * 1.1
    return K.add_review(c, call, milestone=ms, price=price, price_date="2027-03-16", price_source="typed: NSE close",
                        dividends=kw.pop("dividends", 1.0), dividends_source="typed: annual report",
                        claims=claims or [{"status": "held", "evidence": "margin 21.4%, Q3 results"},
                                          {"status": "too_early", "evidence": ""}],
                        triggers=trigs or [{"status": "not_hit", "evidence": "", "view_changed": None}],
                        today=kw.pop("today", K.due_dates(call).get(ms, date.today())), **kw)


# ---------------- recording ----------------
def test_a_call_needs_a_concluded_value_and_rationale():
    c = build_case(PACK, EX["s1"])
    an = analyse(PACK, c)
    assert K.blockers(c, an)
    with pytest.raises(ValueError, match="concluded value"):
        K.record_call(PACK, c, an, CLAIMS, TRIGS)
    assert c.calls == []


def test_recorded_call_freezes_everything_and_survives_save_and_load():
    c, k = recorded()
    assert k["number"] == 1 and k["practice"] and len(k["fingerprint"]) == 64
    assert k["price"]["value"] == c.facts["market_price"] and k["conclusion"]["value"] is not None
    assert k["claims"] == CLAIMS and k["triggers"] == TRIGS and k["methods"] and k["inputs"] and k["log"]
    assert k["reviews"] == [] and K.intact(k)
    c2 = load_case_bytes(save_case_bytes(c))
    assert K.intact(c2.calls[0]) and c2.calls[0]["fingerprint"] == k["fingerprint"]


def test_any_edit_breaks_the_fingerprint():
    c, k = recorded()
    for path in (("conclusion", "value"), ("price", "value")):
        payload = json.loads(save_case_bytes(c))
        payload["case"]["calls"][0][path[0]][path[1]] *= 1.01
        assert not K.intact(load_case_bytes(json.dumps(payload).encode()).calls[0])
    payload = json.loads(save_case_bytes(c))
    payload["case"]["calls"][0]["claims"][0] = "something easier"
    assert not K.intact(load_case_bytes(json.dumps(payload).encode()).calls[0])


def test_later_changes_to_the_case_do_not_touch_a_recorded_call():
    c, k = recorded()
    fp = k["fingerprint"]
    c.interpretation["point_estimate"] = 1.0
    c.facts["market_price"] = 999.0
    assert K.intact(c.calls[0]) and c.calls[0]["fingerprint"] == fp and c.calls[0]["price"]["value"] != 999.0


def test_recording_again_adds_a_call_and_never_replaces():
    c, k1 = recorded()
    k2 = K.record_call(PACK, c, analyse(PACK, c), ["one claim"], [])
    assert [x["number"] for x in c.calls] == [1, 2] and c.calls[0] is k1 and k2["fingerprint"] != k1["fingerprint"]


def test_at_most_three_claims_and_triggers():
    c, an = concluded()
    with pytest.raises(ValueError, match="At most"):
        K.record_call(PACK, c, an, ["a", "b", "c", "d"], [])


def test_old_case_files_load_without_calls():
    payload = json.loads(save_case_bytes(new_case("reading17")))
    payload["case"].pop("calls")
    assert load_case_bytes(json.dumps(payload).encode()).calls == []


def test_real_case_is_not_practice():
    c, an = concluded()
    c.facts["company_name"] = "Real Co"
    assert not K.record_call(PACK, c, an, [], [])["practice"]


# ---------------- reviews ----------------
def test_review_dates_and_due_months():
    _, k = recorded()
    k["recorded_at"] = "2026-11-30T10:00:00+00:00"
    assert {m: d.isoformat() for m, d in K.due_dates(k).items()} == {"3m": "2027-02-28", "6m": "2027-05-30",
                                                                    "12m": "2027-11-30"}


def test_review_returns_gaps_and_its_own_fingerprint():
    c, k = recorded(value=None)
    p0, v = k["price"]["value"], k["conclusion"]["value"]
    r = review(c, k, price=p0 * 1.1, dividends=2.0)
    ret, g = K.returns(k, r), K.gaps(k, r["price"])
    assert ret["price"] == pytest.approx(0.1) and ret["total"] == pytest.approx((p0 * 1.1 + 2) / p0 - 1)
    assert g["at_call"] == pytest.approx(v / p0 - 1) and g["now"] == pytest.approx(v / (p0 * 1.1) - 1)
    assert g["moved"] == ("towards your value" if abs(g["now"]) < abs(g["at_call"]) else "away from your value")
    assert K.review_intact(k, r) and r["call_fingerprint"] == k["fingerprint"] and K.intact(k)
    assert r["early"] is False


def test_moved_towards_and_away():
    _, k = recorded(value=None)
    k = dict(k, conclusion=dict(k["conclusion"], value=120.0), price=dict(k["price"], value=100.0))
    assert K.gaps(k, 110.0)["moved"] == "towards your value"
    assert K.gaps(k, 90.0)["moved"] == "away from your value"
    assert K.gaps(k, 100.0)["moved"] == "no change"


def test_review_rules_evidence_and_never_twice():
    c, k = recorded()
    with pytest.raises(ValueError, match="needs its evidence"):
        review(c, k, claims=[{"status": "failed", "evidence": ""}, {"status": "too_early", "evidence": ""}])
    with pytest.raises(ValueError, match="view changed"):
        review(c, k, trigs=[{"status": "hit", "evidence": "volume -4% two quarters", "view_changed": None}])
    with pytest.raises(ValueError, match="Mark every claim"):
        review(c, k, claims=[{"status": "held", "evidence": "x"}])
    with pytest.raises(ValueError, match="price"):
        review(c, k, price=0.0)
    review(c, k)
    with pytest.raises(ValueError, match="already recorded"):
        review(c, k)
    review(c, k, ms="interim")
    review(c, k, ms="interim")
    assert [r["milestone"] for r in k["reviews"]] == ["3m", "interim", "interim"]


def test_early_review_is_marked():
    c, k = recorded()
    assert review(c, k, ms="12m", today=date.fromisoformat(k["recorded_at"][:10]))["early"] is True


def test_an_edited_review_is_detected():
    c, k = recorded()
    r = review(c, k)
    r["claims"][0]["status"] = "too_early"
    assert not K.review_intact(k, r) and K.intact(k)


# ---------------- summary ----------------
def test_summary_only_from_five_reviewed_real_calls():
    calls = []
    for i in range(5):
        c, k = recorded()
        c.facts["company_name"] = f"Real {i}"
        k = K.record_call(PACK, c, analyse(PACK, c), CLAIMS, TRIGS)
        review(c, k)
        calls.append(k)
        assert K.summary(calls)["ready"] is (i == 4)
    s = K.summary(calls)
    assert s["claims"] == {"held": 5, "failed": 0, "too_early": 5} and s["triggers_hit"] == 0
    _, practice = recorded()
    assert K.summary(calls + [practice])["reviewed_calls"] == 5


def test_calls_from_saved_files():
    c, _ = recorded()
    calls, bad = K.calls_from_files([save_case_bytes(c), b"not json"])
    assert len(calls) == 1 and bad == ["2"]


# ---------------- report, log and pages ----------------
def test_report_appendix_and_decision_log():
    c, k = recorded()
    review(c, k)
    md = to_markdown(build_report(PACK, c, analyse(PACK, c)))
    assert "Appendix: recorded calls and reviews" in md and k["fingerprint"] in md
    assert "unchanged since recording" in md and "3 months" in md
    assert md.index("recorded calls and reviews") < md.index("Appendix: decision log")
    e = L.decision_log(PACK, c)
    assert any(x.area == "Recorded call" for x in e) and any(x.area == "Call review" for x in e)
    assert "buy" not in md.split("Appendix: recorded calls")[1].lower().split("appendix: decision log")[0]


def _app(c, module):
    c.nav = {"module": module, "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = c
    at.run()
    assert not at.exception, [x.value for x in at.exception]
    return at


def test_module8_records_a_call_from_the_page():
    c, _ = concluded()
    at = _app(c, "m8")
    at.text_input(key=next(k for k in at.session_state if "call_claim" in str(k) and str(k).endswith("0"))).input(
        "Margin above 20%")
    next(cb for cb in at.checkbox if "never changed" in cb.label).check()
    next(b for b in at.button if b.label == "Record this call").click().run()
    assert not at.exception
    case = at.session_state["case"]
    assert len(case.calls) == 1 and case.calls[0]["claims"] == ["Margin above 20%"] and K.intact(case.calls[0])


def test_track_record_page_shows_calls_and_reviews():
    c, k = recorded()
    review(c, k)
    at = _app(c, "calls")
    assert any(t.value == "Track record" for t in at.title)
    assert any("Unchanged since recording" in s.value for s in at.success)
    assert any(k["fingerprint"] == x.value for x in at.code)


def test_a_refused_recording_keeps_the_typed_claims():
    c, _ = concluded()
    at = _app(c, "m8")
    key = next(k for k in at.session_state if "call_claim" in str(k) and str(k).endswith("0"))
    at.text_input(key=key).input("Margin above 20%")
    next(b for b in at.button if b.label == "Record this call").click().run()      # box not ticked
    assert at.session_state["case"].calls == [] and at.text_input(key=key).value == "Margin above 20%"
    assert any("Tick the box" in e.value for e in at.error)


def test_review_form_on_the_page_adds_a_review():
    c, k = recorded()
    at = _app(c, "calls")
    n = k["number"]
    key = lambda *a: next(x for x in at.session_state if str(x).endswith(f":rev:{n}:" + ":".join(map(str, a))))  # noqa
    at.number_input(key=key("px")).set_value(50.0)
    at.text_input(key=key("pxd")).input("2027-03-16")
    at.text_input(key=key("pxs")).input("typed: exchange close")
    at.radio(key=key("cl", 0)).set_value("too_early")
    at.radio(key=key("cl", 1)).set_value("too_early")
    at.radio(key=key("tr", 0)).set_value("not_hit")
    next(b for b in at.button if b.label.startswith("Add this review")).click().run()
    assert not at.exception
    rv = at.session_state["case"].calls[0]["reviews"]
    assert len(rv) == 1 and rv[0]["price"] == 50.0 and K.review_intact(at.session_state["case"].calls[0], rv[0])
