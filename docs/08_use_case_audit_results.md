# Use-case audit - generated results

Generated 2026-12-17 11:34 by `tools/audit_use_cases.py` from `tests/use_cases.yaml` in 43 s. Do not edit by hand. The written audit with findings is `docs/08_use_case_audit.md`.

**174 checks passed, 0 failed.** All ten use cases ran in ONE app session with New analysis + confirmation between each.

| Use case | Checks | Failed checks |
|---|---|---|
| UC01 Regional bank - equity research, minority | 22/22 | - |
| UC02 Private family company - fair market value for estate/tax | 17/17 | - |
| UC03 Gold miner - natural-resource company | 16/16 | - |
| UC04 Pre-revenue biotech - nothing fits yet | 15/15 | - |
| UC05 Cyclical industrial - impossible DDM inputs | 13/13 | - |
| UC06 Fairness opinion on a cash offer | 17/17 | - |
| UC07 Leveraged buyout by a private-equity fund | 21/21 | - |
| UC08 Statement-quality red flags | 18/18 | - |
| UC09 Forced liquidation premise | 21/21 | - |
| UC10 Two similar divisions, strategic minority stake, unclear perspective | 14/14 | - |

## UC01 Regional bank - equity research, minority

*Situation:* A listed regional bank with stable dividends and reliable book values. Free cash flow is hard to define for a bank (deposits and loans are operating items).  
*Tests:* Financial-institution rules (R-C2, E-C6, F-C6); whether FCF models are kept away from a bank.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Dividend discount model (DDM) | Primary | +4 | +1 | +1 | +6 | D-C1, D-C2, D-C5, D-D1, D-P1 |
| Residual income (RI) | Supporting / cross-check | +3 | +2 | +0 | +5 | R-C2, R-C3, R-D1, R-D2 |
| Relative valuation (price multiples) | Supporting / cross-check | +1 | +1 | +1 | +3 | M-C1, M-D1, M-P1 |
| Asset-based valuation | Supporting / cross-check | +1 | +0 | +0 | +1 | A-C2 |
| Free cash flow to equity (FCFE) | Use with caution | -1 | +1 | +1 | +1 | E-C3, E-C5, E-C6, E-D1, E-P1 |
| Free cash flow to the firm (FCFF) | Use with caution | -1 | +1 | +0 | +0 | F-C6, F-D1 |
| Liquidation value | Not appropriate | +0 | +1 | +0 | +1 | L-C3, L-D2 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |

Advisories: AV5, AV11, AV13 · Consistency checks: none · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Dividend discount model | primary | gordon | 37.44 | 37.44 |  |
| Residual income | supporting | single | 48.00 | 48.00 |  |
| Relative valuation (multiples) | supporting | P/B | 37.50 | 37.50 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |

Hand calculation, ddm: 1.80 x 1.04 / (0.09 - 0.04) = 37.44

Hand calculation, ri: 30 + (0.12 - 0.09) x 30 / (0.09 - 0.04) = 30 + 18 = 48.00

Hand calculation, multiples: median(1.1, 1.2, 1.3, 1.5) = 1.25;  1.25 x 30 = 37.50

*Expectation rationale:* CFA: RI suits financial institutions (meaningful book values); DDM suits a stable dividend payer from a minority perspective. FCFF is ill-suited to a bank because debt is an operating input, so it should be at most 'use with caution' (R17 p7 criteria: company characteristics).

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID 85bf1123aa54 |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Primary is one of ['ddm', 'ri'] | PASS | primary = ['ddm'] |
| [Method] Not primary: ['fcff', 'fcfe'] | PASS | primary = ['ddm'] |
| [Method] Residual income (RI): verdict in ['primary', 'supporting'] | PASS | got supporting (C +3, D +2, P +0; rules R-C2, R-C3, R-D1, R-D2) |
| [Method] Relative valuation (price multiples): verdict in ['primary', 'supporting'] | PASS | got supporting (C +1, D +1, P +1; rules M-C1, M-D1, M-P1) |
| [Method] Free cash flow to the firm (FCFF): verdict in ['caution', 'not_appropriate'] | PASS | got caution (C -1, D +1, P +0; rules F-C6, F-D1) |
| [Method] Liquidation value: verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D +1, P +0; rules L-C3, L-D2) |
| [Method] Sum-of-the-parts (SOTP): verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D +0, P +0; rules S-C1) |
| [Rules] ri fires ['R-C2'] | PASS | fired: R-C2, R-C3, R-D1, R-D2 |
| [Rules] fcff fires ['F-C6'] | PASS | fired: F-C6, F-D1 |
| [Rules] fcfe fires ['E-C6'] | PASS | fired: E-C3, E-C5, E-C6, E-D1, E-P1 |
| [Advisory] AV5 shown | PASS | shown: AV5, AV11, AV13 |
| [Calc] Dividend discount model = 37.4400 (hand) | PASS | app 37.4400 |
| [Calc] Residual income = 48.0000 (hand) | PASS | app 48.0000 |
| [Calc] Relative valuation (multiples) = 37.5000 (hand) | PASS | app 37.5000 |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Dividend discount model, Residual income, Relative valuation (multiples); 9 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 19,703 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC02 Private family company - fair market value for estate/tax

