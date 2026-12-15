"""The fundamental ratios (design doc section 4), computed only from figures the user entered.

Rules (design sections 4 and 7):
  * A ratio whose inputs are missing returns status "missing" and names the lines it needs. Nothing is estimated,
    interpolated or fetched.
  * Flows are compared with the AVERAGE of the opening and closing balance. With no opening balance (first year, or
    the earlier year left blank) the closing balance is used and the result is marked "closing_only".
  * Cases where a number would mislead (equity <= 0, a loss year, revenue <= 0, no interest expense...) return
    status "not_meaningful" with the reason.
  * Amounts are used as entered. A sign that looks wrong produces a warning, never a silent correction.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "fundamentals" / "ratios.yaml"
UNITS = ("pct", "times", "days", "money")
OK, CLOSING, NM, MISSING, NA = "ok", "closing_only", "not_meaningful", "missing", "not_applicable"
VALUED = (OK, CLOSING)

# line names (must match config/fundamentals/ratios.yaml)
REV, GP, EBIT, DA, INT, EBT, TAX, NI = ("Revenue", "Gross profit", "EBIT", "Depreciation & amortisation",
                                        "Interest expense", "Pre-tax income", "Income tax expense", "Net income")
OCF, CAPEX, DIV = "Operating cash flow", "Capital expenditure", "Dividends paid"
TA, CA, CASH, REC, INV, CL, PAY, DEBT, EQ, SH = ("Total assets", "Current assets", "Cash", "Trade receivables",
                                                 "Inventory", "Current liabilities", "Trade payables", "Total debt",
                                                 "Book value of equity", "Shares outstanding")


# ---------------- settings ----------------
@dataclass(frozen=True)
class Settings:
    raw: dict
    years: tuple
    lines: tuple            # line names in order
    may_be_negative: frozenset
    new_lines: frozenset
    families: tuple         # ((id, label), ...)
    ratios: tuple           # dicts from the YAML, in order
    stable_pp: float
    stable_rel: float
    fi_not_meaningful: frozenset = frozenset()   # ratio ids shown n/m for a financial institution (audit finding 11)
    fi_reason: str = ""
    fi_note: str = ""

    def ratio(self, rid: str) -> dict:
        return next(r for r in self.ratios if r["id"] == rid)


def build_settings(raw: dict) -> Settings:
    for key in ("years", "lines", "trend", "families", "ratios"):
        if key not in raw:
            raise ValueError(f"config/fundamentals/ratios.yaml: missing section '{key}'")
    fams = tuple((f["id"], f["label"]) for f in raw["families"])
    fam_ids = {f for f, _ in fams}
    ids = [r["id"] for r in raw["ratios"]]
    problems = []
    if len(ids) != len(set(ids)):
        problems.append("a ratio id appears twice")
    unknown = [i for i in ids if i not in CALC]
    if unknown:
        problems.append(f"no calculation exists for: {', '.join(unknown)}")
    absent = [i for i in CALC if i not in ids]
    if absent:
        problems.append(f"calculation(s) not listed in the file: {', '.join(absent)}")
    for r in raw["ratios"]:
        if r.get("family") not in fam_ids:
            problems.append(f"{r['id']}: unknown family '{r.get('family')}'")
        if r.get("unit") not in UNITS:
            problems.append(f"{r['id']}: unit must be one of {', '.join(UNITS)}")
    names = [ln["name"] for ln in raw["lines"]]
    needed = {REV, GP, EBIT, DA, INT, EBT, TAX, NI, OCF, CAPEX, DIV, TA, CA, CASH, REC, INV, CL, PAY, DEBT, EQ, SH}
    if needed - set(names):
        problems.append(f"lines missing: {', '.join(sorted(needed - set(names)))}")
    fi = raw.get("financial_institutions") or {}
    fi_ids = list(fi.get("not_meaningful") or [])
    if [i for i in fi_ids if i not in ids]:
        problems.append("financial_institutions: unknown ratio id(s): "
                        + ", ".join(i for i in fi_ids if i not in ids))
    if fi_ids and not (str(fi.get("reason") or "").strip() and str(fi.get("note") or "").strip()):
        problems.append("financial_institutions: reason and note are required")
    if problems:
        raise ValueError("config/fundamentals/ratios.yaml: " + "; ".join(problems))
    return Settings(raw=raw, years=tuple(raw["years"]), lines=tuple(names),
                    may_be_negative=frozenset(ln["name"] for ln in raw["lines"] if ln.get("may_be_negative")),
                    new_lines=frozenset(ln["name"] for ln in raw["lines"] if ln.get("new")),
                    families=fams, ratios=tuple(raw["ratios"]),
                    stable_pp=float(raw["trend"]["stable_percentage_points"]),
                    stable_rel=float(raw["trend"]["stable_relative_change"]),
                    fi_not_meaningful=frozenset(fi_ids), fi_reason=str(fi.get("reason") or "").strip(),
                    fi_note=" ".join(str(fi.get("note") or "").split()))


@lru_cache(maxsize=4)
def load_settings(path: str | None = None) -> Settings:
    p = Path(path) if path else CONFIG_PATH
    return build_settings(yaml.safe_load(p.read_text(encoding="utf-8")))


# ---------------- data ----------------
def as_number(v):
    """A finite int/float as float; anything else (blank, text, NaN, True/False) as None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    v = float(v)
    return v if math.isfinite(v) else None


