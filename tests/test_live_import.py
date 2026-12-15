"""Stage A2b: freeze live data into the case, record decisions, bring figures in (docs/18). Offline, invented data.

The invented company (tests/test_live_data.py): revenue 1,000m growing 8% a year, pre-tax income 20% and tax 5% of
revenue, 100m shares, capital expenditure 6% of revenue, debt 40%, cash 10%, shareholders' equity 120% of revenue.
"""
import json
import time

import pytest
from streamlit.testing.v1 import AppTest

from evf.calcs import registry as R
from evf.data import importer as I
from evf.data.draft import FLAG
from evf.fundamentals.ratios import analyse_history
from evf.report.builder import build_report
from evf.session.state import load_case_bytes, new_case, save_case_bytes
from tests.test_live_data import ROOT, YEARS5, check, fetch, statements

REV0 = 1000 * 1.08 ** 4            # latest year's revenue, millions
REV1 = 1000 * 1.08 ** 3
SPECS = lambda m, mode: R.CALCULATORS[m].specs(mode)  # noqa: E731


def frozen_case(**kw):
    c = new_case("reading17")
    I.freeze(c, fetch(**kw))
    return c, I.case_draft(c)


def select(c, *methods):
    c.selection = {m: {"selected": True, "role": "primary" if i == 0 else "supporting"} for i, m in enumerate(methods)}


# ---------------- freezing and saving ----------------
def test_freeze_stores_the_snapshot_and_a_saved_case_reproduces_it():
    c, d = frozen_case(stmts=statements(YEARS5, merger="2024-03-31"))
    assert not c.is_empty() and c.live_data["symbol"] == "INVENT.NS" and c.live_data["app_version"]
    c2 = load_case_bytes(save_case_bytes(c))
    d2 = I.case_draft(c2)
    assert [(k.id, k.status, k.finding) for k in d2.checks] == [(k.id, k.status, k.finding) for k in d.checks]
    assert d2.history_rows == d.history_rows and d2.beta == d.beta


def test_a_case_file_saved_before_a2b_still_loads():
    payload = json.loads(save_case_bytes(new_case("reading17")).decode("utf-8"))
    payload["case"].pop("live_data")
    c = load_case_bytes(json.dumps(payload).encode("utf-8"))
    assert c.live_data == {} and not I.frozen(c) and I.history_exclusions(c) == {} and I.stamp(c) is None


def test_freezing_again_clears_the_decisions():
    c, d = frozen_case(stmts=statements(YEARS5, one_off="2025-03-31"))
    I.decide(c, "C5", "mark", "asset sale")
    I.freeze(c, fetch())
    assert c.live_data["decisions"] == {}


# ---------------- decisions ----------------
def test_a_decision_needs_a_valid_choice_and_a_reason():
    c, _ = frozen_case()
    with pytest.raises(ValueError):
        I.decide(c, "C5", "mark", "  ")
    with pytest.raises(ValueError):
        I.decide(c, "C5", "delete the year", "why not")
    with pytest.raises(ValueError):
        I.choose(c, "beta", "b5", "")
    I.decide(c, "C5", "keep", "the gain is recurring")
    assert I.decision(c, "C5")["reason"] == "the gain is recurring"


def test_c2_and_c3_are_decided_by_the_proposals():
    c, d = frozen_case(beta_=0.05)
    assert check(d, "C2").status == FLAG and check(d, "C2") in I.open_flags(c, d)
    I.choose(c, "beta", "adj", "the raw beta is noise")
    assert check(d, "C2") not in I.open_flags(c, d)


def test_c10_confirmation_sets_the_asset_type():
    c, d = frozen_case(stmts=statements(YEARS5, bank=True))
    assert check(d, "C10").status == FLAG
    I.decide(c, "C10", "confirm", "a bank")
    assert c.facts["asset_type"] == "financial_institution"


# ---------------- what each group brings ----------------
def test_module1_facts():
    c, _ = frozen_case()
    f = I.facts_values(c)
    assert f["ticker"] == "INVENT.NS" and f["currency"] == "INR" and f["listed"] == "yes"
    assert f["market_price"] == 120.0 and f["market_price_date"] == "2026-12-15" and f["country"] == "India"
    assert "unofficial" in f["market_price_source"] and "industry" not in f and "valuation_date" not in f


def test_history_rows_are_tagged_live_and_unchanged():
    c, d = frozen_case()
    rows, units = I.history_values(c, d)
    assert units == "millions of INR" and all(r["Provenance"] == I.LIVE for r in rows)
    keep = lambda rs: [{k: v for k, v in r.items() if k not in ("Provenance", "Note")} for r in rs]  # noqa: E731
    assert keep(rows) == keep(d.history_rows)


