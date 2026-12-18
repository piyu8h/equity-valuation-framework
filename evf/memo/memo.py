"""The investment memo (stage A5a, docs/25): one page, facts printed by the app and opinions in fixed, structured
parts written by the analyst, with a rule-based checker. The app never writes a sentence of it (J6).

Where it lives: `case.memo` = {
    "claims":    [{"driver", "measure", "target", "unit", "by", "checked", "text", "at"}],   # 1-3 (L2)
    "difference": {"driver", "text", "at"},                                               # where you differ from the market
    "catalysts": [{"event", "date", "date_source", "claim", "at"}],
    "risks":     [{"driver", "text", "at"}],                                              # driver: a saved Bear driver (L5)
    "triggers":  [{"measure", "direction", "threshold", "unit", "by", "source", "at"}],
}
A claim's driver is "model:<scenario driver id>", "ratio:<page 11 ratio id>", "peer" or "other" (then `measure` names
it). The conclusion and the recommendation stay in Module 9 (case.interpretation), so they are stored once.

Non-UI: never imports Streamlit. The checker flags; it never rewrites (P8).
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "memo" / "memo.yaml"
FACT, ESTIMATE, OPINION, NOTE = "Fact", "Estimate", "Opinion", "Note"
PARTS = ("claims", "catalysts", "risks", "triggers")
DIRECTIONS = {"below": "falls below", "above": "rises above"}
YEAR = re.compile(r"(?<!\d)(19|20)\d{2}(?!\d)")          # FY2028, Mar-2028, 2028-03-31
DIGIT = re.compile(r"\d")

# Flag kinds (docs/25 section 4)
NOT_CHECKABLE, NO_DATE_SOURCE, NOT_TIED, VAGUE, TOO_LONG, INCOMPLETE, DIFFERS = (
    "not checkable", "no date source", "not tied to the model", "vague wording", "too long", "incomplete",
    "differs from your model")
# The fields a claim and a trigger keep (A5b: `why` explains a claim that differs from your own model, L4)
CLAIM_KEYS = ("driver", "measure", "target", "unit", "by", "checked", "text", "why")
TRIGGER_KEYS = ("measure", "direction", "threshold", "unit", "by", "source")
CATALYST_KEYS = ("event", "date", "date_source", "claim")
RISK_KEYS = ("driver", "text")


# ---------------- settings ----------------
@dataclass(frozen=True)
class Settings:
    limits: dict
    units: tuple
    vague: tuple
    fingerprint: str


def build_settings(raw: dict, data: bytes = b"") -> Settings:
    lim = dict((raw or {}).get("limits") or {})
    for k in ("max_claims", "max_items", "total_words", "sentence_words", "base_points", "base_relative_pct"):
        v = lim.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            raise ValueError(f"config/memo/memo.yaml: limits.{k} must be a positive number")
    vague = tuple(str(w).lower() for w in (raw.get("vague_words") or []))
    return Settings(lim, tuple(raw.get("units") or ()), vague, hashlib.sha256(data).hexdigest())


@lru_cache(maxsize=1)
def load_settings() -> Settings:
    data = CONFIG_PATH.read_bytes()
    return build_settings(yaml.safe_load(data) or {}, data)


# ---------------- storage ----------------
def memo(case) -> dict:
    if not isinstance(getattr(case, "memo", None), dict):
        case.memo = {}
    return case.memo


def items(case, part: str) -> list[dict]:
    return list(memo(case).get(part) or [])


def has_content(case) -> bool:
    m = memo(case)
    return any(m.get(p) for p in PARTS) or bool((m.get("difference") or {}).get("text"))


def now_iso() -> str:
    from evf.data.importer import now_iso as _now
    return _now()


def save_part(case, part: str, rows: list[dict], keys: tuple) -> None:
    """Store a part's rows, keeping each row's date unless that row changed (rows are matched by position)."""
    old = items(case, part)
    out = []
    for i, r in enumerate(rows):
        prev = old[i] if i < len(old) else {}
        new = {k: r.get(k) for k in keys}
        same = all(prev.get(k) == new.get(k) for k in keys)
        out.append({**new, "at": prev.get("at", "") if same else now_iso()})
    memo(case)[part] = out


def save_difference(case, driver: str | None, text: str) -> None:
    prev = memo(case).get("difference") or {}
    new = {"driver": driver, "text": (text or "").strip()}
    if prev.get("driver") != new["driver"] or prev.get("text", "") != new["text"]:
        memo(case)["difference"] = {**new, "at": now_iso()}


# ---------------- what a claim can be about ----------------
def driver_options(case) -> dict[str, str]:
    """id -> label for a claim's driver: the scenario drivers, the page 11 ratios, peer-relative, other."""
    from evf.fundamentals.ratios import load_settings as fa_settings
    from evf.scenarios import scenarios as S
    out = {f"model:{d.id}": f"Model: {d.label}" for d in S.DRIVERS}
    out.update({f"ratio:{r['id']}": f"Page 11: {r['label']}" for r in fa_settings().ratios})
    out["peer"] = "Peers: the company's multiple against the peer median"
    out["other"] = "Other (name the measure)"
    return out


