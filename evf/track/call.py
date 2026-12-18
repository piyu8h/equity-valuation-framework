"""Recorded calls and their reviews (A7b, docs/20 F4, F5). No Streamlit here.

A call freezes, on the day the analyst concludes: the price, every method's value, the conclusion, every input with its
source tag, the decision log, and up to three claims and three triggers. Since A5b these come from the investment memo,
structured (driver, target, date, where to check), and the whole memo is inside the fingerprint. A SHA-256 fingerprint
of all of that shows any later edit. Calls are added, never replaced; reviews are added, never edited, so the misses
stay visible. Nothing is stored outside the case: Save case writes calls to the analyst's own file.
No recommendation wording: a call records value against price, nothing more.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import date, datetime, timezone

from evf import __version__

MAX_ITEMS = 3                          # claims and triggers per call
MILESTONES = {"3m": ("3 months", 3), "6m": ("6 months", 6), "12m": ("12 months", 12), "interim": ("Interim", None)}
CLAIM_STATUS = {"held": "held", "failed": "failed", "too_early": "too early"}
TRIGGER_STATUS = {"not_hit": "not hit", "hit": "hit"}
SUMMARY_AFTER = 5                      # reviewed calls before a summary across calls means anything (F5)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        o = o.item()                                     # numpy number
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None                                      # an empty cell stays empty
    if hasattr(o, "isoformat"):
        return o.isoformat()
    return o if o is None or isinstance(o, (str, int, float, bool)) else str(o)


def _plain(obj):
    """JSON-safe copy, so the stored call is exactly what was fingerprinted and reloads identically."""
    return json.loads(json.dumps(_clean(obj), allow_nan=False))


def fingerprint(body: dict) -> str:
    text = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _call_body(call: dict) -> dict:
    return {k: v for k, v in call.items() if k not in ("fingerprint", "reviews")}


def _review_body(review: dict) -> dict:
    return {k: v for k, v in review.items() if k != "fingerprint"}


# ---------------- recording ----------------
def is_practice(case) -> bool:
    return "(practice case)" in (case.facts.get("company_name") or "")


def blockers(case, an, pack=None) -> list[str]:
    """What must exist before a call can be recorded."""
    out = []
    it = case.interpretation or {}
    if not case.company_name:
        out.append("the company's name (Module 1)")
    if not case.facts.get("market_price"):
        out.append("the market price (Module 1)")
    if not an.valued():
        out.append("at least one calculated value (Module 7)")
    if it.get("point_estimate") is None:
        out.append("a concluded value per share (above)")
    if not (it.get("approach_rationale") or "").strip():
        out.append("the rationale for your conclusion (above)")
    from evf.audit import auditor as AUD
    n = len(AUD.open_material(AUD.review(case, an, pack=pack)))
    if n:
        out.append(f"answers to {n} material challenge{'s' if n > 1 else ''} in the Thesis audit (docs/23 J5)")
    return out


def memo_blockers(case) -> list[str]:
    """L8 (A5b): a real call takes its claims and triggers from the investment memo, so it needs one of each there."""
    if is_practice(case):
        return []
    from evf.memo import memo as MEMO
    out = []
    if not MEMO.items(case, "claims"):
        out.append("at least one claim in the Investment memo (decision L8)")
    if not MEMO.items(case, "triggers"):
        out.append("at least one trigger in the Investment memo (decision L8)")
    return out


def item_text(x) -> str:
    """A call's claim or trigger as one line: plain text (calls before A5b) or a structured memo item."""
    if isinstance(x, dict):
        line = x.get("line") or ""
        return line + (f" {x['text']}" if x.get("text") else "")
    return str(x)


def not_due(x, today: date | None = None) -> bool:
    """True when a structured claim's date has not come yet, so a review marks it 'too early' by itself (A5b)."""
    if not isinstance(x, dict):
        return False
    from evf.memo import memo as MEMO
    d = MEMO.due_date(x.get("by"))
    return d is not None and (today or date.today()) < d


