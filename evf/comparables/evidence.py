"""Comparable companies, the evidence for a premium or discount (stage A4b, docs/24 sections 6 and 7).

Evidence only: nothing here changes a value. The analyst sets the premium, and the benchmark, with reasons; these
functions show what the figures say about them.
  * side_by_side: the company against each peer and the peer median on the curriculum's drivers of a multiple
    (growth, ROE, margins, leverage), with the direction each difference usually pushes the multiple.
  * justified: the multiple the case's own r, g, ROE, payout and margin imply (the forecasted-fundamentals approach).
  * regression: the peer multiple on one driver, only with enough peers (K7), with Book 1's cautions.
  * peers_history: the fetched peers' multiples at their past year ends against today (K8).
  * normalised_eps: average EPS and average ROE x current book value per share, for cyclical earnings (K9).

Peer ratios use the same functions as page 11 (evf/fundamentals/ratios.py): a fetched peer's frozen statements are
laid out as a page 11 table; a typed peer's figures give its latest-year ratios. Non-UI: never imports Streamlit.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field

from evf.comparables import model as CM
from evf.fundamentals import ratios as FR

ALL = frozenset(CM.MULTIPLES)


@dataclass(frozen=True)
class Driver:
    id: str
    label: str
    unit: str                  # pct (stored as a fraction) | times | money
    ratio: str | None          # page 11 ratio id
    higher: str | None         # what a higher value usually does to the multiple: "raises" | "lowers" | None
    applies: frozenset         # the multiples for which the curriculum names this driver
    note: str = ""


DRIVERS = (
    Driver("growth", "Revenue growth (compound, years on file)", "pct", "revenue_cagr", "raises", ALL,
           "higher expected growth raises every multiple"),
    Driver("eps_growth", "EPS growth (latest year)", "pct", "eps_growth", "raises", ALL,
           "one year of EPS growth is noisy: read it with the compound revenue growth"),
    Driver("roe", "Return on equity", "pct", "roe", "raises", frozenset({"P/B"}),
           "justified P/B = (ROE - g) / (r - g): a higher ROE raises P/B"),
    Driver("net_margin", "Net margin", "pct", "net_margin", "raises", frozenset({"P/S"}),
           "justified P/S rises with the net margin"),
    Driver("ebitda_margin", "EBITDA margin", "pct", "ebitda_margin", "raises", frozenset({"EV/Sales"}),
           "EV/Sales rises with the EBITDA margin"),
    Driver("de", "Debt to equity", "times", "debt_to_equity", "lowers", ALL,
           "more debt means more risk for shareholders, a higher r and a lower multiple"),
    Driver("size", "Market value (millions)", "money", None, None, frozenset(),
           "context only: size is not a driver in the formulas"),
)
BY_ID = {d.id: d for d in DRIVERS}
REG_DRIVER = {"P/E": "eps_growth", "P/B": "roe", "P/S": "net_margin", "EV/EBITDA": "growth", "EV/Sales": "ebitda_margin"}
IN_LINE = 0.10                 # within 10% of the median (relative) reads as "in line"


def fmt(v, unit: str) -> str:
    if v is None:
        return "-"
    if unit == "pct":
        return f"{v * 100:,.1f}%"
    if unit == "times":
        return f"{v:,.2f}x"
    return f"{v:,.0f}"


# ---------------- ratios for a peer and for the company ----------------
def snapshot_rows(raw: dict) -> list[dict]:
    """A fetched peer's frozen statements laid out as a page 11 table (millions of the statement currency)."""
    from evf.data.draft import _line, _years
    from evf.data.settings import load_settings as data_settings
    dst, fa = data_settings(), FR.load_settings()
    yrs = _years(raw, dst)[-len(fa.years):]
    cols = list(fa.years)[-len(yrs):] if yrs else []
    rows = []
    for line in fa.lines:
        if line not in dst.lines:
            continue
        cells = {}
        for col, yr in zip(cols, yrs):
            v = _line(raw, dst, line, yr)[0]
            cells[col] = None if v is None else v / 1e6
        rows.append({"Line item": line, **cells})
    return rows


def _latest(fa: FR.Fundamentals, rid: str):
    rr = fa.ratios.get(rid)
    cell = rr.cells[-1] if rr and rr.cells else None
    return cell.value if cell is not None and cell.has_value else None


def _from_history(fa: FR.Fundamentals) -> dict:
    return {d.id: _latest(fa, d.ratio) for d in DRIVERS if d.ratio}