class Data:
    """The history table as {line: [value per year]}, matched on the line name (case and spaces ignored)."""

    def __init__(self, rows: list[dict], st: Settings):
        self.years = st.years
        self.values: dict[str, list] = {}
        self.unknown: list[str] = []
        self.duplicates: list[str] = []
        canon = {n.strip().lower(): n for n in st.lines}
        for r in rows or []:
            name = str(r.get("Line item") or "").strip()
            if not name:
                continue
            key = canon.get(name.lower())
            if key is None:
                if any(as_number(r.get(y)) is not None for y in st.years):
                    self.unknown.append(name)
                continue
            if key in self.values:
                self.duplicates.append(key)
                continue
            self.values[key] = [as_number(r.get(y)) for y in st.years]

    def get(self, line: str, i: int):
        if i < 0:
            return None
        vals = self.values.get(line)
        return vals[i] if vals else None

    def any(self) -> bool:
        return any(v is not None for vals in self.values.values() for v in vals)


@dataclass
class Cell:
    value: float | None
    status: str = OK
    note: str = ""
    needs: tuple = ()          # lines that were missing (status "missing")

    @property
    def has_value(self) -> bool:
        return self.value is not None and self.status in VALUED


def _missing(*lines) -> Cell:
    return Cell(None, MISSING, "needs " + ", ".join(lines), tuple(lines))


def _nm(reason: str) -> Cell:
    return Cell(None, NM, reason)


def _need(d: Data, i: int, *lines):
    """Values of the lines in year i, or a 'missing' Cell naming the absent ones."""
    vals = [d.get(ln, i) for ln in lines]
    absent = [ln for ln, v in zip(lines, vals) if v is None]
    return _missing(*absent) if absent else vals


def _avg(d: Data, line: str, i: int):
    """(average balance, closing_only flag); (None, False) when the closing balance is missing."""
    cur = d.get(line, i)
    if cur is None:
        return None, False
    prev = d.get(line, i - 1)
    return ((prev + cur) / 2, False) if prev is not None else (cur, True)


def _cell(value: float, closing: bool = False) -> Cell:
    return Cell(value, CLOSING, "closing balance only (no opening balance)") if closing else Cell(value)


# ---------------- the ratios ----------------
def _growth(cur, prev, what: str) -> Cell:
    if prev <= 0:
        return _nm(f"{what} in the earlier year is zero or negative")
    return Cell(cur / prev - 1)


def revenue_growth(d, i):
    if i == 0:
        return Cell(None, NA, "first year: no earlier year")
    v = _need(d, i, REV)
    if isinstance(v, Cell):
        return v
    p = _need(d, i - 1, REV)
    if isinstance(p, Cell):
        return Cell(None, MISSING, "needs Revenue for the earlier year", (REV,))
    return _growth(v[0], p[0], "revenue")