def bear_options(case) -> dict[str, str]:
    """The saved Bear drivers a risk can be tied to (L5)."""
    from evf.scenarios import scenarios as S
    return {did: f"{S.BY_ID[did].label}: Bear {S.fmt(e['value'], S.BY_ID[did].unit)}"
            for did, e in (S.stored(case).get("bear") or {}).items() if did in S.BY_ID}


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if x != x else x


def _amount(v, unit) -> str:
    v = _num(v)
    if v is None:
        return "?"
    s = f"{v:,.2f}".rstrip("0").rstrip(".")          # at most two decimals; 17 stays 17
    if unit == "%":
        return f"{s}%"
    if unit == "x":
        return f"{s}x"
    return s + ("" if unit in (None, "", "amount") else f" {unit}")


def claim_line(case, c: dict, opts: dict | None = None) -> str:
    opts = opts or driver_options(case)
    what = c.get("measure") if c.get("driver") == "other" else opts.get(c.get("driver") or "", "").split(": ", 1)[-1]
    return (f"{what or 'measure not named'} reaches {_amount(c.get('target'), c.get('unit'))} by "
            f"{c.get('by') or 'no date'} (checked in: {c.get('checked') or 'not stated'}).")


def trigger_line(t: dict) -> str:
    return (f"{t.get('measure') or 'measure not named'} {DIRECTIONS.get(t.get('direction'), 'crosses')} "
            f"{_amount(t.get('threshold'), t.get('unit'))} by {t.get('by') or 'no date'} "
            f"(watch: {t.get('source') or 'source not stated'}).")


# ---------------- the facts strip (printed by the app) ----------------
@dataclass
class FactLine:
    item: str
    value: str
    label: str
    source: str