*Situation:* Unlisted company, minority block of shares gifted to family members; irregular dividends; weak comparables.  
*Tests:* Private-company purpose, derived 'not listed', fair market value definition, DLOM advisory and DLOM adjustment arithmetic.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Free cash flow to equity (FCFE) | Primary | +4 | +1 | +1 | +6 | E-C1, E-C2, E-C5, E-D1, E-P1 |
| Free cash flow to the firm (FCFF) | Supporting / cross-check | +2 | +1 | +0 | +3 | F-C1, F-D1 |
| Residual income (RI) | Supporting / cross-check | +1 | +2 | +0 | +3 | R-C3, R-D1, R-D2 |
| Dividend discount model (DDM) | Supporting / cross-check | +0 | +1 | +1 | +2 | D-C3, D-C5, D-D1, D-P1 |
| Relative valuation (price multiples) | Use with caution | +1 | -1 | +1 | +1 | M-C1, M-D1, M-P1 |
| Asset-based valuation | Use with caution | -1 | -2 | +0 | -3 | A-C3, A-D1 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | L-C3, L-D1, L-D2 |

Advisories: AV2, AV11, AV13 · Consistency checks: none · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Free cash flow to equity | primary | direct | 5.77 | 4.32 |  |

Hand calculation, fcfe: FCFE 525.00, 551.25, 578.81 discounted at 12% = 1,320.19; TV = 578.81 x 1.025 / 0.095 = 6,245.08, PV 4,445.13; equity 5,765.32 / 1,000 shares = 5.7653

*Expectation rationale:* Irregular dividends do not reflect capacity to pay, so FCFE is the natural primary (R17 p5-p7). A private, minority, illiquid block calls for a discount for lack of marketability (CFA). There is no market price, so 'reading the market' (AV5) must not be suggested.

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID fa862c534b48 |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Primary is one of ['fcfe', 'fcff'] | PASS | primary = ['fcfe'] |
| [Method] Not primary: ['ddm', 'multiples'] | PASS | primary = ['fcfe'] |
| [Method] Dividend discount model (DDM): verdict in ['supporting', 'caution'] | PASS | got supporting (C +0, D +1, P +1; rules D-C3, D-C5, D-D1, D-P1) |
| [Method] Relative valuation (price multiples): verdict in ['supporting', 'caution'] | PASS | got caution (C +1, D -1, P +1; rules M-C1, M-D1, M-P1) |
| [Method] Liquidation value: verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D +0, P +0; rules L-C3, L-D1, L-D2) |
| [Advisory] AV2 shown | PASS | shown: AV2, AV11, AV13 |
| [Advisory] AV5 NOT shown | PASS | shown: AV2, AV11, AV13 |
| [Calc] Free cash flow to equity = 5.7653 (hand) | PASS | app 5.7653 |
| [Calc] Free cash flow to equity after adjustments = 4.3240 | PASS | app 4.3240; steps: Discount for lack of marketability -25% |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Free cash flow to equity; 4 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 12,866 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC03 Gold miner - natural-resource company

