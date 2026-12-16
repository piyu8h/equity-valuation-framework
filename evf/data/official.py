"""Stage A2c: the official check (docs/19). No Streamlit here.

Official figures (typed from the annual report, or uploaded with the Excel template) are compared with the frozen
Yahoo draft, line by line and year by year. Above the threshold the analyst chooses; a choice of the official figure
is applied to a copy of the frozen data, so every check and import works on the confirmed figures, while the frozen
snapshot itself is never changed. Nothing is applied without a click (decision E5).
"""
from __future__ import annotations

import copy
import io
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

from evf.data.draft import build_draft
from evf.data.settings import load_settings as load_data_settings

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "data" / "official.yaml"
MATCH, DIFFERS, DEFINITION, OFFICIAL_ONLY, NOT_ENTERED = "match", "differs", "definition", "official_only", "not_entered"
STATUS_TEXT = {MATCH: "matches", DIFFERS: "differs", DEFINITION: "definition differs",
               OFFICIAL_ONLY: "official only (Yahoo had none)", NOT_ENTERED: "not checked (no official figure)"}
NEEDS_CHOICE = (DIFFERS, DEFINITION, OFFICIAL_ONLY)
OFFICIAL, YAHOO = "official", "yahoo"
# The statement each line belongs to, for an official figure Yahoo did not report at all
PART_OF = {"Total assets": "balance_sheet", "Book value of equity": "balance_sheet", "Total debt": "balance_sheet",
           "Cash": "balance_sheet", "Current assets": "balance_sheet", "Current liabilities": "balance_sheet",
           "Trade receivables": "balance_sheet", "Inventory": "balance_sheet", "Trade payables": "balance_sheet",
           "Shares outstanding": "balance_sheet", "Operating cash flow": "cashflow", "Capital expenditure": "cashflow",
           "Dividends paid": "cashflow"}


@dataclass(frozen=True)
class OfficialSettings:
    threshold: float
    definition_differs: dict
    units: dict
    default_unit: str
    unit_trap_tolerance: float
    bases: dict
    standalone_note: str
    lines: tuple            # ((line, where), ...)
    edgar: dict = None      # line -> {tags, kind, sum}: SEC EDGAR mapping (stage A2c-2)


def build_settings(raw: dict) -> OfficialSettings:
    known = set(load_data_settings().lines)
    lines = tuple((x["line"], x["where"]) for x in raw["lines"])
    edgar = dict(raw.get("edgar") or {})
    bad = ([ln for ln, _ in lines if ln not in known] + [ln for ln in raw["definition_differs"] if ln not in known]
           + [ln for ln in edgar if ln not in known])
    if bad:
        raise ValueError(f"official.yaml: not page 11 lines: {bad}")
    if raw["default_unit"] not in raw["units"]:
        raise ValueError("official.yaml: default_unit must be one of units")
    if not 0 < raw["threshold"] < 0.2:
        raise ValueError("official.yaml: threshold must be a small fraction such as 0.01")
    return OfficialSettings(float(raw["threshold"]), dict(raw["definition_differs"]),
                            {k: float(v) for k, v in raw["units"].items()}, raw["default_unit"],
                            float(raw["unit_trap_tolerance"]), dict(raw["bases"]), raw["standalone_note"].strip(), lines,
                            edgar)


