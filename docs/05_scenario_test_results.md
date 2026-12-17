# Stage 5 - Scenario test results (generated)

Generated 2026-12-17 11:33 by `tools/run_scenarios.py` in 34 s. Do not edit by hand: re-run `run_scenario_tests.bat` to refresh it.

**Overall: 130 checks passed, 0 failed.** All five scenarios ran one after another in ONE app session, with New analysis + confirmation between each.

| # | Scenario | Company (fictional) | Checks passed | Result |
|---|---|---|---|---|
| 1 | Mature dividend-paying company | Steadfast Consumer Brands (practice case) | 26/26 | PASS |
| 2 | High-growth company with limited earnings | Nimbus Cloud Software (practice case) | 26/26 | PASS |
| 3 | Conglomerate requiring sum-of-the-parts | Meridian Industries Group (practice case) | 26/26 | PASS |
| 4 | Financially distressed company | Harbor Steel Works (practice case) | 26/26 | PASS |
| 5 | Controlling-interest acquisition | Brightline Logistics (practice case) | 26/26 | PASS |

## Scenario 1: Mature dividend-paying company

**Methodology selection (engine output)**

| Method | Verdict | C | D | P | Total | Matches hand trace |
|---|---|---|---|---|---|---|
| Dividend discount model (DDM) | Primary | +4 | +2 | +1 | +7 | yes |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +3 | +2 | +1 | +6 | yes |
| Free cash flow to the firm (FCFF) | Supporting / cross-check | +2 | +2 | +0 | +4 | yes |
| Relative valuation (price multiples) | Supporting / cross-check | +1 | +1 | +1 | +3 | yes |
| Residual income (RI) | Supporting / cross-check | +0 | +2 | +0 | +2 | yes |
| Asset-based valuation | Use with caution | -3 | -2 | +0 | -5 | yes |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | yes |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | yes |

**Valuation (illustrative practice inputs)**

| Method | Role | Variant | Value per share | Sensitivity range | Warnings |
|---|---|---|---|---|---|
| Dividend discount model | primary | gordon | 46.22 | 31.69 to 84.00 |  |
| Free cash flow to equity | supporting | direct | 44.95 | 33.97 to 68.37 |  |
| Free cash flow to the firm | supporting | direct | 67.03 | 45.57 to 122.63 |  |
| Residual income | supporting | single | 41.45 | 33.23 to 53.33 |  |
| Relative valuation (multiples) | supporting | P/E | 53.65 | 34.34 to 77.26 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |

Primary estimate (Dividend discount model) 46.22 vs illustrative market price 52.00: -11.1% (value/price - 1). This is a teaching number, not a recommendation.

**Checks**

| Check | Result | Detail |
|---|---|---|
| Starts from an empty case | PASS | case ID 5a0877917bb2 |
| Starts on Module 1 | PASS | 1. Valuation objective |
| Practice case loaded into a NEW case ID | PASS | 5a0877917bb2 -> 1289d2eba4ee |
| Company shown in sidebar | PASS | Steadfast Consumer Brands (practice case) |
| Opens at Module 6 | PASS | 6. Methodology selection |
| All 8 method verdicts and C/D/P points match the hand trace | PASS | 8/8 match |
| Ticking a method without inputs shows 'missing', never an invented number | PASS | not applicable: every eligible method has practice inputs |
| Module 6 screen opens without error | PASS | 6. Methodology selection |
| Module 7 screen opens without error | PASS | 7. Valuation execution |
| Module 8 screen opens without error | PASS | 8. Interpretation |
| Module 9 screen opens without error | PASS | 9. Research report |
| Primary method produces a positive value per share (or a forced-liquidation floor of 0) | PASS | Dividend discount model 46.22 |
| Sensitivity analysis runs for the primary method | PASS |  |
| Every practice input is tagged 'Illustrative assumption' | PASS | ddm, fcfe, fcff, multiples, ri |
| Report has all 14 sections | PASS |  |
| Report is marked DRAFT because of illustrative inputs | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Dividend discount model, Free cash flow to equity, Free cash flow to the firm, Residual income, Relative valuation (multiples); 10 material challenges unanswered (Thesis audit) |
| Draft warning is visible on the report screen | PASS |  |
| Report labels its content (Fact / Estimate / Assumption) | PASS | Fact, Estimate, Assumption, Analyst judgement, Note |
| PDF export is a valid PDF | PASS | 27,252 bytes |
| Excel export opens with the expected sheets | PASS | Summary, Engine trace, Inputs, Input tables, Historical data, Results, Sensitivity, Statement quality, Industry, Unresolved |
| No data from earlier scenarios in screens, report or Excel | PASS | clean |
| New analysis asks for confirmation first | PASS |  |
| After confirming: new empty case | PASS | new case ID dc300aac4a31 |
| After confirming: no screen or upload state left from the old case | PASS | 0 leftover keys |
| After confirming: company name gone from memory | PASS |  |
| After confirming: back on Module 1 | PASS | 1. Valuation objective |