def test_starting_values_from_the_latest_year():
    c, d = frozen_case()
    v, skipped = I.starting_values(c, d)
    assert skipped == []
    near = lambda key, x: v[key][0] == pytest.approx(x, rel=1e-6)  # noqa: E731
    assert near("shares", 100) and near("ni", 0.15 * REV0) and near("fcinv", 0.06 * REV0) and near("dep", 0.04 * REV0)
    assert near("tax_rate", 25) and near("debt", 0.4 * REV0) and near("cash", 0.1 * REV0)
    assert near("wcinv", 0.1 * (REV0 - REV1)) and near("net_borrowing", 0.4 * (REV0 - REV1))
    assert near("ebit", 0.22 * REV0) and "Operating income" in v["ebit"][2].capitalize()
    assert near("b0", 1.2 * REV0 / 100) and near("metric:P/E", 0.15 * REV0 / 100)
    assert v["ni"][1] == I.LIVE and v["tax_rate"][1] == I.CALC
    assert not set(v) & set(I.NEVER)
    assert "r" not in v and "d0" not in v          # proposals not chosen yet


def test_required_return_and_d0_follow_the_choices():
    c, d = frozen_case()
    I.choose(c, "beta", "adj", "Blume")
    I.choose(c, "d0", "ttm", "last 12 months")
    v, _ = I.starting_values(c, d)
    k = d.cost_of_equity
    assert v["r"][0] == pytest.approx(k["rf"] + d.beta["adjusted"] * k["erp"], abs=1e-4) == pytest.approx(k["r_adj"], abs=1e-4)
    assert v["d0"][0] == pytest.approx(d.d0["total"], abs=1e-4)
    I.choose(c, "beta", "b5", "raw")
    assert I.starting_values(c, d)[0]["r"][0] == pytest.approx(k["r_raw"], abs=1e-4)


def test_another_statement_currency_needs_the_c1_decision():
    c, d = frozen_case(currency="USD", stmt_currency="INR")
    assert check(d, "C1").status == FLAG
    v, skipped = I.starting_values(c, d)
    assert "ni" not in v and skipped and "C1" in skipped[0] and "shares" in v
    I.decide(c, "C1", "convert", "price is in USD")
    rate = c.live_data["snapshot"]["fx"]["rate"]
    v, skipped = I.starting_values(c, d)
    assert not skipped and v["ni"][0] == pytest.approx(0.15 * REV0 * rate, rel=1e-6)
    rows, units = I.history_values(c, d)
    rev = next(r for r in rows if r["Line item"] == "Revenue")
    assert units == "millions of USD" and "converted" in rev["Note"]
    assert rev["Y0 (latest)"] == pytest.approx(REV0 * rate, rel=1e-6)


def test_c7_normalise_uses_the_median_share():
    c, d = frozen_case(stmts=statements(YEARS5, capex_jump=True))
    assert check(d, "C7").status == FLAG
    assert I.starting_values(c, d)[0]["fcinv"][0] == pytest.approx(0.35 * REV0, rel=1e-6)
    I.decide(c, "C7", "normalise", "a one-time plant")
    v = I.starting_values(c, d)[0]["fcinv"]
    assert v[0] == pytest.approx(0.06 * REV0, rel=1e-6) and v[1] == I.CALC and "median" in v[2]


def test_values_go_only_into_selected_methods_and_never_judgements():
    c, d = frozen_case()
    select(c, "ddm", "fcff", "multiples")
    I.choose(c, "beta", "b5", "raw")
    I.choose(c, "d0", "ttm", "ttm")
    v, _ = I.starting_values(c, d)
    written = I.apply_starting_values(c, v, ["ddm", "fcff", "multiples"], SPECS)
    keys = {(m, k) for m, _, k in written}
    assert ("ddm", "d0") in keys and ("ddm", "r") in keys and ("multiples", "metric") in keys
    assert not {k for _, k in keys} & set(I.NEVER) and "ri" not in c.inputs
    p = c.inputs["ddm"]["params"][c.inputs["ddm"]["mode"]]
    assert p["d0"]["provenance"] == I.LIVE and "g" not in p


# ---------------- page 11: years left out ----------------
def test_one_off_year_is_left_out_of_page11_once_history_is_brought_in():
    c, d = frozen_case(stmts=statements(YEARS5, one_off="2025-03-31"))
    I.decide(c, "C5", "mark", "gain on a sale")
    assert I.history_exclusions(c) == {}                 # history not brought in yet
    c.historicals = I.history_values(c, d)[0]
    I.mark_imported(c, "history")
    ex = I.history_exclusions(c)
    assert list(ex) == [3] and "one-off" in ex[3]
    fa = analyse_history(c.historicals, excluded=ex)
    nm = fa.ratios["net_margin"].cells
    assert nm[3].status == "not_meaningful" and nm[4].has_value
    plain = analyse_history(c.historicals)
    assert plain.ratios["net_margin"].cells[3].has_value


