"""Fetch a peer's figures from Yahoo (stage A4a, docs/24 section 3). Works on your computer; Yahoo refuses the
website's server (A2a), and the app never gets around a refusal: there, peers are typed.

A short set per peer, one request at a time with the usual pause (P1): prices and quote, annual statements, shares,
the statement currency, and the exchange rate only when the statements are in another currency. No dividends, index
or bond yield. The result is frozen into the case as fetched (P3, P5); the parts the multiples use are derived from it
here, once, with the Yahoo row each came from.
"""
from __future__ import annotations

import time

from evf.comparables.model import now_iso, num
from evf.data import sources as S
from evf.data.draft import _line, _val, _years
from evf.data.fetch import _why
from evf.data.settings import DataSettings, load_settings

SOURCE = "Yahoo Finance via yfinance (unofficial)"


def fetch_peer(symbol: str, st: DataSettings | None = None, yahoo=None, sleep=time.sleep) -> dict:
    st = st or load_settings()
    yahoo = yahoo or S.YahooClient(st.user_agent, st.timeout)
    raw = {"symbol": symbol, "fetched_at": S.now_iso(), "sources": {}, "meta": {}, "statements": {}, "prices": {},
           "shares": None, "statement_currency": None, "fx": None}
    src = raw["sources"]

    def mark(name, status, detail=""):
        src[name] = {"status": status, "detail": detail, "link": S.YAHOO_LINK.format(symbol=symbol), "at": S.now_iso()}

    try:
        closes, meta = yahoo.chart(symbol, "5y", "1wk")
        raw["prices"]["stock"], raw["meta"] = closes, meta
        mark("Yahoo: prices and quote", "fetched", f"{len(closes)} weekly closes")
    except Exception as e:  # noqa: BLE001  (every failure is recorded, never guessed around)
        mark("Yahoo: prices and quote", "failed", _why(e))
        return raw
    steps = [("Yahoo: statements", lambda: raw["statements"].update(yahoo.statements(symbol))),
             ("Yahoo: shares outstanding", lambda: raw.__setitem__("shares", yahoo.shares(symbol))),
             ("Yahoo: statement currency", lambda: raw.__setitem__("statement_currency",
                                                                   yahoo.statement_currency(symbol)))]
    for name, run in steps:
        sleep(st.pause)
        try:
            run()
            mark(name, "fetched")
        except Exception as e:  # noqa: BLE001
            mark(name, "failed", _why(e))
    fin, cur = raw["statement_currency"], raw["meta"].get("currency")
    if fin and cur and fin != cur:
        sleep(st.pause)
        pair = f"{fin}{cur}=X"
        try:
            closes, _ = yahoo.chart(pair, "1mo", "1d")
            d, v = [(d, v) for d, v in closes.items() if v is not None][-1]
            raw["fx"] = {"pair": f"{fin}/{cur}", "ticker": pair, "date": d, "rate": v}
            mark("Yahoo: exchange rate", "fetched", f"{fin}/{cur} {v:,.4f} on {d}")
        except Exception as e:  # noqa: BLE001
            mark("Yahoo: exchange rate", "failed", _why(e))
    return raw


def ok(raw: dict) -> bool:
    return (raw.get("sources", {}).get("Yahoo: prices and quote") or {}).get("status") == "fetched"


def failures(raw: dict) -> list[str]:
    return [f"{k}: {v['detail']}" for k, v in (raw.get("sources") or {}).items() if v["status"] == "failed"]


def derive_parts(raw: dict, st: DataSettings | None = None) -> tuple[dict, list[str]]:
    """The parts of the latest financial year, in millions of the share-price currency, and notes on how each was
    found. A part Yahoo did not give stays missing; statements in another currency without a rate stay missing."""
    st = st or load_settings()
    meta = raw.get("meta") or {}
    notes = []
    parts = {"price": num(meta.get("price")), "price_date": (meta.get("price_time") or "")[:10] or None,
             "shares": (num(raw.get("shares")) or 0) / 1e6 or None, "currency": meta.get("currency")}
    yrs = _years(raw, st)
    if not yrs:
        notes.append("no annual statements")
        return parts, notes
    fy = yrs[-1]
    parts["fy_end"] = fy
    fin, cur = raw.get("statement_currency"), meta.get("currency")
    factor = 1.0
    if fin and cur and fin != cur:
        if raw.get("fx"):
            factor = raw["fx"]["rate"]
            notes.append(f"statements in {fin} converted at {raw['fx']['pair']} {factor:,.4f} on {raw['fx']['date']}")
        else:
            notes.append(f"statements in {fin}, price in {cur}, no exchange rate: statement figures left missing")
            return parts, notes

    def line(name):
        v, row = _line(raw, st, name, fy)
        if v is not None:
            notes.append(f"{name}: Yahoo row '{row}'")
        return None if v is None else v * factor / 1e6

    parts["sales"] = line("Revenue")
    parts["net_income"] = line("Net income")
    parts["book"] = line("Book value of equity")
    parts["debt"] = line("Total debt")
    parts["cash"] = line("Cash")
    ebit, dep = line("EBIT"), line("Depreciation & amortisation")
    parts["ebitda"] = ebit + dep if ebit is not None and dep is not None else None
    mi = _val(raw, "Minority Interest", fy)
    parts["minority"] = None if mi is None else mi * factor / 1e6
    return parts, notes


def peer_from_raw(raw: dict, st: DataSettings | None = None) -> dict:
    parts, notes = derive_parts(raw, st)
    meta = raw.get("meta") or {}
    return {"name": meta.get("name") or raw["symbol"], "ticker": raw["symbol"], "kind": "fetched", "reason": "",
            "source": f"{SOURCE}, fetched {raw['fetched_at'][:16].replace('T', ' ')} UTC, frozen in this case",
            "standard": None, "basis": "trailing", "parts": parts, "notes": notes, "multiples": {}, "excluded": None,
            "added_at": now_iso(), "at": now_iso(), "fetched_at": raw["fetched_at"], "snapshot": raw}
