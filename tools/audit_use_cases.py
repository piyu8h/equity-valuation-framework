"""Use-case audit runner (2026-12-09).

Runs the ten audit use cases in tests/use_cases.yaml through the REAL app (headless AppTest), one after another in
ONE session, with New analysis + confirmation between each. Each case is checked against expectations written from
Reading 17 / CFA reasoning before the run, plus the standing checks (report, exports, wording, reset, isolation).

Writes docs/08_use_case_audit_results.md. Run with run_tests.bat or:  python tools/audit_use_cases.py
Exit code 0 = every check passed; 1 = at least one finding.
"""
from __future__ import annotations

import io
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from evf.analysis import analyse  # noqa: E402
from evf.calcs import registry as R  # noqa: E402
from evf.conditions import norm  # noqa: E402
from evf.config_loader import load_pack  # noqa: E402
from evf.engine.engine import VERDICT_LABELS, VERDICT_ORDER  # noqa: E402
from evf.examples import build_case  # noqa: E402
from evf.report.builder import build_report, to_markdown  # noqa: E402
from evf.report.export import to_excel, to_pdf  # noqa: E402
from tools.run_scenarios import Checks, all_text, case_of, excel_text, run, wkey  # noqa: E402

PACK = load_pack("reading17")
SRC = ROOT / "tests" / "use_cases.yaml"
OUT = ROOT / "docs" / "08_use_case_audit_results.md"
TOL = 0.005
MISCONDUCT_WORDS = ["fraud", "manipulat", "misconduct", "illegal", "deliberately misstat", "cooked the books", "dishonest"]


def load_use_cases() -> dict:
    data = yaml.safe_load(SRC.read_text(encoding="utf-8"))
    for uc in data.values():
        uc["facts"] = {k: (v if isinstance(v, (list, float)) or k == "market_price" else norm(v))
                       for k, v in uc["facts"].items()}
    return data


def prepare(uc: dict):
    """Fresh case from the use case; every method with inputs is selected so its arithmetic can be audited."""
    case = build_case(PACK, uc)
    forced = []
    for m in (uc.get("inputs") or {}):
        if m not in case.selection:
            case.selection[m] = {"selected": True, "role": "supporting",
                                 "override_reason": "Audit: selected to check the calculation."}
            forced.append(m)
    if uc.get("adjustments"):
        case.adjustments = dict(uc["adjustments"])
    return case, forced