def test_structural_break_starts_trends_after_it():
    c, d = frozen_case(stmts=statements(YEARS5, merger="2024-03-31"))
    I.decide(c, "C6", "mark", "acquisition")
    c.historicals = I.history_values(c, d)[0]
    I.mark_imported(c, "history")
    ex = I.history_exclusions(c)
    assert sorted(ex) == [0, 1] and all("break" in r for r in ex.values())
    g = analyse_history(c.historicals, excluded=ex).ratios["revenue_growth"].cells
    assert g[2].status == "not_meaningful" and g[3].has_value     # growth into the break year needs the year before


# ---------------- report ----------------
def test_report_appendix_has_the_stamp_and_the_decisions():
    from evf.analysis import analyse as analyse_case
    from evf.config_loader import load_pack
    pack = load_pack("reading17")
    c, d = frozen_case(stmts=statements(YEARS5, one_off="2025-03-31", merger="2024-03-31"))
    I.decide(c, "C5", "mark", "gain on a sale")
    rep = build_report(pack, c, analyse_case(pack, c))
    s = next(x for x in rep.sections if x.title.startswith("Appendix: live company data"))
    text = json.dumps([b.content for b in s.blocks])
    assert "INVENT.NS" in text and "gain on a sale" in text and "OPEN: no decision" in text
    assert "Flags without a decision" in text and "C6" in text
    assert not any(x.title.startswith("Appendix: live") for x in
                   build_report(pack, new_case("reading17"), analyse_case(pack, new_case("reading17"))).sections)


# ---------------- the page ----------------
def run_page(case, raw=None):
    case.nav = {"module": "data", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = case
    if raw:
        at.session_state["live_data"] = {raw["symbol"]: {"at": time.time(), "raw": raw}}
        at.session_state["live_data_current"] = raw["symbol"]
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_page_freeze_then_bring_in_each_group():
    c = new_case("reading17")
    select(c, "ddm")
    at = run_page(c, fetch())
    assert at.session_state["case"].live_data == {}
    click(at, "Freeze into my case")
    case = at.session_state["case"]
    assert I.frozen(case) and any(s.value.startswith("Step 2") for s in at.subheader)
    assert case.facts == {} and case.inputs == {}                       # freezing changes no module
    click(at, "Bring into Module 1")
    assert at.session_state["case"].facts["ticker"] == "INVENT.NS"
    click(at, "Bring into the history table")
    assert at.session_state["case"].historicals[0]["Provenance"] == I.LIVE
    assert at.session_state["case"].fundamentals["units"] == "millions"
    click(at, "Bring into Module 7")
    p = at.session_state["case"].inputs["ddm"]["params"]
    assert p and not any("g" in v for v in p.values())
    assert set(at.session_state["case"].live_data["imported"]) == {"facts", "history", "inputs"}


def test_page_shows_a_saved_case_without_fetching():
    c, _ = frozen_case()
    c2 = load_case_bytes(save_case_bytes(c))
    at = run_page(c2)                                        # no fetched data in memory, no network
    assert any("Invented Holdings Ltd" in h.value for h in at.header)
    assert any("no new request is made" in m.value for m in at.markdown)


def test_imported_history_and_decisions_open_on_every_page():
    """Page 11, Module 7, Module 1 and the report all open on a case that brought everything in (browser bug: page 11
    once failed on the units the import stored)."""
    c, d = frozen_case(stmts=statements(YEARS5, one_off="2025-03-31"))
    select(c, "ddm", "fcff")
    I.decide(c, "C5", "mark", "gain on a sale")
    I.choose(c, "beta", "adj", "Blume")
    I.choose(c, "d0", "ttm", "ttm")
    c.facts.update(I.facts_values(c))
    c.historicals = I.history_values(c, d)[0]
    c.fundamentals = {"units": I.HISTORY_UNITS}
    I.mark_imported(c, "history")
    I.apply_starting_values(c, I.starting_values(c, d)[0], ["ddm", "fcff"], SPECS)
    for module in ("m11", "m7", "m9", "m12"):
        c.nav = {"module": module, "step": {}}
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
        at.session_state["case"] = c
        at.run()
        assert not at.exception, (module, [e.value for e in at.exception])
        if module == "m11":
            assert any("left out of the ratios and trends" in i.value for i in at.info)
    old = new_case("reading17")
    old.fundamentals = {"units": "millions of INR"}         # a value page 11 does not list
    old.nav = {"module": "m11", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = old
    at.run()
    assert not at.exception
