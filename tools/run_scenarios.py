"""Stage 5 scenario test runner.

Drives the REAL app (headless, through Streamlit's AppTest) exactly as a user would:
load a practice case from the sidebar, visit Modules 6 to 9, then press New analysis and confirm.
It repeats this for all five scenarios IN ONE SESSION, so any data that survived a reset would be caught.

Results are written to docs/05_scenario_test_results.md. Run it with run_scenario_tests.bat (no coding needed).
Exit code 0 = every check passed.
"""
from __future__ import annotations

import io
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import logging  # noqa: E402

logging.getLogger("streamlit").setLevel(logging.ERROR)

from openpyxl import load_workbook  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from evf.analysis import analyse, illustrative_inputs  # noqa: E402
from evf.calcs import registry as R  # noqa: E402
from evf.config_loader import load_pack  # noqa: E402
from evf.engine.engine import VERDICT_LABELS  # noqa: E402
from evf.examples import load_examples  # noqa: E402
from evf.report.builder import build_report, to_markdown  # noqa: E402
from evf.report.export import to_excel, to_pdf  # noqa: E402
from tests.scenarios import EXPECTED  # noqa: E402

PACK = load_pack("reading17")
EX = load_examples("reading17")
OUT = ROOT / "docs" / "05_scenario_test_results.md"
SCENARIO_NAMES = {
    "s1": "Mature dividend-paying company",
    "s2": "High-growth company with limited earnings",
    "s3": "Conglomerate requiring sum-of-the-parts",
    "s4": "Financially distressed company",
    "s5": "Controlling-interest acquisition",
}


class Checks:
    def __init__(self):
        self.rows: list[tuple[str, bool, str]] = []

    def check(self, name: str, ok: bool, detail: str = ""):
        self.rows.append((name, bool(ok), detail))
        return ok

    @property
    def passed(self) -> int:
        return sum(1 for _, ok, _ in self.rows if ok)

    @property
    def failed(self) -> int:
        return len(self.rows) - self.passed


def run(at: AppTest) -> AppTest:
    at.run()
    if at.exception:
        raise RuntimeError("App error: " + "; ".join(str(e.value) for e in at.exception))
    return at


def case_of(at):
    return at.session_state["case"]


def wkey(case, *parts):
    return "w:" + case.case_id + ":" + ":".join(str(p) for p in parts)


def all_text(at) -> str:
    """Everything visible on the page (main area and sidebar) as one string."""
    parts = []
    for kind in ("title", "header", "subheader", "markdown", "caption", "warning", "info", "error", "success"):
        for el in getattr(at, kind):
            parts.append(str(getattr(el, "value", "")))
    return "\n".join(parts)


def excel_text(data: bytes) -> str:
    wb = load_workbook(io.BytesIO(data), read_only=True)
    return "\n".join(str(v) for ws in wb.worksheets for row in ws.iter_rows(values_only=True) for v in row if v is not None)


