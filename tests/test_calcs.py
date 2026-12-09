"""Calculator tests against hand-computed answers."""
import pytest

from evf.calcs import registry as R


def raw(**kw):
    return {k: {"value": v, "provenance": "User-provided"} for k, v in kw.items()}


def test_gordon_ddm():
    r = R.run("ddm", "gordon", raw(d0=2.0, g=4, r=9), [])
    assert r.ok and r.value_per_share == pytest.approx(41.6)


def test_two_stage_ddm():
    r = R.run("ddm", "two_stage", raw(d0=1.0, g1=10, n=3, g2=5, r=10), [])
    assert r.ok and r.value_per_share == pytest.approx(24.0, rel=1e-9)


def test_ddm_blocks_r_below_g():
    r = R.run("ddm", "gordon", raw(d0=2.0, g=9, r=8), [])
    assert not r.ok and r.errors


def test_missing_inputs_produce_no_number():
    r = R.run("ddm", "gordon", raw(d0=2.0, r=9), [])
    assert not r.ok and r.value_per_share is None and "g" in r.missing


def test_fcff_components():
    r = R.run("fcff", "components", raw(ebit=100, tax_rate=25, dep=20, fcinv=30, wcinv=5, g1=0, n=0, g2=3,
                                         wacc=8, debt=300, cash=36, shares=10), [])
    assert r.ok and r.value_per_share == pytest.approx(97.2)


def test_fcff_explicit_handles_negative_early_years():
    rows = [{"Year": 1, "FCFF": -50}, {"Year": 2, "FCFF": 10}, {"Year": 3, "FCFF": 60}]
    r = R.run("fcff", "explicit", raw(g2=3, wacc=9, debt=100, shares=10), rows)
    assert r.ok and r.value_per_share > 0


def test_fcfe_negative_base_is_rejected_not_fabricated():
    r = R.run("fcfe", "direct", raw(fcfe0=-10, g1=5, n=3, g2=3, r=10, shares=10), [])
    assert not r.ok and r.errors


def test_residual_income():
    r = R.run("ri", "single", raw(b0=20, roe=12, r=10, g=4), [])
    assert r.ok and r.value_per_share == pytest.approx(20 + 0.4 / 0.06)


def test_pe_multiple_median():
    rows = [{"Company": "A", "Multiple": 10}, {"Company": "B", "Multiple": 12}, {"Company": "C", "Multiple": 14}]
    r = R.run("multiples", "P/E", raw(metric=3), rows)
    assert r.ok and r.value_per_share == pytest.approx(36.0)


def test_liquidation_forced_vs_orderly_net_of_liabilities():
    rows = [{"Asset": "Plant", "Book value": 100, "Forced recovery %": 50, "Orderly recovery %": 80}]
    r = R.run("liquidation", "standard", raw(liabilities=40, liq_costs=5, shares=10), rows)
    assert r.ok
    assert r.extra["range"] == (pytest.approx(0.5), pytest.approx(3.5))
    assert r.value_per_share == pytest.approx(3.5)


def test_sotp():
    rows = [{"Segment": "Aero", "Metric": 100, "Multiple": 8, "Direct value": None},
            {"Segment": "Retail", "Metric": None, "Multiple": None, "Direct value": 400}]
    r = R.run("sotp", "standard", raw(corporate_costs=100, net_debt=300, shares=100), rows)
    assert r.ok and r.value_per_share == pytest.approx(8.0)


def test_asset_based():
    rows = [{"Asset": "Oil field", "Book value": 300, "Market value": 500}, {"Asset": "Cash", "Book value": 50, "Market value": 50}]
    r = R.run("asset_based", "standard", raw(liabilities=150, shares=20), rows)
    assert r.ok and r.value_per_share == pytest.approx(20.0)


def test_implied_growth_reads_the_market():
    g = R.solve_for("ddm", "gordon", raw(d0=2.0, g=0, r=9), [], "g", 41.6, -0.05, 0.085)
    assert g == pytest.approx(0.04, abs=1e-6)


def test_sensitivity_grid_centre_equals_base():
    s = R.sensitivity_2d("ddm", "gordon", raw(d0=2.0, g=4, r=9), [])
    assert s["grid"][2][2] == pytest.approx(41.6)


def test_tornado_ranks_inputs():
    t = R.tornado("ddm", "gordon", raw(d0=2.0, g=4, r=9), [])
    assert t[0]["input"].startswith("Required return")