*Situation:* Listed miner whose value sits in proven reserves with independent valuations; earnings are cyclical with the gold price.  
*Tests:* Asset-based rule for natural resources (A-C1), cyclical-earnings advisory, low forecast confidence.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Asset-based valuation | Primary | +2 | +2 | +0 | +4 | A-C1, A-D1 |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +3 | +0 | +1 | +4 | E-C1, E-C2, E-D1, E-D2, E-P1 |
| Free cash flow to the firm (FCFF) | Supporting / cross-check | +2 | +0 | +0 | +2 | F-C1, F-D1, F-D2 |
| Residual income (RI) | Supporting / cross-check | +0 | +2 | +0 | +2 | R-D1, R-D2 |
| Relative valuation (price multiples) | Supporting / cross-check | +0 | +1 | +1 | +2 | M-C1, M-C2, M-D1, M-P1 |
| Dividend discount model (DDM) | Supporting / cross-check | +0 | +0 | +1 | +1 | D-C3, D-C5, D-D1, D-D2, D-P1 |
| Liquidation value | Not appropriate | +0 | +2 | +0 | +2 | L-C3, L-D1, L-D2 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |

Advisories: AV5, AV7, AV11, AV13 · Consistency checks: none · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Relative valuation (multiples) | supporting | P/E | 25.00 | 25.00 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |
| Asset-based valuation | primary | standard | 29.00 | 29.00 |  |

Hand calculation, asset_based: (3,500 + 700 + 200) - 1,500 = 2,900; / 100 shares = 29.00

Hand calculation, multiples: median(8, 10, 12) = 10;  10 x 2.5 = 25.00

*Expectation rationale:* R17 p6: asset-based models are commonly used for firms that own or control natural resources, so asset-based must be at least supporting. Cyclical earnings must be normalised before a P/E is applied (CFA).

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID 7f434ba745c7 |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Asset-based valuation: verdict in ['primary', 'supporting'] | PASS | got primary (C +2, D +2, P +0; rules A-C1, A-D1) |
| [Method] Liquidation value: verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D +2, P +0; rules L-C3, L-D1, L-D2) |
| [Method] Sum-of-the-parts (SOTP): verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D +0, P +0; rules S-C1) |
| [Rules] asset_based fires ['A-C1'] | PASS | fired: A-C1, A-D1 |
| [Rules] multiples fires ['M-C2'] | PASS | fired: M-C1, M-C2, M-D1, M-P1 |
| [Advisory] AV7 shown | PASS | shown: AV5, AV7, AV11, AV13 |
| [Calc] Asset-based valuation = 29.0000 (hand) | PASS | app 29.0000 |
| [Calc] Relative valuation (multiples) = 25.0000 (hand) | PASS | app 25.0000 |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Relative valuation (multiples), Asset-based valuation; 6 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 13,653 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC04 Pre-revenue biotech - nothing fits yet

*Situation:* Early-stage company with no revenue, negative cash flow, no dividends, unpredictable growth and weak peers.  
*Tests:* Collect-more-information mode when no model is suitable; the app must not produce a number or force a primary.

**Engine output** - collect-more-information mode ON

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Residual income (RI) | Use with caution | -1 | +1 | +0 | +0 | R-C1, R-C1b, R-C3, R-C4, R-C5, R-D1 |
| Relative valuation (price multiples) | Use with caution | +0 | -1 | +1 | +0 | M-D1, M-P1 |
| Free cash flow to equity (FCFE) | Use with caution | -2 | -1 | +1 | -2 | E-C1, E-C2, E-C5, E-D2, E-P1 |
| Free cash flow to the firm (FCFF) | Use with caution | -1 | -1 | +0 | -2 | F-C1, F-C4, F-C5, F-D2 |
| Asset-based valuation | Use with caution | -3 | -2 | +0 | -5 | A-C3, A-C4, A-D1 |
| Liquidation value | Not appropriate | +1 | +0 | +0 | +1 | L-C2, L-C3, L-D1, L-D2 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |
| Dividend discount model (DDM) | Not appropriate | -1 | -1 | +1 | -1 | D-C4, D-C6, D-D2, D-P1 |

Advisories: AV5, AV8, AV11, AV13 · Consistency checks: none · Unresolved: none

*Expectation rationale:* R17 p7: the model must fit the company and the data. With no dividends, negative cash flow, inestimable growth and weak data, no model fits; the honest answer is 'collect more information', not a forced recommendation or an invented number.

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID 357e76fe3c74 |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Not primary: ['ddm', 'fcfe', 'fcff', 'ri', 'multiples', 'asset_based', 'sotp', 'liquidation'] | PASS | primary = none |
| [Method] Dividend discount model (DDM): verdict in ['not_appropriate'] | PASS | got not_appropriate (C -1, D -1, P +1; rules D-C4, D-C6, D-D2, D-P1) |
| [Method] Liquidation value: verdict in ['not_appropriate'] | PASS | got not_appropriate (C +1, D +0, P +0; rules L-C2, L-C3, L-D1, L-D2) |
| [Method] Asset-based valuation: verdict in ['caution', 'not_appropriate'] | PASS | got caution (C -3, D -2, P +0; rules A-C3, A-C4, A-D1) |
| [Method] Collect-more-information mode = True | PASS | got True |
| [Advisory] AV8 shown | PASS | shown: AV5, AV8, AV11, AV13 |
| [Calc] No value is produced (nothing invented) | PASS | none produced |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | no valuation has been calculated yet; the analyst's conclusion has not been written; 2 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 8,234 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC05 Cyclical industrial - impossible DDM inputs