def scenario(at: AppTest, sid: str, earlier_names: list[str]) -> tuple[Checks, dict]:
    ck, facts_out = Checks(), {}
    ex = EX[sid]
    name = ex["facts"]["company_name"]

    # ---------- 1. Starting point: an empty case on Module 1
    c0 = case_of(at)
    ck.check("Starts from an empty case", c0.is_empty(), f"case ID {c0.case_id}")
    ck.check("Starts on Module 1", at.title and at.title[0].value.startswith("1."), at.title[0].value if at.title else "")

    # ---------- 2. Load the practice case from the sidebar, as a user would
    at.sidebar.selectbox(key=wkey(c0, "ex_pick")).set_value(sid)
    run(at)
    at.sidebar.button(key=wkey(c0, "ex_load")).click()
    run(at)
    c = case_of(at)
    ck.check("Practice case loaded into a NEW case ID", c.case_id != c0.case_id, f"{c0.case_id} -> {c.case_id}")
    ck.check("Company shown in sidebar", any(name in str(m.value) for m in at.sidebar.markdown), name)
    ck.check("Opens at Module 6", at.title[0].value.startswith("6."), at.title[0].value)

    # ---------- 3. Method selection matches the hand-worked expectations (design doc Part C)
    an = analyse(PACK, c)
    expected = EXPECTED[sid][1]
    mismatches, board = [], []
    for m, (verdict, dims) in expected.items():
        r = an.engine.methods[m]
        got_dims = (r.dims["C"], r.dims["D"], r.dims["P"])
        ok = r.verdict == verdict and (dims is None or got_dims == dims)
        if not ok:
            mismatches.append(f"{m}: expected {verdict} {dims}, got {r.verdict} {got_dims}")
        board.append((r.name, VERDICT_LABELS[r.verdict], got_dims, r.total, verdict == r.verdict))
    ck.check("All 8 method verdicts and C/D/P points match the hand trace", not mismatches, "; ".join(mismatches) or "8/8 match")
    facts_out["board"] = sorted(board, key=lambda b: (["Primary", "Supporting / cross-check", "Use with caution",
                                                      "Need more information", "Not appropriate"].index(b[1]), -b[3]))
    facts_out["collect_info"] = an.engine.collect_info
    facts_out["advisories"] = [a.get("text", "") if isinstance(a, dict) else str(a) for a in an.engine.advisories]

    # ---------- 3b. Tick an eligible method that has NO practice numbers: it must say 'missing', never invent a value
    spare = [m for m, r in an.engine.methods.items() if r.verdict == "supporting" and m not in c.selection]
    if spare:
        m = spare[0]
        at.checkbox(key=wkey(c, "sel", m)).check()
        run(at)
        o = analyse(PACK, case_of(at)).outcomes.get(m)
        ck.check("Ticking a method without inputs shows 'missing', never an invented number",
                 o is not None and not o.result.ok and bool(o.result.missing),
                 f"{o.title}: missing {'; '.join(R.input_label(m, o.mode, k) for k in o.result.missing)}"
                 if o else "method not selected")
        at.checkbox(key=wkey(c, "sel", m)).uncheck()
        run(at)
        an = analyse(PACK, case_of(at))
    else:
        ck.check("Ticking a method without inputs shows 'missing', never an invented number", True,
                 "not applicable: every eligible method has practice inputs")

    # ---------- 4. Visit every downstream screen through the sidebar
    for mid, label in (("m6", "6."), ("m7", "7."), ("m8", "8."), ("m9", "9.")):
        at.sidebar.button(key=wkey(c, "nav", mid)).click()
        run(at)
        ck.check(f"Module {label[:-1]} screen opens without error", at.title[0].value.startswith(label), at.title[0].value)
    page9 = all_text(at)

    # ---------- 5. Valuation: every selected method, with provenance
    vals = []
    for o in an.outcomes.values():
        vps = o.result.value_per_share if o.result.ok else None
        vals.append((o.title, o.role, o.mode, vps, o.vrange, o.result.warnings,
                     [R.input_label(o.method_id, o.mode, k) for k in o.result.missing]))
    facts_out["values"] = vals
    prim = [o for o in an.outcomes.values() if o.role == "primary"]

    def forced_floor(o):
        # Audit F1: a forced-sale headline can legitimately be 0 per share (liabilities exceed forced proceeds).
        return (o.method_id == "liquidation" and (o.result.extra or {}).get("headline") == "forced"
                and o.result.value_per_share == 0)

    ck.check("Primary method produces a positive value per share (or a forced-liquidation floor of 0)",
             prim and all(o.result.ok and ((o.result.value_per_share or 0) > 0 or forced_floor(o)) for o in prim),
             ", ".join(f"{o.title} {o.result.value_per_share:,.2f}"
                       + (" (forced-sale headline; orderly alternative "
                          f"{o.result.extra['range'][1]:,.2f})" if forced_floor(o) else "")
                       for o in prim if o.result.ok))
    ck.check("Sensitivity analysis runs for the primary method",
             all(o.sens and (o.tornado or forced_floor(o)) for o in prim),
             "no tornado for a value floored at 0: every shock still gives 0" if any(forced_floor(o) for o in prim) else "")
    illus = illustrative_inputs(c)
    with_data = {m for m in an.outcomes if (ex.get("inputs") or {}).get(m)}
    ck.check("Every practice input is tagged 'Illustrative assumption'", set(illus) == with_data,
             ", ".join(sorted(illus)))
    price = c.facts.get("market_price")
    if price and prim and prim[0].result.ok:
        facts_out["mispricing"] = (prim[0].title, prim[0].result.value_per_share, price, prim[0].result.value_per_share / price - 1)

    # ---------- 6. Report and exports
    rep = build_report(PACK, c, an)
    ck.check("Report has all 14 sections", [s.number for s in rep.sections if not s.title.startswith("Appendix")] == list(range(1, 15)))
    ck.check("Report is marked DRAFT because of illustrative inputs",
             rep.draft and any("illustrative" in r for r in rep.draft_reasons), "; ".join(rep.draft_reasons))
    ck.check("Draft warning is visible on the report screen", "illustrative" in page9.lower())
    md = to_markdown(rep)
    labels = [lab for lab in ("Fact", "Estimate", "Assumption", "Analyst judgement", "Note") if f"`{lab}`" in md]
    ck.check("Report labels its content (Fact / Estimate / Assumption)",
             {"Fact", "Estimate", "Assumption"} <= set(labels), ", ".join(labels))
    pdf, xl = to_pdf(rep), to_excel(PACK, c, an, rep)
    ck.check("PDF export is a valid PDF", pdf[:4] == b"%PDF", f"{len(pdf):,} bytes")
    sheets = load_workbook(io.BytesIO(xl), read_only=True).sheetnames
    ck.check("Excel export opens with the expected sheets", {"Summary", "Engine trace", "Inputs", "Results"} <= set(sheets),
             ", ".join(sheets))

    # ---------- 7. No data from earlier scenarios anywhere in this one
    everything = md + excel_text(xl) + page9 + "\n".join(str(m.value) for m in at.sidebar.markdown)
    leaks = [n for n in earlier_names if n in everything]
    ck.check("No data from earlier scenarios in screens, report or Excel", not leaks, ", ".join(leaks) or "clean")

    # ---------- 8. New analysis -> confirm -> everything erased
    old_id = c.case_id
    at.sidebar.button(key="btn_new").click()
    run(at)
    ck.check("New analysis asks for confirmation first", case_of(at).case_id == old_id and
             any("Erase" in str(w.value) for w in at.sidebar.warning))
    at.sidebar.button(key="btn_confirm_reset").click()
    run(at)
    new = case_of(at)
    leftover = [k for k in at.session_state.keys() if old_id in k]
    ck.check("After confirming: new empty case", new.case_id != old_id and new.is_empty(), f"new case ID {new.case_id}")
    ck.check("After confirming: no screen or upload state left from the old case", not leftover,
             f"{len(leftover)} leftover keys" if leftover else "0 leftover keys")
    stored = repr(at.session_state.to_dict())
    ck.check("After confirming: company name gone from memory", name not in stored)
    ck.check("After confirming: back on Module 1", at.title[0].value.startswith("1."), at.title[0].value)
    return ck, facts_out