def revenue_cagr(d, i):
    vals = d.values.get(REV) or []
    idx = [k for k, v in enumerate(vals) if v is not None]
    if len(idx) < 2:
        return _missing(REV) if i == len(d.years) - 1 else Cell(None, NA)
    first, last = idx[0], idx[-1]
    if i != last:
        return Cell(None, NA)
    if vals[first] <= 0 or vals[last] <= 0:
        return _nm("revenue is zero or negative in the first or last year")
    return Cell((vals[last] / vals[first]) ** (1 / (last - first)) - 1,
                note=f"{d.years[first]} to {d.years[last]}, {last - first} year(s)")


def _per_share(d, i, line, what):
    if i == 0:
        return Cell(None, NA, "first year: no earlier year")
    cur, prev = _need(d, i, line, SH), _need(d, i - 1, line, SH)
    if isinstance(cur, Cell):
        return cur
    if isinstance(prev, Cell):
        return Cell(None, MISSING, prev.note + " for the earlier year", prev.needs)
    if cur[1] <= 0 or prev[1] <= 0:
        return _nm("shares outstanding must be above zero")
    return _growth(cur[0] / cur[1], prev[0] / prev[1], what)


def eps_growth(d, i):
    return _per_share(d, i, NI, "EPS")


def dps_growth(d, i):
    return _per_share(d, i, DIV, "the dividend per share")


def _margin(d, i, *num_lines):
    v = _need(d, i, *num_lines, REV)
    if isinstance(v, Cell):
        return v
    if v[-1] <= 0:
        return _nm("revenue is zero or negative")
    return Cell(sum(v[:-1]) / v[-1])


def gross_margin(d, i):
    return _margin(d, i, GP)


def ebitda_margin(d, i):
    return _margin(d, i, EBIT, DA)


def ebit_margin(d, i):
    return _margin(d, i, EBIT)


def net_margin(d, i):
    return _margin(d, i, NI)


def effective_tax_rate(d, i):
    v = _need(d, i, TAX, EBT)
    if isinstance(v, Cell):
        return v
    if v[1] <= 0:
        return _nm("pre-tax loss or zero")
    return Cell(v[0] / v[1])


def _over_average(d, i, num_line, bal_line, what):
    v = _need(d, i, num_line, bal_line)
    if isinstance(v, Cell):
        return v
    avg, closing = _avg(d, bal_line, i)
    if avg <= 0:
        return _nm(f"{what} is zero or negative")
    return _cell(v[0] / avg, closing)


def roe(d, i):
    return _over_average(d, i, NI, EQ, "book value of equity")


def roa(d, i):
    return _over_average(d, i, NI, TA, "total assets")


def tax_burden(d, i):
    v = _need(d, i, NI, EBT)
    if isinstance(v, Cell):
        return v
    if v[1] <= 0:
        return _nm("pre-tax loss or zero")
    return Cell(v[0] / v[1])


def interest_burden(d, i):
    v = _need(d, i, EBT, EBIT)
    if isinstance(v, Cell):
        return v
    if v[1] <= 0:
        return _nm("operating loss or zero EBIT")
    return Cell(v[0] / v[1])


def equity_multiplier(d, i):
    v = _need(d, i, TA, EQ)
    if isinstance(v, Cell):
        return v
    (ta, c1), (eq, c2) = _avg(d, TA, i), _avg(d, EQ, i)
    if eq <= 0:
        return _nm("book value of equity is zero or negative")
    return _cell(ta / eq, c1 or c2)


def asset_turnover(d, i):
    return _over_average(d, i, REV, TA, "total assets")


def dso(d, i):
    v = _need(d, i, REC, REV)
    if isinstance(v, Cell):
        return v
    if v[1] <= 0:
        return _nm("revenue is zero or negative")
    avg, closing = _avg(d, REC, i)
    return _cell(avg / v[1] * 365, closing)


def _cogs_days(d, i, line):
    v = _need(d, i, line, REV, GP)
    if isinstance(v, Cell):
        return v
    cogs = v[1] - v[2]
    if cogs <= 0:
        return _nm("cost of sales (revenue - gross profit) is zero or negative")
    avg, closing = _avg(d, line, i)
    return _cell(avg / cogs * 365, closing)