*Situation:* Mature, dividend-paying machinery maker. The analyst enters a growth rate above the required return in the DDM.  
*Tests:* Input validation: r <= g must be refused with an explanation; the supporting FCFE still values correctly.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Dividend discount model (DDM) | Primary | +4 | +1 | +1 | +6 | D-C1, D-C2, D-C5, D-D1, D-P1 |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +3 | +1 | +1 | +5 | E-C1, E-C5, E-D1, E-P1 |
| Free cash flow to the firm (FCFF) | Supporting / cross-check | +2 | +1 | +0 | +3 | F-C1, F-D1 |
| Residual income (RI) | Supporting / cross-check | +1 | +2 | +0 | +3 | R-C3, R-D1, R-D2 |
| Relative valuation (price multiples) | Supporting / cross-check | +0 | +1 | +1 | +2 | M-C1, M-C2, M-D1, M-P1 |
| Asset-based valuation | Use with caution | +1 | -2 | +0 | -1 | A-C3, A-D1 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | L-C3, L-D1, L-D2 |

Advisories: AV5, AV7, AV11, AV13 · Consistency checks: none · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Dividend discount model | primary | gordon | not calculated | - | The required return on equity (5.00%) must exceed the long-term growth rate (6.00%); otherwise the terminal value is infinite or negative. |
| Free cash flow to equity | supporting | direct | 53.78 | 53.78 |  |

Hand calculation, fcfe: FCFE 312.00, 324.48, 337.46, 350.96, 365.00 at 9% = 1,305.78; TV = 365.00 x 1.03 / 0.06 = 6,265.76, PV 4,072.32; equity 5,378.09 / 100 = 53.7809

*Expectation rationale:* The Gordon model requires r > g (CFA). Any number produced with r <= g would be fabricated. Cyclical earnings trigger the normalisation advisory.

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID 358f36ca7b8d |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Primary is one of ['ddm', 'fcfe', 'fcff'] | PASS | primary = ['ddm'] |
| [Method] Not primary: ['multiples'] | PASS | primary = ['ddm'] |
| [Advisory] AV7 shown | PASS | shown: AV5, AV7, AV11, AV13 |
| [Calc] Free cash flow to equity = 53.7809 (hand) | PASS | app 53.7809 |
| [Calc] Dividend discount model refuses impossible inputs (no number) | PASS | The required return on equity (5.00%) must exceed the long-term growth rate (6.00%); otherwise the terminal value is infinite or negative. |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Dividend discount model, Free cash flow to equity; 12 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 22,158 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC06 Fairness opinion on a cash offer

*Situation:* The board must give a fairness opinion to minority shareholders on a cash offer for 100% of the shares.  
*Tests:* Fairness-opinion purpose (F-P2, AV4), control perspective blocking the DDM, EV/EBITDA arithmetic with net debt.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Free cash flow to the firm (FCFF) | Primary | +2 | +2 | +3 | +7 | F-C1, F-D1, F-D2, F-P1, F-P2 |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +3 | +2 | +1 | +6 | E-C1, E-C5, E-D1, E-D2, E-P1 |
| Residual income (RI) | Supporting / cross-check | +1 | +2 | +0 | +3 | R-C3, R-D1, R-D2 |
| Relative valuation (price multiples) | Supporting / cross-check | +1 | +1 | +1 | +3 | M-C1, M-D1, M-P1 |
| Asset-based valuation | Use with caution | +1 | -2 | +0 | -1 | A-C3, A-D1 |
| Dividend discount model (DDM) | Not appropriate | +4 | +2 | +0 | +6 | D-C1, D-C2, D-C5, D-D1, D-D2, D-P2 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | L-C3, L-D1, L-D2 |

