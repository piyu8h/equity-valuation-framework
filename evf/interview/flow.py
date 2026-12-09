"""Interview logic: visibility, derived facts, suggestions, consistency checks, progress.

No Streamlit here. Everything takes plain dictionaries of facts.
"""
from __future__ import annotations

from dataclasses import dataclass

from evf.conditions import UNRESOLVED_VALUES, is_answered, matches, norm
from evf.config_loader import ReadingPack

INTERVIEW_MODULES = ["m1", "m2", "m3", "m4", "m5", "m6"]
FORCES = [
    ("force_entrants", "Threat of new entrants"),
    ("force_substitutes", "Threat of substitutes"),
    ("force_buyers", "Bargaining power of buyers"),
    ("force_suppliers", "Bargaining power of suppliers"),
    ("force_rivalry", "Rivalry among existing competitors"),
]


# ---------------- visibility ----------------
def visible_steps(pack: ReadingPack, module_id: str, facts: dict) -> list[dict]:
    eff = effective_facts(pack, facts)
    return [s for s in pack.steps if s["module"] == module_id and matches(s.get("show_if"), eff)]


def visible_fields(step: dict, facts: dict, pack: ReadingPack | None = None) -> list[dict]:
    eff = effective_facts(pack, facts) if pack else facts
    return [f for f in step.get("fields", []) or [] if matches(f.get("show_if"), eff)]


def prune_hidden(pack: ReadingPack, facts: dict) -> list[str]:
    """Remove answers to questions that are no longer shown (e.g., dividend-link after dividends
    changed to 'none'), so stale answers can never feed the engine. Returns the removed facts."""
    removed = []
    for _ in range(3):  # visibility can cascade
        eff = effective_facts(pack, facts)
        visible = set()
        for step in pack.steps:
            if matches(step.get("show_if"), eff):
                visible.update(f["fact"] for f in step.get("fields", []) or [] if matches(f.get("show_if"), eff))
        stale = [k for k in list(facts) if k in pack.fact_module and k not in visible]
        if not stale:
            break
        for k in stale:
            facts.pop(k, None)
            removed.append(k)
    return removed


# ---------------- derived facts ----------------
def checklist_value(facts: dict, item_id: str) -> str:
    return facts.get(f"chk_{item_id}") or "insufficient"


def quality_summary(pack: ReadingPack, facts: dict) -> dict:
    items = pack.content["checklist"]
    counts = {"none": 0, "warning": 0, "significant": 0, "insufficient": 0}
    for it in items:
        counts[checklist_value(facts, it["id"])] += 1
    if counts["significant"]:
        overall = "significant"
    elif counts["warning"]:
        overall = "some_warning"
    elif counts["insufficient"] * 2 >= len(items):
        overall = "insufficient"
    else:
        overall = "clean"
    flagged = lambda ids: any(checklist_value(facts, i) in ("warning", "significant") for i in ids)
    return {
        "counts": counts,
        "overall": overall,
        "offbs_flag": "yes" if flagged(["A5"]) else "no",
        "earnings_flag": "yes" if flagged(["A1", "A1b", "A2", "A3"]) else "no",
        "flagged_items": [it for it in items if checklist_value(facts, it["id"]) in ("warning", "significant")],
    }


def derive(pack: ReadingPack | None, facts: dict) -> dict:
    """Facts computed from other answers. Never overrides an explicit answer."""
    d: dict = {}
    signals = facts.get("distress_signals") or []
    if signals:
        if any(s not in ("none", "unknown") for s in signals):
            d["going_concern_doubt"] = "yes"
        elif "none" in signals:
            d["going_concern_doubt"] = "no"
        else:
            d["going_concern_doubt"] = "unknown"
    seg, div = facts.get("segments_count"), facts.get("segments_diverse")
    if seg == "1":
        d["multi_diverse"] = "no"
    elif seg in ("2", "3+") and div in ("yes", "no"):
        d["multi_diverse"] = div
    if facts.get("purpose") == "private_company" and not is_answered(facts.get("listed")):
        d["listed"] = "no"
    if pack is not None and _checklist_touched(facts):
        q = quality_summary(pack, facts)
        d["quality_overall"] = q["overall"]
        d["offbs_flag"] = q["offbs_flag"]
        d["earnings_flag"] = q["earnings_flag"]
    return d


def _checklist_touched(facts: dict) -> bool:
    return any(k.startswith("chk_part_") for k in facts) or any(k.startswith("chk_") for k in facts)


def effective_facts(pack: ReadingPack | None, facts: dict) -> dict:
    eff = dict(facts)
    for k, v in derive(pack, facts).items():
        if not is_answered(eff.get(k)):
            eff[k] = v
    return eff