def record_call(pack, case, an, claims: list[str] | None = None, triggers: list[str] | None = None) -> dict:
    """Freeze the call into case.calls and return it. Raises ValueError if something it needs is missing.

    With no claims and triggers given (A5b, L8) they come from the investment memo, every field kept, and the memo
    goes inside the fingerprint. Plain-text lists are the earlier way, kept for practice cases written before A5."""
    from evf.analysis import method_inputs, selected_methods
    from evf.report.builder import build_report
    from evf.track import log as L
    missing = blockers(case, an, pack)
    if missing:
        raise ValueError("Before recording a call, complete: " + "; ".join(missing) + ".")
    from evf.memo import memo as MEMO
    memo_snap = None
    if claims is None and triggers is None:
        missing = memo_blockers(case)
        if missing:
            raise ValueError("Before recording a call, complete: " + "; ".join(missing) + ".")
        memo_snap = MEMO.snapshot(case)
        claims = [{k: v for k, v in c.items() if k != "model"} for c in (memo_snap or {}).get("claims", [])]
        triggers = list((memo_snap or {}).get("triggers", []))
    else:
        claims = [c.strip() for c in (claims or []) if c and c.strip()]
        triggers = [t.strip() for t in (triggers or []) if t and t.strip()]
    if len(claims) > MAX_ITEMS or len(triggers) > MAX_ITEMS:
        raise ValueError(f"At most {MAX_ITEMS} claims and {MAX_ITEMS} triggers.")
    f, it, ld = case.facts, case.interpretation, case.live_data or {}
    inputs = {}
    for m in selected_methods(case):
        mode, raw, rows = method_inputs(case, m)
        inputs[m] = {"mode": mode, "params": {k: {x: v.get(x) for x in ("value", "provenance", "note")}
                                              for k, v in (raw or {}).items()}, "rows": rows or []}
    data = None
    if ld.get("snapshot"):
        from evf.data.importer import stamp
        s = stamp(case)
        data = {k: s[k] for k in ("symbol", "fetched_at", "frozen_at", "official")}
    body = {
        "number": len(case.calls) + 1,
        "recorded_at": now_iso(),
        "app_version": __version__,
        "practice": is_practice(case),
        "company": case.company_name,
        "ticker": f.get("ticker") or (ld.get("symbol") if ld else None),
        "currency": f.get("currency"),
        "price": {"value": f.get("market_price"), "date": f.get("market_price_date"),
                  "source": f.get("market_price_source")},
        "data": data,
        "methods": [{"method": o.method_id, "title": o.title, "role": o.role, "value": o.result.value_per_share,
                     "after_adjustments": o.adjusted_value} for o in an.valued()],
        "conclusion": {"approach": it.get("approach_label") or it.get("approach"), "value": it.get("point_estimate"),
                       "low": it.get("range_low"), "high": it.get("range_high"),
                       "rationale": it.get("approach_rationale")},
        "draft_reasons": build_report(pack, case, an).draft_reasons,
        "inputs": inputs,
        "log": [e.row() for e in L.decision_log(pack, case)],
        "claims": claims,
        "triggers": triggers,
    }
    from evf.audit import auditor as AUD
    body["audit"] = AUD.snapshot(case, an, pack)          # A9b: the challenges and answers at this moment
    if memo_snap:                 # A5b: only for calls taken from the memo, so earlier calls keep their exact shape
        body["memo"] = memo_snap
    from evf.comparables import model as CM
    comps = CM.snapshot(case)
    if comps:                     # only with A4 peers, so earlier calls keep their exact shape
        body["comparables"] = comps
    from evf.scenarios import scenarios as S
    scen = S.snapshot(case)
    if scen:                      # only when Bear or Bull values exist, so earlier calls keep their exact shape
        body["scenarios"] = scen
    body = _plain(body)
    call = {**body, "fingerprint": fingerprint(body), "reviews": []}
    case.calls.append(call)
    return call


def intact(call: dict) -> bool:
    return fingerprint(_call_body(call)) == call.get("fingerprint")


def review_intact(call: dict, review: dict) -> bool:
    return fingerprint(_review_body(review)) == review.get("fingerprint")


# ---------------- dates ----------------
def _add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(y, m, day)
        except ValueError:
            continue
    raise ValueError("bad date")


def due_dates(call: dict) -> dict:
    d0 = date.fromisoformat(call["recorded_at"][:10])
    return {k: _add_months(d0, n) for k, (_, n) in MILESTONES.items() if n}


def done_milestones(call: dict) -> set:
    return {r["milestone"] for r in call.get("reviews", []) if r["milestone"] != "interim"}


def next_due(call: dict) -> tuple[str, date] | None:
    done = done_milestones(call)
    left = [(k, d) for k, d in due_dates(call).items() if k not in done]
    return min(left, key=lambda x: x[1]) if left else None


# ---------------- reviews ----------------
def gaps(call: dict, price_now: float) -> dict:
    """Value against price at the call and now (value / price - 1), and whether the price moved towards the value."""
    v, p0 = call["conclusion"]["value"], call["price"]["value"]
    g0, g1 = v / p0 - 1, v / price_now - 1
    moved = "towards your value" if abs(g1) < abs(g0) else "away from your value" if abs(g1) > abs(g0) else "no change"
    return {"at_call": g0, "now": g1, "moved": moved}


