# Fundamental analysis page: design for approval

Version 1.0 (approved) · 12 December 2026 · Stage FA of the combined sentiment + fundamental view
([09_management_confidence_design.md](09_management_confidence_design.md), section 10)

> **Status: approved 12 December 2026** ("Approve all, build"): decisions FA1-FA8 as recommended in section 10.
> Stages FA2 and FA3 are built and live; see sections 12 and 13.

## 1. What it does, in one paragraph

You enter (or upload) up to five years of the company's own figures. A new page, **"11. Fundamental analysis"**,
turns them into about 30 standard ratios in eight families: growth, margins, returns (with the DuPont breakdown),
efficiency, liquidity, solvency, cash-flow quality, and payout with **sustainable growth**. It shows how each one
moved over the years, and then puts **your Module 7 forecast assumptions next to that history**, so you can see where
a forecast departs from the company's track record. Every ratio shows its formula and the inputs it used. A ratio
whose inputs are missing says what is missing; it is never estimated.

## 2. Where it fits

| | |
|---|---|
| Place in the app | A **supplementary** page, "11. Fundamental analysis", in the sidebar's *Supplementary* group under Module 10. |
| Link to Reading 17 | Reading 17 step 1 (understand the business) and step 2 (forecast performance) rely on this kind of analysis; the ratio definitions themselves come from the wider CFA curriculum (financial reporting and analysis), so the page is labelled "CFA, supplementary". |
| Data | **The same history table Module 7 already has** (decision FA2), extended with ten more lines. Typing in either place changes the same figures. |
| Effect on the valuation | **None.** It never changes an input, value, verdict or recommendation. The forecast check (section 6) only *shows* differences. |
| Report | An optional appendix "Fundamental analysis (supplementary)" and an Excel sheet with every ratio and its inputs, only when figures were entered. |
| Session rules | Unchanged: the figures live in the case only, New analysis erases them, Save case includes them. |
| Next stage (S5) | The combined view puts these ratios, the valuation and the Module 10 confidence scores side by side. |

## 3. What already exists, and what changes

Module 7 already has an optional **"Historical financial data"** table: 11 lines × 5 years (Y-4 to Y0), an Excel
template, and three ratios (revenue CAGR, latest EBIT margin, operating cash flow / net income).

| Today | After stage FA |
|---|---|
| 11 lines in Module 7 | Same 11 lines, **same names** (so saved cases and filled templates still load), **plus 10 new optional lines** (table below) |
| 3 ratios in Module 7 | Module 7 keeps a short summary and a link: "See all ratios in 11. Fundamental analysis" |
| Template with 11 rows | Template with 21 rows; an old 11-row file still loads |

**New optional lines:** Gross profit · Interest expense · Pre-tax income · Income tax expense · Total assets ·
Current assets · Current liabilities · Inventory · Trade receivables · Trade payables.

**Sign convention** (shown on screen and in the template): enter every amount as a positive number, including capital
expenditure, dividends paid and interest expense. Only income lines (EBIT, pre-tax income, net income), operating cash
flow and book value of equity may be negative. The app warns, rather than guesses, if a sign looks wrong.

## 4. The ratios

All use the **standard CFA definitions**. Where a balance-sheet figure is compared with a flow (a year's revenue or
profit), the app uses the **average of the opening and closing balance**. For the first year entered there is no
opening balance, so it uses the closing figure and marks the ratio "closing balance only".