def peer_metrics(peer: dict) -> dict:
    parts = peer.get("parts") or {}
    snap = peer.get("snapshot")
    if snap:
        out = _from_history(FR.analyse_history(snapshot_rows(snap)))
    else:
        n = CM.num
        ni, book, sales = n(parts.get("net_income")), n(parts.get("book")), n(parts.get("sales"))
        ebitda, debt = n(parts.get("ebitda")), n(parts.get("debt"))
        out = {"growth": None if n(parts.get("sales_growth")) is None else n(parts["sales_growth"]) / 100,
               "eps_growth": None if n(parts.get("eps_growth")) is None else n(parts["eps_growth"]) / 100,
               "roe": ni / book if ni is not None and book and book > 0 else None,
               "net_margin": ni / sales if ni is not None and sales and sales > 0 else None,
               "ebitda_margin": ebitda / sales if ebitda is not None and sales and sales > 0 else None,
               "de": debt / book if debt is not None and book and book > 0 else None}
    out["size"] = CM.market_value(parts)
    return out


def company_history(case) -> FR.Fundamentals | None:
    if not any(FR.as_number(r.get(y)) is not None for r in case.historicals or [] for y in FR.load_settings().years):
        return None
    from evf.data.importer import history_exclusions
    return FR.analyse_history(case.historicals, financial_institution=FR.is_financial_institution(case.facts),
                              excluded=history_exclusions(case) or None)


def company_metrics(case) -> dict:
    fa = company_history(case)
    out = _from_history(fa) if fa else {d.id: None for d in DRIVERS if d.ratio}
    price = case.facts.get("market_price")
    sh = fa.data.get(FR.SH, len(fa.years) - 1) if fa else None
    out["size"] = price * sh if isinstance(price, (int, float)) and sh else None
    return out


# ---------------- side by side ----------------
@dataclass
class SideRow:
    driver: Driver
    company: float | None
    median: float | None
    peers: list                # [(name, value)]
    position: str              # above | below | in line | -
    pushes: str                # towards a premium | towards a discount | neutral | not a driver of this multiple | -


def side_by_side(case, mtype: str) -> list[SideRow]:
    rows = CM.used_rows(CM.table(case, mtype))
    by_id = {p.get("id"): p for p in CM.peers(case, mtype)[0]}
    pm = {r.id: peer_metrics(by_id.get(r.id) or {}) for r in rows}
    co = company_metrics(case)
    out = []
    for d in DRIVERS:
        vals = [(r.name, pm[r.id].get(d.id)) for r in rows]
        have = [v for _, v in vals if v is not None]
        med = statistics.median(have) if have else None
        cv = co.get(d.id)
        if cv is None or med is None:
            pos = "-"
        elif abs(cv - med) <= IN_LINE * abs(med):
            pos = "in line"
        else:
            pos = "above" if cv > med else "below"
        if not d.higher or mtype not in d.applies:
            push = "not a driver of this multiple" if d.higher else "-"
        elif pos in ("above", "below"):
            up = (pos == "above") == (d.higher == "raises")
            push = "towards a premium" if up else "towards a discount"
        else:
            push = "neutral" if pos == "in line" else "-"
        out.append(SideRow(d, cv, med, vals, pos, push))
    return out


def direction_counts(rows: list[SideRow]) -> tuple[int, int]:
    return (sum(1 for r in rows if r.pushes == "towards a premium"),
            sum(1 for r in rows if r.pushes == "towards a discount"))


# ---------------- justified multiple from the case's own inputs ----------------
@dataclass
class Justified:
    mtype: str
    value: float | None
    formula: str
    inputs: list = field(default_factory=list)      # [(name, value text, source)]
    why: str = ""


def _param(case, m: str, key: str):
    from evf.analysis import method_inputs
    if not (case.selection or {}).get(m, {}).get("selected"):
        return None, ""
    mode, raw, _ = method_inputs(case, m)
    v = CM.num((raw.get(key) or {}).get("value"))
    return (None, "") if v is None else (v / 100.0, mode)


def _first(case, options: list[tuple[str, str]]):
    from evf.calcs import registry as R
    for m, key in options:
        v, mode = _param(case, m, key)
        if v is not None:
            return v, f"Module 7, {R.CALCULATORS[m].title}: {R.input_label(m, mode, key)}"
    return None, ""