## Scenario 2: High-growth company with limited earnings

**Methodology selection (engine output)**

| Method | Verdict | C | D | P | Total | Matches hand trace |
|---|---|---|---|---|---|---|
| Free cash flow to the firm (FCFF) | Primary | +2 | +1 | +0 | +3 | yes |
| Residual income (RI) | Supporting / cross-check | +0 | +2 | +0 | +2 | yes |
| Relative valuation (price multiples) | Supporting / cross-check | +0 | +1 | +1 | +2 | yes |
| Free cash flow to equity (FCFE) | Use with caution | -1 | +1 | +1 | +1 | yes |
| Asset-based valuation | Use with caution | -3 | -2 | +0 | -5 | yes |
| Dividend discount model (DDM) | Not appropriate | +0 | +0 | +1 | +1 | yes |
| Liquidation value | Not appropriate | +1 | +0 | +0 | +1 | yes |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | yes |

**Valuation (illustrative practice inputs)**

| Method | Role | Variant | Value per share | Sensitivity range | Warnings |
|---|---|---|---|---|---|
| Free cash flow to the firm | primary | explicit | 22.02 | 16.70 to 32.67 | The terminal value is 87% of firm value. |
| Residual income | supporting | single | 3.43 | 2.25 to 5.00 | ROE is below the cost of equity: the model values the share below book value. |
| Relative valuation (multiples) | supporting | EV/Sales | 44.83 | 29.53 to 63.53 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |

Primary estimate (Free cash flow to the firm) 22.02 vs illustrative market price 38.00: -42.0% (value/price - 1). This is a teaching number, not a recommendation.

**Checks**

| Check | Result | Detail |
|---|---|---|
| Starts from an empty case | PASS | case ID dc300aac4a31 |
| Starts on Module 1 | PASS | 1. Valuation objective |
| Practice case loaded into a NEW case ID | PASS | dc300aac4a31 -> 2496c417a5a8 |
| Company shown in sidebar | PASS | Nimbus Cloud Software (practice case) |
| Opens at Module 6 | PASS | 6. Methodology selection |
| All 8 method verdicts and C/D/P points match the hand trace | PASS | 8/8 match |
| Ticking a method without inputs shows 'missing', never an invented number | PASS | not applicable: every eligible method has practice inputs |
| Module 6 screen opens without error | PASS | 6. Methodology selection |
| Module 7 screen opens without error | PASS | 7. Valuation execution |
| Module 8 screen opens without error | PASS | 8. Interpretation |
| Module 9 screen opens without error | PASS | 9. Research report |
| Primary method produces a positive value per share (or a forced-liquidation floor of 0) | PASS | Free cash flow to the firm 22.02 |
| Sensitivity analysis runs for the primary method | PASS |  |
| Every practice input is tagged 'Illustrative assumption' | PASS | fcff, multiples, ri |
| Report has all 14 sections | PASS |  |
| Report is marked DRAFT because of illustrative inputs | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Free cash flow to the firm, Residual income, Relative valuation (multiples); 8 material challenges unanswered (Thesis audit) |
| Draft warning is visible on the report screen | PASS |  |
| Report labels its content (Fact / Estimate / Assumption) | PASS | Fact, Estimate, Assumption, Analyst judgement, Note |
| PDF export is a valid PDF | PASS | 21,670 bytes |
| Excel export opens with the expected sheets | PASS | Summary, Engine trace, Inputs, Input tables, Historical data, Results, Sensitivity, Statement quality, Industry, Unresolved |
| No data from earlier scenarios in screens, report or Excel | PASS | clean |
| New analysis asks for confirmation first | PASS |  |
| After confirming: new empty case | PASS | new case ID 1bf5747c72d6 |
| After confirming: no screen or upload state left from the old case | PASS | 0 leftover keys |
| After confirming: company name gone from memory | PASS |  |
| After confirming: back on Module 1 | PASS | 1. Valuation objective |