| Family | Ratios | Lines needed |
|---|---|---|
| **Growth** | Revenue growth (each year, and CAGR); EPS growth; dividend-per-share growth | Revenue · Net income · Shares · Dividends |
| **Margins** | Gross, EBITDA, EBIT and net margin | Gross profit · EBIT · D&A · Net income |
| **Returns** | ROE, ROA; **DuPont, 3 steps**: net margin × asset turnover × equity multiplier; **DuPont, 5 steps**: tax burden × interest burden × EBIT margin × asset turnover × equity multiplier | Net income · Pre-tax income · EBIT · Total assets · Book equity |
| **Efficiency** | Asset turnover; days sales outstanding, days inventory, days payables; cash conversion cycle | Receivables · Inventory · Payables · Gross profit (cost of sales = revenue − gross profit) |
| **Liquidity** | Current ratio; quick ratio = (cash + receivables) / current liabilities | Current assets · Current liabilities · Cash · Receivables |
| **Solvency** | Debt / equity; net debt / EBITDA; interest coverage = EBIT / interest expense | Debt · Cash · Equity · EBIT · D&A · Interest |
| **Cash flow and earnings quality** | Operating cash flow / net income; free cash flow = OCF − capex; FCF / net income; capex / D&A; accrual ratio = (net income − OCF) / average total assets | OCF · Capex · D&A · Net income · Total assets |
| **Payout and sustainable growth** | Payout ratio; retention ratio b = 1 − payout; **sustainable growth g = b × ROE** | Dividends · Net income · ROE |