Advisories: AV1, AV4, AV5, AV11, AV13 · Consistency checks: none · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Free cash flow to the firm | primary | direct | 45.15 | 45.15 |  |
| Relative valuation (multiples) | supporting | EV/EBITDA | 30.33 | 30.33 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |

Hand calculation, fcff: FCFF 420.00, 441.00, 463.05, 486.20, 510.51 at 8.5% = 1,814.58; TV = 510.51 x 1.03 / 0.055 = 9,560.51, PV 6,358.17; firm value 8,172.75; equity = 8,172.75 - 1,500 + 100 = 6,772.75; / 150 = 45.1517

Hand calculation, multiples: median(7, 8, 9, 10) = 8.5; EV = 8.5 x 700 = 5,950; equity = 5,950 - 1,400 = 4,550; / 150 = 30.3333

*Expectation rationale:* A buyer of 100% sets dividend policy, so a cash-flow model fits better than a DDM (R17 p7). Fairness opinions use at least two methods (R17 p3).

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID 79d12243b215 |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Primary is one of ['fcff'] | PASS | primary = ['fcff'] |
| [Method] Dividend discount model (DDM): verdict in ['not_appropriate'] | PASS | got not_appropriate (C +4, D +2, P +0; rules D-C1, D-C2, D-C5, D-D1, D-D2, D-P2) |
| [Method] Relative valuation (price multiples): verdict in ['supporting'] | PASS | got supporting (C +1, D +1, P +1; rules M-C1, M-D1, M-P1) |
| [Rules] fcff fires ['F-P1', 'F-P2'] | PASS | fired: F-C1, F-D1, F-D2, F-P1, F-P2 |
| [Rules] ddm fires ['D-P2'] | PASS | fired: D-C1, D-C2, D-C5, D-D1, D-D2, D-P2 |
| [Advisory] AV1 shown | PASS | shown: AV1, AV4, AV5, AV11, AV13 |
| [Advisory] AV4 shown | PASS | shown: AV1, AV4, AV5, AV11, AV13 |
| [Calc] Free cash flow to the firm = 45.1517 (hand) | PASS | app 45.1517 |
| [Calc] Relative valuation (multiples) = 30.3333 (hand) | PASS | app 30.3333 |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Free cash flow to the firm, Relative valuation (multiples); 8 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 19,019 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC07 Leveraged buyout by a private-equity fund

*Situation:* A financial sponsor buys control and will add debt. No operating synergies; investment value is chosen.  
*Tests:* Financial buyer: CC6 (investment value without synergies), CC3 must stay silent; changing leverage; control premium arithmetic; precedent-transaction advisory.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Free cash flow to the firm (FCFF) | Primary | +3 | +2 | +3 | +8 | F-C1, F-C3, F-D1, F-D2, F-P1, F-P2 |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +2 | +2 | +1 | +5 | E-C1, E-C4, E-C5, E-D1, E-D2, E-P1 |
| Residual income (RI) | Supporting / cross-check | +1 | +2 | +0 | +3 | R-C3, R-D1, R-D2 |
| Relative valuation (price multiples) | Supporting / cross-check | +1 | +1 | +1 | +3 | M-C1, M-D1, M-P1 |
| Asset-based valuation | Use with caution | -1 | -2 | +0 | -3 | A-C3, A-D1 |
| Dividend discount model (DDM) | Not appropriate | +4 | +2 | +0 | +6 | D-C1, D-C2, D-C5, D-D1, D-D2, D-P2 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +1 | +1 | S-C1, S-P2 |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | L-C3, L-D1, L-D2 |

Advisories: AV1, AV5, AV10, AV11, AV13 · Consistency checks: CC6 · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Free cash flow to the firm | primary | components | 25.63 | 25.63 |  |
| Relative valuation (multiples) | supporting | EV/EBITDA | 27.00 | 32.40 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |

Hand calculation, fcff: FCFF0 = 1,000 x 0.75 + 200 - 300 - 50 = 600; grown 3% for 5 years (618.00 ... 695.56) at WACC 9% = 2,539.48; TV = 695.56 x 1.02 / 0.07 = 10,135.37, PV 6,587.29; firm value 9,126.77; equity 5,126.77 / 200 = 25.6339

Hand calculation, multiples: median(6, 7, 8) = 7; EV = 8,400; equity 5,400 / 200 = 27.00; with a 20% control premium 32.40 (premium applied to the trading-multiple value only, not to the control-basis FCFF)

