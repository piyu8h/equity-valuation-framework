# Stage 5 - Test report: five scenarios with a reset between each

Version 1.0 · 2026-12-07 · Equity Valuation Intelligence Framework

**Result: PASS.** All five scenarios produce the method recommendations worked out by hand in Stage 2 (design doc
Part C), value correctly, report and export. After each **New analysis**, nothing from the previous case remains.
130 of 130 scenario checks and 47 of 47 unit tests pass.

> **Update 2026-12-09 (after the use-case audit, [08_use_case_audit.md](08_use_case_audit.md)).** Fixing findings
> F1-F5 changed one figure here. In scenario 4, going concern is *uncertain*, so the liquidation headline is now the
> **forced-sale** value, the conservative downside. That is **0.00** per share (-100% vs price), because liabilities
> exceed forced proceeds. The orderly **0.87** is shown as the alternative. Everything else is unchanged. Re-run
> after the fixes: 130 of 130 scenario checks and **61 of 61** tests pass, including 14 new tests for the fixes.

The check-by-check evidence, regenerated on every run, is in
[05_scenario_test_results.md](05_scenario_test_results.md).

---

## 1. What was tested and how

The brief asked for five scenarios, tested one after another with a reset between each. They were tested at three
levels:

| Level | What it proves | How | Result |
|---|---|---|---|
| **1. Formulas** | Each calculator gives the textbook answer, and refuses rather than invents | 15 tests against values worked by hand (e.g. Gordon DDM 41.60, two-stage 24.00, FCFF 97.20, P/E 36, liquidation 0.50 forced / 3.50 orderly, SOTP 8.00, implied growth 4%), plus r <= g blocked and missing inputs giving no number | 15/15 pass |
| **2. Method engine** | The C/D/P scores and verdicts equal the Stage 2 hand traces | All 8 methods x 5 scenarios, plus 6 "what-if" tests (T1-T6), the collect-information tests and a rule sanity check | 14/14 pass |
| **3. The app, end to end** | A user can do the whole flow, and reset really erases everything | `tools/run_scenarios.py` drives the real app headlessly **in a single session**: load a practice case from the sidebar → Modules 6-9 → report and exports → **New analysis → Yes, erase** → next scenario | 130/130 checks pass |
| Other automated tests | Reset, save/load, rejection of foreign files, pruning of hidden answers, every screen of every case renders | `tests/` | 18/18 pass |
| Manual (browser) | The screens look right | Practice cases 3 and 5 opened in the browser; the Module 6 board for case 3 matches Part C exactly; Module 8 conglomerate discount and mispricing shown | Pass (partial, see §5) |

The five scenarios are the five practice cases in the app (`config/reading17/examples.yaml`). The tests and the
practice cases read the same file, so they cannot drift apart. All companies and numbers are invented and tagged
*Illustrative assumption*.

## 2. Results by scenario

Values per share use the illustrative practice inputs. They show that the mechanics work, not what any real company
is worth.

| # | Scenario | Primary method (expected = actual) | Key curriculum point demonstrated | Primary value | vs price |
|---|---|---|---|---|---|
| 1 | Mature dividend payer | **DDM** (C +4, D +2, P +1) | Stable dividends linked to earnings and a minority perspective favour the DDM (17.h) | 46.22 | -11.1% |
| 2 | High growth, limited earnings | **FCFF** (C +2, D +1, P 0) | No dividends → DDM *not appropriate*; negative near-term FCFE → FCFE *caution*; explicit FCFF forecast to positive cash flow (17.h) | 22.02 | -42.0% |
| 3 | Conglomerate | **Sum-of-the-parts** (C +3, D +2, P +1) | Diverse segments with segment data → SOTP; weak comparables → multiples *caution*; conglomerate discount in Module 8 (17.g) | 40.00 | +90.5% |
| 4 | Financially distressed | **Liquidation value** (C +3, D +1, P +1) | Going concern *uncertain* → liquidation primary, going-concern models *caution*, RI *need more information*; forced vs orderly recovery (17.b) | 0.00 forced headline (orderly 0.87)¹ | -100% (orderly -21.2%) |
| 5 | Controlling-interest acquisition | **FCFF** (C +3, D +2, P +3) | Controlling buyer sets dividend policy → DDM *not appropriate* despite C +4; investment value with synergies (17.c, 17.h) | 40.78 | +35.9% |

