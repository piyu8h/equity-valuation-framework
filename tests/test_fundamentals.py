"""Fundamental analysis (stage FA2): ratio engine, settings, shared history table. Design: docs/11.
Expected values are worked by hand from config/fundamentals/sample_history.yaml (fictional)."""
from pathlib import Path

import pytest
import yaml
from streamlit.testing.v1 import AppTest

from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.fundamentals.ratios import (CALC, CLOSING, CONFIG_PATH, MISSING, NA, NM, OK, analyse_history, blank_rows,
                                     build_settings, load_settings, module7_summary, sample_rows, with_all_lines)

ROOT = Path(__file__).resolve().parents[1]
ST = load_settings()
Y = list(ST.years)
SAMPLE, META = sample_rows()
FA = analyse_history(SAMPLE)
Y0 = 4


def rows_from(lines: dict) -> list[dict]:
    """{line: [5 values]} -> table rows."""
    return [{"Line item": k, **dict(zip(Y, v))} for k, v in lines.items()]


def sample_dict() -> dict:
    return {r["Line item"]: [r[y] for y in Y] for r in SAMPLE}


def val(fa, rid, i=Y0):
    return fa.ratios[rid].cells[i].value


# ---------------- settings ----------------
def test_settings_cover_every_calculation_and_the_original_lines():
    assert len(ST.ratios) == len(CALC) == 32
    assert ST.lines[:1] == ("Revenue",) and len(ST.lines) == 21 and len(ST.new_lines) == 10
    original = ["Revenue", "EBIT", "Net income", "Depreciation & amortisation", "Capital expenditure",
                "Operating cash flow", "Dividends paid", "Total debt", "Cash", "Book value of equity",
                "Shares outstanding"]
    assert set(original) <= set(ST.lines) and not (set(original) & ST.new_lines)
    assert Y == ["Y-4", "Y-3", "Y-2", "Y-1", "Y0 (latest)"]


@pytest.mark.parametrize("change, message", [
    (lambda r: r["ratios"].append({"id": "magic", "family": "growth", "unit": "pct"}), "no calculation exists for: magic"),
    (lambda r: r.__setitem__("ratios", r["ratios"][1:]), "not listed in the file: revenue_growth"),
    (lambda r: r["ratios"][0].__setitem__("unit", "percent"), "unit must be one of"),
    (lambda r: r["ratios"][0].__setitem__("family", "nope"), "unknown family"),
    (lambda r: r.__setitem__("lines", r["lines"][1:]), "lines missing: Revenue"),
    (lambda r: r.pop("trend"), "missing section 'trend'"),
])
def test_settings_problems_are_named(change, message):
    raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    change(raw)
    with pytest.raises(ValueError, match=message):
        build_settings(raw)


# ---------------- the worked example (design section 5), year Y0 ----------------
def test_worked_example_y0():
    approx = lambda x: pytest.approx(x, rel=1e-12)  # noqa: E731
    assert val(FA, "revenue_cagr") == approx((4810 / 3600) ** 0.25 - 1)           # 7.5%
    assert val(FA, "net_margin") == approx(559 / 4810)                             # 11.6%
    assert val(FA, "asset_turnover") == approx(4810 / 5350)                        # 0.90
    assert val(FA, "equity_multiplier") == approx(5350 / 2625)                     # 2.04
    assert val(FA, "roe") == approx(559 / 2625)                                    # 21.3%
    assert val(FA, "tax_burden") == approx(559 / 726)                              # 0.770
    assert val(FA, "interest_burden") == approx(726 / 790)                         # 0.919
    assert val(FA, "ebit_margin") == approx(790 / 4810)                            # 16.4%
    assert val(FA, "ocf_to_net_income") == approx(610 / 559)                       # 1.09
    assert val(FA, "fcf_to_net_income") == approx(310 / 559)                       # 0.55
    assert val(FA, "payout_ratio") == approx(210 / 559)                            # 37.6%
    assert val(FA, "sustainable_growth") == approx((1 - 210 / 559) * 559 / 2625)   # 13.3%
    assert round(val(FA, "roe"), 3) == 0.213 and round(val(FA, "sustainable_growth"), 3) == 0.133