def facts(case, an=None) -> list[FactLine]:
    from evf.comparables import model as CM
    from evf.scenarios import implied as IM
    from evf.scenarios import scenarios as S
    f, it = case.facts or {}, case.interpretation or {}
    cur = f.get("currency") or ""
    out = []
    pt, price = it.get("point_estimate"), f.get("market_price")
    if isinstance(pt, (int, float)):
        rng = (f", range {it['range_low']:,.2f} to {it['range_high']:,.2f}"
               if isinstance(it.get("range_low"), (int, float)) and isinstance(it.get("range_high"), (int, float)) else "")
        out.append(FactLine("Concluded value per share", f"{cur} {pt:,.2f}{rng}".strip(), ESTIMATE,
                            f"Module 8 ({it.get('approach_label') or it.get('approach') or 'approach not stated'})"))
    if isinstance(price, (int, float)):
        out.append(FactLine("Market price", f"{cur} {price:,.2f} on {f.get('market_price_date') or 'date not stated'}"
                            .strip(), FACT, f.get("market_price_source") or "source not stated"))
    if isinstance(pt, (int, float)) and isinstance(price, (int, float)) and price:
        out.append(FactLine("Value against price", f"{pt / price - 1:+.1%}", ESTIMATE,
                            "perceived mispricing = actual mispricing + valuation error (R17 p1)"))
    if an is not None:
        prim = [o for o in an.valued() if o.role == "primary"]
        for o in prim[:2]:
            out.append(FactLine(f"Primary method: {o.title}", f"{cur} {o.adjusted_value:,.2f}".strip(), ESTIMATE,
                                "Module 7"))
    rows = [r for r in IM.implied(case) if r.implied is not None]
    rows = [r for r in rows if r.role == "primary"] or rows
    for r in rows[:2]:
        out.append(FactLine(f"The price implies ({r.title})", f"{r.label} {S.fmt(r.implied, r.unit)}; you assume "
                            f"{S.fmt(r.base, r.unit)}", ESTIMATE, "A3b, what the price implies"))
    for mv in (S.values(case) if S.has_values(case) else []):
        if mv.role == "primary" and (mv.values.get("bear") is not None or mv.values.get("bull") is not None):
            v = mv.values
            out.append(FactLine(f"Bear / Base / Bull ({mv.title})", " / ".join(
                "-" if v.get(k) is None else f"{v[k]:,.2f}" for k in ("bear", "base", "bull")), ESTIMATE,
                "A3a scenarios"))
    if CM.in_use(case):
        mode = CM.mode_of(case)
        stt = CM.stats([r.multiple for r in CM.used_rows(CM.table(case, mode))])
        name, _, _ = CM.benchmark(case)
        pct, _, _ = CM.premium(case)
        if stt.n:
            out.append(FactLine(f"Peers' {CM.BENCHMARKS[name]} {mode}", f"{CM.fmt_multiple(stt.get(name))} across "
                                f"{stt.n} peers; your premium {pct:+g}%", ESTIMATE, "A4 comparables"))
    return out


def difference_options(case) -> dict[str, str]:
    """The drivers the price implies a value for (A3b): what 'where you differ from the market' is about."""
    from evf.scenarios import implied as IM
    from evf.scenarios import scenarios as S
    out = {}
    for r in IM.implied(case):
        if r.implied is not None:
            out.setdefault(f"{r.method}:{r.driver}", f"{r.label} ({r.title}): the price implies "
                           f"{S.fmt(r.implied, r.unit)}, you assume {S.fmt(r.base, r.unit)}")
    return out


# ---------------- the checker (L3) ----------------
@dataclass
class Flag:
    part: str          # "Claim 1", "Trigger 2", "Memo"
    kind: str
    text: str


def words(text) -> int:
    return len(str(text or "").split())


