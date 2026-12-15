"""Stage A2a: live company data (docs/18). Offline: invented companies in Yahoo's shape, a fake Yahoo and a fake FRED.

No test touches the network. The companies and numbers are invented.
"""
import copy
import math
import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from evf.data import sources as S
from evf.data.draft import FLAG, NOT_CHECKED, PASS, beta, build_draft
from evf.data.fetch import clean_ticker, fetch_company
from evf.data.settings import build_settings, load_settings
from evf.session.state import new_case

ROOT = Path(__file__).resolve().parents[1]
ST = load_settings()
YEARS4 = ["2023-03-31", "2024-03-31", "2025-03-31", "2026-03-31"]
YEARS5 = ["2022-03-31"] + YEARS4


def _weeks(n=262, start=(2021, 12, 20)):
    from datetime import date, timedelta
    d0 = date(*start)
    return [str(d0 + timedelta(weeks=i)) for i in range(n)]


def prices(beta_=1.3, n=262):
    """Index with a deterministic wiggle; the stock moves beta_ times the index plus a small independent wiggle."""
    idx, stk, a, b = {}, {}, 100.0, 50.0
    for i, d in enumerate(_weeks(n)):
        rm = 0.02 * math.sin(i * 0.7) + 0.001
        a *= 1 + rm
        b *= 1 + beta_ * rm + 0.004 * math.cos(i * 1.3)
        idx[d], stk[d] = a, b
    return stk, idx


def statements(years, *, one_off=None, merger=None, capex_jump=False, bank=False, drop_gross=False):
    inc, bal, cf = {}, {}, {}
    for k, y in enumerate(years):
        rev = 1000e6 * 1.08 ** k
        if merger and y >= merger:
            rev *= 1.7
        pt, tax = 0.2 * rev, 0.05 * rev
        ni = pt - tax + (0.5 * rev if y == one_off else 0)
        put = lambda d, row, v: d.setdefault(row, {}).__setitem__(y, v)  # noqa: E731
        put(inc, "Operating Revenue", rev)
        put(inc, "Pretax Income", pt)
        put(inc, "Tax Provision", tax)
        put(inc, "Net Income Common Stockholders", ni)
        put(inc, "Reconciled Depreciation", 0.04 * rev)
        put(inc, "Interest Expense", 0.01 * rev)
        put(inc, "EBIT", 0.26 * rev)
        if not bank:
            put(inc, "Operating Income", 0.22 * rev)
            if not drop_gross:
                put(inc, "Gross Profit", 0.45 * rev)
            put(bal, "Current Assets", 0.5 * rev)
            put(bal, "Current Liabilities", 0.3 * rev)
            put(bal, "Accounts Receivable", 0.15 * rev)
            put(bal, "Inventory", 0.1 * rev)
            put(bal, "Accounts Payable", 0.12 * rev)
        assets = 3 * rev
        put(bal, "Total Assets", assets)
        put(bal, "Cash Cash Equivalents And Short Term Investments", 0.1 * rev)
        put(bal, "Total Debt", 0.4 * rev)
        put(bal, "Common Stock Equity", 1.2 * rev)
        put(bal, "Total Equity Gross Minority Interest", 1.2 * rev * (1.2 if bank else 1.0))
        put(bal, "Ordinary Shares Number", 100e6)
        put(cf, "Operating Cash Flow", 0.18 * rev)
        put(cf, "Capital Expenditure", -(0.35 if capex_jump and k == len(years) - 1 else 0.06) * rev)
        put(cf, "Cash Dividends Paid", -0.5 * (pt - tax))
        put(cf, "Repurchase Of Capital Stock", -0.02 * rev)
    return {"income_stmt": inc, "balance_sheet": bal, "cashflow": cf}


def dividends(years):
    """Two equal payments per fiscal year (August and February) adding up to the cash-flow statement's dividends per
    share (half of 15% of revenue, over 100m shares), plus the next year's August interim."""
    out = {}
    for k, y in enumerate(years + [str(int(years[-1][:4]) + 1) + years[-1][4:]]):
        yr, per = int(y[:4]), 0.5 * 0.5 * 0.15 * 1000e6 * 1.08 ** k / 100e6
        out[f"{yr - 1}-08-01"] = per
        if k < len(years):
            out[f"{yr}-02-01"] = per
    return out


