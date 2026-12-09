"""Methodology selection engine (design doc Part B).

evaluate(pack, facts) applies every rule in rules.yaml to the effective facts and returns,
for each method, a verdict with the full rule trace. No Streamlit, no hidden state.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from evf.conditions import is_answered, is_unresolved, matches
from evf.config_loader import ReadingPack
from evf.interview.flow import effective_facts

PRIMARY = "primary"
SUPPORTING = "supporting"
CAUTION = "caution"
NOT_APPROPRIATE = "not_appropriate"
NEED_INFO = "need_info"

VERDICT_LABELS = {
    PRIMARY: "Primary",
    SUPPORTING: "Supporting / cross-check",
    CAUTION: "Use with caution",
    NOT_APPROPRIATE: "Not appropriate",
    NEED_INFO: "Need more information",
}
VERDICT_ORDER = [PRIMARY, SUPPORTING, CAUTION, NEED_INFO, NOT_APPROPRIATE]
DIMS = {"C": "Company characteristics", "D": "Data availability & quality", "P": "Purpose & perspective"}


@dataclass
class FiredRule:
    id: str
    dim: str
    effect: int | str
    reason: str
    source: str


@dataclass
class MethodResult:
    method_id: str
    name: str
    family: str
    verdict: str = SUPPORTING
    dims: dict = field(default_factory=lambda: {"C": 0, "D": 0, "P": 0})
    total: int = 0
    fired: list = field(default_factory=list)
    missing_gates: list = field(default_factory=list)
    explanation: str = ""

    @property
    def blocks(self) -> list:
        return [r for r in self.fired if r.effect == "BLOCK"]

    @property
    def verdict_label(self) -> str:
        return VERDICT_LABELS[self.verdict]


@dataclass
class EngineResult:
    methods: dict
    primary: list
    advisories: list
    unresolved_critical: list
    collect_info: bool
    gaps: list = field(default_factory=list)
    # Why no method is primary (audit finding F3): None | "quality" | "weak_data" | "no_fit"; leaders = best-fitting methods
    no_primary_reason: str | None = None
    leaders: list = field(default_factory=list)

    def verdicts(self) -> dict:
        return {m: r.verdict for m, r in self.methods.items()}


def _gate_facts(method: dict, facts: dict) -> list[str]:
    out = []
    for g in method.get("gates", []):
        if isinstance(g, str):
            out.append(g)
        elif matches(g.get("when"), facts):
            out.append(g["fact"])
    return out


def _score_method(method: dict, rules: list, facts: dict) -> MethodResult:
    res = MethodResult(method["id"], method["name"], method["family"])
    for rule in rules:
        if method["id"] not in rule["methods"]:
            continue
        if not matches(rule.get("when"), facts):
            continue
        fr = FiredRule(rule["id"], rule["dim"], rule["effect"], rule["reason"], str(rule.get("source", "")))
        res.fired.append(fr)
        if fr.effect != "BLOCK":
            res.dims[fr.dim] += int(fr.effect)
    res.total = sum(res.dims.values())
    res.missing_gates = [g for g in _gate_facts(method, facts) if _gate_missing(facts.get(g))]
    return res


def _gate_missing(value) -> bool:
    """A gate fails only when the fact is unanswered or 'I don't know'. A deliberate
    'uncertain' / 'undetermined' is an answer (handled by rules such as G2), not a gap."""
    return (not is_answered(value)) or value == "unknown"


def _assign_verdicts(results: dict, settings: dict) -> list[str]:
    eligible = []
    for r in results.values():
        if r.blocks:
            r.verdict = NOT_APPROPRIATE
            r.explanation = "Ruled out by " + ", ".join(b.id for b in r.blocks) + ". You may override with a written rationale."
        elif r.missing_gates:
            r.verdict = NEED_INFO
            r.explanation = "Depends on facts that are still unknown: " + ", ".join(r.missing_gates) + "."
        elif any(v < 0 for v in r.dims.values()):
            neg = [DIMS[d] for d, v in r.dims.items() if v < 0]
            r.verdict = CAUTION
            r.explanation = "Argued against on: " + "; ".join(neg) + "."
        elif r.total < settings["eligible_min_total"]:
            r.verdict = CAUTION
            r.explanation = "Nothing in this case positively supports this method."
        else:
            eligible.append(r)
    primary: list[str] = []
    if eligible:
        top = max(r.total for r in eligible)
        for r in eligible:
            if r.total == top and top >= settings["primary_min_total"] and r.dims["D"] >= settings["primary_min_data"]:
                r.verdict = PRIMARY
                r.explanation = "Best fit on the three criteria (highest total, adequate data)."
                primary.append(r.method_id)
            else:
                r.verdict = SUPPORTING
                if r.total == top and r.dims["D"] < settings["primary_min_data"]:
                    r.explanation = "Fits well, but the data dimension is too weak to make it primary."
                else:
                    r.explanation = "Fits, but less well than the primary method: use as a cross-check."
    return primary


def evaluate(pack: ReadingPack, facts: dict, with_gaps: bool = True) -> EngineResult:
    eff = effective_facts(pack, facts)
    rules_cfg = pack.rules
    settings = rules_cfg["settings"]
    results = {m["id"]: _score_method(m, rules_cfg["rules"], eff) for m in rules_cfg["methods"]}
    primary = _assign_verdicts(results, settings)

    advisories = []
    for av in rules_cfg.get("advisories", []):
        if av.get("method") and av["method"] not in results:
            continue
        if matches(av.get("when"), eff):
            advisories.append(av)

    unresolved_critical = [f for f in settings["critical_facts"] if is_unresolved(eff.get(f))]
    collect = len(unresolved_critical) >= settings["collect_info_threshold"] or not primary

    result = EngineResult(results, primary, advisories, unresolved_critical, collect)
    if not primary:
        result.no_primary_reason, result.leaders = _no_primary_reason(results, settings)
    if with_gaps:
        result.gaps = information_gaps(pack, facts, result)
    return result


QUALITY_RULES = {"G3", "R-D3"}   # rules driven by the Module 5 statement-quality checklist


def _no_primary_reason(results: dict, settings: dict) -> tuple[str, list[str]]:
    """Explain an empty primary list: the leading methods fit, but their data score is too weak
    (because of statement-quality concerns, or for other data reasons), or nothing fits at all."""
    eligible = [r for r in results.values() if r.verdict == SUPPORTING]
    if not eligible:
        return "no_fit", []
    top = max(r.total for r in eligible)
    leaders = [r for r in eligible if r.total == top]
    if top >= settings["primary_min_total"] and all(r.dims["D"] < settings["primary_min_data"] for r in leaders):
        quality = any(f.id in QUALITY_RULES for r in leaders for f in r.fired)
        return ("quality" if quality else "weak_data"), [r.method_id for r in leaders]
    return "no_fit", [r.method_id for r in leaders]


def information_gaps(pack: ReadingPack, facts: dict, base: EngineResult) -> list[dict]:
    """For each unknown fact that matters, re-run the engine for every possible answer (B6)."""
    eff = effective_facts(pack, facts)
    candidates = list(base.unresolved_critical)
    for m in pack.rules["methods"]:
        for g in _gate_facts(m, eff):
            if _gate_missing(eff.get(g)) and g not in candidates:
                candidates.append(g)
    gaps = []
    base_verdicts = base.verdicts()
    for fact in candidates:
        options = [o for o in pack.fact_options.get(fact, []) if o not in ("unknown", "uncertain", "undetermined")]
        if not options:
            continue
        scenarios, changes_primary, changed_methods = [], False, set()
        for opt in options:
            trial = dict(facts)
            trial[fact] = opt
            r = evaluate(pack, trial, with_gaps=False)
            diff = {m: v for m, v in r.verdicts().items() if v != base_verdicts.get(m)}
            if set(r.primary) != set(base.primary):
                changes_primary = True
            changed_methods.update(diff)
            scenarios.append({"answer": pack.option_label(fact, opt), "primary": r.primary, "changes": diff})
        gaps.append({
            "fact": fact,
            "label": pack.fact_labels.get(fact, fact),
            "module": pack.fact_module.get(fact, "?"),
            "changes_primary": changes_primary,
            "methods_affected": sorted(changed_methods),
            "scenarios": scenarios,
        })
    gaps.sort(key=lambda g: (not g["changes_primary"], -len(g["methods_affected"])))
    return gaps