def vague_found(text: str, st: Settings | None = None) -> list[str]:
    """Vague words in a sentence that has no number in it."""
    st = st or load_settings()
    t = str(text or "")
    if not t.strip() or DIGIT.search(t):
        return []
    low = t.lower()
    return [w for w in st.vague if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", low)]


def has_year(text) -> bool:
    return bool(YEAR.search(str(text or "")))


def user_words(case) -> int:
    m = memo(case)
    n = words((m.get("difference") or {}).get("text"))
    for c in m.get("claims") or []:
        n += words(c.get("text")) + words(c.get("measure")) + words(c.get("checked")) + words(c.get("why"))
    for c in m.get("catalysts") or []:
        n += words(c.get("event")) + words(c.get("date_source"))
    for r in m.get("risks") or []:
        n += words(r.get("text"))
    for t in m.get("triggers") or []:
        n += words(t.get("measure")) + words(t.get("source"))
    return n


def check(case) -> list[Flag]:
    st = load_settings()
    lim = st.limits
    out: list[Flag] = []

    def sentence(part, text):
        if words(text) > lim["sentence_words"]:
            out.append(Flag(part, TOO_LONG, f"{words(text)} words; at most {lim['sentence_words']:g}."))
        vg = vague_found(text, st)
        if vg:
            out.append(Flag(part, VAGUE, f"'{', '.join(vg)}' with no number: say how much, or by when."))

    claims = items(case, "claims")
    if not claims:
        out.append(Flag("Thesis", INCOMPLETE, "No claim yet: at least one claim with a number and a date (L2)."))
    for i, c in enumerate(claims, 1):
        p = f"Claim {i}"
        miss = [name for name, ok in (("a driver", c.get("driver")),
                                      ("the measure's name", c.get("driver") != "other" or (c.get("measure") or "").strip()),
                                      ("a target number", _num(c.get("target")) is not None),
                                      ("a date with its year", has_year(c.get("by")))) if not ok]
        if miss:
            out.append(Flag(p, NOT_CHECKABLE, "needs " + ", ".join(miss) + "."))
        if not (c.get("checked") or "").strip():
            out.append(Flag(p, INCOMPLETE, "say where a reviewer will find the outcome (Checked against)."))
        sentence(p, c.get("text"))
        mv = model_view(case, c)
        if mv.differs and not (c.get("why") or "").strip():
            out.append(Flag(p, DIFFERS, mv.differs + " Say which it is: a mistake, or upside your model leaves out "
                            "(the 'why' column)."))
        sentence(p, c.get("why"))

    diff = memo(case).get("difference") or {}
    if difference_options(case) and not (diff.get("text") or "").strip():
        out.append(Flag("Where you differ from the market", INCOMPLETE,
                        "the price implies a different value for a driver: say which one you disagree on, and why."))
    sentence("Where you differ from the market", diff.get("text"))

    for i, c in enumerate(items(case, "catalysts"), 1):
        p = f"Catalyst {i}"
        if not has_year(c.get("date")):
            out.append(Flag(p, NOT_CHECKABLE, "needs an expected date with its year (a month or quarter is enough)."))
        if not (c.get("date_source") or "").strip():
            out.append(Flag(p, NO_DATE_SOURCE, "say where the date comes from (company calendar, regulator, results "
                                                "date)."))
        sentence(p, c.get("event"))

    bear = bear_options(case)
    for i, r in enumerate(items(case, "risks"), 1):
        p = f"Risk {i}"
        if not bear:
            out.append(Flag(p, NOT_TIED, "no Bear case is saved (Module 7, Scenarios): a risk needs a Bear number."))
        elif r.get("driver") not in bear:
            out.append(Flag(p, NOT_TIED, "choose the saved Bear driver this risk works through (L5)."))
        sentence(p, r.get("text"))

    triggers = items(case, "triggers")
    if not triggers:
        out.append(Flag("What would change your mind", INCOMPLETE, "no trigger yet: at least one measurable trigger."))
    for i, t in enumerate(triggers, 1):
        p = f"Trigger {i}"
        miss = [name for name, ok in (("a measure", (t.get("measure") or "").strip()),
                                      ("above or below", t.get("direction") in DIRECTIONS),
                                      ("a threshold number", _num(t.get("threshold")) is not None),
                                      ("a date with its year", has_year(t.get("by")))) if not ok]
        if miss:
            out.append(Flag(p, NOT_CHECKABLE, "needs " + ", ".join(miss) + "."))
        if not (t.get("source") or "").strip():
            out.append(Flag(p, INCOMPLETE, "say where you will watch it (Source to watch)."))
        sentence(p, t.get("measure"))

    n = user_words(case)
    if n > lim["total_words"]:
        out.append(Flag("Memo", TOO_LONG, f"{n} words of your text; one page is at most {lim['total_words']:g}."))
    return out


# ---------------- the model check (A5b, L4) ----------------
# Which model driver and which page 11 ratio describe the same thing, and the peer driver (A4b) for each.
MODEL_RATIO = {"growth": "revenue_growth", "roe": "roe"}
RATIO_MODEL = {v: k for k, v in MODEL_RATIO.items()}
RATIO_PEER = {"revenue_growth": "growth", "revenue_cagr": "growth", "eps_growth": "eps_growth", "roe": "roe",
              "net_margin": "net_margin", "ebitda_margin": "ebitda_margin", "debt_to_equity": "de"}
UNIT_OF = {"pct": "%", "count": "years", "times": "x", "days": "days", "money": "amount"}


@dataclass
class ModelView:
    """What your own case says about a claim's driver, in the claim's units (percent as typed: 8 = 8%)."""
    unit: str | None = None          # the driver's unit: %, x, days, years, amount
    base: float | None = None
    base_note: str = ""              # "your Module 7 input", "latest year on page 11"
    bear: float | None = None
    bull: float | None = None
    hist_low: float | None = None
    hist_high: float | None = None
    hist_years: int = 0
    peer_median: float | None = None
    peer_note: str = ""
    differs: str = ""                # why the claim differs from the model, or "" when it agrees or cannot be compared
    agrees: str = ""                 # "inside your Bear-Bull range", "within tolerance of Base", "" when not compared

    def lines(self) -> list[str]:
        f = lambda v: _amount(v, self.unit)      # noqa: E731
        out = []
        if self.base is not None:
            out.append(f"Base {f(self.base)} ({self.base_note})")
        if self.bear is not None or self.bull is not None:
            out.append(f"Bear {f(self.bear) if self.bear is not None else '-'}, Bull "
                       f"{f(self.bull) if self.bull is not None else '-'}")
        if self.hist_low is not None:
            out.append(f"history {f(self.hist_low)} to {f(self.hist_high)} ({self.hist_years} years, page 11)")
        if self.peer_median is not None:
            out.append(f"peer median {f(self.peer_median)} ({self.peer_note})")
        return out


def _ratio_history(case, rid: str):
    """(values in the claim's units, years) of a page 11 ratio, with its unit."""
    from evf.fundamentals.ratios import load_settings as fa_settings
    from evf.scenarios import scenarios as S
    unit = next((r["unit"] for r in fa_settings().ratios if r["id"] == rid), None)
    try:
        fa, _ = S.history(case)
    except Exception:  # noqa: BLE001  (no history on file)
        return [], [], unit
    r = fa.ratios.get(rid)
    if r is None:
        return [], [], unit
    pairs = [(c.value * (100 if unit == "pct" else 1), y) for c, y in zip(r.cells, fa.years) if c.has_value]
    return [v for v, _ in pairs], [y for _, y in pairs], unit


def _peer_median(case, peer_id: str | None):
    if not peer_id:
        return None, ""
    from evf.comparables import evidence as CE
    from evf.comparables import model as CM
    if not CM.in_use(case):
        return None, ""
    try:
        row = next((r for r in CE.side_by_side(case, CM.mode_of(case)) if r.driver.id == peer_id), None)
    except Exception:  # noqa: BLE001
        return None, ""
    if row is None or row.median is None:
        return None, ""
    scale = 100 if row.driver.unit == "pct" else 1
    return row.median * scale, f"{len([v for _, v in row.peers if v is not None])} peers, A4b"


def model_view(case, c: dict) -> ModelView:
    """The model check for one claim (docs/25 sections 3-4): Base, Bear and Bull, the history range and the peer
    median for its driver; and whether the target differs from your own model (L4). Flags only."""
    from evf.scenarios import scenarios as S
    drv = c.get("driver") or ""
    kind, _, did = drv.partition(":")
    mv = ModelView()
    if kind == "model" and did in S.BY_ID:
        d = S.BY_ID[did]
        mv.unit = UNIT_OF.get(d.unit)
        uses = S.drivers_in_use(case).get(did) or []
        bases = [u.base for u in uses if u.base is not None]
        if bases:
            mv.base, mv.base_note = bases[0], "your Module 7 input" + (
                f", {uses[0].title}" if len({round(b, 9) for b in bases}) > 1 else "")
        rid = MODEL_RATIO.get(did)
    elif kind == "ratio":
        rid = did
        did = RATIO_MODEL.get(rid)
    else:
        return mv
    if rid:
        vals, years, unit = _ratio_history(case, rid)
        if kind == "ratio":
            mv.unit = UNIT_OF.get(unit)
            if vals:
                mv.base, mv.base_note = vals[-1], f"latest year on page 11, {years[-1]}"
        if vals and UNIT_OF.get(unit) == mv.unit:
            mv.hist_low, mv.hist_high, mv.hist_years = min(vals), max(vals), len(vals)
        mv.peer_median, mv.peer_note = _peer_median(case, RATIO_PEER.get(rid))
        if mv.unit != "%":
            mv.peer_median = None if UNIT_OF.get(unit) != mv.unit else mv.peer_median
    if did:
        st = S.stored(case)
        bear, bull = (st.get("bear") or {}).get(did), (st.get("bull") or {}).get(did)
        mv.bear = bear.get("value") if bear else None
        mv.bull = bull.get("value") if bull else None
    t = _num(c.get("target"))
    if t is None or mv.unit is None:
        return mv
    if (c.get("unit") or mv.unit) != mv.unit:
        mv.differs = ""
        mv.agrees = f"not compared: the claim is in '{c.get('unit')}', the driver in '{mv.unit}'"
        return mv
    lim = load_settings().limits
    f = lambda v: _amount(v, mv.unit)      # noqa: E731
    if mv.bear is not None and mv.bull is not None:
        lo, hi = min(mv.bear, mv.bull), max(mv.bear, mv.bull)
        if lo <= t <= hi:
            mv.agrees = f"inside your Bear-Bull range ({f(lo)} to {f(hi)})"
        else:
            mv.differs = f"The target {f(t)} is outside your own Bear-Bull range for this driver ({f(lo)} to {f(hi)})."
    elif mv.base is not None:
        if mv.unit == "%":
            gap, ok = abs(t - mv.base), abs(t - mv.base) <= lim["base_points"]
            how = f"{gap:.2f} percentage points"
            tol = f"{lim['base_points']:g} points"
        else:
            rel = abs(t - mv.base) / abs(mv.base) * 100 if mv.base else float("inf")
            ok, how, tol = rel <= lim["base_relative_pct"], f"{rel:.0f}%", f"{lim['base_relative_pct']:g}%"
        if ok:
            mv.agrees = f"within {tol} of Base ({f(mv.base)})"
        else:
            mv.differs = (f"The target {f(t)} is {how} from Base ({f(mv.base)}, {mv.base_note}); the tolerance is "
                          f"{tol}.")
    return mv


def snapshot(case) -> dict | None:
    """What a recorded call keeps of the memo (A5b): every part with its fields and dates, the checker's flags at that
    moment, and the settings file's fingerprint. None when the memo is empty."""
    if not has_content(case):
        return None
    m = memo(case)
    return {"settings_fingerprint": load_settings().fingerprint,
            "claims": [{**c, "model": model_view(case, c).lines(), "line": claim_line(case, c)}
                       for c in items(case, "claims")],
            "difference": dict(m.get("difference") or {}),
            "catalysts": items(case, "catalysts"), "risks": items(case, "risks"),
            "triggers": [{**t, "line": trigger_line(t)} for t in items(case, "triggers")],
            "flags": [{"part": f.part, "kind": f.kind, "text": f.text} for f in check(case)]}


def due_date(text) -> date | None:
    """The last day a 'by' text can mean: a full date as written; otherwise the end of the year it names (so a review
    before then marks the claim 'too early' by itself). None when no year is written."""
    s = str(text or "")
    m = re.search(r"(?<!\d)((?:19|20)\d{2})-(\d{2})-(\d{2})(?!\d)", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    y = YEAR.search(s)
    return date(int(y.group(0)), 12, 31) if y else None


def earlier_text(case) -> dict:
    """Module 9's free-text thesis, catalysts and risks from before A5: kept, shown for copying, never deleted."""
    it = case.interpretation or {}
    return {k: it[k] for k in ("thesis", "catalysts", "risks") if (it.get(k) or "").strip()}
