"""Fetch one company's data (protocol P1): side by side across sources, one request at a time within each source.

The result is a plain dictionary (JSON-ready). Each piece records whether it was fetched, failed (with the reason) or
is not available; a failure never stops the other sources and nothing missing is ever filled in.
"""
from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor

from evf.data import sources as S
from evf.data.settings import DataSettings

TICKER = re.compile(r"^[A-Z0-9^][A-Z0-9.\-=^&]{0,19}$")


def clean_ticker(text: str) -> str | None:
    t = (text or "").strip().upper()
    return t if TICKER.match(t) else None


def _why(e: Exception) -> str:
    msg = str(e).strip().splitlines()[0][:200] if str(e).strip() else ""
    if "401" in msg or "403" in msg:
        return f"refused by the source ({msg})"
    if "429" in msg or "rate" in msg.lower():
        return f"the source is limiting requests; try again in a few minutes ({msg})"
    return f"{type(e).__name__}: {msg}" if msg else type(e).__name__


def index_for(symbol: str, country: str | None, st: DataSettings) -> str | None:
    for suffix, idx in st.beta["index_by_suffix"].items():
        if symbol.endswith(suffix):
            return idx
    return st.beta["index_by_country"].get(country or "")


def country_for(symbol: str, currency: str | None) -> str | None:
    """The country whose risk premium applies: from the exchange suffix, else from the price currency."""
    if symbol.endswith((".NS", ".BO")) or currency == "INR":
        return "India"
    if "." not in symbol and currency == "USD":
        return "United States"
    return None


def fetch_company(symbol: str, st: DataSettings, yahoo=None, get_text=None, sleep=time.sleep) -> dict:
    yahoo = yahoo or S.YahooClient(st.user_agent, st.timeout)
    get_text = get_text or (lambda url: S.http_text(url, st.user_agent, st.timeout))
    out = {"symbol": symbol, "fetched_at": S.now_iso(), "sources": {}, "meta": {}, "statements": {}, "dividends": {},
           "prices": {}, "shares": None, "statement_currency": None, "fx": None, "bond": None, "country": None}
    src = out["sources"]

    def mark(name, status, detail="", link=""):
        src[name] = {"status": status, "detail": detail, "link": link, "at": S.now_iso()}

    # Step 1 (Yahoo): weekly prices and the quote details. Without them there is nothing to show.
    link = S.YAHOO_LINK.format(symbol=symbol)
    try:
        closes, meta = yahoo.chart(symbol, "5y", "1wk")
        out["prices"]["stock"], out["meta"] = closes, meta
        mark("Yahoo: prices and quote", "fetched", f"{len(closes)} weekly closes", link)
    except Exception as e:  # noqa: BLE001  (every failure is recorded, never guessed around)
        mark("Yahoo: prices and quote", "failed", _why(e), link)
        return out
    currency = out["meta"].get("currency")
    out["country"] = country_for(symbol, currency)

    def yahoo_rest():
        steps = [("Yahoo: statements", lambda: out["statements"].update(yahoo.statements(symbol)),
                  lambda: f"{sum(len(v) for v in out['statements'].values())} lines"),
                 ("Yahoo: dividends", lambda: out["dividends"].update(yahoo.dividends(symbol)),
                  lambda: f"{len(out['dividends'])} payments"),
                 ("Yahoo: shares outstanding", lambda: out.__setitem__("shares", yahoo.shares(symbol)), lambda: ""),
                 ("Yahoo: statement currency", lambda: out.__setitem__("statement_currency",
                                                                       yahoo.statement_currency(symbol)),
                  lambda: str(out["statement_currency"] or "not stated"))]
        idx = index_for(symbol, out["country"], st)
        if idx:
            def get_index():
                out["prices"]["index"], _ = yahoo.chart(idx, "5y", "1wk")
                out["prices"]["index_symbol"] = idx
            steps.append((f"Yahoo: index {st.beta['index_names'].get(idx, idx)}", get_index,
                          lambda: f"{len(out['prices'].get('index') or {})} weekly closes"))
        else:
            mark("Yahoo: market index", "not available", "no home index on file for this exchange or country")
        for i, (name, run, detail) in enumerate(steps):
            if i:
                sleep(st.pause)
            try:
                run()
                mark(name, "fetched", detail(), link)
            except Exception as e:  # noqa: BLE001
                mark(name, "failed", _why(e), link)
        fin = out["statement_currency"]
        if fin and currency and fin != currency:
            sleep(st.pause)
            pair = f"{fin}{currency}=X"
            try:
                closes, _ = yahoo.chart(pair, "1mo", "1d")
                d, v = [(d, v) for d, v in closes.items() if v is not None][-1]
                out["fx"] = {"pair": f"{fin}/{currency}", "ticker": pair, "date": d, "rate": v}
                mark("Yahoo: exchange rate", "fetched", f"{fin}/{currency} {v:,.4f} on {d}", S.YAHOO_LINK.format(symbol=pair))
            except Exception as e:  # noqa: BLE001
                mark("Yahoo: exchange rate", "failed", _why(e))

    def fred():
        y = st.bond_yields.get(currency or "")
        if not y:
            mark("FRED: bond yield", "not available", f"no 10-year yield series on file for {currency}")
            return
        link = S.FRED_LINK.format(series=y["series"])
        try:
            d, v = S.fred_latest(y["series"], get_text)
            out["bond"] = {"series": y["series"], "label": y["label"], "date": d, "value": v, "link": link}
            mark("FRED: bond yield", "fetched", f"{y['label']}: {v:.2f}% on {d}", link)
        except Exception as e:  # noqa: BLE001
            mark("FRED: bond yield", "failed", _why(e), link)

    with ThreadPoolExecutor(max_workers=2) as pool:      # two different sources, side by side
        for f in [pool.submit(yahoo_rest), pool.submit(fred)]:
            f.result()
    return out