def fmt(v):
    return "-" if v is None else f"{v:,.2f}"


def main() -> int:
    started = time.time()
    at = run(AppTest.from_file(str(ROOT / "app.py"), default_timeout=120))
    results, earlier = {}, []
    for sid in ["s1", "s2", "s3", "s4", "s5"]:
        print(f"Scenario {sid[1]}: {SCENARIO_NAMES[sid]} ...", flush=True)
        try:
            ck, info = scenario(at, sid, list(earlier))
        except Exception as exc:  # noqa: BLE001  - record and continue so the report is complete
            ck, info = Checks(), {}
            ck.check("Scenario ran to completion", False, f"{type(exc).__name__}: {exc}")
            at = run(AppTest.from_file(str(ROOT / "app.py"), default_timeout=120))
        results[sid] = (ck, info)
        earlier.append(EX[sid]["facts"]["company_name"])
        print(f"   {ck.passed} passed, {ck.failed} failed", flush=True)

    total_pass = sum(ck.passed for ck, _ in results.values())
    total_fail = sum(ck.failed for ck, _ in results.values())
    L = ["# Stage 5 - Scenario test results (generated)", "",
         f"Generated {datetime.now():%Y-%m-%d %H:%M} by `tools/run_scenarios.py` in {time.time() - started:.0f} s. "
         "Do not edit by hand: re-run `run_scenario_tests.bat` to refresh it.", "",
         f"**Overall: {total_pass} checks passed, {total_fail} failed.** "
         "All five scenarios ran one after another in ONE app session, with New analysis + confirmation between each.", "",
         "| # | Scenario | Company (fictional) | Checks passed | Result |", "|---|---|---|---|---|"]
    for sid, (ck, _) in results.items():
        L.append(f"| {sid[1]} | {SCENARIO_NAMES[sid]} | {EX[sid]['facts']['company_name']} | {ck.passed}/{len(ck.rows)} | "
                 f"{'PASS' if ck.failed == 0 else 'FAIL'} |")
    for sid, (ck, info) in results.items():
        L += ["", f"## Scenario {sid[1]}: {SCENARIO_NAMES[sid]}", ""]
        if info.get("board"):
            L += ["**Methodology selection (engine output)**" + ("  - *collect-more-information mode is ON*" if info["collect_info"] else ""), "",
                  "| Method | Verdict | C | D | P | Total | Matches hand trace |", "|---|---|---|---|---|---|---|"]
            for nm, verdict, (cc, dd, pp), tot, ok in info["board"]:
                L.append(f"| {nm} | {verdict} | {cc:+d} | {dd:+d} | {pp:+d} | {tot:+d} | {'yes' if ok else '**NO**'} |")
        if info.get("values"):
            L += ["", "**Valuation (illustrative practice inputs)**", "",
                  "| Method | Role | Variant | Value per share | Sensitivity range | Warnings |", "|---|---|---|---|---|---|"]
            for title, role, mode, vps, vr, warns, missing in info["values"]:
                rng = f"{fmt(vr[0])} to {fmt(vr[1])}" if vr else "-"
                w = "; ".join(warns) if warns else ("missing: " + ", ".join(missing) if missing else "")
                L.append(f"| {title} | {role} | {mode} | {fmt(vps)} | {rng} | {w} |")
        if info.get("mispricing"):
            t, v, p, gap = info["mispricing"]
            L += ["", f"Primary estimate ({t}) {fmt(v)} vs illustrative market price {fmt(p)}: "
                      f"{gap:+.1%} (value/price - 1). This is a teaching number, not a recommendation."]
        L += ["", "**Checks**", "", "| Check | Result | Detail |", "|---|---|---|"]
        for name, ok, detail in ck.rows:
            L.append(f"| {name} | {'PASS' if ok else '**FAIL**'} | {str(detail).replace('|', '/')} |")
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"\n{total_pass} checks passed, {total_fail} failed. Results written to {OUT.relative_to(ROOT)}")
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