@lru_cache(maxsize=1)
def load_settings() -> OfficialSettings:
    return build_settings(yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def official(case) -> dict:
    return (case.live_data or {}).get("official") or {}


def col(year: str) -> str:
    return f"FY to {year}"


def as_number(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, str):
        v = v.replace(",", "").strip()
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ValueError(f"'{v}' is not a number") from None
    return None if x != x else x          # NaN -> empty


# ---------------- entering the figures ----------------
def entry_rows(case, years: list, st: OfficialSettings | None = None) -> list[dict]:
    """The table to type into: one row per line, one column per fiscal year (latest first), in the chosen unit."""
    st = st or load_settings()
    ent = official(case).get("entered") or {}
    return [{"Line item": ln, "Where to find it": where,
             **{col(y): (ent.get(ln) or {}).get(y) for y in sorted(years, reverse=True)}} for ln, where in st.lines]


def save_figures(case, rows: list[dict], years: list, *, unit: str, basis: str, document: str, pages: str = "",
                 link: str = "", method: str = "typed", st: OfficialSettings | None = None,
                 require_checked: bool = False, sources: dict | None = None) -> int:
    """Store the official figures (converted to millions). Returns how many figures were stored. Choices already made
    are kept only where the figure is unchanged. With require_checked (figures the app read from a PDF), every line
    holding a figure must be ticked 'Checked' by the analyst first (stage A2c-3)."""
    st = st or load_settings()
    if unit not in st.units:
        raise ValueError(f"Unknown unit '{unit}'.")
    if basis not in st.bases:
        raise ValueError(f"Unknown basis '{basis}'.")
    if not (document or "").strip():
        raise ValueError("Name the document the figures come from (for example 'ITC Annual Report 2025-26').")
    names = {ln for ln, _ in st.lines} | (set(st.edgar or {}) if method == "edgar" else set())
    entered, figures, read_from = {}, {}, dict(sources or {})
    for r in rows:
        ln = str(r.get("Line item") or "").strip()
        if ln not in names:
            continue
        for y in years:
            try:
                v = as_number(r.get(col(y)))
            except ValueError as e:
                raise ValueError(f"{ln}, {col(y)}: {e}.") from None
            if v is not None:
                entered.setdefault(ln, {})[y] = v
                figures.setdefault(ln, {})[y] = v * st.units[unit]
        if ln in entered and r.get("Read from"):
            read_from[ln] = str(r["Read from"])
    if require_checked:
        unticked = [str(r.get("Line item")) for r in rows if str(r.get("Line item") or "").strip() in entered
                    and r.get("Checked") is not True]
        if unticked:
            raise ValueError("Compare each figure with the page shown and tick 'Checked' first. Not ticked: "
                             + ", ".join(unticked) + ". (Or clear a figure you do not want to use.)")
    latest = max(years)
    if not any(latest in v for v in figures.values()):
        raise ValueError(f"Enter at least one figure for the latest year ({col(latest)}): it is required (decision E3).")
    old = official(case)
    keep = {k: v for k, v in (old.get("choices") or {}).items()
            if _figure(old, *k.split("|")) == _figure({"figures": figures}, *k.split("|"))}
    case.live_data["official"] = {"method": method, "unit": unit, "basis": basis, "document": document.strip(),
                                  "pages": (pages or "").strip(), "link": (link or "").strip(), "saved_at": now_iso(),
                                  "entered": entered, "figures": figures, "choices": keep, "read_from": read_from}
    return sum(len(v) for v in figures.values())


def save_edgar(case, symbol: str, contact: str, years: list, version: str, session=None,
               st: OfficialSettings | None = None) -> tuple[int, list]:
    """Fetch the 10-K figures from SEC EDGAR and store them as the official figures (in millions). Returns (figures
    stored, lines with no official equivalent)."""
    from evf.data import edgar as E
    st = st or load_settings()
    cik, facts = E.fetch_facts(symbol, contact, version, session)
    found, none = E.map_facts(facts, years, st.edgar or {})
    if not found:
        raise ValueError("SEC EDGAR has no annual 10-K figures for this company's fiscal year ends.")
    rows, src = E.rows_and_sources(found, years)
    n = save_figures(case, rows, years, unit="millions", basis="consolidated", method="edgar", st=st,
                     document=f"SEC EDGAR company facts, 10-K filings of {facts.get('entityName') or symbol} "
                              f"(CIK {cik})", link=E.FILING_URL.format(cik=cik), sources=src)
    return n, none


def clear(case) -> None:
    case.live_data.pop("official", None)


def _figure(off: dict, line: str, year: str):
    return ((off.get("figures") or {}).get(line) or {}).get(year)


# ---------------- the Excel template ----------------
def template_bytes(years: list, st: OfficialSettings | None = None) -> bytes:
    st = st or load_settings()
    rows = [{"Line item": ln, "Where to find it": where, **{col(y): None for y in sorted(years, reverse=True)}}
            for ln, where in st.lines]
    about = [["Official figures for the official check (Equity Valuation Framework, stage A2c)"],
             ["Type each figure exactly as printed in the annual report, in the report's unit (choose the unit on "
              "the page after uploading)."], ["The latest year is required; earlier years are optional."],
             ["Leave a cell empty if the figure is not in the report. Do not change the line names or column titles."],
             ["Outflows (capital expenditure, dividends paid) as positive amounts."]]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        pd.DataFrame(rows).to_excel(xw, sheet_name="Official figures", index=False)
        pd.DataFrame(about).to_excel(xw, sheet_name="How to fill", index=False, header=False)
    return buf.getvalue()


def read_template(data: bytes, years: list) -> list[dict]:
    """Rows from a completed template. Raises ValueError with a plain message when the file does not fit."""
    try:
        df = pd.read_excel(io.BytesIO(data), sheet_name="Official figures")
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"Could not read the file as the official-figures template ({type(e).__name__}).") from None
    if "Line item" not in df.columns:
        raise ValueError("The sheet 'Official figures' has no 'Line item' column.")
    if not any(col(y) in df.columns for y in years):
        raise ValueError("No column matches this company's fiscal years: download the template from this page.")
    df = df.astype(object).where(pd.notna(df), None)
    return df.to_dict("records")