def dio(d, i):
    return _cogs_days(d, i, INV)


def dpo(d, i):
    return _cogs_days(d, i, PAY)


def cash_conversion_cycle(d, i):
    parts = (dso(d, i), dio(d, i), dpo(d, i))
    for p in parts:
        if not p.has_value:
            return p
    return _cell(parts[0].value + parts[1].value - parts[2].value, any(p.status == CLOSING for p in parts))


def _over_cl(d, i, *num_lines):
    v = _need(d, i, *num_lines, CL)
    if isinstance(v, Cell):
        return v
    if v[-1] <= 0:
        return _nm("current liabilities are zero or negative")
    return Cell(sum(v[:-1]) / v[-1])


def current_ratio(d, i):
    return _over_cl(d, i, CA)


def quick_ratio(d, i):
    return _over_cl(d, i, CASH, REC)


def debt_to_equity(d, i):
    v = _need(d, i, DEBT, EQ)
    if isinstance(v, Cell):
        return v
    if v[1] <= 0:
        return _nm("book value of equity is zero or negative")
    return Cell(v[0] / v[1])


def net_debt_to_ebitda(d, i):
    v = _need(d, i, DEBT, CASH, EBIT, DA)
    if isinstance(v, Cell):
        return v
    ebitda = v[2] + v[3]
    if ebitda <= 0:
        return _nm("EBITDA is zero or negative")
    return Cell((v[0] - v[1]) / ebitda)


def interest_coverage(d, i):
    v = _need(d, i, EBIT, INT)
    if isinstance(v, Cell):
        return v
    if v[1] == 0:
        return _nm("no interest expense")
    if v[1] < 0:
        return _nm("interest expense entered as a negative number")
    return Cell(v[0] / v[1])


def _over_ni(d, i, value_fn, *lines):
    v = _need(d, i, *lines, NI)
    if isinstance(v, Cell):
        return v
    if v[-1] <= 0:
        return _nm("loss year (net income zero or negative)")
    return Cell(value_fn(*v[:-1]) / v[-1])


def ocf_to_net_income(d, i):
    return _over_ni(d, i, lambda o: o, OCF)


def free_cash_flow(d, i):
    v = _need(d, i, OCF, CAPEX)
    return v if isinstance(v, Cell) else Cell(v[0] - v[1])


def fcf_to_net_income(d, i):
    return _over_ni(d, i, lambda o, c: o - c, OCF, CAPEX)


def capex_to_da(d, i):
    v = _need(d, i, CAPEX, DA)
    if isinstance(v, Cell):
        return v
    if v[1] <= 0:
        return _nm("depreciation & amortisation is zero or negative")
    return Cell(v[0] / v[1])


def accrual_ratio(d, i):
    v = _need(d, i, NI, OCF, TA)
    if isinstance(v, Cell):
        return v
    avg, closing = _avg(d, TA, i)
    if avg <= 0:
        return _nm("total assets are zero or negative")
    return _cell((v[0] - v[1]) / avg, closing)


def payout_ratio(d, i):
    return _over_ni(d, i, lambda x: x, DIV)


def retention_ratio(d, i):
    p = payout_ratio(d, i)
    return Cell(1 - p.value) if p.has_value else p


def sustainable_growth(d, i):
    b, r = retention_ratio(d, i), roe(d, i)
    for x in (b, r):
        if not x.has_value:
            return x
    return _cell(b.value * r.value, r.status == CLOSING)


CALC = {f.__name__: f for f in (
    revenue_growth, revenue_cagr, eps_growth, dps_growth,
    gross_margin, ebitda_margin, ebit_margin, net_margin, effective_tax_rate,
    roe, roa, tax_burden, interest_burden, equity_multiplier,
    asset_turnover, dso, dio, dpo, cash_conversion_cycle,
    current_ratio, quick_ratio,
    debt_to_equity, net_debt_to_ebitda, interest_coverage,
    ocf_to_net_income, free_cash_flow, fcf_to_net_income, capex_to_da, accrual_ratio,
    payout_ratio, retention_ratio, sustainable_growth)}


