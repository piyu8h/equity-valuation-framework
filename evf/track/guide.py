"""Stage A7c: the worked-case guide (docs/20). No Streamlit here.

A checklist of every judgement a real case needs, in the order of the work, with where its evidence is and whether it
is done; company notes for the worked cases (config/guides.yaml); and consistency checks that compare Module 7's
inputs with the choices made in Company data. The guide reads the case; it never sets or proposes a value.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from evf.calcs import registry as R

CONFIG = Path(__file__).resolve().parents[2] / "config" / "guides.yaml"
DONE, OPEN, TODO, YOURS = "done", "open", "to do", "your step"


@lru_cache(maxsize=1)
def companies() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["companies"]


def notes_for(symbol: str | None) -> dict | None:
    return companies().get((symbol or "").strip().upper())


@dataclass
class Step:
    part: str
    what: str
    where: str            # module id to open, or "" for a step outside the app
    where_label: str
    status: str
    detail: str = ""


def _param(case, m, key):
    entry = (case.inputs or {}).get(m) or {}
    mode = entry.get("mode") or R.default_mode(m)
    return ((entry.get("params") or {}).get(mode) or {}).get(key) or {}


def checklist(pack, case, states: dict) -> list[Step]:
    """states: module id -> not_started / in_progress / complete / stale / open (as the sidebar shows them)."""
    from evf.data import importer as I
    from evf.data import official as O
    from evf.track import call as K
    from evf.track.log import decision_log, open_count
    out = []
    fz = I.frozen(case)
    ld = case.live_data or {}
    d = I.case_draft(case) if fz else None
    out.append(Step("Company data", "Fetch the company and freeze its data in the case", "data", "Company data",
                    DONE if fz else TODO, ld.get("symbol", "") if fz else ""))
    if fz:
        rows = O.compare(case)
        off = O.official(case)
        out.append(Step("Company data", "Official check: compare with the annual report or 10-K, and choose where "
                        "figures differ", "data", "Company data, step 2",
                        TODO if not off else (OPEN if O.open_rows(case, rows) else DONE),
                        "" if not off else f"{len(O.open_rows(case, rows))} choices open; {O.source_text(case)}"))
        flags = I.open_flags(case, d)
        out.append(Step("Company data", "Decide on each flagged check (C1-C10), with a reason", "data",
                        "Company data, step 3", OPEN if flags else DONE,
                        f"{len(flags)} flags undecided" if flags else ""))
        props = ld.get("proposals") or {}
        missing = [n for k, n in (("beta", "beta"), ("d0", "current dividend D0"), ("wacc", "WACC"))
                   if k not in props]
        out.append(Step("Company data", "Choose or reject each proposal (beta, current dividend, WACC), with a reason",
                        "data", "Company data, step 4", OPEN if missing else DONE,
                        ("not decided: " + ", ".join(missing)) if missing else ""))
        out.append(Step("Company data", "Bring the figures into page 11 and Module 7", "data", "Company data, step 5",
                        DONE if ld.get("imported") else TODO))
    for mid in ("m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8"):
        m = pack.module(mid)
        s = states.get(mid, "not_started")
        status = DONE if s == "complete" else (OPEN if s in ("open", "stale") else TODO)
        what = {"m6": "Choose the methods (an override needs a reason)",
                "m7": "Set every input: growth, duration, required return, WACC; a note for each judgement",
                "m8": "Write your conclusion and its rationale"}.get(mid, m["title"])
        out.append(Step("Reading 17 modules", what, mid, f"Module {m['number']}", status))
    from evf.scenarios import scenarios as S
    if S.drivers_in_use(case):
        n = sum(len(v) for k, v in S.stored(case).items() if k in S.SCENARIOS)
        out.append(Step("Scenarios", "Type Bear and Bull values for each driver, each with a reason, against the "
                        "evidence shown", "m7", "Module 7, Scenarios", DONE if n else TODO,
                        f"{n} values, {len(S.checks(case))} flags" if n else ""))
    from evf.memo import memo as MEMO
    mf = MEMO.check(case) if MEMO.has_content(case) else []
    out.append(Step("Memo", "Write the investment memo: claims with a number and a date, where you differ from the "
                    "market, catalysts, risks tied to the Bear case, triggers", "memo", "Investment memo",
                    DONE if MEMO.has_content(case) and not mf else (OPEN if MEMO.has_content(case) else TODO),
                    f"{len(mf)} flags" if MEMO.has_content(case) and mf else ""))
    from evf.audit import auditor as AUD
    items = AUD.review(case, pack=pack)
    om = AUD.open_material(items)
    out.append(Step("Before recording", "Answer the auditor's challenges: rebut with evidence and a source, or "
                    "concede and change the case", "audit", "Thesis audit", OPEN if om else DONE,
                    f"{len(om)} material unanswered of {len(items)}" if om else f"{len(items)} challenges answered "
                    "or minor"))
    entries = decision_log(pack, case)
    n_open = open_count(entries)
    out.append(Step("Before recording", "Close the open entries in the decision log (or leave them open knowingly)",
                    "log", "Decision log", OPEN if n_open else DONE, f"{n_open} open" if n_open else ""))
    real = [k for k in case.calls if not k.get("practice")]
    out.append(Step("Record", "Record the call: value against price, with the memo's claims and triggers (decision L8)", "m8",
                    "Module 8, end of page", DONE if real else TODO,
                    f"{len(real)} recorded" if real else ""))
    out.append(Step("Record", "Save the case to your computer (Save case): the call lives only in the file", "", "",
                    YOURS))
    out.append(Step("Record", "Publish the fingerprint and date only (decision F7)", "calls", "Track record", YOURS,
                    "the case itself stays private"))
    out.append(Step("Afterwards", "Review at 3, 6 and 12 months: claims held or failed, with evidence", "calls",
                    "Track record", YOURS))
    return out


def consistency(case) -> list[str]:
    """Module 7 inputs against the choices made in Company data. Flags only: a difference can be intended, and then
    the note should say why."""
    from evf.data import importer as I
    if not I.frozen(case):
        return []
    d = I.case_draft(case)
    chosen = {"r": I.chosen_r(case, d), "wacc": I.chosen_wacc(case, d)}
    out = []
    for m in (case.selection or {}):
        if m not in R.CALCULATORS:
            continue
        mode = ((case.inputs or {}).get(m) or {}).get("mode") or R.default_mode(m)
        keys = {s.key: s.label for s in R.CALCULATORS[m].specs(mode)}
        for key, ch in chosen.items():
            if key not in keys or not ch:
                continue
            v = _param(case, m, key).get("value")
            if v is not None and abs(v - ch[0]) > 0.005:
                note = (_param(case, m, key).get("note") or "").strip()
                out.append(f"{R.CALCULATORS[m].title}: {keys[key]} is {v:.2f}, but your Company data choice gives "
                           f"{ch[0]:.2f}." + (f" Your note: \"{note}\"." if note else
                                              " If that is intended, say why in Module 7's note."))
        for key in ("g", "g2"):
            g, r = _param(case, m, key).get("value"), _param(case, m, "r").get("value")
            if g is not None and r is not None and g >= r:
                out.append(f"{R.CALCULATORS[m].title}: growth {g:.2f}% is not below the required return {r:.2f}%: a "
                           "constant-growth value is not defined.")
    from evf.comparables import model as CM
    out += ["Comparable companies (Module 7): " + p + "." for p in CM.problems(case)]
    return out