def test_every_other_ratio_y0_by_hand():
    approx = lambda x: pytest.approx(x, rel=1e-12)  # noqa: E731
    cogs = 4810 - 1660
    expected = {
        "revenue_growth": 4810 / 4440 - 1, "eps_growth": 5.59 / 4.85 - 1, "dps_growth": 2.10 / 1.90 - 1,
        "gross_margin": 1660 / 4810, "ebitda_margin": 1000 / 4810, "effective_tax_rate": 167 / 726,
        "roa": 559 / 5350, "dso": 720 / 4810 * 365, "dio": 635 / cogs * 365, "dpo": 440 / cogs * 365,
        "cash_conversion_cycle": 720 / 4810 * 365 + 635 / cogs * 365 - 440 / cogs * 365,
        "current_ratio": 1900 / 1150, "quick_ratio": (420 + 740) / 1150, "debt_to_equity": 1300 / 2750,
        "net_debt_to_ebitda": (1300 - 420) / 1000, "interest_coverage": 790 / 64, "free_cash_flow": 310,
        "capex_to_da": 300 / 210, "accrual_ratio": (559 - 610) / 5350, "retention_ratio": 1 - 210 / 559,
    }
    for rid, x in expected.items():
        assert val(FA, rid) == approx(x), rid
        assert FA.ratios[rid].cells[Y0].status == OK, rid


def test_dupont_identity_holds_every_year():
    rows = FA.dupont()
    assert [r["year"] for r in rows] == Y
    for r in rows:
        assert r["three_step"] == pytest.approx(r["roe"], rel=1e-12)
        assert r["five_step"] == pytest.approx(r["roe"], rel=1e-12)
    assert rows[0]["closing_only"] and not any(r["closing_only"] for r in rows[1:])


def test_first_year_uses_closing_balances_and_says_so():
    c = FA.ratios["roe"].cells[0]
    assert c.status == CLOSING and c.value == pytest.approx(335 / 1950) and "closing balance" in c.note
    assert FA.ratios["gross_margin"].cells[0].status == OK          # no balance involved
    assert FA.ratios["revenue_growth"].cells[0].status == NA


def test_trends_on_the_sample():
    t = {k: r.trend for k, r in FA.ratios.items()}
    assert t["effective_tax_rate"] == "stable" and t["tax_burden"] == "stable"
    assert t["roe"] == "rising" and t["debt_to_equity"] == "falling" and t["ocf_to_net_income"] == "stable"
    assert t["revenue_cagr"] is None


# ---------------- missing and unusual data ----------------
def test_missing_line_names_what_is_needed_and_touches_nothing_else():
    d = sample_dict()
    del d["Gross profit"]
    fa = analyse_history(rows_from(d))
    for rid in ("gross_margin", "dio", "dpo", "cash_conversion_cycle"):
        assert fa.ratios[rid].cells[Y0].status == MISSING and "Gross profit" in fa.ratios[rid].needs, rid
        assert fa.ratios[rid].trend is None
    assert val(fa, "roe") == val(FA, "roe") and val(fa, "dso") == val(FA, "dso")


def test_nothing_is_invented_for_an_empty_table():
    fa = analyse_history(blank_rows())
    assert not fa.has_data and not fa.warnings and fa.dupont() == []
    assert all(not c.has_value for r in fa.ratios.values() for c in r.cells)