*Expectation rationale:* A controlling buyer with changing leverage: FCFF over FCFE and DDM (R17 p7; CFA). Investment value with no buyer-specific synergies is close to intrinsic value (R17 p2), which CC6 should point out.

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID 3b36fd4085d4 |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Primary is one of ['fcff'] | PASS | primary = ['fcff'] |
| [Method] Not primary: ['fcfe', 'ddm'] | PASS | primary = ['fcff'] |
| [Method] Dividend discount model (DDM): verdict in ['not_appropriate'] | PASS | got not_appropriate (C +4, D +2, P +0; rules D-C1, D-C2, D-C5, D-D1, D-D2, D-P2) |
| [Advisory] AV1 shown | PASS | shown: AV1, AV5, AV10, AV11, AV13 |
| [Advisory] AV10 shown | PASS | shown: AV1, AV5, AV10, AV11, AV13 |
| [Advisory] AV3 NOT shown | PASS | shown: AV1, AV5, AV10, AV11, AV13 |
| [Consistency] CC6 raised | PASS | raised: CC6 |
| [Consistency] CC3 NOT raised | PASS | raised: CC6 |
| [Consistency] CC1 NOT raised | PASS | raised: CC6 |
| [Calc] Free cash flow to the firm = 25.6339 (hand) | PASS | app 25.6339 |
| [Calc] Relative valuation (multiples) = 27.0000 (hand) | PASS | app 27.0000 |
| [Calc] Relative valuation (multiples) after adjustments = 32.4000 | PASS | app 32.4000; steps: Control premium +20% |
| [Calc] Free cash flow to the firm after adjustments = 25.6339 | PASS | app 25.6339; steps: none |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Free cash flow to the firm, Relative valuation (multiples); 8 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 21,302 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC08 Statement-quality red flags

*Situation:* A profitable dividend payer whose filings show premature revenue recognition (significant) and off-balance-sheet financing (warning).  
*Tests:* Quality checklist feeding the engine (G3, R-D3), AV9 advisory, report wording that never infers misconduct.

**Engine output** - collect-more-information mode ON

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Dividend discount model (DDM) | Supporting / cross-check | +4 | +0 | +1 | +5 | G3, D-C1, D-C2, D-C5, D-D1, D-P1 |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +3 | +0 | +1 | +4 | G3, E-C1, E-C5, E-D1, E-P1 |
| Free cash flow to the firm (FCFF) | Supporting / cross-check | +2 | +0 | +0 | +2 | G3, F-C1, F-D1 |
| Relative valuation (price multiples) | Supporting / cross-check | +1 | +0 | +1 | +2 | G3, M-C1, M-D1, M-P1 |
| Residual income (RI) | Supporting / cross-check | +1 | +0 | +0 | +1 | R-C3, R-D1, R-D2, R-D3 |
| Asset-based valuation | Use with caution | +1 | -2 | +0 | -1 | A-C3, A-D1 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | L-C3, L-D1, L-D2 |

Advisories: AV5, AV9, AV11, AV13 · Consistency checks: none · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Dividend discount model | supporting | gordon | 25.75 | 25.75 |  |

Hand calculation, ddm: 1.5 x 1.03 / (0.09 - 0.03) = 25.75

