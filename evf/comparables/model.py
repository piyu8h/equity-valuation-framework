"""Comparable companies (stage A4a, docs/24): the peer table, multiples computed from their parts, the rules that
exclude meaningless values, the basis flags, the peer statistics, and your benchmark and premium.

One data path: the multiples calculator (evf/calcs/models.py) receives its peer rows and context from `method_rows`,
so the page, the report, the decision log and a recorded call all see the same peers.

Where peers live: `case.comparables` = {
    "peers": [peer, ...],
    "basis": {"value": "trailing" | "forward", "at"},
    "standard": {"value": "Ind AS" | ..., "at"},          # the company's accounting standard
    "company_fy_end": {"value": "YYYY-MM-DD", "at"},      # only needed when no company data is frozen
    "benchmark": {"value": "median" | "mean" | "harmonic", "reason", "at"},
    "premium": {"pct": float, "reason", "at"},
}
A peer = {"id", "name", "ticker", "kind": "fetched" | "typed", "reason", "source", "standard", "basis",
          "parts": {price, price_date, shares, net_income, book, sales, ebitda, debt, cash, minority, fy_end, currency},
          "multiples": {"P/E": 18.0, ...}  (typed peers: a multiple typed without its parts, K4),
          "excluded": {"reason", "at"} | None, "added_at", "at",
          "fetched_at", "snapshot"  (fetched peers only: the data as fetched, frozen)}
Amounts and shares are in millions; the price is per share. A multiple has no units, so only the consistency inside
each peer matters.

Non-UI: never imports Streamlit. Checks flag, never correct (P8). Nothing is invented: a missing part is "missing".
"""
from __future__ import annotations

import hashlib
import json
import statistics
from dataclasses import dataclass, field
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "comparables" / "comparables.yaml"
METHOD = "multiples"

# multiple -> (numerator, denominator part, what the denominator is)
MULTIPLES = {
    "P/E": ("equity", "net_income", "net income"),
    "P/B": ("equity", "book", "book value of equity"),
    "P/S": ("equity", "sales", "sales"),
    "EV/EBITDA": ("ev", "ebitda", "EBITDA"),
    "EV/Sales": ("ev", "sales", "sales"),
}
EV_TYPES = {"EV/EBITDA", "EV/Sales"}

# The parts of a typed peer: (key, label, number | text). Fetched peers fill the same keys from the frozen data.
PARTS = [
    ("price", "Price per share", "number"),
    ("price_date", "Price date (YYYY-MM-DD)", "text"),
    ("shares", "Shares (millions)", "number"),
    ("net_income", "Net income to common (millions)", "number"),
    ("book", "Book value of common equity (millions)", "number"),
    ("sales", "Sales (millions)", "number"),
    ("ebitda", "EBITDA (millions)", "number"),
    ("debt", "Total debt (millions)", "number"),
    ("cash", "Cash (millions)", "number"),
    ("minority", "Preferred and minority interest (millions, optional)", "number"),
    ("fy_end", "Financial year end (YYYY-MM-DD)", "text"),
    ("sales_growth", "Sales growth, % a year (optional)", "number"),     # A4b evidence only, never in a multiple
    ("eps_growth", "EPS growth, % a year (optional)", "number"),
]
PART_LABEL = {k: lbl for k, lbl, _ in PARTS}
BASES = {"trailing": "Trailing (last financial year)", "forward": "Forward (a forecast year)"}
BENCHMARKS = {"median": "median", "mean": "arithmetic mean", "harmonic": "harmonic mean"}
KIND_LABEL = {"fetched": "fetched", "typed": "typed"}
USED, NOT_USED, EXCLUDED = "used", "not used", "excluded by you"
LEGACY_SOURCE = "source not recorded (typed before stage A4)"


# ---------------- settings ----------------
@dataclass(frozen=True)
class Settings:
    limits: dict
    standards: tuple
    fingerprint: str


def build_settings(raw: dict, data: bytes = b"") -> Settings:
    lim = dict((raw or {}).get("limits") or {})
    need = ("min_peers", "max_peers", "fy_gap_months", "price_max_age_days", "outlier_factor", "reason_min_words",
            "min_regression_peers", "history_years")
    bad = [k for k in need if not isinstance(lim.get(k), (int, float)) or isinstance(lim.get(k), bool) or lim[k] <= 0]
    if bad:
        raise ValueError(f"config/comparables/comparables.yaml: limits {bad} must be positive numbers")
    if lim["min_peers"] > lim["max_peers"]:
        raise ValueError("config/comparables/comparables.yaml: min_peers is above max_peers")
    return Settings(lim, tuple((raw or {}).get("standards") or ()), hashlib.sha256(data).hexdigest())


