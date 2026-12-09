# Use-case audit: ten new use cases

Audit date 2026-12-09 · App version as approved on 2026-12-07 (no app code was changed for the audit itself)

**Update, 2026-12-09: all five findings are fixed** (F3 with option (a), as you chose). After the fixes, **174 of 174
checks pass**. Each finding below keeps its original description and now has a *Fix* and a *Verified by* row.
See section 9 for the side effects, including a changed figure in practice case 4.

## 1. Summary

**What I audited.** I wrote ten new fictional use cases, different from the five practice cases. Each one aims at a
situation, rule or answer option the practice cases never exercise. For every case I wrote the expected result from
Reading 17 and CFA reasoning **before** running the app. Every expected value was calculated by hand, separately
from the app's code.

**Result at the time of the audit.** 168 of 172 checks passed. The audit recorded **5 findings** and
**2 observations**. The findings have since been fixed; the observations remain for your decision.

| Area | Verdict |
|---|---|
| Arithmetic (18 values, including control premium and DLOM) | **Correct.** Every figure matches the hand calculation to 4 decimals. |
| Refusing bad inputs (r <= g) and never inventing numbers | **Correct** |
| Reset and isolation (10 cases, one session) | **Correct.** 0 leftover keys; no earlier company appears anywhere. |
| Report: 14 sections, DRAFT banner, no wording that infers misconduct, valid PDF and Excel | **Correct** in all 10 cases |
| Method selection | **3 findings.** 7 of 10 cases match the curriculum expectation fully. |
| Robustness | **1 finding.** A malformed saved-case file can crash Module 7. |

**The finding that matters most is F1.** Under a *forced* liquidation premise, the app reports the *orderly*
liquidation value as its headline figure. In UC09 that is 13.60 per share instead of 3.80, which overstates the
primary value 3.6 times.

## 2. Method

1. **Pick the gaps.** I listed the answer options and rules that the five practice cases never trigger. Examples:
   banks, natural resources, a forced liquidation premise, statement-quality flags, a fairness opinion, a financial
   buyer, the `early` growth stage, `fair market value`, and perspective `other`. I then built one realistic case around
   each gap.
2. **Write the expectations first.** Each case's `expect` block in `tests/use_cases.yaml` comes with a written
   rationale and source. Where the app later disagreed, I did not change the expectation. The disagreement became a
   finding, and where the expectation itself is a judgement call, the finding says so.
3. **Check every number independently.** Multi-year values were calculated outside the app with plain arithmetic, and
   the working is recorded in the YAML file and in the results file.
4. **Run it the way a user would.** `tools/audit_use_cases.py` drives the real app headlessly. All ten cases run in
   **one** session: open the case, open Modules 6 to 9, build the report and exports, then **New analysis → Yes, erase**,
   then the next case.
5. **Read the output by hand.** I read every engine board and report beyond the automated checks, which is how the
   two observations in section 5 were found.

Evidence: [08_use_case_audit_results.md](08_use_case_audit_results.md), generated check by check. Inputs and expectations:
[tests/use_cases.yaml](../tests/use_cases.yaml).

## 3. Use-case register

"Checks" and "Result" are from the original audit run. After the fixes, every case passes all its checks
(UC01 22/22, UC08 18/18, UC09 21/21, UC10 14/14).

| ID | Use case (fictional company) | What it tests | Main LOS | Checks | Result |
|---|---|---|---|---|---|
| UC01 | Regional bank, equity research (Lakeshore Community Bank) | Rules for financial institutions; keeping cash-flow models away from a bank | 17.h | 21/22 | **F2** |
| UC02 | Private family company, fair market value for estate tax (Hollins & Daughters) | Private-company purpose, "not listed" worked out automatically, FMV, DLOM advisory and arithmetic | 17.c, 17.d | 17/17 | Pass |
| UC03 | Gold miner (Redcliff Gold Mining) | Asset-based rule for natural resources, cyclical-earnings advisory | 17.f, 17.h | 16/16 | Pass, see O2 |
| UC04 | Pre-revenue biotech (Veridian Therapeutics) | "Collect more information" when no model fits; no invented number | 17.h | 15/15 | Pass |
| UC05 | Cyclical machinery maker, impossible DDM inputs (Kessler Machine Tools) | r <= g refused with an explanation; FCFE still correct | 17.f | 13/13 | Pass |
| UC06 | Fairness opinion on a cash offer (Northgate Packaging) | Fairness purpose, control perspective blocking the DDM, EV/EBITDA with net debt | 17.d, 17.h | 17/17 | Pass |
| UC07 | Leveraged buyout by a PE fund (Brookfield Uniform Services) | Financial buyer, CC6 (investment value without synergies), changing leverage, control premium | 17.c, 17.h | 21/21 | Pass |
| UC08 | Statement-quality red flags (Pinnacle Home Appliances) | Quality checklist feeding the engine; wording never infers misconduct | 17.e | 15/16 | **F3** |
| UC09 | Forced liquidation (Corran Textiles) | Liquidation premise blocking going-concern models; headline liquidation figure | 17.b | 20/21 | **F1**, see O1 |
| UC10 | Two similar divisions, strategic minority stake (Alder Foods Group) | SOTP with non-diverse segments, CC1, AV3, perspective "other" | 17.g, 17.h | 13/14 | **F4** |
| - | Found while building UC02 and UC07 | A whole-number adjustment in a case file | - | - | **F5** |