**Cases the app handles instead of producing a misleading number:**
- Negative or zero equity: ROE, debt/equity and the equity multiplier show "not meaningful (equity ≤ 0)".
- Loss years: payout and growth measured from a negative base show "not meaningful (loss year)".
- Interest expense of zero: coverage shows "no interest expense".
- The accrual ratio above is a simplified version (the curriculum's version uses net operating assets). The screen
  says so.

## 5. Worked example (fictional: Kestrel Ridge Industrial Corp., USD millions)

The same invented company as the Module 10 practice transcript, so the combined view (S5) can show both.

| Line | Y-4 | Y-3 | Y-2 | Y-1 | Y0 |
|---|---|---|---|---|---|
| Revenue | 3,600 | 3,820 | 4,150 | 4,440 | 4,810 |
| Dividends paid | 150 | 160 | 172 | 190 | 210 |
| Gross profit | | | | 1,510 | 1,660 |
| EBIT | | | | 700 | 790 |
| Interest expense | | | | 70 | 64 |
| Pre-tax income | | | | 630 | 726 |
| Net income | | | | 485 | 559 |
| Total assets | | | | 5,200 | 5,500 |
| Book value of equity | | | | 2,500 | 2,750 |

Y0 also has: D&A 210, capex 300, operating cash flow 610, cash 420, total debt 1,300, 100 million shares.

| Ratio (Y0) | Working | Result |
|---|---|---|
| Revenue CAGR, Y-4 to Y0 | (4,810 / 3,600)^(1/4) − 1 | **7.5%** |
| Net margin | 559 / 4,810 | **11.6%** |
| Asset turnover | 4,810 / average assets 5,350 | **0.90** |
| Equity multiplier | average assets 5,350 / average equity 2,625 | **2.04** |
| **ROE (DuPont, 3 steps)** | 11.6% × 0.90 × 2.04 | **21.3%** (= 559 / 2,625) |
| DuPont, 5 steps | tax burden 0.770 × interest burden 0.919 × EBIT margin 16.4% × 0.90 × 2.04 | **21.3%** (same, as it must be) |
| Operating cash flow / net income | 610 / 559 | **1.09** |
| Free cash flow / net income | (610 − 300) / 559 | **0.55** |
| Payout ratio | 210 / 559 | **37.6%** |
| **Sustainable growth** | b 62.4% × ROE 21.3% | **13.3%** |

**The forecast check on this example** (your Module 7 inputs on the left are made-up teaching values):

| Your Module 7 assumption | History it is compared with | What the page says |
|---|---|---|
| DDM high-growth rate g1 = 18% | Sustainable growth 13.3%; dividends paid grew 8.8% a year | **Above** everything in the years entered. Worth explaining in Module 8. |
| Residual income: expected ROE = 25% | ROE 21.3% | **Above** the years entered. |
| Long-term growth g_L = 4% | Revenue CAGR 7.5% | **Below** the years entered, which is normal for a long-term rate. |

The page describes the gap; it does not say the assumption is wrong. A forecast *can* depart from history for good
reasons (a new plant, a disposal), and the analyst's explanation belongs in Module 8.

## 6. What you see on screen

1. **Data table:** the shared 21-line × 5-year table, an "Upload template" button, units (units / thousands /
   millions) and currency from Module 1, and sign warnings.
2. **Ratio table by family:** every ratio for every year it can be calculated, a trend word, and a "needs ..." note
   where inputs are missing. Hovering a ratio shows its formula.
3. **Trend words (neutral):** "rising", "stable" or "falling", never "improving" or "worsening" (rising debt is not an
   improvement; rising margins usually are; the analyst judges). Stable means the change from the first to the last
   year calculated is within ±1 percentage point for percentages, or ±5% for other ratios.
4. **DuPont chart:** ROE split into its parts for each year, so you can see *why* ROE moved.
5. **Forecast check** (section 5): each Module 7 growth, ROE or margin assumption next to its history, labelled
   "above", "within" or "below the range of the years entered".
6. **Links, not conclusions:** where a pattern relates to a Module 5 quality check (for example operating cash flow
   below net income for several years, or days sales outstanding rising fast), the page points to that check. It never
   concludes that the accounts are wrong.

## 7. Guardrails (from your project rules)

| Rule | How the page respects it |
|---|---|
| Do not fabricate missing financial information | Only figures you enter or upload are used. A missing line makes the ratios that need it show "needs ..."; the app never fills gaps, never interpolates a year, and never fetches data. |
| Never infer misconduct without evidence | Ratios are described, not judged. Patterns link to the Module 5 checklist, where *you* classify the evidence. |
| Never make a critical assumption silently | The forecast check never changes Module 7. It only shows the gap and asks for an explanation in Module 8. |
| Do not mechanically average | No "average score" of the ratios, and no blended rating. Averages appear only as defined in a formula (average balances). |
| Provenance | Every ratio is tagged "Calculated". Its inputs keep their own tags (User-provided, External source, Illustrative assumption). |
| Not investment advice | Ratios are inputs to judgement, not signals. |

## 8. Architecture (no change to how the app is built)

A new non-screen package `evf/fundamentals/`, like `evf/nlp/`: no Streamlit inside, so every ratio is tested without
a browser. Ratio names, families, formulas shown to you, and the "stable" thresholds live in
`config/fundamentals/ratios.yaml` (editable in Notepad). The page is `evf/ui/page_fundamentals.py`.

**One change to an existing, tested area, and why:** Module 7's history table gains ten optional lines, and its three
ratios move into the new package. This keeps one copy of the figures and one copy of each formula, so the two pages
can never disagree. The 11 existing line names stay exactly the same, and the existing tests for Module 7 stay in place.

## 9. How it will be tested

- **Every ratio** gets an automatic test against hand-worked values (the worked example above, plus edge cases:
  negative equity, loss year, zero interest, a missing line, one year only).
- **DuPont identity:** the 3-step and 5-step products must equal ROE exactly, for every year.
- **Old data:** a saved case and a filled template from today's 11-line version must still load and give the same
  three ratios as today.
- **Screens:** the page renders for every practice case, with and without figures; New analysis erases it.
- **No-code checks for you:** `run_tests.bat`, plus loading the fictional example and comparing the screen with the
  table in section 5.

## 10. Decisions needed

| ID | Decision | Options | My recommendation |
|---|---|---|---|
| **FA1** | **Where it lives** | Separate supplementary page "11. Fundamental analysis" · inside Module 5 or 7 | **Separate page**, as you asked. Module 7 keeps a short summary and a link. |
| **FA2** | **Where the figures are kept** | One shared table (Module 7 and page 11) · a second, separate table | **One shared table.** Two tables could disagree, and you would type everything twice. |
| **FA3** | **How many lines** | 21 lines (today's 11 + 10) · keep 11 · full financial statements (60+ lines) | **21 lines.** Enough for all eight families; full statements are a lot of typing for little extra. |
| **FA4** | **How many years** | 5 fixed years (Y-4 to Y0) · any number from 3 to 10 | **5 fixed years** now, matching today's table and template. More years can come later. |
| **FA5** | **Which ratios** | The ~30 in section 4 · a shorter core set of ~12 | **All ~30.** Missing inputs simply show "needs ...", so a longer list costs you nothing. |
| **FA6** | **Trend words** | Neutral "rising / stable / falling" · judging "improving / worsening" | **Neutral.** Whether a rise is good depends on the ratio and the company; that is your judgement. |
| **FA7** | **Forecast check** | Show beside Module 7 assumptions, never change them · no check | **Show, never change.** It is the most useful link between history and valuation, and it respects your rule on assumptions. |
| **FA8** | **Peer comparison** | Later stage · now (you type peers' ratios) | **Later.** One company first, like Module 10. Peer figures would also need sources you enter, never built-in benchmarks. |

## 11. Roadmap after approval

| Stage | Content | You test with |
|---|---|---|
| **FA1** (done) | Design | Read and approve |
| **FA2** (done) | `evf/fundamentals/` ratio engine, `ratios.yaml`, extended history table and template, automatic tests, the worked example as a fictional practice dataset | `run_tests.bat` |
| **FA3** (done) | Page 11 screens, DuPont chart, forecast check, report appendix and Excel sheet; then update the website | The app, locally and online |
| **S5** (done; see doc 12) | Combined view: valuation (Modules 7-8), fundamental ratios (page 11) and management confidence (Module 10) side by side, with interpretation guidance and no automatic blending | The app |

## 12. Stage FA2 build notes (12 December 2026)

- **Built:** `evf/fundamentals/ratios.py` (32 ratios in the eight families, trends, DuPont, sign checks) and
  `config/fundamentals/ratios.yaml` (line items, ratio labels, formulas and meanings shown on screen, trend limits).
  The file and the code check each other: a ratio listed without a calculation, or the reverse, stops the tests.
- **32 ratios, not "about 30":** the effective tax rate was added so the income tax line is used.
- **Shared table:** Module 7's history table now has the 21 lines. A case or template with the old 11 lines gains
  the 10 new lines as blank rows; nothing entered is changed or reordered. The template explains the sign rule.
- **Module 7's three ratios** come from the new engine and match the old ones exactly on old data (tested against a
  copy of the old function). One correction: the revenue CAGR now counts the years between the first and last
  revenue entered; before, a blank year in between made the period one year too short.
- **Practice figures:** `config/fundamentals/sample_history.yaml`, five fictional years for Kestrel Ridge; its Y-1
  and Y0 columns are the worked example in section 5, and the tests check every number there.
- **Results on the practice figures:** ROE 21.3% in Y0, and both DuPont breakdowns equal ROE exactly in all five years.
  The first year's average-based ratios are marked "closing balance only".
- **Tests:** 33 new (131 in total), including negative equity, a loss year, zero interest, zero revenue, one year only,
  a blank middle year, text in a number cell, wrong signs, unknown and duplicate line names.
- **Not yet built (FA3):** page 11 itself, the forecast check, the DuPont chart, units selection, the report appendix
  and Excel sheet, and the website update.

## 13. Stage FA3 build notes (12 December 2026)

- **Page 11** (`evf/ui/page_fundamentals.py`), under *Supplementary* in the sidebar. It has: units choice; the shared
  table (the same panel as Module 7, opened); the fictional practice figures, which need a tick box if they would
  replace figures already in the table; ratio tables by family in tabs, with trend words, notes and formulas; the
  DuPont small multiples with a table view; the forecast check; and links to Module 5 checks C1, C2 and B9.
- **Forecast check and links** (`evf/fundamentals/checks.py`): growth, ROE and tax-rate assumptions of the selected
  Module 7 methods are compared with the matching history. The worked example in section 5 is a test. Module 7 is
  never changed (also tested).
- **DuPont chart:** each panel spans at least 10% of its level. Without this, a stable tax burden (0.7696 to 0.7700)
  was stretched to fill its panel and looked volatile. Found when checking the page in the browser.
- **Report and workbook:** an appendix (numbered after the last section present: 15, or 16 after the Module 10
  appendix) with every ratio's latest value and trend, the DuPont line and the forecast check, plus Excel sheets
  *Fundamental ratios* (all 32 for all years, with formulas) and *Forecast check*. Only when figures exist; the
  valuation sections are unchanged (tested).
- **Case:** a new `CaseState.fundamentals` field holds the units choice. New analysis erases it; Save case includes it;
  older saved files still load.
- **Tests:** 17 new (148 in total).