# ---------------- suggestions (user must still confirm) ----------------
def suggestion(field_or_step_key: str, facts: dict) -> tuple[str | None, str]:
    if field_or_step_key == "value_definition":
        purpose = facts.get("purpose")
        if purpose == "ma" and facts.get("buyer_type") == "strategic":
            return "investment", "Acquisition by a strategic buyer: investment value may be more appropriate (R17 p2)."
        if purpose == "ma":
            return "intrinsic", "Acquisition without a strategic buyer: intrinsic value is the usual starting point; consider investment value if buyer-specific synergies exist (R17 p2)."
        if purpose in ("fairness_opinion", "private_company"):
            return "fmv", "Fairness opinions and private-company appraisals commonly use fair market value (CFA, supplementary)."
        if purpose:
            return "intrinsic", "Intrinsic value is the most relevant definition for most investment decisions (R17 p2)."
        return None, "Answer the purpose question in Module 1 to get a suggestion."
    if field_or_step_key == "perspective":
        mapping = {"minority": "minority", "controlling": "controlling",
                   "full_equity": "controlling", "enterprise": "enterprise"}
        interest = facts.get("interest")
        if interest in mapping:
            return mapping[interest], f"Based on the interest you entered in Module 1 ({interest.replace('_', ' ')})."
        return None, "Answer the ownership-interest question in Module 1 to get a suggestion."
    return None, ""


# ---------------- consistency checks ----------------
def consistency_alerts(pack: ReadingPack, facts: dict) -> list[dict]:
    eff = effective_facts(pack, facts)
    return [c for c in pack.rules.get("consistency_checks", []) if matches(c["when"], eff)]


# ---------------- industry attractiveness ----------------
def industry_assessment(facts: dict) -> dict:
    score, insufficient, detail = 0, 0, []
    points = {"low": 1, "medium": 0, "high": -1}
    for fact, label in FORCES:
        v = facts.get(fact)
        if v in points:
            score += points[v]
            detail.append((label, v, points[v]))
        else:
            insufficient += 1
            detail.append((label, v or "not answered", None))
    if insufficient >= 2:
        result = "Insufficient information"
    elif score >= 2:
        result = "Attractive"
    elif score <= -2:
        result = "Unattractive"
    else:
        result = "Moderate"
    return {"score": score, "result": result, "detail": detail, "insufficient": insufficient}


# ---------------- progress & unresolved ----------------
@dataclass
class ModuleStatus:
    module_id: str
    state: str           # not_started | in_progress | complete | open_items
    answered: int
    total: int


def _step_answer_state(step: dict, facts: dict, pack: ReadingPack) -> tuple[int, int, bool]:
    if step.get("type") == "checklist":
        done = facts.get(f"chk_part_{step['checklist_part']}") == "done"
        return (1 if done else 0), 1, False
    answered = total = 0
    unresolved = False
    for f in visible_fields(step, facts, pack):
        if f["type"] in ("radio", "multiselect") or f.get("required"):
            total += 1
            v = facts.get(f["fact"])
            if is_answered(v):
                answered += 1
                if (isinstance(v, str) and v in UNRESOLVED_VALUES) or (isinstance(v, list) and "unknown" in v):
                    unresolved = True
    return answered, total, unresolved


def module_status(pack: ReadingPack, module_id: str, facts: dict) -> ModuleStatus:
    answered = total = 0
    unresolved = False
    for step in visible_steps(pack, module_id, facts):
        a, t, u = _step_answer_state(step, facts, pack)
        answered, total, unresolved = answered + a, total + t, unresolved or u
    if answered == 0:
        state = "not_started"
    elif answered < total:
        state = "in_progress"
    else:
        state = "open_items" if unresolved else "complete"
    return ModuleStatus(module_id, state, answered, total)


def unresolved_items(pack: ReadingPack, facts: dict) -> list[dict]:
    """Every answered-as-unknown fact and every unanswered critical fact (FR-0.3)."""
    out = []
    eff = effective_facts(pack, facts)
    critical = pack.rules["settings"]["critical_facts"]
    seen = set()
    for step in pack.steps:
        if not matches(step.get("show_if"), eff):
            continue
        for f in visible_fields(step, facts, pack):
            fact = f["fact"]
            v = facts.get(fact)
            if isinstance(v, str) and v in UNRESOLVED_VALUES:
                out.append({"fact": fact, "label": pack.fact_labels.get(fact, fact), "module": step["module"],
                            "status": pack.option_label(fact, v), "critical": fact in critical})
                seen.add(fact)
            elif isinstance(v, list) and "unknown" in v:
                out.append({"fact": fact, "label": pack.fact_labels.get(fact, fact), "module": step["module"],
                            "status": "I don't know", "critical": False})
                seen.add(fact)
    for fact, spec in (pack.rules["settings"].get("needs_description") or {}).items():
        if fact not in seen and is_answered(eff.get(fact)) and norm(eff.get(fact)) in spec.get("values", []):
            out.append({"fact": fact, "label": pack.fact_labels.get(fact, fact),
                        "module": pack.fact_module.get(fact, "?"), "status": spec.get("status", "Needs a description"),
                        "critical": fact in critical})
            seen.add(fact)
    for fact in critical:
        if fact not in seen and not is_answered(eff.get(fact)):
            out.append({"fact": fact, "label": pack.fact_labels.get(fact, fact),
                        "module": pack.fact_module.get(fact, "?"), "status": "Not answered yet", "critical": True})
    return out


def fact_display(pack: ReadingPack, fact: str, facts: dict) -> str:
    return pack.option_label(fact, norm(facts.get(fact)))