def audit_case(at: AppTest, uid: str, uc: dict, earlier: list[str]) -> tuple[Checks, dict]:
    ck, info = Checks(), {}
    exp = uc.get("expect") or {}
    name = uc["facts"]["company_name"]

    c0 = case_of(at)
    ck.check("[Standing] Starts from an empty case", c0.is_empty(), f"case ID {c0.case_id}")
    case, forced = prepare(uc)
    info["forced"] = forced
    at.session_state["case"] = case
    run(at)
    c = case_of(at)
    ck.check("[Standing] Case opens at Module 6 without error", at.title[0].value.startswith("6."), at.title[0].value)

    an = analyse(PACK, c)
    eng = an.engine
    verdicts = eng.verdicts()
    primaries = sorted(m for m, v in verdicts.items() if v == "primary")
    fired = {m: [f.id for f in r.fired] for m, r in eng.methods.items()}
    adv = [a["id"] for a in eng.advisories]
    cons = [a["id"] for a in an.alerts]
    unresolved = [u["fact"] for u in an.unresolved]
    info.update(board=sorted(eng.methods.values(), key=lambda r: (VERDICT_ORDER.index(r.verdict), -r.total)),
                adv=adv, cons=cons, unresolved=unresolved, collect=eng.collect_info)

    # ---------------- expectations written before the run ----------------
    if "primary_any_of" in exp:
        allowed = set(exp["primary_any_of"])
        ck.check(f"[Method] Primary is one of {sorted(allowed)}", bool(primaries) and set(primaries) <= allowed,
                 f"primary = {primaries or 'none'}")
    if "not_primary" in exp:
        bad = sorted(set(primaries) & set(exp["not_primary"]))
        ck.check(f"[Method] Not primary: {exp['not_primary']}", not bad, f"primary = {primaries or 'none'}")
    for m, allowed in (exp.get("verdict_in") or {}).items():
        r = eng.methods[m]
        ck.check(f"[Method] {r.name}: verdict in {allowed}", verdicts[m] in allowed,
                 f"got {verdicts[m]} (C {r.dims['C']:+d}, D {r.dims['D']:+d}, P {r.dims['P']:+d}; rules {', '.join(fired[m]) or 'none'})")
    if "collect_info" in exp:
        ck.check(f"[Method] Collect-more-information mode = {exp['collect_info']}", eng.collect_info == exp["collect_info"],
                 f"got {eng.collect_info}")
    if "no_primary_reason" in exp:
        ck.check(f"[Method] No primary, and the reason is '{exp['no_primary_reason']}'",
                 not primaries and eng.no_primary_reason == exp["no_primary_reason"],
                 f"primary = {primaries or 'none'}; reason = {eng.no_primary_reason}; leaders = {eng.leaders}")
    for text in exp.get("banner_contains", []):
        shown = " ".join(w.value for w in at.warning)
        ck.check(f"[Method] Module 6 banner says \"{text}\"", text in shown, shown[:140] + ("..." if len(shown) > 140 else ""))
    for m, ids in (exp.get("rules_fired") or {}).items():
        missing = [i for i in ids if i not in fired[m]]
        ck.check(f"[Rules] {m} fires {ids}", not missing, f"fired: {', '.join(fired[m]) or 'none'}")
    for i in exp.get("advisories", []):
        ck.check(f"[Advisory] {i} shown", i in adv, f"shown: {', '.join(adv)}")
    for i in exp.get("advisories_absent", []):
        ck.check(f"[Advisory] {i} NOT shown", i not in adv, f"shown: {', '.join(adv)}")
    for i in exp.get("consistency", []):
        ck.check(f"[Consistency] {i} raised", i in cons, f"raised: {', '.join(cons) or 'none'}")
    for i in exp.get("consistency_absent", []):
        ck.check(f"[Consistency] {i} NOT raised", i not in cons, f"raised: {', '.join(cons) or 'none'}")
    for f in exp.get("unresolved_includes", []):
        ck.check(f"[Unresolved] '{PACK.fact_labels.get(f, f)}' listed as unresolved", f in unresolved,
                 f"listed: {', '.join(unresolved) or 'none'}")

    # ---------------- calculations vs independent hand calculation ----------------
    vals = {}
    for m, o in an.outcomes.items():
        vals[m] = (o.title, o.role, o.mode, o.result, o.adjusted_value, m in forced)
    info["values"] = vals
    hc = uc.get("hand_calc") or {}
    for m, expected in (exp.get("values") or {}).items():
        o = an.outcomes.get(m)
        got = o.result.value_per_share if o and o.result.ok else None
        ok = got is not None and abs(got - expected) <= TOL
        ck.check(f"[Calc] {R.CALCULATORS[m].title} = {expected:,.4f} (hand)", ok,
                 f"app {got:,.4f}" if got is not None else
                 f"app gave no value: {'; '.join(o.result.errors + o.result.missing) if o else 'not selected'}")
        info.setdefault("hand", {})[m] = hc.get(m, "")
    for m, expected in (exp.get("adjusted") or {}).items():
        o = an.outcomes.get(m)
        got = o.adjusted_value if o else None
        ck.check(f"[Calc] {R.CALCULATORS[m].title} after adjustments = {expected:,.4f}",
                 got is not None and abs(got - expected) <= TOL,
                 f"app {got:,.4f}; steps: {'; '.join(s for s, _ in o.adjustment_steps) or 'none'}" if got is not None else "no value")
    for m in exp.get("value_error", []):
        o = an.outcomes.get(m)
        ck.check(f"[Calc] {R.CALCULATORS[m].title} refuses impossible inputs (no number)",
                 o is not None and not o.result.ok and bool(o.result.errors),
                 "; ".join(o.result.errors) if o else "not selected")
    if exp.get("no_values"):
        produced = [o.title for o in an.outcomes.values() if o.result.ok]
        ck.check("[Calc] No value is produced (nothing invented)", not produced, ", ".join(produced) or "none produced")

    # ---------------- standing checks: screens, report, exports, wording ----------------
    for mid in ("m7", "m8", "m9"):
        at.sidebar.button(key=wkey(c, "nav", mid)).click()
        run(at)
    ck.check("[Standing] Modules 7-9 open without error", at.title[0].value.startswith("9."), at.title[0].value)
    page9 = all_text(at)
    rep = build_report(PACK, c, an)
    md = to_markdown(rep)
    ck.check("[Report] 14 sections, marked DRAFT", [s.number for s in rep.sections if not s.title.startswith("Appendix")] == list(range(1, 15)) and rep.draft,
             "; ".join(rep.draft_reasons))
    for phrase in exp.get("report_contains", []):
        ck.check(f"[Report] mentions '{phrase}'", phrase in md)
    low = md.lower()
    hits = [w for w in MISCONDUCT_WORDS if w in low]
    ck.check("[Report] No wording that infers misconduct", not hits, ", ".join(hits) or "none found")
    pdf, xl = to_pdf(rep), to_excel(PACK, c, an, rep)
    ck.check("[Report] PDF and Excel exports are valid", pdf[:4] == b"%PDF" and
             "Engine trace" in load_workbook(io.BytesIO(xl), read_only=True).sheetnames, f"PDF {len(pdf):,} bytes")
    everything = md + excel_text(xl) + page9
    leaks = [n for n in earlier if n in everything]
    ck.check("[Isolation] No data from earlier use cases", not leaks, ", ".join(leaks) or "clean")

    # ---------------- reset ----------------
    old_id = c.case_id
    at.sidebar.button(key="btn_new").click()
    run(at)
    at.sidebar.button(key="btn_confirm_reset").click()
    run(at)
    new = case_of(at)
    leftover = [k for k in at.session_state.keys() if old_id in k]
    ck.check("[Reset] New analysis + confirm leaves an empty case and no leftover state",
             new.case_id != old_id and new.is_empty() and not leftover and name not in repr(at.session_state.to_dict()),
             f"{len(leftover)} leftover keys")
    return ck, info