## Scenario 3: Conglomerate requiring sum-of-the-parts

**Methodology selection (engine output)**

| Method | Verdict | C | D | P | Total | Matches hand trace |
|---|---|---|---|---|---|---|
| Sum-of-the-parts (SOTP) | Primary | +3 | +2 | +1 | +6 | yes |
| Dividend discount model (DDM) | Supporting / cross-check | +3 | +1 | +1 | +5 | yes |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +2 | +1 | +1 | +4 | yes |
| Free cash flow to the firm (FCFF) | Supporting / cross-check | +1 | +1 | +0 | +2 | yes |
| Residual income (RI) | Supporting / cross-check | +0 | +2 | +0 | +2 | yes |
| Asset-based valuation | Supporting / cross-check | +1 | +0 | +0 | +1 | yes |
| Relative valuation (price multiples) | Use with caution | +0 | -1 | +1 | +0 | yes |
| Liquidation value | Not appropriate | +0 | +1 | +0 | +1 | yes |

**Valuation (illustrative practice inputs)**

| Method | Role | Variant | Value per share | Sensitivity range | Warnings |
|---|---|---|---|---|---|
| Dividend discount model | supporting | two_stage | 22.86 | 17.31 to 34.69 |  |
| Free cash flow to the firm | supporting | direct | 30.36 | 19.97 to 52.54 |  |
| Sum-of-the-parts | primary | standard | 40.00 | 27.95 to 52.05 |  |

Primary estimate (Sum-of-the-parts) 40.00 vs illustrative market price 21.00: +90.5% (value/price - 1). This is a teaching number, not a recommendation.

**Checks**

| Check | Result | Detail |
|---|---|---|
| Starts from an empty case | PASS | case ID 1bf5747c72d6 |
| Starts on Module 1 | PASS | 1. Valuation objective |
| Practice case loaded into a NEW case ID | PASS | 1bf5747c72d6 -> 41be8ccbb92b |
| Company shown in sidebar | PASS | Meridian Industries Group (practice case) |
| Opens at Module 6 | PASS | 6. Methodology selection |
| All 8 method verdicts and C/D/P points match the hand trace | PASS | 8/8 match |
| Ticking a method without inputs shows 'missing', never an invented number | PASS | Free cash flow to equity: missing Net income; Non-cash charges (depreciation etc.); Fixed capital investment (capex); Working capital investment; Net borrowing (new debt - repayments); High-growth rate g1 (% a year); Years of high growth n (0 = single stage); Long-term growth rate g_L (%); Required return on equity r (%); Shares outstanding |
| Module 6 screen opens without error | PASS | 6. Methodology selection |
| Module 7 screen opens without error | PASS | 7. Valuation execution |
| Module 8 screen opens without error | PASS | 8. Interpretation |
| Module 9 screen opens without error | PASS | 9. Research report |
| Primary method produces a positive value per share (or a forced-liquidation floor of 0) | PASS | Sum-of-the-parts 40.00 |
| Sensitivity analysis runs for the primary method | PASS |  |
| Every practice input is tagged 'Illustrative assumption' | PASS | ddm, fcff, sotp |
| Report has all 14 sections | PASS |  |
| Report is marked DRAFT because of illustrative inputs | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Dividend discount model, Free cash flow to the firm, Sum-of-the-parts; 11 material challenges unanswered (Thesis audit) |
| Draft warning is visible on the report screen | PASS |  |
| Report labels its content (Fact / Estimate / Assumption) | PASS | Fact, Estimate, Assumption, Analyst judgement, Note |
| PDF export is a valid PDF | PASS | 24,309 bytes |
| Excel export opens with the expected sheets | PASS | Summary, Engine trace, Inputs, Input tables, Historical data, Results, Sensitivity, Statement quality, Industry, Unresolved |
| No data from earlier scenarios in screens, report or Excel | PASS | clean |
| New analysis asks for confirmation first | PASS |  |
| After confirming: new empty case | PASS | new case ID 7c99ae725b4f |
| After confirming: no screen or upload state left from the old case | PASS | 0 leftover keys |
| After confirming: company name gone from memory | PASS |  |
| After confirming: back on Module 1 | PASS | 1. Valuation objective |

