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
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "memo" / "memo.yaml"
FACT, ESTIMATE, OPINION, NOTE = "Fact", "Estimate", "Opinion", "Note"
PARTS = ("claims", "catalysts", "risks", "triggers")
DIRECTIONS = {"below": "falls below", "above": "rises above"}
YEAR = re.compile(r"(?<!\d)(19|20)\d{2}(?!\d)")          # FY2028, Mar-2028, 2028-03-31
DIGIT = re.compile(r"\d")

# Flag kinds (docs/25 section 4); A5b adds "differs from your model"
NOT_CHECKABLE, NO_DATE_SOURCE, NOT_TIED, VAGUE, TOO_LONG, INCOMPLETE = (
    "not checkable", "no date source", "not tied to the model", "vague wording", "too long", "incomplete")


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
    if unit == "%":
        return f"{v:g}%"
    if unit == "x":
        return f"{v:g}x"
    return f"{v:,g}" + ("" if unit in (None, "", "amount") else f" {unit}")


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
        n += words(c.get("text")) + words(c.get("measure")) + words(c.get("checked"))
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


def earlier_text(case) -> dict:
    """Module 9's free-text thesis, catalysts and risks from before A5: kept, shown for copying, never deleted."""
    it = case.interpretation or {}
    return {k: it[k] for k in ("thesis", "catalysts", "risks") if (it.get(k) or "").strip()}