# ---------------- results ----------------
@dataclass
class RatioResult:
    id: str
    family: str
    label: str
    unit: str
    formula: str
    meaning: str
    cells: list                # one Cell per year, in year order
    trend: str | None = None   # rising | stable | falling | None (fewer than two values)
    needs: tuple = ()          # lines missing in at least one year

    @property
    def latest(self) -> Cell | None:
        """The last year with a value, or None."""
        return next((c for c in reversed(self.cells) if c.has_value), None)


@dataclass
class Fundamentals:
    years: tuple
    ratios: dict               # id -> RatioResult, in settings order
    warnings: list = field(default_factory=list)
    has_data: bool = False
    data: Data | None = None

    def family(self, fid: str) -> list:
        return [r for r in self.ratios.values() if r.family == fid]

    def dupont(self) -> list[dict]:
        """Per year with every factor available: the 5 factors, the 3- and 5-step products, and ROE."""
        out = []
        for i, y in enumerate(self.years):
            f = {k: self.ratios[k].cells[i] for k in
                 ("tax_burden", "interest_burden", "ebit_margin", "asset_turnover", "equity_multiplier", "net_margin",
                  "roe")}
            if not all(c.has_value for c in f.values()):
                continue
            v = {k: c.value for k, c in f.items()}
            out.append({"year": y, **v,
                        "three_step": v["net_margin"] * v["asset_turnover"] * v["equity_multiplier"],
                        "five_step": v["tax_burden"] * v["interest_burden"] * v["ebit_margin"] * v["asset_turnover"]
                        * v["equity_multiplier"],
                        "closing_only": any(c.status == CLOSING for c in f.values())})
        return out


def trend_points(cells: list) -> list:
    """The values a trend is based on: all years with a value, or, when at least two are on average balances, only
    those (like-for-like)."""
    vals = [c for c in cells if c.has_value]
    averaged = [c for c in vals if c.status == OK]
    return averaged if len(averaged) >= 2 else vals


def trend_of(cells: list, unit: str, st: Settings) -> str | None:
    vals = trend_points(cells)
    if len(vals) < 2:
        return None
    first, last = vals[0].value, vals[-1].value
    change = last - first
    if unit == "pct":
        stable = abs(change) * 100 <= st.stable_pp + 1e-12
    else:
        base = max(abs(first), abs(last))
        stable = base == 0 or abs(change) <= st.stable_rel * base + 1e-12
    return "stable" if stable else ("rising" if change > 0 else "falling")


def _sign_warnings(d: Data, st: Settings) -> list[str]:
    out = []
    for line, vals in d.values.items():
        for y, v in zip(st.years, vals):
            if v is None:
                continue
            if line == SH and v <= 0:
                out.append(f"{line}, {y}: {v:,.0f}. Shares outstanding must be above zero.")
            elif v < 0 and line not in st.may_be_negative:
                out.append(f"{line}, {y}: {v:,.2f} is negative. Amounts are entered as positive numbers; the ratios "
                           "use the figure as entered, so check the sign.")
    out += [f"'{n}' is not one of the table's lines, so no ratio uses it." for n in d.unknown]
    out += [f"'{n}' appears more than once; only the first row is used." for n in d.duplicates]
    return out


def is_financial_institution(facts: dict | None) -> bool:
    """Module 4's answer (asset_type) says the company is a bank or insurer."""
    return (facts or {}).get("asset_type") == "financial_institution"


def _masked(d: Data, excluded: dict) -> Data:
    """A copy of the figures with the excluded years blanked (for ratios only; the table itself is unchanged)."""
    m = object.__new__(Data)
    m.years, m.unknown, m.duplicates = d.years, d.unknown, d.duplicates
    m.values = {k: [None if i in excluded else v for i, v in enumerate(vals)] for k, vals in d.values.items()}
    return m


