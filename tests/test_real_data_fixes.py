"""Fixes from the real-data audit (docs/16): finding 13 (growth limit per currency) and 11 (banks on page 11)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from evf.analysis import analyse
from evf.calcs import registry as R
from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.fundamentals.ratios import (NA, NM, analyse_history, build_settings, is_financial_institution, load_settings,
                                     sample_rows)
from evf.report.builder import build_report, to_markdown

ROOT = Path(__file__).resolve().parents[1]
PACK = load_pack("reading17")
EX = load_examples("reading17")
ST = load_settings()


def raw(**kw):
    return {k: {"value": v} for k, v in kw.items()}


def growth_warnings(res):
    return [w for w in res.warnings if "Long-term growth" in w]


# ---------------- finding 13: growth limit per currency ----------------
def test_limits_file_loads_with_sourced_dated_values():
    lim = R.growth_limits()
    assert lim["INR"][0] == pytest.approx(0.074) and "India 10-year" in lim["INR"][1] and "FRED" in lim["INR"][1]
    assert lim["USD"][0] == pytest.approx(0.049) and "2026-12-11" in lim["USD"][1]
    assert lim["*"][0] == pytest.approx(0.04)
    assert all(len(k) == 3 and k.isupper() for k in lim if k != "*")


def test_limit_lookup():
    assert R.growth_limit(None) is None and R.growth_limit("") is None
    assert R.growth_limit("inr") == R.growth_limits()["INR"]
    assert R.growth_limit("XYZ") == R.growth_limits()["*"]


@pytest.mark.parametrize("currency, warns, text", [
    ("INR", False, None),                         # 6% is below India's 7.4% bond yield: no warning (the audit case)
    ("USD", True, "4.9%: US 10-year Treasury yield"),
    ("EUR", True, "3.4%: Germany 10-year"),
    ("XYZ", True, "4.0%: Illustrative cap"),
    (None, True, "illustrative cap 4%"),          # no currency: unchanged behaviour
])
def test_gordon_growth_warning_depends_on_currency(currency, warns, text):
    res = R.run("ddm", "gordon", raw(d0=14.5, g=6, r=11), [], currency)
    assert res.ok
    w = growth_warnings(res)
    assert bool(w) is warns
    if text:
        assert text in w[0]


def test_value_never_changes_with_the_currency():
    vals = {c: R.run("fcff", "components", raw(ebit=100, tax_rate=25, dep=20, fcinv=30, wcinv=5, g1=0, n=0, g2=6,
                                               wacc=11, debt=50, shares=10), [], c).value_per_share
            for c in (None, "INR", "USD", "CHF")}
    assert len(set(vals.values())) == 1


@pytest.mark.parametrize("method, mode, params", [
    ("ddm", "two_stage", dict(d0=1, g1=10, n=3, g2=5, r=10)),
    ("fcfe", "direct", dict(fcfe0=10, g1=5, n=3, g2=5, r=10, shares=10)),
    ("fcff", "direct", dict(fcff0=10, g1=5, n=3, g2=5, wacc=10, debt=1, shares=10)),
    ("ri", "single", dict(b0=20, roe=12, r=10, g=5)),
])
def test_every_growth_model_uses_the_currency_limit(method, mode, params):
    assert growth_warnings(R.run(method, mode, raw(**params), [], "USD"))      # 5% > 4.9%
    assert not growth_warnings(R.run(method, mode, raw(**params), [], "INR"))  # 5% < 7.4%


def test_analysis_passes_the_case_currency():
    case = build_case(PACK, EX["s6"])                    # DDM two-stage, long-run growth 4%
    case.facts["currency"] = "USD"
    assert not growth_warnings(analyse(PACK, case).outcomes["ddm"].result)
    case.facts["currency"] = "EUR"                       # 4% > 3.4%
    assert growth_warnings(analyse(PACK, case).outcomes["ddm"].result)


@pytest.mark.parametrize("bad, msg", [({"default": {"limit": 25, "basis": "x"}}, "between 0 and 20"),
                                      ({"default": {"limit": 4}}, "basis is required"),
                                      ({"default": {"limit": 4, "basis": "x"}, "currencies": {"USD": {"limit": "4",
                                                                                                       "basis": "x"}}},
                                       "USD")])
def test_limits_file_is_checked(bad, msg):
    with pytest.raises(ValueError, match=msg):
        R.build_growth_limits(bad)


# ---------------- finding 11: banks on page 11 ----------------
SAMPLE = sample_rows()[0]


def test_industrial_ratios_are_not_meaningful_for_a_bank():
    fa = analyse_history(SAMPLE, financial_institution=True)
    for rid in ST.fi_not_meaningful:
        cells = fa.ratios[rid].cells
        assert all(c.status in (NM, NA) for c in cells) and fa.ratios[rid].trend is None, rid
    for rid in ("roe", "roa", "net_margin", "payout_ratio", "sustainable_growth", "equity_multiplier"):
        assert fa.ratios[rid].latest is not None, rid
    assert fa.warnings[0] == ST.fi_note


def test_other_companies_unchanged():
    a, b = analyse_history(SAMPLE), analyse_history(SAMPLE, financial_institution=False)
    assert [c.value for c in a.ratios["gross_margin"].cells] == [c.value for c in b.ratios["gross_margin"].cells]
    assert a.ratios["gross_margin"].latest is not None and ST.fi_note not in a.warnings


def test_bank_list_is_checked():
    import copy
    raw_ = copy.deepcopy(ST.raw)
    raw_["financial_institutions"]["not_meaningful"].append("no_such_ratio")
    with pytest.raises(ValueError, match="no_such_ratio"):
        build_settings(raw_)


def test_is_financial_institution():
    assert is_financial_institution({"asset_type": "financial_institution"})
    assert not is_financial_institution({"asset_type": "asset_light"}) and not is_financial_institution(None)


def bank_case():
    case = build_case(PACK, EX["s6"])
    case.facts["asset_type"] = "financial_institution"
    return case


def test_page_11_for_a_bank():
    case = bank_case()
    case.nav = {"module": "m11", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = case
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("financial institution (Module 4)" in i.value for i in at.info)


def test_report_appendix_for_a_bank():
    case = bank_case()
    md = to_markdown(build_report(PACK, case, analyse(PACK, case)))
    part = md.split("## 16.")[1].split("## 17.")[0]
    assert "This company is a financial institution" in part
    assert "| Gross margin | - | n/m |" in part