# ---------------- comparing ----------------
@dataclass
class Row:
    line: str
    year: str
    yahoo: float | None
    official: float | None
    gap: float | None          # (Yahoo - official) / |official|
    status: str
    note: str = ""

    @property
    def key(self) -> str:
        return f"{self.line}|{self.year}"


def yahoo_amounts(case) -> dict:
    """{line: {fiscal year end: millions}} from the frozen draft as fetched (before any official figure)."""
    d = build_draft(case.live_data["snapshot"])
    out = {}
    for r in d.history_rows:
        cols = [k for k in r if k not in ("Line item", "Provenance", "Note")]
        use = ([None] * (len(cols) - len(d.years)) + d.years)[-len(cols):]
        out[r["Line item"]] = {y: r[c] for c, y in zip(cols, use) if y and r[c] is not None}
    return out


def compare(case, st: OfficialSettings | None = None) -> list[Row]:
    st = st or load_settings()
    off = official(case)
    if not off:
        return []
    ya = yahoo_amounts(case)
    years = sorted({y for v in off["figures"].values() for y in v}, reverse=True)
    out = []
    names = [ln for ln, _ in st.lines] + [ln for ln in (st.edgar or {}) if ln in off["figures"]
                                          and ln not in dict(st.lines)]
    for y in years:
        for ln in names:
            o, v = _figure(off, ln, y), (ya.get(ln) or {}).get(y)
            if o is None:
                out.append(Row(ln, y, v, None, None, NOT_ENTERED))
                continue
            if v is None:
                out.append(Row(ln, y, None, o, None, OFFICIAL_ONLY))
                continue
            gap = (v - o) / abs(o) if o else (0.0 if v == 0 else None)
            if gap is not None and abs(gap) <= st.threshold:
                out.append(Row(ln, y, v, o, gap, MATCH))
            elif ln in st.definition_differs:
                out.append(Row(ln, y, v, o, gap, DEFINITION, st.definition_differs[ln]))
            else:
                out.append(Row(ln, y, v, o, gap, DIFFERS))
    return out