class FakeYahoo:
    def __init__(self, symbol, *, currency="INR", stmt_currency="INR", stmts=None, divs=None, fail=(), beta_=1.3):
        self.symbol, self.currency, self.stmt_currency = symbol, currency, stmt_currency
        self.stmts = stmts if stmts is not None else statements(YEARS5)
        self.divs = divs if divs is not None else dividends(YEARS5)
        self.fail = set(fail)
        self.stock, self.index = prices(beta_)
        self.calls = []

    def _maybe_fail(self, what):
        self.calls.append(what)
        if what in self.fail:
            raise RuntimeError("401 Client Error: Unauthorized for url: https://query2.finance.yahoo.com/...")

    def chart(self, symbol, period, interval):
        self._maybe_fail(f"chart:{symbol}")
        if symbol == self.symbol:
            return dict(self.stock), {"name": "Invented Holdings Ltd", "currency": self.currency, "exchange": "NSE",
                                      "type": "EQUITY", "price": 120.0, "price_time": "2026-12-15T10:00:00+05:30"}
        if symbol.endswith("=X"):
            return {"2026-12-12": 91.5, "2026-12-15": 92.0}, {}
        return dict(self.index), {}

    def statements(self, symbol):
        self._maybe_fail("statements")
        return copy.deepcopy(self.stmts)

    def dividends(self, symbol):
        self._maybe_fail("dividends")
        return dict(self.divs)

    def shares(self, symbol):
        self._maybe_fail("shares")
        return 100e6

    def statement_currency(self, symbol):
        self._maybe_fail("currency")
        return self.stmt_currency


def fred_text(url):
    assert "fredgraph.csv" in url
    return "observation_date,X\n2026-09-01,7.20\n2026-10-01,7.38\n2026-11-01,.\n"


def fetch(symbol="INVENT.NS", **kw):
    return fetch_company(symbol, ST, yahoo=FakeYahoo(symbol, **kw), get_text=fred_text, sleep=lambda s: None)


def check(d, cid):
    return next(c for c in d.checks if c.id == cid)


# ---------------- settings ----------------
def test_settings_load_and_name_the_app_honestly():
    assert "EquityValuationFramework" in ST.user_agent and "Mozilla" not in ST.user_agent
    assert set(ST.lines) == set(__import__("evf.fundamentals.ratios", fromlist=["x"]).load_settings().lines)


@pytest.mark.parametrize("change, msg", [
    (lambda r: r.__setitem__("user_agent", "Mozilla/5.0 Chrome/131"), "no browser disguise"),
    (lambda r: r["lines"].__setitem__("Not a line", [{"row": "X"}]), "Not a line"),
    (lambda r: r["lines"].pop("Revenue"), "Revenue"),
    (lambda r: r["checks"].pop("one_off_gap"), "one_off_gap"),
    (lambda r: r["risk_premiums"].pop("as_of"), "as_of"),
])
def test_settings_are_checked(change, msg):
    raw = copy.deepcopy(ST.raw)
    change(raw)
    with pytest.raises(ValueError, match=msg):
        build_settings(raw)


def test_ticker_cleaning():
    assert clean_ticker(" itc.ns ") == "ITC.NS" and clean_ticker("MSFT") == "MSFT" and clean_ticker("^NSEI") == "^NSEI"
    assert clean_ticker("") is None and clean_ticker("ITC NS") is None and clean_ticker("x" * 21) is None


def test_real_client_is_honest_and_keeps_nothing_on_disk():
    yc = S.YahooClient(ST.user_agent, 5)                      # builds a session only: no request is made
    assert yc.session.headers["User-Agent"] == ST.user_agent
    from yfinance import cache as c
    assert isinstance(c._TzCacheManager._tz_cache, c._TzCacheDummy)
    assert isinstance(c._CookieCacheManager._Cookie_cache, c._CookieCacheDummy)


# ---------------- fetching (P1) ----------------
def test_fetch_gets_every_source():
    raw = fetch()
    assert {k: v["status"] for k, v in raw["sources"].items()} == {
        "Yahoo: prices and quote": "fetched", "Yahoo: statements": "fetched", "Yahoo: dividends": "fetched",
        "Yahoo: shares outstanding": "fetched", "Yahoo: statement currency": "fetched",
        "Yahoo: index Nifty 50": "fetched", "FRED: bond yield": "fetched"}
    assert raw["bond"]["value"] == 7.38 and raw["bond"]["date"] == "2026-10-01"     # the '.' row is skipped
    assert raw["country"] == "India" and raw["prices"]["index_symbol"] == "^NSEI" and raw["fx"] is None


