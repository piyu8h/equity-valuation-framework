"""The data sources: Yahoo Finance (through yfinance) and FRED. No Streamlit here.

Every request names this app honestly (settings.user_agent). yfinance's default presents itself to Yahoo as a Chrome
browser; the app replaces that with a plain session carrying its own name. Yahoo then refuses its company-summary
endpoint, and the app accepts the refusal: it never retries in disguise (docs/17 P1, docs/18 section 7).
"""
from __future__ import annotations

import csv
import io
import math
import urllib.request
from datetime import datetime, timezone

YAHOO = "Yahoo Finance via yfinance (unofficial)"
YAHOO_LINK = "https://finance.yahoo.com/quote/{symbol}"
FRED = "FRED, Federal Reserve Bank of St. Louis"
FRED_LINK = "https://fred.stlouisfed.org/series/{series}"
TIMESERIES = ("https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{symbol}"
              "?type=annualOperatingRevenue,annualTotalRevenue&period1=1262304000&period2={now}")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clean(v):
    """A finite number as float, anything else as None (missing stays missing)."""
    if v is None or isinstance(v, bool):
        return None
    if hasattr(v, "item"):
        v = v.item()
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _frame(df) -> dict:
    """A yfinance statement as {row: {period_end ISO date: value}}."""
    if df is None or getattr(df, "empty", True):
        return {}
    return {str(r): {str(c.date()): clean(df.loc[r, c]) for c in df.columns} for r in df.index}


def memory_only_caches() -> bool:
    """Stop yfinance writing its small technical caches (ticker time zones, cookies, ISINs) to disk: the app keeps
    nothing on disk (protocol P3). Uses yfinance 1.8's no-op caches; returns False if that version changes them."""
    try:
        from yfinance import cache as c
        c._TzCacheManager._tz_cache = c._TzCacheDummy()
        c._CookieCacheManager._Cookie_cache = c._CookieCacheDummy()
        if hasattr(c, "_ISINCacheDummy"):
            c._ISINCacheManager._isin_cache = c._ISINCacheDummy()
        return True
    except AttributeError:
        return False


class YahooClient:
    """The real Yahoo client. Tests use a fake with the same five methods."""

    def __init__(self, user_agent: str, timeout: float):
        import requests
        import yfinance  # noqa: F401  (fail here, clearly, if the library is missing)
        memory_only_caches()
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent})
        self.timeout = timeout
        self._tickers = {}

    def _t(self, symbol):
        import yfinance as yf
        if symbol not in self._tickers:
            self._tickers[symbol] = yf.Ticker(symbol, session=self.session)
        return self._tickers[symbol]

    def chart(self, symbol: str, period: str, interval: str) -> tuple[dict, dict]:
        t = self._t(symbol)
        h = t.history(period=period, interval=interval, auto_adjust=True, raise_errors=True, timeout=self.timeout)
        if h is None or h.empty:
            raise LookupError(f"no prices returned for {symbol}")
        m = t.history_metadata or {}
        when = m.get("regularMarketTime")
        meta = {"name": m.get("longName") or m.get("shortName"), "currency": m.get("currency"),
                "exchange": m.get("fullExchangeName") or m.get("exchangeName"), "type": m.get("instrumentType"),
                "price": clean(m.get("regularMarketPrice")),
                "price_time": when.isoformat() if hasattr(when, "isoformat") else (
                    datetime.fromtimestamp(when, tz=timezone.utc).isoformat() if isinstance(when, (int, float)) else None)}
        return {str(i.date()): clean(v) for i, v in h["Close"].items()}, meta

    def statements(self, symbol: str) -> dict:
        t = self._t(symbol)
        return {"income_stmt": _frame(t.income_stmt), "balance_sheet": _frame(t.balance_sheet),
                "cashflow": _frame(t.cashflow)}

    def dividends(self, symbol: str) -> dict:
        return {str(i.date()): clean(v) for i, v in self._t(symbol).dividends.items()}

    def shares(self, symbol: str):
        return clean(self._t(symbol).fast_info.get("shares"))

    def statement_currency(self, symbol: str):
        url = TIMESERIES.format(symbol=symbol, now=int(datetime.now(timezone.utc).timestamp()))
        r = self.session.get(url, timeout=self.timeout)
        r.raise_for_status()
        for res in r.json()["timeseries"]["result"] or []:
            for key in ("annualOperatingRevenue", "annualTotalRevenue"):
                pts = [p for p in res.get(key) or [] if p]
                if pts:
                    return pts[-1].get("currencyCode")
        return None


def http_text(url: str, user_agent: str, timeout: float) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310  (fixed https URLs from settings)
        return r.read().decode("utf-8", "replace")


def fred_latest(series: str, get_text) -> tuple[str, float]:
    """Latest observation of a FRED series: (date, value in percent)."""
    rows = list(csv.reader(io.StringIO(get_text(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
                                                "&cosd=2024-01-01"))))
    obs = [(r[0], clean(r[1])) for r in rows[1:] if len(r) >= 2]
    obs = [(d, v) for d, v in obs if v is not None]
    if not obs:
        raise LookupError(f"FRED returned no values for {series}")
    return obs[-1]