def warnings(case, rows: list[Row], st: OfficialSettings | None = None) -> list[str]:
    st = st or load_settings()
    off, out = official(case), []
    pairs = [r.yahoo / r.official for r in rows if r.yahoo and r.official]
    for f in (10, 100, 1000, 10000, 0.1, 0.01, 0.001, 0.0001):
        n = sum(abs(p / f - 1) <= st.unit_trap_tolerance for p in pairs)
        if n >= 2 and n * 2 >= len(pairs):
            size = f"{f:,.0f} times" if f > 1 else f"1/{1 / f:,.0f} of"
            out.append(f"Most figures differ by the same factor: Yahoo's are about {size} yours. Check the unit: you "
                       f"chose '{off.get('unit')}' (1 crore = 10 million, 1 lakh = 0.1 million).")
            break
    if off.get("basis") == "standalone":
        out.append(st.standalone_note)
    return out


# ---------------- choosing ----------------
def choice(case, line: str, year: str) -> dict | None:
    return (official(case).get("choices") or {}).get(f"{line}|{year}")


def choose(case, row: Row, pick: str, reason: str = "") -> None:
    if pick not in (OFFICIAL, YAHOO):
        raise ValueError(f"'{pick}' is not official or yahoo")
    if row.official is None:
        raise ValueError("There is no official figure to choose.")
    if pick == YAHOO and row.status != MATCH and not (reason or "").strip():
        raise ValueError("Keeping Yahoo's figure against a different official figure needs a reason.")
    official(case).setdefault("choices", {})[row.key] = {"choice": pick, "reason": (reason or "").strip(),
                                                         "at": now_iso()}


def accept_all(case, rows: list[Row]) -> int:
    """Use every official figure not yet decided (decision E5: allowed and recorded, one entry per figure). A figure
    where the analyst already chose Yahoo, with a reason, is left as decided."""
    n = 0
    for r in rows:
        if r.official is not None and not choice(case, r.line, r.year):
            official(case).setdefault("choices", {})[r.key] = {"choice": OFFICIAL, "reason": "accepted all official "
                                                              "figures", "at": now_iso()}
            n += 1
    return n


def open_rows(case, rows: list[Row]) -> list[Row]:
    return [r for r in rows if r.status in NEEDS_CHOICE and not choice(case, r.line, r.year)]


def applied(case) -> dict:
    """{line: [years]} where the official figure is the one used."""
    off = official(case)
    out = {}
    for k, v in (off.get("choices") or {}).items():
        ln, y = k.split("|")
        if v["choice"] == OFFICIAL and _figure(off, ln, y) is not None:
            out.setdefault(ln, []).append(y)
    return {k: sorted(v) for k, v in out.items()}


def effective_raw(case) -> dict:
    """The frozen data with the chosen official figures in place of Yahoo's (a copy: the snapshot is unchanged)."""
    raw = case.live_data["snapshot"]
    use = applied(case)
    if not use:
        return raw
    raw = copy.deepcopy(raw)
    st, off = load_data_settings(), official(case)
    stm = raw.setdefault("statements", {})
    for ln, years in use.items():
        for y in years:
            v = _figure(off, ln, y) * 1e6
            done = False
            for row, sign in st.lines[ln]:
                for part in ("income_stmt", "balance_sheet", "cashflow"):
                    s = (stm.get(part) or {}).get(row)
                    if s is not None and s.get(y) is not None:
                        s[y] = sign * v
                        done = True
            if not done:
                row, sign = st.lines[ln][0]
                part = next((p for p in ("income_stmt", "balance_sheet", "cashflow") if row in (stm.get(p) or {})),
                            PART_OF.get(ln, "income_stmt"))
                stm.setdefault(part, {}).setdefault(row, {})[y] = sign * v
    return raw


def source_text(case) -> str:
    off = official(case)
    if not off:
        return ""
    st = load_settings()
    how = {"pdf": "read from the PDF by the app and checked line by line by you",
           "edgar": "fetched from SEC EDGAR"}.get(off.get("method"), f"entered in {off['unit']}")
    return (f"{off['document']}" + (f", pages {off['pages']}" if off.get("pages") else "")
            + f" ({st.bases[off['basis']].split(' (')[0].lower()}, {how})")