*Expectation rationale:* R17 p4-p5: quality issues must be reflected in the valuation - accounting-based models (RI) are hurt most. The app must describe warning signs without inferring misconduct (project rule).

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID d76981bc338f |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Not primary: ['ri'] | PASS | primary = none |
| [Method] No primary, and the reason is 'quality' | PASS | primary = none; reason = quality; leaders = ['ddm'] |
| [Method] Module 6 banner says "Adjust the reported figures first" | PASS | **Adjust the reported figures first.** Statement-quality concerns from Module 5 lowered the data score of the best-fitting method(s) (Divide... |
| [Method] Module 6 banner says "Statement-quality concerns from Module 5" | PASS | **Adjust the reported figures first.** Statement-quality concerns from Module 5 lowered the data score of the best-fitting method(s) (Divide... |
| [Rules] ddm fires ['G3'] | PASS | fired: G3, D-C1, D-C2, D-C5, D-D1, D-P1 |
| [Rules] ri fires ['R-D3'] | PASS | fired: R-C3, R-D1, R-D2, R-D3 |
| [Advisory] AV9 shown | PASS | shown: AV5, AV9, AV11, AV13 |
| [Calc] Dividend discount model = 25.7500 (hand) | PASS | app 25.7500 |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Dividend discount model; 8 material challenges unanswered (Thesis audit) |
| [Report] mentions 'Accelerating or premature revenue recognition' | PASS |  |
| [Report] mentions 'Off-balance-sheet financing' | PASS |  |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 16,406 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC09 Forced liquidation premise

*Situation:* Lenders have called the loans and the company will be wound up quickly. The analyst chooses 'liquidation' (not orderly) as the premise of value.  
*Tests:* Liquidation premise blocking going-concern models (G1); which liquidation figure is the headline.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Liquidation value | Primary | +3 | +2 | +3 | +8 | L-C1, L-C2, L-D1, L-D2, L-P1 |
| Asset-based valuation | Supporting / cross-check | +2 | +2 | +1 | +5 | A-C3, A-C5, A-D1, A-P1 |
| Free cash flow to the firm (FCFF) | Not appropriate | +0 | +0 | +0 | +0 | G1, F-C1, F-C3, F-C4, F-C5, F-D1, F-D2 |
| Relative valuation (price multiples) | Not appropriate | +0 | -1 | +1 | +0 | G1, M-D1, M-P1 |
| Sum-of-the-parts (SOTP) | Not appropriate | +0 | +0 | +0 | +0 | S-C1 |
| Dividend discount model (DDM) | Not appropriate | -1 | -1 | +1 | -1 | G1, D-C4, D-C6, D-C7, D-D2, D-P1 |
| Residual income (RI) | Not appropriate | +0 | -1 | +0 | -1 | G1, R-C1, R-C1b, R-C3, R-C5, R-D1, R-D2 |
| Free cash flow to equity (FCFE) | Not appropriate | -4 | +0 | +1 | -3 | G1, E-C1, E-C2, E-C3, E-C4, E-C5, E-D1, E-D2, E-P1 |

Advisories: AV5, AV8, AV11, AV13 · Consistency checks: none · Unresolved: none

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Asset-based valuation | supporting | standard | 26.60 | 26.60 |  |
| Liquidation value | primary | standard | 3.80 | 3.80 | Headline = forced-sale value, because the premise chosen in Module 3 is liquidation (a quick sale). The orderly figure is shown as the alternative (R17 p2). |

Hand calculation, liquidation: Forced proceeds 150 + 300 + 240 = 690; less costs 100 and liabilities 400 = 190; / 50 = 3.80 (orderly would be 1,180 - 500 = 680 -> 13.60)

Hand calculation, asset_based: (450 + 900 + 380) - 400 = 1,330; / 50 = 26.60

*Expectation rationale:* R17 p2: liquidation value is what the assets fetch sold separately; ORDERLY liquidation value applies when they can be sold over time for better prices. The analyst chose a quick (forced) liquidation, so the headline value should be the forced figure, 3.80, with 13.60 shown as the orderly alternative.

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID ab026cf587de |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Primary is one of ['liquidation'] | PASS | primary = ['liquidation'] |
| [Method] Dividend discount model (DDM): verdict in ['not_appropriate'] | PASS | got not_appropriate (C -1, D -1, P +1; rules G1, D-C4, D-C6, D-C7, D-D2, D-P1) |
| [Method] Free cash flow to equity (FCFE): verdict in ['not_appropriate'] | PASS | got not_appropriate (C -4, D +0, P +1; rules G1, E-C1, E-C2, E-C3, E-C4, E-C5, E-D1, E-D2, E-P1) |
| [Method] Free cash flow to the firm (FCFF): verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D +0, P +0; rules G1, F-C1, F-C3, F-C4, F-C5, F-D1, F-D2) |
| [Method] Residual income (RI): verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D -1, P +0; rules G1, R-C1, R-C1b, R-C3, R-C5, R-D1, R-D2) |
| [Method] Relative valuation (price multiples): verdict in ['not_appropriate'] | PASS | got not_appropriate (C +0, D -1, P +1; rules G1, M-D1, M-P1) |
| [Method] Asset-based valuation: verdict in ['primary', 'supporting'] | PASS | got supporting (C +2, D +2, P +1; rules A-C3, A-C5, A-D1, A-P1) |
| [Rules] fcff fires ['G1'] | PASS | fired: G1, F-C1, F-C3, F-C4, F-C5, F-D1, F-D2 |
| [Rules] multiples fires ['G1'] | PASS | fired: G1, M-D1, M-P1 |
| [Advisory] AV12 NOT shown | PASS | shown: AV5, AV8, AV11, AV13 |
| [Consistency] CC2 NOT raised | PASS | raised: none |
| [Calc] Liquidation value = 3.8000 (hand) | PASS | app 3.8000 |
| [Calc] Asset-based valuation = 26.6000 (hand) | PASS | app 26.6000 |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Asset-based valuation, Liquidation value; 6 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 14,225 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |

