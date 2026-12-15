"""Real-data audit, step 1: fetch and FREEZE the data (docs/16_real_data_audit.md).

Fetches four real companies from Yahoo Finance (yfinance, unofficial), the 10-year government bond yields from FRED,
and Damodaran's country equity risk premiums, and writes everything, with fetch times and links, to one JSON file.
Step 2 (tools/real_data_audit.py) reads only that file, so the audit gives the same answer every time it is rerun.

Run:  python tools/real_data_fetch.py            (writes audit/real_data_snapshot.json)
Not part of the app; nothing here is imported by it.

Note (16 Dec 2026): this one-off tool used yfinance's default setting, which presents itself to Yahoo as a Chrome
browser. The app does not (docs/18 section 11): it names itself and accepts Yahoo's refusals. Do not rerun this as is.
"""
from __future__ import annotations

import io
import json
import math
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "audit" / "real_data_snapshot.json"
UA = {"User-Agent": "Mozilla/5.0 (educational valuation audit)"}
COMPANIES = {"ITC.NS": "^NSEI", "INFY.NS": "^NSEI", "HDFCBANK.NS": "^NSEI", "MSFT": "^GSPC"}
INFO_KEYS = ["longName", "currency", "financialCurrency", "exchange", "country", "sector", "industry",
             "currentPrice", "previousClose", "regularMarketTime", "sharesOutstanding", "impliedSharesOutstanding",
             "marketCap", "enterpriseValue", "beta", "trailingPE", "forwardPE", "priceToBook", "bookValue",
             "trailingEps", "forwardEps", "dividendRate", "dividendYield", "payoutRatio", "trailingAnnualDividendRate",
             "totalDebt", "totalCash", "ebitda", "totalRevenue", "returnOnEquity", "returnOnAssets",
             "earningsGrowth", "revenueGrowth", "lastFiscalYearEnd", "mostRecentQuarter", "fullTimeEmployees"]
FRED = {"US 10-year Treasury yield (daily)": "DGS10",
        "India 10-year government bond yield (monthly, OECD via FRED)": "INDIRLTLT01STM"}
DAMODARAN = "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ctryprem.html"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clean(v):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    if hasattr(v, "item"):
        return clean(v.item())
    return v


def frame(df: pd.DataFrame) -> dict:
    """Statement as {row: {period_end: value}}, periods as ISO dates, missing values as None."""
    return {str(r): {str(c.date()): clean(df.loc[r, c]) for c in df.columns} for r in df.index}


def get(url: str) -> str:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read().decode("utf-8", "replace")


def fetch_company(sym: str, index: str) -> dict:
    import yfinance as yf
    t = yf.Ticker(sym)
    out = {"ticker": sym, "index": index, "source": "Yahoo Finance via yfinance (unofficial)",
           "link": f"https://finance.yahoo.com/quote/{sym}", "fetched_at": now(), "errors": []}
    try:
        info = t.info
        out["info"] = {k: clean(info.get(k)) for k in INFO_KEYS}
    except Exception as e:                                   # noqa: BLE001  (record every failure, never guess)
        out["info"], out["errors"] = {}, out["errors"] + [f"info: {e}"]
    for name in ("income_stmt", "balance_sheet", "cashflow"):
        try:
            out[name] = frame(getattr(t, name))
        except Exception as e:                               # noqa: BLE001
            out[name] = {}
            out["errors"].append(f"{name}: {e}")
    try:
        d = t.dividends
        out["dividends"] = {str(i.date()): float(v) for i, v in d.items()}
    except Exception as e:                                   # noqa: BLE001
        out["dividends"] = {}
        out["errors"].append(f"dividends: {e}")
    return out


def fetch_prices(symbols: list[str]) -> dict:
    import yfinance as yf
    res = {}
    for s in symbols:
        h = yf.Ticker(s).history(period="5y", interval="1wk", auto_adjust=True)
        res[s] = {"fetched_at": now(), "interval": "1 week, adjusted for dividends and splits",
                  "close": {str(i.date()): clean(v) for i, v in h["Close"].items()}}
        time.sleep(2)
    return res


def fetch_fx(pairs: set[tuple[str, str]]) -> dict:
    """Exchange rates for companies whose statements are in a different currency from their share price."""
    import yfinance as yf
    res = {}
    for fin, px in sorted(pairs):
        sym = f"{fin}{px}=X"
        h = yf.Ticker(sym).history(period="1y", interval="1d")
        res[f"{fin}/{px}"] = {"ticker": sym, "source": "Yahoo Finance via yfinance (unofficial)", "fetched_at": now(),
                              "close": {str(i.date()): clean(v) for i, v in h["Close"].items()}}
        time.sleep(2)
    return res


def fetch_fred() -> dict:
    res = {}
    for label, sid in FRED.items():
        csv = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2025-01-01")
        df = pd.read_csv(io.StringIO(csv))
        vals = pd.to_numeric(df.iloc[:, 1], errors="coerce")
        res[sid] = {"label": label, "link": f"https://fred.stlouisfed.org/series/{sid}", "fetched_at": now(),
                    "observations": {d: clean(v) for d, v in zip(df.iloc[:, 0], vals)}}
    return res


def fetch_damodaran() -> dict:
    html = get(DAMODARAN)
    cells = lambda r: [re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", c)).strip()
                       for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
    rows = [cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S)]
    head = next(c for c in rows if c and c[0] == "Country")
    keep = {c[0]: dict(zip(head[1:], c[1:])) for c in rows if c and c[0] in ("India", "United States")}
    text = re.sub(r"<[^>]+>", " ", html)
    upd = re.search(r"Last updated:\s*([A-Za-z]+ \d+, \d{4})", text)
    return {"source": "Aswath Damodaran, Country Default Spreads and Risk Premiums", "link": DAMODARAN,
            "last_updated": upd.group(1) if upd else None, "fetched_at": now(), "rows": keep}


def main():
    snap = {"created_at": now(), "note": "Frozen inputs for the real-data audit (docs/16). Yahoo figures are "
            "unofficial; every figure keeps its source and fetch time.", "companies": {}}
    for sym, idx in COMPANIES.items():
        print("fetching", sym, flush=True)
        snap["companies"][sym] = fetch_company(sym, idx)
        time.sleep(3)
    print("fetching prices", flush=True)
    snap["prices"] = fetch_prices(list(COMPANIES) + sorted(set(COMPANIES.values())))
    pairs = {(c["info"].get("financialCurrency"), c["info"].get("currency")) for c in snap["companies"].values()}
    snap["fx"] = fetch_fx({(f, x) for f, x in pairs if f and x and f != x})
    print("fetching FRED and Damodaran", flush=True)
    snap["fred"] = fetch_fred()
    snap["damodaran"] = fetch_damodaran()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(snap, indent=1, default=str), encoding="utf-8")
    errs = {s: c["errors"] for s, c in snap["companies"].items() if c["errors"]}
    print(f"written {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB); errors: {errs or 'none'}")


if __name__ == "__main__":
    sys.exit(main())
