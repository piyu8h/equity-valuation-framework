"""Stage A7a: the WACC proposal and the decision log (docs/20). Offline, invented data.

The invented company (tests/test_live_data.py): price 120, 100m shares, revenue 1,000m growing 8% a year, pre-tax
income 20% and tax 5% of revenue, interest 1% of revenue, debt 40% of revenue.
"""
import pytest
from streamlit.testing.v1 import AppTest

from evf.config_loader import load_pack
from evf.data import importer as I
from evf.data import official as O
from evf.examples import build_case, load_examples
from evf.report.builder import build_report
from evf.analysis import analyse
from evf.session.state import load_case_bytes, new_case, save_case_bytes
from evf.track import log as L
from tests.test_live_data import ROOT, YEARS5, fetch, statements
from tests.test_live_import import SPECS, click, frozen_case, run_page, select

REV0, REV1 = 1000 * 1.08 ** 4, 1000 * 1.08 ** 3
PACK = load_pack("reading17")


def chosen(**kw):
    c, d = frozen_case(**kw)
    I.choose(c, "beta", "b5", "five years of weekly prices")
    return c, d


# ---------------- WACC proposal ----------------
def test_wacc_proposal_parts_from_the_frozen_data():
    c, d = chosen()
    p = I.wacc_proposal(c, d)
    assert p["ok"]
    E, D = 120 * 100, 0.4 * REV0
    rd = 0.01 * REV0 / ((0.4 * REV0 + 0.4 * REV1) / 2) * 100
    assert p["E"] == pytest.approx(E) and p["D"] == pytest.approx(D)
    assert p["rd"] == pytest.approx(rd) and p["tax"] == pytest.approx(25.0)
    re_ = I.chosen_r(c, d)[0]
    assert p["re"] == pytest.approx(re_)
    assert p["wacc"] == pytest.approx(E / (E + D) * re_ + D / (E + D) * rd * 0.75)
    assert "book value" in p["note"] and "market value" in p["note"]


def test_wacc_needs_a_beta_first_and_is_never_brought_in_without_a_choice():
    c, d = frozen_case()
    assert not I.wacc_proposal(c, d)["ok"] and "beta" in I.wacc_proposal(c, d)["why"]
    I.choose(c, "beta", "b5", "x")
    assert I.chosen_wacc(c, d) is None and "wacc" not in I.starting_values(c, d)[0]
    with pytest.raises(ValueError):
        I.choose(c, "wacc", "proposed", "  ")
    I.choose(c, "wacc", "own", "I use a target capital structure")
    assert "wacc" not in I.starting_values(c, d)[0]


def test_chosen_wacc_goes_into_fcff_only_and_growth_never():
    c, d = chosen()
    I.choose(c, "wacc", "proposed", "market weights are right for this company")
    select(c, "fcff", "ddm")
    v, _ = I.starting_values(c, d)
    assert v["wacc"][1] == I.CALC and v["wacc"][0] == pytest.approx(I.wacc_proposal(c, d)["wacc"])
    written = I.apply_starting_values(c, v, ["fcff", "ddm"], SPECS)
    assert ("fcff", c.inputs["fcff"]["mode"], "wacc") in written
    assert not {k for _, _, k in written} & {"g", "g1", "g2", "n", "roe"}
    assert all("at" in e for e in c.inputs["fcff"]["params"][c.inputs["fcff"]["mode"]].values())


def test_wacc_refused_for_a_bank_and_before_the_currency_decision():
    c, d = chosen(stmts=statements(YEARS5, bank=True))
    if any(k.id == "C10" for k in d.flags):
        assert "C10" in I.wacc_proposal(c, d)["why"]
    I.decide(c, "C10", "confirm", "a bank")
    assert not I.wacc_proposal(c, d)["ok"] and "bank" in I.wacc_proposal(c, d)["why"]
    c2, d2 = frozen_case(stmt_currency="USD")
    I.choose(c2, "beta", "b5", "x")
    assert "C1" in I.wacc_proposal(c2, d2)["why"]


def test_wacc_flags_a_cost_of_debt_out_of_range():
    c, d = chosen()
    raw = c.live_data["snapshot"]
    inc = raw["statements"]["income_stmt"]["Interest Expense"]
    for y in inc:
        inc[y] = inc[y] * 30                                   # 30% of revenue / 40% debt: far above 20%
    d = I.case_draft(c)
    p = I.wacc_proposal(c, d)
    assert p["ok"] and any("above 20%" in f for f in p["flags"])