## 4. Findings register

Severity: **High** gives a wrong headline number. **Medium** gives a misleading method recommendation.
**Low** is robustness or clarity.

### F1 - High - The forced-liquidation premise still reports the orderly liquidation value

| | |
|---|---|
| Use case | UC09. The analyst chose premise **liquidation** (forced), not **orderly liquidation**. |
| Expected | Headline 3.80 per share: forced proceeds 690, less costs 100 and liabilities 400, gives 190, over 50 shares. 13.60 should appear as the orderly alternative. |
| Actual | Headline **13.60** per share. Both figures appear in the calculation lines, but the headline always uses the orderly value. |
| Why it matters | The headline feeds the football field, the mispricing figure (+240% instead of -5% against a price of 4.00) and the report summary. R17 p2 separates liquidation value from orderly liquidation value. |
| Root cause | [evf/calcs/models.py:348](../evf/calcs/models.py#L348) always uses `eq_orderly`. The calculator is never told which premise was chosen in Module 3. |
| Recommended fix | Choose the headline from the premise: *liquidation* → forced; *orderly liquidation* → orderly; *uncertain* → forced (the conservative downside), with the other figure shown as the alternative. Add UC09 as a permanent test. |
| Fix | The Module 3 premise is now passed to the liquidation calculator. Headline: *liquidation* or *uncertain* → forced; *orderly liquidation*, *going concern* or not answered → orderly. Both figures are always shown, the chosen one is labelled "(headline)", and a note says why that figure was chosen. Files: `evf/analysis.py`, `evf/calcs/models.py`, `evf/calcs/registry.py`. |
| Verified by | UC09 now shows **3.80** (audit check passes). New tests cover all five premise cases. Side effect on practice case 4: see section 9. |
| Status | **Fixed** 2026-12-09 |

### F2 - Medium - FCFF is rated a cross-check for a bank

| | |
|---|---|
| Use case | UC01 (bank, high leverage, as banks are) |
| Expected | FCFF at most *Use with caution*: for a bank, debt is an operating input and free cash flow is hard to define (CFA). |
| Actual | *Supporting / cross-check* (C 0, D +1, P 0). The bank penalty F-C6 (-1) is cancelled by the high-leverage bonus F-C3 (+1). |
| Why it matters | A learner is told that FCFF is a valid cross-check for a bank. The DDM was still primary, so the headline is unaffected. |
| Root cause | [config/reading17/rules.yaml:94](../config/reading17/rules.yaml#L94). F-C3 rewards high leverage without excluding financial institutions; for a bank, high leverage is normal, not a reason to prefer FCFF. |
| Recommended fix | Restrict F-C3 to non-financial companies. Optionally make F-C6 stronger (-2) for FCFF and FCFE. This is a YAML change only. |
| Fix | F-C3 now applies only when the asset type is **not** "financial institution". This uses a new rule condition, `none_of`, documented at the top of `rules.yaml`. F-C6 was left at -1; the optional strengthening was not needed. |
| Verified by | UC01: FCFF is now *Use with caution*, and F-C3 no longer fires. New tests cover `none_of` and the bank FCFF verdict. |
| Status | **Fixed** 2026-12-09 |

### F3 - Medium (design question) - Quality red flags leave no primary method and do not explain why

| | |
|---|---|
| Use case | UC08 (profitable, stable dividend payer; one *significant* and one *warning* quality item) |
| Expected | A cash-flow or dividend model is still primary, with a clear instruction to adjust the reported figures first (R17 p4-p5, advisory AV9). |
| Actual | **No primary.** "Collect more information" switches on, and the banner says only "No method clearly fits yet", with nothing listed to find out. The cause is rule G3 (-1 Data), which takes DDM, FCFE, FCFF and multiples from D +1 to D 0. A primary needs D ≥ 1. Each method card does say the data dimension is too weak. |
| Why it matters | The remedy for quality flags is to **adjust** the inputs, not to collect more information. The banner points the learner the wrong way. |
| Root cause | [config/reading17/rules.yaml:58](../config/reading17/rules.yaml#L58) (G3), the primary rule in [evf/engine/engine.py:128](../evf/engine/engine.py#L128), and the banner text in [evf/ui/page_methods.py:31](../evf/ui/page_methods.py#L31). |
| Options | **(a)** Keep the conservative behaviour, but make the banner name the cause: "Statement-quality concerns lowered the data score of every method; adjust the reported figures (Module 5) and the engine will name a primary method." **(b)** Let quality concerns lower the score without removing primary status, and show a prominent "adjust first" warning. I recommend **(a)**, because it keeps the Stage 2 design and fixes the misleading message. |
| Decision | **Option (a)**, chosen by you on 2026-12-09. |
| Fix | The engine now records *why* there is no primary method: **quality** (a statement-quality rule, G3 or R-D3, pulled the best-fitting methods below the data threshold), **weak data**, or **no fit**. For *quality*, the Module 6 banner reads "Adjust the reported figures first". It names the affected methods, says that collecting more information will not help, and gives two ways forward: re-classify the item in Module 5 if the adjustment resolves the concern, or tick the best-fitting method as primary yourself with a rationale. The engine's conservative scoring is unchanged. Files: `evf/engine/engine.py`, `evf/ui/page_methods.py`. |
| Wording note | The suggested text "the engine will name a primary method" was **not** used. Adjusting the figures does not by itself change the Module 5 answer, so that promise would be untrue. |
| Verified by | UC08: still no primary (as intended), the reason is *quality*, and the banner shows the new text. The audit's UC08 expectation was updated to match option (a); the original expectation is kept as a comment in `tests/use_cases.yaml`. |
| Status | **Fixed** 2026-12-09 (option a) |

### F4 - Low/Medium - A perspective of "other" is never flagged

| | |
|---|---|
| Use case | UC10 (perspective = *other*) |
| Expected | Perspective listed under *Unresolved assumptions*, because R17 p7 needs purpose and perspective to be clear before a model is chosen. |
| Actual | Not listed. The engine treats "other" as answered, so the perspective rules never fire, and the DDM becomes primary without any perspective check. CC1 (M&A but minority stake) did fire correctly. |
| Root cause | [evf/conditions.py:13](../evf/conditions.py#L13): the unresolved values are *unknown, uncertain, undetermined*, and *other* is not among them. |
| Recommended fix | List perspective "other" as unresolved, with the text "describe the perspective, or choose minority / controlling / enterprise", while still letting the method gates pass. |
| Fix | A new setting in `rules.yaml`, `needs_description`, lists answers that count as given but are too vague to rely on. Perspective "other" is the only entry. Such answers appear under *Unresolved assumptions* in the app and the report, while the method gates still pass. |
| Verified by | UC10: perspective is listed as unresolved, and the DDM is still primary. New tests confirm that "other" is listed and that "minority" is not. |
| Status | **Fixed** 2026-12-09 |

### F5 - Low - A whole-number adjustment in a case file crashes Module 7

| | |
|---|---|
| Found | While building UC02 and UC07, written as `pct: 25` instead of `25.0` |
| Actual | Module 7 stops with "All numerical arguments must be of the same type". |
| Reachable? | Not through the screens, which always store decimals. Only through a hand-edited or externally produced saved-case file, which **Load a saved case** accepts. |
| Root cause | [evf/ui/page_valuation.py:268](../evf/ui/page_valuation.py#L268): the number box gets a whole-number value with decimal limits. [evf/session/state.py:85](../evf/session/state.py#L85) does not tidy numbers when loading. |
| Recommended fix | Convert the stored value to a decimal before showing it, and tidy numbers when loading a case file. |
| Fix | Every number box that shows a stored value now converts it to a decimal first: adjustments, the interpretation range and weights, and numeric interview answers. Loading a case file also turns whole-number percentages into decimals. Files: `evf/ui/common.py` (`as_float`), `evf/ui/page_valuation.py`, `evf/ui/page_interpret.py`, `evf/ui/widgets.py`, `evf/session/state.py`. |
| Verified by | UC02 now deliberately uses `pct: 25` (a whole number) and passes 17/17. New tests load a hand-edited file with `25` and open Module 7 with a whole-number adjustment, without a crash. |
| Status | **Fixed** 2026-12-09 |

## 5. Observations (no change recommended without your decision)

| ID | Observation | Where seen |
|---|---|---|
| O1 | **Advisories ignore the method verdicts and the premise.** With a liquidation premise, the app still suggests "use sales-based multiples" (AV8), although multiples are blocked, and "reading the market: what growth does the price imply?" (AV5), which means little for a company being wound up. | UC09 |
| O2 | **"Supporting / cross-check" is a broad category.** Any method with a total of at least +1 and no negative dimension qualifies. In UC03 the DDM is a cross-check on +1 (C 0, D 0, P +1) despite irregular dividends and low forecast confidence. This follows the Stage 2 threshold `eligible_min_total: 1`, so it is working as designed. A threshold of 2 would tighten it. | UC03, UC02 |

## 6. What the audit confirms is right

**Every calculation matches the independent hand calculation:**

| Case | Method | Hand | App |
|---|---|---|---|
| UC01 | Gordon DDM | 37.44 | 37.44 |
| UC01 | Residual income | 48.00 | 48.00 |
| UC01 | P/B multiple | 37.50 | 37.50 |
| UC02 | FCFE (3 years, then Gordon) | 5.7653 | 5.7653 |
| UC02 | After 25% DLOM | 4.3240 | 4.3240 |
| UC03 | Asset-based | 29.00 | 29.00 |
| UC03 | P/E multiple | 25.00 | 25.00 |
| UC05 | FCFE (5 years) | 53.7809 | 53.7809 |
| UC05 | DDM with r <= g | refuse | refused, with an explanation |
| UC06 | FCFF (5 years, plus cash, less debt) | 45.1517 | 45.1517 |
| UC06 | EV/EBITDA | 30.3333 | 30.3333 |
| UC07 | FCFF built from EBIT | 25.6339 | 25.6339 |
| UC07 | EV/EBITDA | 27.00 | 27.00 |
| UC07 | EV/EBITDA + 20% control premium | 32.40 | 32.40 |
| UC07 | FCFF (premium not applied) | 25.6339 | 25.6339 |
| UC08 | Gordon DDM | 25.75 | 25.75 |
| UC09 | Asset-based | 26.60 | 26.60 |
| UC09 | Liquidation, orderly figure | 13.60 | 13.60 (correct arithmetic; wrong headline, F1) |
| UC09 | Liquidation, forced headline (after the F1 fix) | 3.80 | 3.80 |
| UC10 | P/E multiple | 56.00 | 56.00 |

**The curriculum behaviours confirmed:**
- **Control perspective.** The DDM is blocked for a controlling buyer (UC06, UC07; R17 p7).
- **Natural resources.** Asset-based is primary for the natural-resource company (UC03; R17 p6).
- **Liquidation premise.** It blocks all five going-concern models (UC09; R17 p2).
- **Private company.** It triggers the DLOM advisory and suppresses "reading the market" (UC02).
- **Investment value.** Without synergies it is flagged as close to intrinsic value (UC07; R17 p2). A strategic buyer
  of a minority stake triggers CC1 (UC10).
- **Statement quality.** Items are reported by name, with no wording that infers misconduct (UC08).
- **Nothing fits.** When no model fits, no number is produced and the app asks for more information (UC04).

## 7. Limits of this audit

- The cases are fictional and written by the same team that built the app. An outside reviewer, such as a CFA
  charterholder, would add independence.
- Expectations marked as judgement calls (F3, O2) are open to debate. The curriculum gives criteria, not a scoring
  scale.
- The interview screens (Modules 1-5) were not answered by hand. The cases enter answers directly, as the practice
  cases do.

## 8. How to repeat the audit

Double-click **`run_use_case_audit.bat`**. It takes about 30 seconds and regenerates
`docs/08_use_case_audit_results.md`. With F1-F5 fixed, it should report **174 checks passed, 0 failed**.

The fixes also have permanent tests in `tests/test_audit_fixes.py` (14 tests), which run with everything else when
you double-click **`run_tests.bat`**.

## 9. Side effects of the fixes

| Fix | Side effect | Assessment |
|---|---|---|
| F1 | **Practice case 4 (Harbor Steel Works)**: going concern is *uncertain*, so the liquidation headline is now the forced figure. Forced proceeds of 790, less costs of 80 and liabilities of 1,000, give **-290**. That shows as **0.00 per share**, with the note that shareholders would receive nothing in a forced sale. The orderly **0.87** appears as the alternative. There is no tornado chart, because every shock still gives 0. | Intended. It is the correct downside under an uncertain premise. The practice-case test and the scenario runner now expect it, and `docs/05_test_report.md` records the change. |
| F2 | FCFF for other financial institutions loses the leverage point in the same way. Non-financial companies are unaffected. | Intended |
| F3 | The banner text for no primary now depends on the cause. The *weak data* and *no fit* wording applies to other cases, for example UC04 (no fit). | Intended |
| F4 | None outside perspective "other". | - |
| F5 | None. Numbers already stored as decimals look the same. | - |