## UC10 Two similar divisions, strategic minority stake, unclear perspective

*Situation:* A strategic buyer takes a 20% stake in a company with two divisions that share one business model. The analyst ticks 'other' for perspective.  
*Tests:* SOTP with non-diverse segments (S-C2 = -1), CC1 (M&A but minority), AV3 (synergies), handling of perspective 'other'.

**Engine output**

| Method | Verdict | C | D | P | Total | Rules fired |
|---|---|---|---|---|---|---|
| Dividend discount model (DDM) | Primary | +4 | +1 | +0 | +5 | D-C1, D-C2, D-C5, D-D1 |
| Free cash flow to equity (FCFE) | Supporting / cross-check | +3 | +1 | +0 | +4 | E-C1, E-C5, E-D1 |
| Free cash flow to the firm (FCFF) | Supporting / cross-check | +2 | +1 | +1 | +4 | F-C1, F-D1, F-P2 |
| Residual income (RI) | Supporting / cross-check | +1 | +2 | +0 | +3 | R-C3, R-D1, R-D2 |
| Relative valuation (price multiples) | Supporting / cross-check | +1 | +1 | +1 | +3 | M-C1, M-D1, M-P1 |
| Sum-of-the-parts (SOTP) | Use with caution | -1 | +2 | +1 | +2 | S-C2, S-D1, S-P2 |
| Asset-based valuation | Use with caution | -1 | -2 | +0 | -3 | A-C3, A-D1 |
| Liquidation value | Not appropriate | +0 | +0 | +0 | +0 | L-C3, L-D1, L-D2 |

Advisories: AV3, AV5, AV11, AV13 · Consistency checks: CC1 · Unresolved: perspective

**Calculations**

| Method | Role | Variant | App value / share | After adjustments | Note |
|---|---|---|---|---|---|
| Dividend discount model | primary | gordon | not calculated | - | Current annual dividend per share D0; Constant growth rate g (%); Required return on equity r (%) |
| Relative valuation (multiples) | supporting | P/E | 56.00 | 56.00 | Relative value, not intrinsic value: if the peers are mispriced, so is this estimate (R17 p6). |

Hand calculation, multiples: median(12, 14, 16) = 14;  14 x 4 = 56.00

*Expectation rationale:* R17 p6: SOTP is most useful when divisions have different business models and risk; similar divisions gain little. R17 p7 requires the purpose and perspective to be clear before choosing a model, so an 'other' perspective should be flagged for clarification rather than silently ignored.

| Check | Result | Detail |
|---|---|---|
| [Standing] Starts from an empty case | PASS | case ID b80e5a6d024c |
| [Standing] Case opens at Module 6 without error | PASS | 6. Methodology selection |
| [Method] Not primary: ['sotp'] | PASS | primary = ['ddm'] |
| [Rules] sotp fires ['S-C2'] | PASS | fired: S-C2, S-D1, S-P2 |
| [Advisory] AV3 shown | PASS | shown: AV3, AV5, AV11, AV13 |
| [Consistency] CC1 raised | PASS | raised: CC1 |
| [Unresolved] 'Valuation perspective' listed as unresolved | PASS | listed: perspective |
| [Calc] Relative valuation (multiples) = 56.0000 (hand) | PASS | app 56.0000 |
| [Standing] Modules 7-9 open without error | PASS | 9. Research report |
| [Report] 14 sections, marked DRAFT | PASS | unresolved critical assumptions: Valuation perspective; the analyst's conclusion has not been written; illustrative (teaching) inputs are still used in: Relative valuation (multiples); 6 material challenges unanswered (Thesis audit) |
| [Report] No wording that infers misconduct | PASS | none found |
| [Report] PDF and Excel exports are valid | PASS | PDF 13,436 bytes |
| [Isolation] No data from earlier use cases | PASS | clean |
| [Reset] New analysis + confirm leaves an empty case and no leftover state | PASS | 0 leftover keys |