def test_negative_equity_is_not_meaningful():
    d = sample_dict()
    d["Book value of equity"] = [1950, 2100, 2300, -100, -50]
    fa = analyse_history(rows_from(d))
    for rid in ("roe", "equity_multiplier", "debt_to_equity", "sustainable_growth"):
        c = fa.ratios[rid].cells[Y0]
        assert c.status == NM and "equity" in c.note, rid
    assert not any("Book value of equity" in w for w in fa.warnings)     # negative equity is allowed, no warning


def test_loss_year():
    d = sample_dict()
    d["Net income"] = [335, 368, 434, -40, 559]
    fa = analyse_history(rows_from(d))
    for rid in ("payout_ratio", "ocf_to_net_income", "fcf_to_net_income", "retention_ratio"):
        assert fa.ratios[rid].cells[3].status == NM and "loss" in fa.ratios[rid].cells[3].note, rid
    assert fa.ratios["eps_growth"].cells[Y0].status == NM                  # growth from a negative base
    assert fa.ratios["roe"].cells[3].value == pytest.approx(-40 / 2400)     # ROE itself is meaningful


def test_zero_interest_and_zero_revenue():
    d = sample_dict()
    d["Interest expense"] = [85, 82, 76, 70, 0]
    d["Revenue"] = [3600, 3820, 4150, 0, 4810]
    fa = analyse_history(rows_from(d))
    assert fa.ratios["interest_coverage"].cells[Y0].note == "no interest expense"
    assert fa.ratios["net_margin"].cells[3].status == NM
    assert fa.ratios["revenue_growth"].cells[Y0].status == NM                # from a zero base


def test_one_year_only():
    fa = analyse_history(rows_from({k: [None, None, None, None, v[Y0]] for k, v in sample_dict().items()}))
    assert fa.ratios["revenue_growth"].cells[Y0].status == MISSING
    assert fa.ratios["revenue_cagr"].cells[Y0].status == MISSING
    assert fa.ratios["roe"].cells[Y0].status == CLOSING and fa.ratios["roe"].trend is None
    assert val(fa, "roe") == pytest.approx(559 / 2750)


def test_blank_middle_year_uses_year_span_and_closing_balance():
    d = sample_dict()
    d["Revenue"][2] = None
    d["Book value of equity"][2] = None
    fa = analyse_history(rows_from(d))
    assert val(fa, "revenue_cagr") == pytest.approx((4810 / 3600) ** 0.25 - 1)        # still 4 years
    assert fa.ratios["roe"].cells[3].status == CLOSING                                # Y-1 has no opening balance
    assert fa.ratios["revenue_growth"].cells[3].status == MISSING


def test_text_and_nan_count_as_blank():
    d = sample_dict()
    rows = rows_from(d)
    rows[0]["Y0 (latest)"] = "n/a"
    rows[1]["Y0 (latest)"] = float("nan")
    fa = analyse_history(rows)
    assert fa.ratios["gross_margin"].cells[Y0].status == MISSING


def test_sign_and_name_warnings():
    d = sample_dict()
    d["Capital expenditure"] = [230, 250, 270, 290, -300]
    d["Net income"] = [335, 368, 434, -40, 559]
    d["Shares outstanding"] = [100, 100, 100, 100, 0]
    rows = rows_from(d) + [{"Line item": "Goodwill", "Y0 (latest)": 50}, {"Line item": "revenue ", "Y0 (latest)": 1}]
    fa = analyse_history(rows)
    text = " ".join(fa.warnings)
    assert "Capital expenditure, Y0 (latest)" in text and "positive numbers" in text
    assert "Net income" not in text                                      # losses are normal
    assert "Shares outstanding must be above zero" in text
    assert "'Goodwill' is not one of the table's lines" in text
    assert "'Revenue' appears more than once" in text
    assert val(fa, "free_cash_flow") == 610 + 300                          # used as entered, never corrected