# ---------------- decision log ----------------
def test_log_collects_every_kind_of_decision_with_dates():
    c, d = chosen(stmts=statements(YEARS5, one_off="2025-03-31"))
    I.decide(c, "C5", "mark", "asset sale")
    I.choose(c, "wacc", "proposed", "market weights")
    c.selection = {"fcff": {"selected": True, "role": "primary", "override_reason": "cash flows are the point",
                            "override_at": "2026-12-16T09:00:00+00:00"}}
    c.inputs = {"fcff": {"mode": "components", "params": {"components": {
        "g1": {"value": 9.0, "provenance": "User-provided", "note": "five-year revenue growth 8.0%",
               "at": "2026-12-16T09:05:00+00:00"},
        "g2": {"value": 4.0, "provenance": "Illustrative assumption", "note": None}}}}}
    c.adjustments = {"dlom": {"pct": 10.0, "rationale": "", "at": "2026-12-16T09:10:00+00:00"}}
    c.interpretation = {"approach": "primary", "approach_label": "Rely on the primary method", "point_estimate": 150.0,
                        "approach_rationale": "FCFF fits", "approach_at": "2026-12-16T09:20:00+00:00"}
    e = L.decision_log(PACK, c)
    areas = {x.area for x in e}
    assert {"Company data check C5", "Company data proposal", "Module 6 method choice", "Module 7 judgement",
            "Module 7 assumption", "Module 7 adjustment", "Module 8 conclusion"} <= areas
    g2 = next(x for x in e if "g_L" in x.item)
    assert g2.when == L.NO_DATE and g2.reason.startswith("no note")
    assert next(x for x in e if x.area == "Module 7 adjustment").reason.startswith("OPEN")
    assert next(x for x in e if "g1" in x.item).when == "2026-12-16 09:05 UTC"
    wacc = next(x for x in e if x.item == "WACC")
    assert wacc.decision == "Use the proposed WACC" and wacc.reason == "market weights" and wacc.at
    assert any(x.area.startswith("Unresolved assumption") for x in e)        # empty interview: critical facts open
    assert L.open_count(e) >= 2
    assert not any(x.area == "Company data check C5" and x.decision.startswith("OPEN") for x in e)


def test_undecided_flags_are_open_entries():
    c, d = chosen(stmts=statements(YEARS5, one_off="2025-03-31"))
    e = L.decision_log(PACK, c)
    c5 = next(x for x in e if x.area == "Company data check C5")
    assert c5.decision.startswith("OPEN") and c5.when == L.NO_DATE
    assert not any(x.area in ("Company data check C2", "Company data check C3") and x.decision.startswith("OPEN")
                   for x in e if I.decision(c, x.area[-2:]))


def test_stamped_keeps_the_time_until_the_decision_changes_and_never_backdates():
    old = {"pct": 5.0, "rationale": "thin trading", "at": "2026-12-01T10:00:00+00:00"}
    assert L.stamped(old, {"pct": 5.0, "rationale": "thin trading"}, ("pct", "rationale")) == old["at"]
    assert L.stamped(old, {"pct": 6.0, "rationale": "thin trading"}, ("pct", "rationale")) > old["at"]
    assert L.stamped({"pct": 5.0}, {"pct": 5.0}, ("pct",)) == ""          # undated stays undated


def test_practice_case_log_shows_illustrative_assumptions_undated():
    ex = load_examples("reading17")
    c = build_case(PACK, next(iter(ex.values())))
    e = L.decision_log(PACK, c)
    assert e and all(x.when == L.NO_DATE for x in e if x.area == "Module 7 assumption")


def test_log_survives_save_and_load_and_reaches_the_report():
    c, d = chosen()
    I.choose(c, "wacc", "proposed", "market weights")
    c2 = load_case_bytes(save_case_bytes(c))
    assert [x.row() for x in L.decision_log(PACK, c2)] == [x.row() for x in L.decision_log(PACK, c)]
    rep = build_report(PACK, c2, analyse(PACK, c2))
    log = next(s for s in rep.sections if s.title == "Appendix: decision log")
    rows = next(b for b in log.blocks if b.kind == "table").content["rows"]
    assert any(r[1] == "WACC" and r[4] == "market weights" for r in rows)
    live = next(s for s in rep.sections if s.title.startswith("Appendix: live company data"))
    assert any("WACC: Use the proposed WACC" in i for b in live.blocks if b.kind == "bullets" for i in b.content)


def test_a_case_without_decisions_has_no_log_appendix_entries_beyond_open_items():
    c = new_case("reading17")
    # open items, and the auditor's computed flags (A9b: an empty case has no currency, a minor challenge)
    assert all(x.decision.startswith(("OPEN", L.FLAG)) for x in L.decision_log(PACK, c))


# ---------------- pages ----------------
def test_company_page_shows_and_saves_the_wacc_choice():
    c, d = chosen()
    at = run_page(c)
    assert any("WACC" in m.value for m in at.markdown)
    assert any(df.value.iloc[-1]["Part"] == "= WACC" for df in at.dataframe if "Part" in df.value.columns)


def test_decision_log_page_opens():
    c, _ = chosen()
    I.choose(c, "wacc", "proposed", "market weights")
    c.nav = {"module": "log", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = c
    at.run()
    assert not at.exception, [x.value for x in at.exception]
    assert any(t.value == "Decision log" for t in at.title)
    assert any("market weights" in str(df.value.values) for df in at.dataframe)