def add_review(case, call: dict, *, milestone: str, price: float, price_date: str, price_source: str,
               dividends: float | None, dividends_source: str, claims: list[dict], triggers: list[dict],
               note: str = "", today: date | None = None) -> dict:
    """Add a review to a call. claims: [{"status", "evidence"}] in the call's order; triggers: [{"status", "evidence",
    "view_changed"}]. Evidence is required for every claim marked held or failed and every trigger hit."""
    if milestone not in MILESTONES:
        raise ValueError(f"'{milestone}' is not a review point")
    if milestone in done_milestones(call):
        raise ValueError(f"The {MILESTONES[milestone][0]} review is already recorded; reviews are never edited. "
                         "Add an interim review to note anything new.")
    if not price or price <= 0:
        raise ValueError("Today's price is required.")
    if not (price_date or "").strip() or not (price_source or "").strip():
        raise ValueError("Give the price's date and source.")
    if dividends and not (dividends_source or "").strip():
        raise ValueError("Give the source of the dividends.")
    if len(claims) != len(call["claims"]) or len(triggers) != len(call["triggers"]):
        raise ValueError("Mark every claim and every trigger.")
    for i, c in enumerate(claims):
        if c.get("status") not in CLAIM_STATUS:
            raise ValueError(f"Claim {i + 1}: choose held, failed or too early.")
        if c["status"] != "too_early" and not (c.get("evidence") or "").strip():
            raise ValueError(f"Claim {i + 1}: a claim marked {CLAIM_STATUS[c['status']]} needs its evidence "
                             "(a figure and its source).")
    for i, t in enumerate(triggers):
        if t.get("status") not in TRIGGER_STATUS:
            raise ValueError(f"Trigger {i + 1}: choose hit or not hit.")
        if t["status"] == "hit" and (not (t.get("evidence") or "").strip() or t.get("view_changed") not in ("yes", "no")):
            raise ValueError(f"Trigger {i + 1}: a trigger that was hit needs its evidence and whether your view changed.")
    today = today or date.today()
    early = milestone != "interim" and today < due_dates(call)[milestone]
    body = _plain({
        "milestone": milestone, "at": now_iso(), "early": early, "call_fingerprint": call["fingerprint"],
        "price": price, "price_date": price_date.strip(), "price_source": price_source.strip(),
        "dividends": dividends or 0.0, "dividends_source": (dividends_source or "").strip(),
        "claims": [{"status": c["status"], "evidence": (c.get("evidence") or "").strip()} for c in claims],
        "triggers": [{"status": t["status"], "evidence": (t.get("evidence") or "").strip(),
                      "view_changed": t.get("view_changed") if t["status"] == "hit" else ""} for t in triggers],
        "note": (note or "").strip(),
    })
    review = {**body, "fingerprint": fingerprint(body)}
    call.setdefault("reviews", []).append(review)
    return review


def returns(call: dict, review: dict) -> dict:
    p0, p1, d = call["price"]["value"], review["price"], review.get("dividends") or 0.0
    return {"price": p1 / p0 - 1, "total": (p1 + d) / p0 - 1}


# ---------------- summary across calls ----------------
def summary(calls: list[dict]) -> dict:
    """Counts across reviewed, real (not practice), intact calls; 'ready' only from SUMMARY_AFTER of them."""
    real = [c for c in calls if not c.get("practice") and c.get("reviews") and intact(c)]
    out = {"reviewed_calls": len(real), "ready": len(real) >= SUMMARY_AFTER, "claims": {k: 0 for k in CLAIM_STATUS},
           "triggers_hit": 0, "moved": {"towards your value": 0, "away from your value": 0, "no change": 0},
           "left_out": len(calls) - len(real)}
    for c in real:
        last = c["reviews"][-1]
        for x in last["claims"]:
            out["claims"][x["status"]] += 1
        out["triggers_hit"] += sum(1 for t in last["triggers"] if t["status"] == "hit")
        out["moved"][gaps(c, last["price"])["moved"]] += 1
    return out


def fetch_since(symbol: str, since: str, yahoo=None) -> dict:
    """Today's close and the dividends per share with an ex-date after `since` (Yahoo, unofficial). On the computer
    only: Yahoo refuses the website's shared server. Raises on failure; the analyst can type the figures instead."""
    from evf.data import sources as S
    from evf.data.settings import load_settings
    st = load_settings()
    yahoo = yahoo or S.YahooClient(st.user_agent, st.timeout)
    closes, meta = yahoo.chart(symbol, "1mo", "1d")
    d, v = [(d, v) for d, v in closes.items() if v is not None][-1]
    divs = {k: x for k, x in yahoo.dividends(symbol).items() if k > since[:10] and x}
    return {"price": round(v, 4), "date": d, "currency": meta.get("currency"), "dividends": round(sum(divs.values()), 4),
            "payments": sorted(divs.items()), "fetched_at": now_iso(),
            "source": f"Yahoo Finance via yfinance (unofficial), close on {d}, fetched {now_iso()[:16]} UTC"}


def calls_from_files(blobs: list[bytes]) -> tuple[list[dict], list[str]]:
    """Calls read from several saved case files (read-only, for the summary); and the files that could not be read."""
    from evf.session.state import load_case_bytes
    calls, bad = [], []
    for i, b in enumerate(blobs):
        try:
            calls += load_case_bytes(b).calls
        except Exception:  # noqa: BLE001
            bad.append(str(i + 1))
    return calls, bad