@pytest.mark.parametrize("first, last, unit, expected", [
    (0.160, 0.169, "pct", "stable"), (0.160, 0.171, "pct", "rising"), (0.160, 0.149, "pct", "falling"),
    (1.60, 1.67, "times", "stable"), (1.60, 1.69, "times", "rising"), (60.0, 56.0, "days", "falling"),
])
def test_trend_thresholds(first, last, unit, expected):
    from evf.fundamentals.ratios import Cell, trend_of
    assert trend_of([Cell(first), Cell(None, MISSING), Cell(last)], unit, ST) == expected


# ---------------- the shared table and Module 7 ----------------
OLD_ITEMS = ["Revenue", "EBIT", "Net income", "Depreciation & amortisation", "Capital expenditure",
             "Operating cash flow", "Dividends paid", "Total debt", "Cash", "Book value of equity", "Shares outstanding"]


def _old_historical_ratios(rows):
    """Module 7's ratio function as it was before stage FA (kept here as the reference)."""
    def series(name):
        for r in rows:
            if (r.get("Line item") or "").lower() == name.lower():
                return [r.get(y) for y in Y]
        return []
    out = []
    rev = series("Revenue")
    vals = [v for v in rev if isinstance(v, (int, float))]
    if len(vals) >= 2 and vals[0] > 0 and vals[-1] > 0:
        out.append(("Revenue growth (CAGR)", f"{(vals[-1] / vals[0]) ** (1 / (len(vals) - 1)) - 1:.1%}",
                    "Average annual growth over the years entered"))
    ebit = series("EBIT")
    if rev and ebit and isinstance(rev[-1], (int, float)) and isinstance(ebit[-1], (int, float)) and rev[-1]:
        out.append(("EBIT margin (latest)", f"{ebit[-1] / rev[-1]:.1%}", "Operating profit per unit of revenue"))
    ni, cfo = series("Net income"), series("Operating cash flow")
    pairs = [(a, b) for a, b in zip(ni, cfo) if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a]
    if pairs:
        out.append(("Operating cash flow / net income", f"{sum(b for _, b in pairs) / sum(a for a, _ in pairs):.2f}",
                    "Below 1 for several years can signal accrual-driven earnings (Module 5, check C1)"))
    return out


def test_module7_summary_matches_the_old_three_ratios_on_old_data():
    old_rows = [r for r in SAMPLE if r["Line item"] in OLD_ITEMS]
    assert len(old_rows) == 11
    assert module7_summary(old_rows) == _old_historical_ratios(old_rows)
    partial = rows_from({"Revenue": [None, 100, 110, 121, None], "EBIT": [None, 10, 11, 12, 13]})
    assert module7_summary(partial) == _old_historical_ratios(partial)


def test_old_eleven_line_case_gains_the_new_lines_without_changes():
    old_rows = [dict(r) for r in SAMPLE if r["Line item"] in OLD_ITEMS]
    full = with_all_lines(old_rows)
    assert full[:11] == old_rows and len(full) == 21
    assert {r["Line item"] for r in full[11:]} == set(ST.new_lines)
    assert with_all_lines(full) == full


def test_sample_is_labelled_fictional():
    assert "FICTIONAL" in META["title"]
    assert all(r["Provenance"] == "Illustrative assumption" for r in SAMPLE)


def test_fundamentals_package_never_imports_streamlit():
    for f in (ROOT / "evf" / "fundamentals").glob("*.py"):
        assert "streamlit" not in f.read_text(encoding="utf-8"), f.name


@pytest.mark.parametrize("rows", ["sample", "old"])
def test_module7_screen_with_the_shared_table(rows):
    pack, ex = load_pack("reading17"), load_examples("reading17")
    case = build_case(pack, ex[sorted(ex)[0]])
    case.historicals = [dict(r) for r in SAMPLE if rows == "sample" or r["Line item"] in OLD_ITEMS]
    case.nav = {"module": "m7", "step": {}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)
    at.session_state["case"] = case
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    lines = [r["Line item"] for r in at.session_state["case"].historicals]
    assert len(lines) == 21 and lines[0] == "Revenue"