def analyse_history(rows: list[dict], st: Settings | None = None, financial_institution: bool = False,
                    excluded: dict | None = None) -> Fundamentals:
    """excluded: {year column index: reason}, years the analyst chose to leave out (Company data, decisions C5 and
    C6). Their ratios become n/m with the reason, and so does any ratio in another year that needed them (growth,
    averages); trends then use the remaining years only. The figures themselves are never changed."""
    st = st or load_settings()
    d = Data(rows, st)
    dm = _masked(d, excluded) if excluded else d
    ratios = {}
    for spec in st.ratios:
        fn = CALC[spec["id"]]
        cells = [fn(dm, i) for i in range(len(st.years))]
        if excluded:
            full = [fn(d, i) for i in range(len(st.years))]
            dep = "needs a year you left out (Company data, decisions C5 and C6)"
            cells = [(_nm(excluded[i]) if i in excluded else
                      _nm(dep) if c.status == MISSING and f.status != MISSING else c)
                     if c.status != NA or i in excluded else c for i, (c, f) in enumerate(zip(cells, full))]
        needs = tuple(dict.fromkeys(n for c in cells for n in c.needs))
        if financial_institution and spec["id"] in st.fi_not_meaningful:
            cells = [c if c.status == NA else _nm(st.fi_reason) for c in cells]
            needs = ()
        trend = None if spec["id"] == "revenue_cagr" else trend_of(cells, spec["unit"], st)
        ratios[spec["id"]] = RatioResult(spec["id"], spec["family"], spec["label"], spec["unit"], spec["formula"],
                                         spec["meaning"], cells, trend, needs)
    notes = [st.fi_note] if financial_institution and st.fi_not_meaningful and d.any() else []
    return Fundamentals(st.years, ratios, notes + _sign_warnings(d, st), d.any(), d)


# ---------------- the shared table's rows ----------------
SAMPLE_PATH = CONFIG_PATH.parent / "sample_history.yaml"
SAMPLE_NOTE = "fictional practice figures"


def blank_rows(st: Settings | None = None) -> list[dict]:
    st = st or load_settings()
    return [{"Line item": n} for n in st.lines]


def with_all_lines(rows: list[dict], st: Settings | None = None) -> list[dict]:
    """The user's rows, then a blank row for each standard line not yet present (old 11-line cases gain the 10 new
    lines). Nothing the user entered is changed or reordered."""
    st = st or load_settings()
    have = {str(r.get("Line item") or "").strip().lower() for r in rows or []}
    return list(rows or []) + [{"Line item": n} for n in st.lines if n.lower() not in have]


def sample_rows(st: Settings | None = None) -> tuple[list[dict], dict]:
    """The fictional practice figures as table rows (tagged 'Illustrative assumption'), and their title and units."""
    st = st or load_settings()
    raw = yaml.safe_load(SAMPLE_PATH.read_text(encoding="utf-8"))
    rows = []
    for name in st.lines:
        vals = raw["lines"].get(name) or [None] * len(st.years)
        rows.append({"Line item": name, **dict(zip(st.years, vals)), "Provenance": "Illustrative assumption",
                     "Note": SAMPLE_NOTE})
    return rows, {"title": raw["title"], "units": raw["units"]}


# ---------------- Module 7's short summary (the three ratios it always showed) ----------------
def module7_summary(rows: list[dict], st: Settings | None = None) -> list[tuple]:
    """Revenue CAGR, latest EBIT margin and operating cash flow / net income summed over the years: the same three
    ratios Module 7 showed before stage FA. One correction: the CAGR now counts the years between the first and last
    revenue entered (before, a blank year in between shortened the period)."""
    st = st or load_settings()
    d = Data(rows, st)
    out = []
    last = len(st.years) - 1
    cagr = revenue_cagr(d, next((k for k in range(last, -1, -1) if d.get(REV, k) is not None), last))
    if cagr.has_value:
        out.append(("Revenue growth (CAGR)", f"{cagr.value:.1%}", "Average annual growth over the years entered"))
    rev, ebit = d.get(REV, last), d.get(EBIT, last)
    if rev and ebit is not None:
        out.append(("EBIT margin (latest)", f"{ebit / rev:.1%}", "Operating profit per unit of revenue"))
    pairs = [(d.get(NI, k), d.get(OCF, k)) for k in range(len(st.years))]
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None and a]
    if pairs:
        ratio = sum(b for _, b in pairs) / sum(a for a, _ in pairs)
        out.append(("Operating cash flow / net income", f"{ratio:.2f}",
                    "Below 1 for several years can signal accrual-driven earnings (Module 5, check C1)"))
    return out