## Scenario 4: Financially distressed company

**Methodology selection (engine output)**

| Method | Verdict | C | D | P | Total | Matches hand trace |
|---|---|---|---|---|---|---|
| Liquidation value | Primary | +3 | +1 | +1 | +5 | yes |
| Asset-based valuation | Supporting / cross-check | +2 | +0 | +1 | +3 | yes |
| Relative valuation (price multiples) | Use with caution | +0 | -1 | +0 | -1 | yes |
| Free cash flow to the firm (FCFF) | Use with caution | -1 | +0 | -1 | -2 | yes |
| Free cash flow to equity (FCFE) | Use with caution | -5 | +0 | +0 | -5 | yes |
| Residual income (RI) | Need more information | -1 | +0 | -1 | -2 | yes |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | yes |
| Dividend discount model (DDM) | Not appropriate | -2 | +0 | +0 | -2 | yes |

**Valuation (illustrative practice inputs)**

| Method | Role | Variant | Value per share | Sensitivity range | Warnings |
|---|---|---|---|---|---|
| Asset-based valuation | supporting | standard | 2.07 | -1.01 to 5.15 |  |
| Liquidation value | primary | standard | 0.00 | 0.00 to 0.87 | Headline = forced-sale value, used as the downside because the going-concern assumption is uncertain. The orderly figure is shown as the alternative (R17 p2).; In a forced liquidation, shareholders would receive nothing (equity floored at zero per share). |

Primary estimate (Liquidation value) 0.00 vs illustrative market price 1.10: -100.0% (value/price - 1). This is a teaching number, not a recommendation.

**Checks**

| Check | Result | Detail |
|---|---|---|
| Starts from an empty case | PASS | case ID 7c99ae725b4f |
| Starts on Module 1 | PASS | 1. Valuation objective |
| Practice case loaded into a NEW case ID | PASS | 7c99ae725b4f -> 3815f646a1f9 |
| Company shown in sidebar | PASS | Harbor Steel Works (practice case) |
| Opens at Module 6 | PASS | 6. Methodology selection |
| All 8 method verdicts and C/D/P points match the hand trace | PASS | 8/8 match |
| Ticking a method without inputs shows 'missing', never an invented number | PASS | not applicable: every eligible method has practice inputs |
| Module 6 screen opens without error | PASS | 6. Methodology selection |
| Module 7 screen opens without error | PASS | 7. Valuation execution |
| Module 8 screen opens without error | PASS | 8. Interpretation |
| Module 9 screen opens without error | PASS | 9. Research report |
| Primary method produces a positive value per share (or a forced-liquidation floor of 0) | PASS | Liquidation value 0.00 (forced-sale headline; orderly alternative 0.87) |
| Sensitivity analysis runs for the primary method | PASS | no tornado for a value floored at 0: every shock still gives 0 |
| Every practice input is tagged 'Illustrative assumption' | PASS | asset_based, liquidation |
| Report has all 14 sections | PASS |  |
| Report is marked DRAFT because of illustrative inputs | PASS | unresolved critical assumptions: Going-concern assumption; the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Asset-based valuation, Liquidation value; 5 material challenges unanswered (Thesis audit) |
| Draft warning is visible on the report screen | PASS |  |
| Report labels its content (Fact / Estimate / Assumption) | PASS | Fact, Estimate, Assumption, Analyst judgement, Note |
| PDF export is a valid PDF | PASS | 14,162 bytes |
| Excel export opens with the expected sheets | PASS | Summary, Engine trace, Inputs, Input tables, Historical data, Results, Sensitivity, Statement quality, Industry, Unresolved |
| No data from earlier scenarios in screens, report or Excel | PASS | clean |
| New analysis asks for confirmation first | PASS |  |
| After confirming: new empty case | PASS | new case ID e208c3c8192c |
| After confirming: no screen or upload state left from the old case | PASS | 0 leftover keys |
| After confirming: company name gone from memory | PASS |  |
| After confirming: back on Module 1 | PASS | 1. Valuation objective |