@lru_cache(maxsize=1)
def load_settings() -> Settings:
    data = CONFIG_PATH.read_bytes()
    return build_settings(yaml.safe_load(data) or {}, data)


# ---------------- small helpers ----------------
def now_iso() -> str:
    from evf.data.importer import now_iso as _now
    return _now()


def num(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if x != x else x


def _day(text) -> date | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(str(text)[:10]).date()
    except ValueError:
        return None


def words(text) -> int:
    return len(str(text or "").split())


def _months_apart(a: date, b: date) -> float:
    return abs((a - b).days) / 30.44


def fmt_multiple(v) -> str:
    return "-" if v is None else f"{v:,.2f}x"


# ---------------- where the peers live ----------------
def part(case) -> dict:
    if not isinstance(getattr(case, "comparables", None), dict):
        case.comparables = {}
    return case.comparables


def stored_peers(case) -> list[dict]:
    return list(part(case).get("peers") or [])


def legacy_rows(case, mode: str) -> list[dict]:
    """The bare-number table of the multiples method before A4 (old cases, the sample cases, the Excel upload)."""
    rows = ((case.inputs or {}).get(METHOD) or {}).get("rows") or {}
    return [r for r in (rows.get(mode) or []) if (r or {}).get("Company") not in (None, "")
            or num((r or {}).get("Multiple")) is not None]


def _legacy_peer(i: int, r: dict, mode: str) -> dict:
    note = (r.get("Note") or "").strip()
    return {"id": f"legacy{i + 1}", "name": str(r.get("Company") or f"Peer {i + 1} (unnamed)"), "ticker": "",
            "kind": "typed", "reason": "", "source": note or LEGACY_SOURCE, "standard": None, "basis": None,
            "parts": {}, "multiples": {mode: num(r.get("Multiple"))}, "excluded": None, "added_at": "", "at": "",
            "legacy": True, "provenance": r.get("Provenance") or "User-provided"}


def peers(case, mode: str) -> tuple[list[dict], bool]:
    """(peers, legacy): the stored peers, or, when there are none, the old bare-number rows read as typed peers with
    no reason and no recorded source (nothing is invented for them). Old rows are never changed in place."""
    sp = stored_peers(case)
    if sp:
        return sp, False
    rows = legacy_rows(case, mode)
    return [_legacy_peer(i, r, mode) for i, r in enumerate(rows)], bool(rows)


def adopt_legacy(case, mode: str) -> int:
    """Keep the old rows as typed peers of the case, so they can be named, reasoned and sourced. Returns the count."""
    ps, legacy = peers(case, mode)
    if not legacy:
        return 0
    stamp = now_iso()
    out = []
    for p in ps:
        p = {k: v for k, v in p.items() if k not in ("legacy", "provenance")}
        out.append({**p, "id": new_id(case, out), "added_at": stamp, "at": stamp})
    part(case)["peers"] = out
    return len(out)


def new_id(case, extra: list | None = None) -> str:
    used = {p.get("id") for p in stored_peers(case) + list(extra or [])}
    i = 1
    while f"p{i}" in used:
        i += 1
    return f"p{i}"


def add_typed(case, name: str, mode: str, multiple, source: str) -> dict | None:
    """A typed peer with a multiple only (the Excel template's Comparables sheet). K4: labelled basis not checkable."""
    st = load_settings()
    if len(stored_peers(case)) >= st.limits["max_peers"]:
        return None
    stamp = now_iso()
    p = {"id": new_id(case), "name": str(name or "").strip() or "Unnamed peer", "ticker": "", "kind": "typed",
         "reason": "", "source": source, "standard": None, "basis": None, "parts": {},
         "multiples": {mode: num(multiple)}, "excluded": None, "added_at": stamp, "at": stamp}
    part(case).setdefault("peers", []).append(p)
    return p


def add_fetched(case, peer: dict) -> bool:
    """Add a peer built by evf.comparables.fetch.peer_from_raw. A ticker already in the table is replaced (refetched)."""
    st = load_settings()
    ps = stored_peers(case)
    same = [i for i, p in enumerate(ps) if p.get("kind") == "fetched" and p.get("ticker") == peer.get("ticker")]
    if same:
        old = ps[same[0]]
        ps[same[0]] = {**peer, "id": old["id"], "reason": old.get("reason", ""), "standard": old.get("standard"),
                       "excluded": old.get("excluded"), "added_at": old.get("added_at", ""), "at": now_iso()}
    else:
        if len(ps) >= st.limits["max_peers"]:
            return False
        ps.append({**peer, "id": new_id(case)})
    part(case)["peers"] = ps
    return True


def setting(case, key: str, default=None):
    v = part(case).get(key)
    return (v or {}).get("value", default) if isinstance(v, dict) else default


def set_setting(case, key: str, value, **extra) -> None:
    prev = part(case).get(key) or {}
    new = {"value": value, **extra}
    if any(prev.get(k) != v for k, v in new.items()):
        part(case)[key] = {**new, "at": now_iso()}


def premium(case) -> tuple[float, str, str]:
    p = part(case).get("premium") or {}
    return num(p.get("pct")) or 0.0, p.get("reason", ""), p.get("at", "")


def set_premium(case, pct, reason: str) -> None:
    prev = part(case).get("premium") or {}
    new = {"pct": num(pct) or 0.0, "reason": (reason or "").strip()}
    if prev.get("pct", 0.0) != new["pct"] or prev.get("reason", "") != new["reason"]:
        part(case)["premium"] = {**new, "at": now_iso()}


def benchmark(case) -> tuple[str, str, str]:
    b = part(case).get("benchmark") or {}
    name = b.get("value") if b.get("value") in BENCHMARKS else "median"
    return name, b.get("reason", ""), b.get("at", "")


# ---------------- the company side ----------------
@dataclass
class Company:
    bank: bool
    basis: str
    standard: str | None
    fy_end: str | None
    fy_source: str


def company(case) -> Company:
    ld = case.live_data or {}
    c10 = ((ld.get("decisions") or {}).get("C10") or {}).get("choice")
    bank = case.facts.get("asset_type") == "financial_institution" or c10 == "confirm"
    fy, src = setting(case, "company_fy_end"), "typed in the Comparable companies panel"
    if ld.get("snapshot"):
        from evf.data.draft import _years
        from evf.data.settings import load_settings as data_settings
        yrs = _years(ld["snapshot"], data_settings())
        if yrs:
            fy, src = yrs[-1], "the frozen company data"
    return Company(bank, setting(case, "basis", "trailing") or "trailing", setting(case, "standard"), fy, src)


# ---------------- one multiple from its parts ----------------
def compute(parts: dict, mtype: str) -> tuple[float | None, str]:
    """(multiple, why not). Meaningless values are excluded by a stated rule, never by eye."""
    numer, den_key, den_label = MULTIPLES[mtype]
    need = ["price", "shares", den_key] + (["debt", "cash"] if mtype in EV_TYPES else [])
    missing = [PART_LABEL[k].split(" (")[0].lower() for k in need if num(parts.get(k)) is None]
    if missing:
        return None, "missing: " + ", ".join(missing)
    price, shares = num(parts["price"]), num(parts["shares"])
    if price <= 0 or shares <= 0:
        return None, "NM: price or shares not positive"
    mv = price * shares
    top = mv if numer == "equity" else mv + num(parts["debt"]) - num(parts["cash"]) + (num(parts.get("minority")) or 0)
    den = num(parts[den_key])
    if den <= 0:
        why = f"NM: {den_label} not positive"
        if mtype == "P/E":
            why += f" (earnings yield E/P {den / mv * 100:,.1f}%)"
        return None, why
    if top <= 0:
        return None, "NM: enterprise value not positive"
    return top / den, ""


def market_value(parts: dict) -> float | None:
    p, s = num(parts.get("price")), num(parts.get("shares"))
    return p * s if p is not None and s is not None else None


# ---------------- the peer table with its rules and flags ----------------
@dataclass
class PeerRow:
    id: str
    name: str
    ticker: str
    kind: str
    reason: str
    source: str
    date: str                  # the price date (or the multiple's date for a typed multiple)
    multiple: float | None
    status: str                # used | not used | excluded by you
    why: str                   # the rule that left it out, or your exclusion reason
    flags: list = field(default_factory=list)
    from_parts: bool = True
    legacy: bool = False


def table(case, mtype: str, today: date | None = None) -> list[PeerRow]:
    st, co = load_settings(), company(case)
    lim = st.limits
    today = today or date.today()
    ps, _ = peers(case, mtype)
    fy_ref = _day(co.fy_end) or max((d for d in (_day((p.get("parts") or {}).get("fy_end")) for p in ps) if d),
                                    default=None)
    out = []
    for p in ps:
        parts = p.get("parts") or {}
        v, why = compute(parts, mtype)
        from_parts = v is not None or not why.startswith("missing")
        typed_m = num((p.get("multiples") or {}).get(mtype))
        flags = []
        if v is None and why.startswith("missing") and p.get("kind") == "typed" and typed_m is not None:
            from_parts = False
            if typed_m > 0:
                v, why = typed_m, ""
            else:
                why = "NM: zero or negative multiple"
            flags.append("basis not checkable: a typed multiple without its parts (K4)")
        status = USED if v is not None else NOT_USED
        basis = p.get("basis") or ("trailing" if p.get("kind") == "fetched" else None)
        if status == USED and basis and basis != co.basis:
            status, why = NOT_USED, f"basis: {BASES[basis].split(' (')[0].lower()} against the case's {co.basis}"
        if mtype in EV_TYPES and co.bank:
            status, why = NOT_USED, "an enterprise-value multiple is not meaningful for a bank or insurer (F3)"
        if p.get("excluded") and status == USED:
            status, why = EXCLUDED, p["excluded"].get("reason", "")
        if words(p.get("reason")) < lim["reason_min_words"]:
            flags.append(f"reason under {lim['reason_min_words']:g} words" if p.get("reason") else "no reason given")
        if p.get("kind") == "typed" and (not (p.get("source") or "").strip() or p.get("source") == LEGACY_SOURCE):
            flags.append("no source")
        if not basis and p.get("kind") == "typed":
            flags.append("basis not stated (trailing or forward)")
        pd_ = _day(parts.get("price_date"))
        if from_parts:
            if pd_ is None:
                flags.append("price date not stated")
            elif (today - pd_).days > lim["price_max_age_days"]:
                flags.append(f"price is {(today - pd_).days} days old")
            fy = _day(parts.get("fy_end"))
            if fy is None:
                flags.append("financial year end not stated")
            elif fy_ref and _months_apart(fy, fy_ref) > lim["fy_gap_months"]:
                flags.append(f"year end {fy} is more than {lim['fy_gap_months']:g} months from {fy_ref}")
        if co.standard and p.get("standard") and p["standard"] != co.standard:
            flags.append(f"accounting standard {p['standard']} differs from the company's {co.standard}")
        out.append(PeerRow(p.get("id", ""), p.get("name", ""), p.get("ticker", ""), p.get("kind", "typed"),
                           p.get("reason", ""), p.get("source", ""), parts.get("price_date") or "",
                           v, status, why, flags, from_parts, bool(p.get("legacy"))))
    used = [r.multiple for r in out if r.status == USED]
    if len(used) >= 2:
        med, k = statistics.median(used), lim["outlier_factor"]
        for r in out:
            if r.status == USED and (r.multiple > med * k or r.multiple < med / k):
                r.flags.append(f"outlier: {r.multiple:,.2f}x against the median {med:,.2f}x (keep it, or exclude it "
                               "with a reason)")
    return out


# ---------------- statistics and the benchmark ----------------
@dataclass
class Stats:
    n: int
    median: float | None = None
    mean: float | None = None
    harmonic: float | None = None
    q1: float | None = None
    q3: float | None = None
    low: float | None = None
    high: float | None = None

    def get(self, name: str):
        return getattr(self, name)


def stats(values: list[float]) -> Stats:
    v = [x for x in values if x is not None and x > 0]
    if not v:
        return Stats(0)
    q = statistics.quantiles(v, n=4) if len(v) >= 3 else [min(v), statistics.median(v), max(v)]
    return Stats(len(v), statistics.median(v), statistics.fmean(v), statistics.harmonic_mean(v), q[0], q[2],
                 min(v), max(v))


def used_rows(rows: list[PeerRow]) -> list[PeerRow]:
    return [r for r in rows if r.status == USED]


def method_rows(case, mode: str) -> tuple[list[dict], dict]:
    """The calculator's peer rows and context keys. Context keys are added only when they differ from the default
    (median, no premium), so an old case gives exactly the answer it gave before A4."""
    rows = table(case, mode)
    by_id = {p.get("id"): p for p in peers(case, mode)[0]}
    out = []
    for r in used_rows(rows):
        p = by_id.get(r.id) or {}
        prov = p.get("provenance") or ("External source (live)" if r.kind == "fetched" else "User-provided")
        out.append({"Company": r.name, "Multiple": r.multiple, "Provenance": prov,
                    "Note": "; ".join(x for x in (r.ticker, r.source, r.date) if x)})
    ctx = {}
    name, _, _ = benchmark(case)
    if name != "median":
        ctx["_benchmark"] = {"value": name}
    pct, _, _ = premium(case)
    if pct:
        ctx["_premium"] = {"value": pct}
    if mode in EV_TYPES and company(case).bank:
        ctx["_bank"] = {"value": True}
    return out, ctx


def in_use(case) -> bool:
    return bool((case.selection or {}).get(METHOD, {}).get("selected"))


def mode_of(case) -> str:
    from evf.calcs import registry as R
    return ((case.inputs or {}).get(METHOD) or {}).get("mode") or R.default_mode(METHOD)


def problems(case, mode: str | None = None) -> list[str]:
    """Plain-language list of what still makes the peer set unchallengeable (guide, page, A4b auditor)."""
    if not in_use(case):
        return []
    mode = mode or mode_of(case)
    lim = load_settings().limits
    rows = table(case, mode)
    _, legacy = peers(case, mode)
    out = []
    if legacy:
        out.append(f"{len(rows)} peers were typed before stage A4 as bare numbers: keep them as typed peers and give "
                   "each a reason and a source")
    n = len(used_rows(rows))
    if n < lim["min_peers"]:
        out.append(f"{n} usable peers for {mode}; at least {lim['min_peers']:g} are needed (K3)")
    rows = [r for r in rows if r.status != EXCLUDED]           # an excluded peer needs only its exclusion reason
    thin = [r.name for r in rows if any(f.startswith(("no reason", "reason under")) for f in r.flags)]
    if thin:
        out.append("give a reason of at least " + f"{lim['reason_min_words']:g} words for: " + ", ".join(thin))
    nosrc = [r.name for r in rows if "no source" in r.flags]
    if nosrc:
        out.append("give the source for: " + ", ".join(nosrc))
    pct, why, _ = premium(case)
    if pct and not why.strip():
        out.append(f"give a reason for the {pct:+g}% premium or discount")
    name, bwhy, _ = benchmark(case)
    if name != "median" and not bwhy.strip():
        out.append(f"give a reason for using the {BENCHMARKS[name]} as the benchmark")
    return out


# ---------------- record (recorded call) ----------------
def snapshot(case) -> dict | None:
    """What a recorded call keeps: settings fingerprint, choices and every peer row with its parts. A fetched peer's
    raw data is represented by its hash, so the call stays small but a changed snapshot is still detectable."""
    if not in_use(case) or not stored_peers(case):
        return None
    mode = mode_of(case)
    st = load_settings()
    rows = {r.id: r for r in table(case, mode)}
    pct, pwhy, _ = premium(case)
    name, bwhy, _ = benchmark(case)
    co = company(case)
    out = {"settings_fingerprint": st.fingerprint, "limits": st.limits, "multiple": mode, "basis": co.basis,
           "standard": co.standard, "company_fy_end": co.fy_end, "benchmark": {"name": name, "reason": bwhy},
           "premium": {"pct": pct, "reason": pwhy}, "peers": []}
    for p in stored_peers(case):
        r = rows.get(p["id"])
        snap = p.get("snapshot")
        out["peers"].append({
            "name": p.get("name"), "ticker": p.get("ticker"), "kind": p.get("kind"), "reason": p.get("reason"),
            "source": p.get("source"), "standard": p.get("standard"), "basis": p.get("basis"),
            "parts": p.get("parts") or {}, "multiples": p.get("multiples") or {}, "excluded": p.get("excluded"),
            "multiple": r.multiple if r else None, "status": r.status if r else None, "why": r.why if r else None,
            "flags": r.flags if r else [],
            "snapshot_sha256": hashlib.sha256(json.dumps(snap, sort_keys=True, default=str).encode()).hexdigest()
            if snap else None})
    return out