def test_a_refused_source_is_shown_and_never_filled_in():
    raw = fetch(fail={"dividends"})
    s = raw["sources"]["Yahoo: dividends"]
    assert s["status"] == "failed" and "refused" in s["detail"]
    assert raw["dividends"] == {} and raw["sources"]["Yahoo: statements"]["status"] == "fetched"
    d = build_draft(raw)
    assert d.ok and check(d, "C3").status == NOT_CHECKED and "could not be fetched" in check(d, "C3").finding
    assert d.d0 is None                                        # not proposed as zero: nothing invented


def test_no_quote_means_no_draft():
    raw = fetch(fail={"chart:INVENT.NS"})
    assert raw["sources"]["Yahoo: prices and quote"]["status"] == "failed" and len(raw["sources"]) == 1
    assert not build_draft(raw).ok


def test_one_request_at_a_time_within_yahoo():
    y = FakeYahoo("INVENT.NS")
    pauses = []
    fetch_company("INVENT.NS", ST, yahoo=y, get_text=fred_text, sleep=pauses.append)
    assert y.calls == ["chart:INVENT.NS", "statements", "dividends", "shares", "currency", "chart:^NSEI"]
    assert pauses == [ST.pause] * 4


def test_exchange_rate_fetched_when_currencies_differ():
    raw = fetch(stmt_currency="USD")
    assert raw["fx"]["pair"] == "USD/INR" and raw["fx"]["rate"] == 92.0
    c1 = check(build_draft(raw), "C1")
    assert c1.status == FLAG and "USD" in c1.finding and "92.0000" in c1.finding


def test_us_company_uses_the_sp500_and_treasury():
    raw = fetch_company("INVENT", ST, yahoo=FakeYahoo("INVENT", currency="USD", stmt_currency="USD"),
                        get_text=fred_text, sleep=lambda s: None)
    assert raw["country"] == "United States" and raw["prices"]["index_symbol"] == "^GSPC"
    assert raw["bond"]["series"] == "DGS10"


def test_unknown_market_says_not_available():
    raw = fetch_company("INVENT.L", ST, yahoo=FakeYahoo("INVENT.L", currency="GBX", stmt_currency="GBP"),
                        get_text=fred_text, sleep=lambda s: None)
    assert raw["sources"]["Yahoo: market index"]["status"] == "not available"
    assert raw["sources"]["FRED: bond yield"]["status"] == "not available"
    d = build_draft(raw)
    assert d.beta is None and d.cost_of_equity is None and check(d, "C2").status == NOT_CHECKED


# ---------------- the draft ----------------
def test_beta_regression_recovers_a_known_beta():
    stk, idx = prices(1.3)
    b = beta(stk, idx, 260)
    assert b["n"] == 260 and abs(b["beta"] - 1.3) < 0.05 and b["se"] < 0.05 and b["r2"] > 0.9
    assert beta(dict(list(stk.items())[:20]), idx, 260) is None


def test_clean_company_passes_and_history_is_mapped():
    d = build_draft(fetch())
    assert d.ok and [c.id for c in d.checks] == [f"C{i}" for i in range(1, 11)]
    assert {c.id for c in d.flags} == {"C9"}                    # risk premium dated Jan 2026, price Dec 2026
    rows = {r["Line item"]: r for r in d.history_rows}
    assert rows["Revenue"]["Y-4"] == pytest.approx(1000.0) and rows["Capital expenditure"]["Y0 (latest)"] > 0
    assert rows["EBIT"]["Y0 (latest)"] == pytest.approx(0.22 * 1000 * 1.08 ** 4)          # operating income
    assert all(r["Provenance"] == "External source" and "Yahoo (unofficial)" in r["Note"] for r in d.history_rows)
    assert d.units == "millions of INR" and any("Yahoo's 'EBIT'" in n for n in d.notes)


def test_proposals_show_their_evidence():
    d = build_draft(fetch())
    assert abs(d.beta["beta"] - 1.3) < 0.05 and d.beta["adjusted"] == pytest.approx(0.67 * d.beta["beta"] + 0.33)
    k = d.cost_of_equity
    assert k["rf"] == pytest.approx(7.38 - 1.87) and k["erp"] == 7.08
    assert k["r_raw"] == pytest.approx(k["rf"] + d.beta["beta"] * 7.08)
    assert d.d0["total"] == pytest.approx(sum(v for _, v in d.d0["payments"])) and len(d.d0["payments"]) == 2
    assert [g["Measure"].split(":")[0] for g in d.growth[:3]] == ["Revenue", "Net income", "Dividends paid"]
    assert d.growth[0]["Value"] == "8.0%" and "not a long-run growth rate" in d.growth[3]["Evidence"]
    assert d.payout["buybacks_reported"] and d.payout["total"] > d.payout["dividends"]


