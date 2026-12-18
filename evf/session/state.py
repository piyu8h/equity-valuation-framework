"""Session management: the single case container, reset, and save/load.

Data isolation (spec section 4):
  * ALL case data lives in one CaseState object.
  * reset_session() deletes EVERY key in the session store (including Streamlit widget
    state and uploaded-file buffers) and creates a brand-new CaseState with a new case_id.
  * Nothing is written to disk. save_case_bytes() returns bytes for a browser download
    that the user triggers themself; load_case_bytes() reads them back.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, MutableMapping

SCHEMA_VERSION = 1
CASE_KEY = "case"


@dataclass
class CaseState:
    case_id: str
    created_at: str
    reading: str = "reading17"
    facts: dict = field(default_factory=dict)          # interview answers + evidence text
    nav: dict = field(default_factory=lambda: {"module": "m1", "step": {}})
    selection: dict = field(default_factory=dict)      # method -> {selected, role, override_reason}
    selection_basis: dict = field(default_factory=dict)  # verdicts at time of selection (stale check)
    inputs: dict = field(default_factory=dict)         # method -> {"mode": str, "params": {...}, "rows": [...]}
    historicals: list = field(default_factory=list)    # rows of the historical data table
    adjustments: dict = field(default_factory=dict)
    interpretation: dict = field(default_factory=dict)
    report: dict = field(default_factory=dict)
    # Module 10 (supplementary): {"text", "source", "label", "roles": {speaker: role}}. Results are recomputed from
    # these, never stored. Held only in this session; New analysis erases it; included in a saved case file.
    transcript: dict = field(default_factory=dict)
    # Page 11 (supplementary): settings for the shared history table, e.g. {"units": "millions"}. The figures
    # themselves stay in `historicals` (shared with Module 7).
    fundamentals: dict = field(default_factory=dict)
    # Page 12 (supplementary): the user's topic moves and readings, e.g. {"topics": {"3": ["margins"]},
    # "readings": {"growth:P2": {"choice": "in tension", "note": "..."}}}. Everything else is recomputed.
    combined: dict = field(default_factory=dict)
    # Company data (live, stage A2b): the frozen data snapshot and the analyst's decisions on it, e.g.
    # {"symbol", "frozen_at", "snapshot": {...}, "decisions": {"C5": {...}}, "proposals": {...}, "imported": {...}}.
    # Written only when the user clicks "Freeze"; included in a saved case file so the valuation reproduces.
    live_data: dict = field(default_factory=dict)
    # Recorded calls (stage A7b): each a frozen, fingerprinted record of the conclusion with its reviews appended.
    # Added, never replaced (docs/20 F4-F5); stored only in the case, so Save case writes them to the user's file.
    calls: list = field(default_factory=list)
    # Scenarios (stage A3a, docs/21): the analyst's Bear and Bull driver values, each with a reason, e.g.
    # {"bear": {"growth": {"value": 4.0, "reason": "...", "beyond": False, "evidence": "...", "at": "..."}}, "bull": {}}.
    # Base is always Module 7's inputs. Written only when the user clicks "Save scenarios".
    scenarios: dict = field(default_factory=dict)
    # Thesis audit (stage A9a, docs/23): {"answers": [...]}, each answer added, never edited (J7). The challenges are
    # recomputed from the case, so only the answers are stored. Written only when the user saves an answer.
    audit: dict = field(default_factory=dict)
    # Comparable companies (stage A4a, docs/24): named peers with reasons, their figures (fetched and frozen, or typed
    # with a source), exclusions, the basis, the benchmark and the premium. See evf/comparables/model.py for the shape.
    comparables: dict = field(default_factory=dict)
    # Investment memo (stage A5a, docs/25): structured claims, the difference from the market, catalysts, risks tied to
    # the Bear case and triggers, each dated. See evf/memo/memo.py for the shape. The facts strip is recomputed.
    memo: dict = field(default_factory=dict)

    def is_empty(self) -> bool:
        """True when the user has not entered anything yet."""
        return not (self.facts or self.selection or self.inputs or self.historicals
                    or self.adjustments or self.interpretation or self.report or self.transcript or self.fundamentals
                    or self.combined or self.live_data or self.calls
                    or self.scenarios or self.audit or self.comparables or self.memo)

    @property
    def company_name(self) -> str:
        return (self.facts.get("company_name") or "").strip()


def new_case(reading: str = "reading17") -> CaseState:
    return CaseState(case_id=uuid.uuid4().hex[:12],
                     created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     reading=reading)


def get_case(store: MutableMapping[str, Any]) -> CaseState:
    existing = store.get(CASE_KEY)
    if existing is None:
        store[CASE_KEY] = new_case()
    elif not isinstance(existing, CaseState):
        # Same case from before a code reload (class object changed): carry it over, never silently discard it.
        allowed = set(CaseState.__dataclass_fields__)
        store[CASE_KEY] = CaseState(**{k: v for k, v in vars(existing).items() if k in allowed})
    return store[CASE_KEY]


def reset_session(store: MutableMapping[str, Any], reading: str = "reading17") -> CaseState:
    """Erase everything held for the previous case and start a new one (FR-R.3 to R.6)."""
    for key in list(store.keys()):
        del store[key]
    case = new_case(reading)
    store[CASE_KEY] = case
    return case


# ---------- Save / Load (FR-R.7) ----------
def _json_default(obj):
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    raise TypeError(f"Not serialisable: {type(obj).__name__}")


def save_case_bytes(case: CaseState) -> bytes:
    payload = {"schema_version": SCHEMA_VERSION, "app": "EVF", "case": asdict(case)}
    return json.dumps(payload, indent=2, default=_json_default).encode("utf-8")


def load_case_bytes(data: bytes) -> CaseState:
    payload = json.loads(data.decode("utf-8"))
    if payload.get("app") != "EVF" or "case" not in payload:
        raise ValueError("This file is not a saved EVF case.")
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("This case file was saved by an incompatible version of the app.")
    raw = payload["case"]
    allowed = set(CaseState.__dataclass_fields__.keys())
    case = CaseState(**{k: v for k, v in raw.items() if k in allowed})
    # JSON turns 25.0 into 25 when a file is hand-edited; store percentages as floats (audit finding F5).
    for entry in (case.adjustments or {}).values():
        if isinstance(entry, dict) and isinstance(entry.get("pct"), int) and not isinstance(entry.get("pct"), bool):
            entry["pct"] = float(entry["pct"])
    # A loaded case always gets a fresh id so no widget state can be shared with any other case.
    case.case_id = uuid.uuid4().hex[:12]
    return case


def install_loaded_case(store: MutableMapping[str, Any], case: CaseState) -> CaseState:
    """Reset first, then install the loaded case (FR-R.7: load only after a reset)."""
    reset_session(store, case.reading)
    store[CASE_KEY] = case
    return case