def justified(case, mtype: str) -> Justified:
    basis = CM.company(case).basis
    trailing = basis == "trailing"
    if mtype in CM.EV_TYPES:
        return Justified(mtype, None, "", why="no simple justified form in the curriculum for an enterprise-value "
                                              "multiple: the FCFF value is its intrinsic counterpart")
    r, r_src = _first(case, [("ri", "r"), ("ddm", "r"), ("fcfe", "r")])
    g, g_src = _first(case, [("ddm", "g"), ("ri", "g")])
    if g is None:
        g, g_src = _first(case, [("ddm", "g2"), ("fcfe", "g2"), ("fcff", "g2")])
        if g is not None:
            g_src += " (long-term growth used as a single-stage rate)"
    fa = company_history(case)
    inputs = [("r", fmt(r, "pct"), r_src or "not on file"), ("g", fmt(g, "pct"), g_src or "not on file")]
    need = {"r": r, "g": g}
    if mtype == "P/B":
        roe, roe_src = _first(case, [("ri", "roe")])
        if roe is None and fa:
            roe, roe_src = _latest(fa, "roe"), "page 11, latest year"
        inputs.append(("ROE", fmt(roe, "pct"), roe_src or "not on file"))
        need["ROE"] = roe
        formula = "justified P/B = (ROE - g) / (r - g)"
    else:
        payout = _latest(fa, "payout_ratio") if fa else None
        inputs.append(("payout ratio", fmt(payout, "pct"), "page 11, latest year" if payout is not None else "not on file"))
        need["payout"] = payout
        if mtype == "P/E":
            formula = ("justified trailing P/E = payout x (1 + g) / (r - g)" if trailing
                       else "justified forward P/E = payout / (r - g)")
        else:
            margin = _latest(fa, "net_margin") if fa else None
            inputs.append(("net margin", fmt(margin, "pct"), "page 11, latest year" if margin is not None else "not on file"))
            need["margin"] = margin
            formula = ("justified trailing P/S = net margin x payout x (1 + g) / (r - g)" if trailing
                       else "justified forward P/S = net margin x payout / (r - g)")
    miss = [k for k, v in need.items() if v is None]
    if miss:
        return Justified(mtype, None, formula, inputs, "not on file: " + ", ".join(miss))
    if r <= g:
        return Justified(mtype, None, formula, inputs, "r is not above g: the formula is not defined")
    grow = (1 + g) if trailing else 1.0
    if mtype == "P/B":
        v = (need["ROE"] - g) / (r - g)
    elif mtype == "P/E":
        v = need["payout"] * grow / (r - g)
    else:
        v = need["margin"] * need["payout"] * grow / (r - g)
    return Justified(mtype, v, formula, inputs)


# ---------------- regression on one driver (K7) ----------------
@dataclass
class Regression:
    driver: Driver
    n: int
    slope: float | None = None          # change in the multiple per 1.00 of the driver (per 100 percentage points)
    intercept: float | None = None
    r2: float | None = None
    t: float | None = None
    company_x: float | None = None
    fitted: float | None = None
    why: str = ""


CAUTIONS = ("Few peers make the slope unreliable; the relationship shifts over time; drivers that move together "
            "(multicollinearity) blur each one's effect, which is why one driver is used (Book 1, multiple regression).")


def regression(case, mtype: str) -> Regression:
    d = BY_ID[REG_DRIVER[mtype]]
    rows = CM.used_rows(CM.table(case, mtype))
    by_id = {p.get("id"): p for p in CM.peers(case, mtype)[0]}
    pts = [(peer_metrics(by_id.get(r.id) or {}).get(d.id), r.multiple) for r in rows]
    pts = [(x, y) for x, y in pts if x is not None and y is not None]
    need = CM.load_settings().limits["min_regression_peers"]
    reg = Regression(d, len(pts), company_x=company_metrics(case).get(d.id))
    if len(pts) < need:
        reg.why = f"needs at least {need:g} usable peers with {d.label.lower()}; {len(pts)} have it (K7)"
        return reg
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    if sxx <= 0:
        reg.why = f"every peer has the same {d.label.lower()}"
        return reg
    b = sum((x - mx) * (y - my) for x, y in pts) / sxx
    a = my - b * mx
    sse = sum((y - a - b * x) ** 2 for x, y in pts)
    sst = sum((y - my) ** 2 for _, y in pts)
    reg.slope, reg.intercept = b, a
    reg.r2 = 1 - sse / sst if sst > 0 else None
    se = math.sqrt(sse / (n - 2) / sxx) if n > 2 else None
    reg.t = b / se if se else None
    if reg.company_x is not None:
        reg.fitted = a + b * reg.company_x
    return reg