## Scenario 5: Controlling-interest acquisition

**Methodology selection (engine output)**

| Method | Verdict | C | D | P | Total | Matches hand trace |
|---|---|---|---|---|---|---|
| Free cash flow to the firm (FCFF) | Primary | +3 | +2 | +3 | +8 | yes |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +2 | +2 | +1 | +5 | yes |
| Residual income (RI) | Supporting / cross-check | +1 | +2 | +0 | +3 | yes |
| Relative valuation (price multiples) | Supporting / cross-check | +1 | +1 | +1 | +3 | yes |
| Asset-based valuation | Use with caution | -1 | -2 | +0 | -3 | yes |
| Dividend discount model (DDM) | Not appropriate | +4 | +2 | +0 | +6 | yes |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +1 | +1 | yes |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | yes |

**Valuation (illustrative practice inputs)**

| Method | Role | Variant | Value per share | Sensitivity range | Warnings |
|---|---|---|---|---|---|
| Free cash flow to equity | supporting | direct | 29.66 | 23.77 to 40.20 |  |
| Free cash flow to the firm | primary | components | 40.78 | 29.62 to 64.57 |  |
| Residual income | supporting | single | 34.71 | 28.12 to 43.50 |  |
| Relative valuation (multiples) | supporting | EV/EBITDA | 38.88 | 20.92 to 60.82 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |

Primary estimate (Free cash flow to the firm) 40.78 vs illustrative market price 30.00: +35.9% (value/price - 1). This is a teaching number, not a recommendation.

**Checks**

| Check | Result | Detail |
|---|---|---|
| Starts from an empty case | PASS | case ID e208c3c8192c |
| Starts on Module 1 | PASS | 1. Valuation objective |
| Practice case loaded into a NEW case ID | PASS | e208c3c8192c -> 60d693318bd3 |
| Company shown in sidebar | PASS | Brightline Logistics (practice case) |
| Opens at Module 6 | PASS | 6. Methodology selection |
| All 8 method verdicts and C/D/P points match the hand trace | PASS | 8/8 match |
| Ticking a method without inputs shows 'missing', never an invented number | PASS | not applicable: every eligible method has practice inputs |
| Module 6 screen opens without error | PASS | 6. Methodology selection |
| Module 7 screen opens without error | PASS | 7. Valuation execution |
| Module 8 screen opens without error | PASS | 8. Interpretation |
| Module 9 screen opens without error | PASS | 9. Research report |
| Primary method produces a positive value per share (or a forced-liquidation floor of 0) | PASS | Free cash flow to the firm 40.78 |
| Sensitivity analysis runs for the primary method | PASS |  |
| Every practice input is tagged 'Illustrative assumption' | PASS | fcfe, fcff, multiples, ri |
| Report has all 14 sections | PASS |  |
| Report is marked DRAFT because of illustrative inputs | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Free cash flow to equity, Free cash flow to the firm, Residual income, Relative valuation (multiples); 10 material challenges unanswered (Thesis audit) |
| Draft warning is visible on the report screen | PASS |  |
| Report labels its content (Fact / Estimate / Assumption) | PASS | Fact, Estimate, Assumption, Analyst judgement, Note |
| PDF export is a valid PDF | PASS | 26,428 bytes |
| Excel export opens with the expected sheets | PASS | Summary, Engine trace, Inputs, Input tables, Historical data, Results, Sensitivity, Statement quality, Industry, Unresolved |
| No data from earlier scenarios in screens, report or Excel | PASS | clean |
| New analysis asks for confirmation first | PASS |  |
| After confirming: new empty case | PASS | new case ID 143b3539d7f0 |
| After confirming: no screen or upload state left from the old case | PASS | 0 leftover keys |
| After confirming: company name gone from memory | PASS |  |
| After confirming: back on Module 1 | PASS | 1. Valuation objective |