¹ Changed on 2026-12-09 by audit fix F1. The original report showed 0.87 (orderly) as the headline.

Every one of the 40 method verdicts (8 methods x 5 scenarios) and every C/D/P score matches the hand trace.
Supporting values, sensitivity ranges and warnings are listed in the results file. Examples:
- Scenario 2: "terminal value is 87% of firm value".
- Scenario 2 RI: "ROE below the cost of equity".
- Scenario 4: "in a forced liquidation, shareholders would receive nothing".

## 3. Reset and isolation (non-negotiable requirement)

Checked after every scenario, in the same app session:

| Check | Result (5/5 scenarios) |
|---|---|
| New analysis asks for confirmation before erasing a non-empty case | Pass |
| After "Yes, erase": a new case ID and an empty case | Pass |
| No screen, table or upload state left from the old case (0 leftover keys) | Pass |
| The previous company's name appears nowhere in the app's memory | Pass |
| The app returns to Module 1 | Pass |
| No earlier company appears in the next scenario's screens, report, Excel workbook or saved-case file | Pass |
| Cancel keeps the case untouched (unit test) | Pass |

## 4. Defects found during Stages 5-6, and fixes

| # | Found by | Problem | Fix | Status |
|---|---|---|---|---|
| 1 | Scenario runner | The report was **not** marked DRAFT when illustrative (teaching) inputs remained, contrary to what was promised at Stage 4 | New draft reason, listing the methods that still use illustrative inputs; shown in the app, PDF and Markdown | Fixed, tested |
| 2 | Scenario runner | Practice case 3 ticked three supporting methods that had no practice numbers, so they showed as "missing" and looked broken | Practice cases now tick only the methods they have numbers for; the rest keep their verdict in Module 6 and can be ticked | Fixed, tested |
| 3 | Scenario runner | Scenario 4's draft banner said "unresolved critical assumptions: **Assumption**" | Short names for summaries (e.g. "Going-concern assumption", "Earnings growth estimable") in 12 questions; used in the sidebar, report and Excel | Fixed, tested |
| 4 | Scenario runner | Excel "Results" listed missing inputs as codes (`ni, ncc, fcinv`) | Shown by name (e.g. "Fixed capital investment") | Fixed |
| 5 | Usability review | No orientation for a first-time user | "How this works" panel on the first question (opens by itself on an empty case) | Fixed |
| 6 | Browser check (Stage 4) | Step 6.0 text showed "(rules )" because of a formatting clash | Rewritten | Fixed |
| 7 | Setup test (Stage 7) | `setup_windows.bat` fallback install used the wrong pip option order | Corrected; setup re-run successfully | Fixed, tested |

A new check now also proves that ticking an eligible method without inputs shows "missing", never an invented number.
In scenario 3, FCFE lists its 10 missing inputs by name.

## 5. Limitations: what this testing does not cover

- **Real company data.** Only invented practice cases were used. Accuracy on real data depends on your inputs, and the
  report stays DRAFT until the illustrative values are replaced.
- **Visual layout.** Automated tests prove that every screen renders without error and that the exports are valid files. A
  full visual click-through in a browser was done for practice cases 3 and 5 only. The PDF was checked for validity and
  section content, not page by page.
- **The guided interview with your own answers** (Modules 1-5) is covered by screen-rendering tests and engine tests,
  not by a person answering every question. This is the most useful thing for you to try (see §6).
- **Online deployment** was not executed, because it needs your GitHub and Streamlit accounts.
- **Mac/Linux** were not tested (Windows only).

## 6. How to repeat these tests without programming

1. Double-click `run_tests.bat`. It finishes in about a minute with **ALL TESTS PASSED**, and `docs/05_scenario_test_results.md` is regenerated.
2. Manual check (10 minutes), for each practice case:
   1. Load it.
   2. Compare the Module 6 board with the table in §2.
   3. Open Module 9 and download the PDF.
   4. Press **New analysis → Yes, erase** and confirm that the sidebar says *new case*.
3. Then answer Modules 1-5 for a company you know, using "I don't know" at least once. Check that the item appears under
   *Unresolved assumptions* and in the report.