# ---------------- the peers against their own history (K8) ----------------
@dataclass
class History:
    positions: list                     # ["latest year end", "1 year earlier", ...]
    rows: list                          # [(name, [multiple or None per position], today)]
    medians: list                       # peer median per position
    today: float | None                 # today's median of the same peers
    above_all: bool
    why: str = ""
    caveat: str = ("Approximate: past prices are Yahoo's adjusted closes (lowered for later dividends and splits), "
                   "shares are that year's reported average or count, and statements in another currency use "
                   "today's rate.")


def _close_on(prices: dict, day: str):
    ds = [d for d in sorted(prices or {}) if d <= day and prices[d] is not None]
    return prices[ds[-1]] if ds else None


def _year_parts(raw: dict, yr: str) -> dict:
    from evf.data.draft import _line, _val
    from evf.data.settings import load_settings as data_settings
    dst = data_settings()
    meta = raw.get("meta") or {}
    fin, cur = raw.get("statement_currency"), meta.get("currency")
    f = 1.0
    if fin and cur and fin != cur:
        if not raw.get("fx"):
            return {}
        f = raw["fx"]["rate"]

    def line(name):
        v = _line(raw, dst, name, yr)[0]
        return None if v is None else v * f / 1e6

    sh = next((v for v in (_val(raw, "Diluted Average Shares", yr), _val(raw, "Basic Average Shares", yr),
                           _line(raw, dst, "Shares outstanding", yr)[0]) if v), None)
    ebit, dep = line("EBIT"), line("Depreciation & amortisation")
    mi = _val(raw, "Minority Interest", yr)
    return {"price": _close_on((raw.get("prices") or {}).get("stock"), yr), "shares": None if sh is None else sh / 1e6,
            "net_income": line("Net income"), "book": line("Book value of equity"), "sales": line("Revenue"),
            "ebitda": ebit + dep if ebit is not None and dep is not None else None, "debt": line("Total debt"),
            "cash": line("Cash"), "minority": None if mi is None else mi * f / 1e6}


def peers_history(case, mtype: str) -> History | None:
    from evf.data.draft import _years
    from evf.data.settings import load_settings as data_settings
    k = int(CM.load_settings().limits["history_years"])
    rows = CM.used_rows(CM.table(case, mtype))
    by_id = {p.get("id"): p for p in CM.peers(case, mtype)[0]}
    fetched = [(r, by_id[r.id]["snapshot"]) for r in rows if (by_id.get(r.id) or {}).get("snapshot")]
    if not fetched:
        return None
    positions = ["latest year end"] + [f"{i} year{'s' if i > 1 else ''} earlier" for i in range(1, k)]
    out = []
    for r, raw in fetched:
        yrs = list(reversed(_years(raw, data_settings())))[:k]
        vals = [CM.compute(_year_parts(raw, y), mtype)[0] for y in yrs]
        out.append((r.name, vals + [None] * (k - len(vals)), r.multiple))
    meds = []
    for i in range(k):
        have = [v[i] for _, v, _ in out if v[i] is not None]
        meds.append(statistics.median(have) if have else None)
    today = statistics.median([t for _, _, t in out])
    past = [m for m in meds if m is not None]
    h = History(positions, out, meds, today, len(past) >= 2 and today > max(past))
    if len(past) < 2:
        h.why = "fewer than two past year ends could be valued"
    return h


# ---------------- normalised EPS for cyclical earnings (K9) ----------------
@dataclass
class Normalised:
    years: int
    average_eps: float | None
    average_roe: float | None
    bvps: float | None
    roe_eps: float | None
    latest_eps: float | None


def normalised_eps(case) -> Normalised | None:
    if case.facts.get("earnings_stability") != "cyclical":
        return None
    fa = company_history(case)
    if not fa:
        return None
    d = fa.data
    n = len(fa.years)
    eps = []
    for i in range(n):
        ni, sh = d.get(FR.NI, i), d.get(FR.SH, i)
        eps.append(ni / sh if ni is not None and sh and sh > 0 else None)
    have = [e for e in eps if e is not None]
    roes = [c.value for c in fa.ratios["roe"].cells if c.has_value]
    bv, sh = d.get(FR.EQ, n - 1), d.get(FR.SH, n - 1)
    bvps = bv / sh if bv is not None and sh and sh > 0 else None
    avg_roe = statistics.fmean(roes) if roes else None
    return Normalised(len(have), statistics.fmean(have) if have else None, avg_roe, bvps,
                      avg_roe * bvps if avg_roe is not None and bvps is not None else None, eps[-1])