def test_four_years_leave_a_column_empty_and_flag_it():
    d = build_draft(fetch(stmts=statements(YEARS4), divs=dividends(YEARS4)))
    assert all(r["Y-4"] is None for r in d.history_rows)
    assert check(d, "C8").status == FLAG and "4 fiscal years" in check(d, "C8").finding


def test_troubled_company_raises_the_audits_flags():
    raw = fetch(stmts=statements(YEARS5, one_off="2025-03-31", merger="2024-03-31", capex_jump=True))
    d = build_draft(raw)
    assert check(d, "C5").status == FLAG and "2025-03-31" in check(d, "C5").finding
    assert check(d, "C6").status == FLAG and "+84%" in check(d, "C6").finding
    assert check(d, "C7").status == FLAG and "capex" in check(d, "C7").finding
    assert check(d, "C10").status == PASS


def test_bank_shape_and_minority_interests():
    d = build_draft(fetch(stmts=statements(YEARS5, bank=True)))
    assert check(d, "C10").status == FLAG and "bank or insurer" in check(d, "C10").finding
    assert check(d, "C4").status == FLAG and "+20.0%" in check(d, "C4").finding
    assert check(d, "C8").status == FLAG and "EBIT" in check(d, "C8").finding
    assert check(d, "C7").status in (PASS, NOT_CHECKED)


def test_missing_gross_profit_alone_is_not_a_bank():
    assert check(build_draft(fetch(stmts=statements(YEARS5, drop_gross=True))), "C10").status == PASS


def test_dividend_check_compares_payments_with_cash_flow():
    divs = {k: v * 1.5 for k, v in dividends(YEARS5).items()}
    c3 = check(build_draft(fetch(divs=divs)), "C3")
    assert c3.status == FLAG and "+50%" in c3.finding


def test_beta_floor_flag():
    d = build_draft(fetch(beta_=0.05))
    assert check(d, "C2").status == FLAG and "below 0.2" in check(d, "C2").finding


# ---------------- the page (read-only) ----------------
def run_page(symbol, raw, at=None):
    case = new_case("reading17")
    case.nav = {"module": "data", "step": {}}
    at_ = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at_.session_state["case"] = case
    at_.session_state["live_data"] = {symbol: {"at": at or time.time(), "raw": raw}}
    at_.session_state["live_data_current"] = symbol
    at_.run()
    return at_, case


def test_page_shows_the_draft_without_touching_the_case():
    raw = fetch(stmts=statements(YEARS5, merger="2024-03-31"))
    at, case = run_page("INVENT.NS", raw)
    assert not at.exception, [e.value for e in at.exception]
    text = " ".join(m.value for m in at.markdown)
    assert "Invented Holdings Ltd (INVENT.NS)" in [h.value for h in at.header][0]
    assert "Structural break" in text and any("need your decision" in s.value for s in at.subheader)
    after = at.session_state["case"]
    assert after.facts == {} and after.historicals == case.historicals and after.inputs == case.inputs


def test_page_refused_fetch_points_to_the_computer():
    at, _ = run_page("NOPE.NS", fetch(symbol="NOPE.NS", fail={"chart:NOPE.NS"}))     # a 401 refusal
    assert not at.exception and any("Yahoo refused" in e.value for e in at.error)
    assert any("Use the app on your computer" in i.value for i in at.info)


def test_page_other_failure_suggests_the_ticker():
    raw = fetch(symbol="NOPE.NS")
    raw["meta"] = {}
    raw["sources"] = {"Yahoo: prices and quote": {"status": "failed", "detail": "LookupError: no prices returned",
                                                  "link": "", "at": ""}}
    at, _ = run_page("NOPE.NS", raw)
    assert not at.exception and any("Check the ticker" in e.value for e in at.error)


def test_new_analysis_erases_fetched_data():
    from evf.session.state import reset_session
    store = {"case": new_case("reading17"), "live_data": {"X": {}}, "live_data_current": "X"}
    reset_session(store)
    assert "live_data" not in store and "live_data_current" not in store


def test_sidebar_opens_the_page():
    case = new_case("reading17")
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["case"] = case
    at.run()
    btn = next(b for b in at.button if b.label == "Open Company data")
    btn.click().run()
    assert not at.exception and any(t.value == "Company data (live)" for t in at.title)