def fmt(v):
    return "-" if v is None else f"{v:,.2f}"


def main() -> int:
    t0 = time.time()
    ucs = load_use_cases()
    at = run(AppTest.from_file(str(ROOT / "app.py"), default_timeout=120))
    results, earlier = {}, []
    for uid, uc in ucs.items():
        print(f"{uc['title']} ...", flush=True)
        try:
            ck, info = audit_case(at, uid, uc, list(earlier))
        except Exception as exc:  # noqa: BLE001
            ck, info = Checks(), {}
            ck.check("[Standing] Use case ran to completion", False, f"{type(exc).__name__}: {exc}")
            at = run(AppTest.from_file(str(ROOT / "app.py"), default_timeout=120))
        results[uid] = (ck, info)
        earlier.append(uc["facts"]["company_name"])
        print(f"   {ck.passed} passed, {ck.failed} failed", flush=True)

    tp = sum(c.passed for c, _ in results.values())
    tf = sum(c.failed for c, _ in results.values())
    L = ["# Use-case audit - generated results", "",
         f"Generated {datetime.now():%Y-%m-%d %H:%M} by `tools/audit_use_cases.py` from `tests/use_cases.yaml` in "
         f"{time.time() - t0:.0f} s. Do not edit by hand. The written audit with findings is `docs/08_use_case_audit.md`.", "",
         f"**{tp} checks passed, {tf} failed.** All ten use cases ran in ONE app session with New analysis + confirmation between each.", "",
         "| Use case | Checks | Failed checks |", "|---|---|---|"]
    for uid, (ck, _) in results.items():
        fails = "; ".join(n for n, ok, _ in ck.rows if not ok) or "-"
        L.append(f"| {ucs[uid]['title']} | {ck.passed}/{len(ck.rows)} | {fails} |")
    for uid, (ck, info) in results.items():
        uc = ucs[uid]
        L += ["", f"## {uc['title']}", "", f"*Situation:* {uc['situation']}  ", f"*Tests:* {uc['tests']}", ""]
        if info.get("board"):
            L += ["**Engine output**" + (" - collect-more-information mode ON" if info["collect"] else ""), "",
                  "| Method | Verdict | C | D | P | Total | Rules fired |", "|---|---|---|---|---|---|---|"]
            for r in info["board"]:
                L.append(f"| {r.name} | {VERDICT_LABELS[r.verdict]} | {r.dims['C']:+d} | {r.dims['D']:+d} | {r.dims['P']:+d} | "
                         f"{r.total:+d} | {', '.join(f.id for f in r.fired) or '-'} |")
            L += ["", f"Advisories: {', '.join(info['adv']) or 'none'} · Consistency checks: {', '.join(info['cons']) or 'none'} · "
                      f"Unresolved: {', '.join(info['unresolved']) or 'none'}"]
        if info.get("values"):
            L += ["", "**Calculations**", "", "| Method | Role | Variant | App value / share | After adjustments | Note |",
                  "|---|---|---|---|---|---|"]
            for m, (title, role, mode, res, adj, forced) in info["values"].items():
                note = "; ".join(res.errors + [R.input_label(m, mode, k) for k in res.missing] + res.warnings)
                L.append(f"| {title} | {role}{' (selected for audit)' if forced else ''} | {mode} | "
                         f"{fmt(res.value_per_share) if res.ok else 'not calculated'} | {fmt(adj)} | {note.replace('|', '/')} |")
            for m, text in (info.get("hand") or {}).items():
                if text:
                    L.append(f"\nHand calculation, {m}: {text}")
        L += ["", f"*Expectation rationale:* {uc['rationale']}", "", "| Check | Result | Detail |", "|---|---|---|"]
        for n, ok, d in ck.rows:
            L.append(f"| {n} | {'PASS' if ok else '**FAIL**'} | {str(d).replace('|', '/')} |")
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"\n{tp} checks passed, {tf} failed. Results written to {OUT.relative_to(ROOT)}")
    return 0 if tf == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
