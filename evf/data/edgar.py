"""Stage A2c-2: the official check for a US company from SEC EDGAR "company facts" (docs/19, section 4). No Streamlit.

The SEC asks every program to name itself and give a contact email in each request. The address is the project's own
(decision E1), passed in by the caller from the secrets file; it is never written in the code or the repository.
Without it nothing is fetched. One request at a time, kept in memory only, never shared between users.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
FILING_URL = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=10-K"
ANNUAL_FORMS = ("10-K", "10-K/A", "10-KT")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)


def is_us_symbol(symbol: str) -> bool:
    """A US listing in Yahoo's notation has no exchange suffix (ITC.NS, HDFCBANK.NS and 7203.T do)."""
    s = (symbol or "").strip().upper()
    return bool(s) and "." not in s and not s.startswith("^")


def valid_contact(email: str | None) -> bool:
    return bool(email) and bool(_EMAIL.match(email.strip()))


def user_agent(contact: str, version: str) -> str:
    """The SEC's requested form: a program name and a contact address."""
    if not valid_contact(contact):
        raise ValueError("No valid contact address is set for SEC EDGAR.")
    return f"EquityValuationFramework/{version} {contact.strip()}"


def _get_json(url: str, ua: str, session=None, timeout: float = 30.0):
    import requests
    s = session or requests.Session()
    r = s.get(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}, timeout=timeout)
    if r.status_code != 200:
        raise ValueError(f"SEC EDGAR answered {r.status_code} for {url.split('/')[-1]}: the official check could not "
                         "be fetched. Try again on your computer, or type the 10-K figures.")
    return r.json()


def cik_for(symbol: str, tickers: dict) -> int | None:
    s = symbol.strip().upper()
    for v in (tickers or {}).values():
        if str(v.get("ticker", "")).upper() == s:
            return int(v["cik_str"])
    return None


@dataclass
class Fact:
    line: str
    year: str            # fiscal year end, as in the frozen data
    value: float         # millions
    tag: str
    form: str
    filed: str
    accn: str


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _near(end: str, year: str, tol: int = 7) -> bool:
    try:
        return abs(_days(end, year)) <= tol
    except ValueError:
        return False


def pick(facts: dict, tag: str, year: str, duration: bool) -> dict | None:
    """The latest-filed annual figure for this year end (decision E7: a restatement in a later 10-K wins)."""
    units = ((facts.get("facts") or {}).get("us-gaap") or {}).get(tag, {}).get("units") or {}
    rows = units.get("USD") or []
    best = None
    for f in rows:
        if f.get("form") not in ANNUAL_FORMS or not _near(str(f.get("end", "")), year):
            continue
        if duration:
            if not f.get("start") or not 330 <= _days(f["start"], f["end"]) <= 380:
                continue
        elif f.get("start"):
            continue
        if best is None or (f.get("filed", ""), f.get("accn", "")) > (best.get("filed", ""), best.get("accn", "")):
            best = f
    return best


def map_facts(facts: dict, years: list, mapping: dict) -> tuple[list[Fact], list[str]]:
    """Facts per page-11 line and year. mapping: line -> {tags: [...], kind: duration|instant, sum: bool}. Returns
    (facts, lines with no official equivalent)."""
    out, none = [], []
    for line, m in mapping.items():
        dur = m.get("kind", "duration") == "duration"
        got = False
        for y in years:
            if m.get("sum"):
                parts = [(t, pick(facts, t, y, dur)) for t in m["tags"]]
                parts = [(t, f) for t, f in parts if f]
                if parts:
                    last = max(parts, key=lambda p: p[1].get("filed", ""))[1]
                    out.append(Fact(line, y, sum(f["val"] for _, f in parts) / 1e6, " + ".join(t for t, _ in parts),
                                    last.get("form", ""), last.get("filed", ""), last.get("accn", "")))
                    got = True
                continue
            for t in m["tags"]:
                f = pick(facts, t, y, dur)
                if f:
                    out.append(Fact(line, y, f["val"] / 1e6 * m.get("sign", 1), t, f.get("form", ""),
                                    f.get("filed", ""), f.get("accn", "")))
                    got = True
                    break
        if not got:
            none.append(line)
    return out, none


def fetch_facts(symbol: str, contact: str, version: str, session=None) -> tuple[int, dict]:
    ua = user_agent(contact, version)
    tickers = _get_json(TICKERS_URL, ua, session)
    cik = cik_for(symbol, tickers)
    if cik is None:
        raise ValueError(f"{symbol} is not in the SEC's list of company tickers: it may not file with the SEC.")
    return cik, _get_json(FACTS_URL.format(cik=cik), ua, session)


def rows_and_sources(found: list[Fact], years: list) -> tuple[list[dict], dict]:
    """Rows for official.save_figures (in millions) and, per line, where each figure was filed."""
    from evf.data.official import col
    rows, src = {}, {}
    for f in found:
        rows.setdefault(f.line, {"Line item": f.line})[col(f.year)] = f.value
        src.setdefault(f.line, []).append(f"year to {f.year}: {f.tag}, {f.form} filed {f.filed} ({f.accn})")
    return list(rows.values()), {k: "; ".join(v) for k, v in src.items()}
