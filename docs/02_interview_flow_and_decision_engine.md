# Equity Valuation Intelligence Framework
## Stage 2: Interview Flow and Methodology Decision Engine

| Item | Value |
|---|---|
| Version | 1.0 (draft for approval) |
| Date | 7 December 2026 |
| Builds on | `01_requirements_specification.md` v0.2 (approved: D1–D10 as recommended) |
| Source tags | **[R17, pX]** your Reading 17 pages · **[CFA]** wider CFA L2 material · **[S]** supplementary · **[D]** design choice |

This document is the blueprint for the app's "brain". It covers:
- **Part A**: every question the app asks, in what order, and when it is skipped;
- **Part B**: the rules that turn your answers into method recommendations;
- **Part C**: the five test cases worked through those rules by hand, so you can check the logic before any code exists.

---

## Part A: Interview flow

### A1. Overall route

```
 STEP 1  UNDERSTAND THE BUSINESS  [R17 p2]
   M1 Objective ──► M2 Business ──► M3 Assumptions ──► M4 Industry ──► M5 Statement quality
                                                                             │
 STEP 3  SELECT THE MODEL                                                    ▼
   M6  6.0 Data inventory ──► 6.1 Engine runs ──► 6.2 Verdict board ──► 6.3 You choose methods (+ overrides)
                                                                             │
 STEP 2 + 4  FORECAST AND CONVERT TO A VALUATION                             ▼
   M7  One calculator per chosen method ──► adjustments (control premium / DLOM) [CFA]
                                                                             │
 STEP 5  APPLY THE CONCLUSIONS                                               ▼
   M8 Interpretation (mispricing, differences, sensitivity, reading the market) ──► M9 Report
```

The reading's steps are *forecast*, then *select model* **[R17 p3]**. The app puts model selection before detailed forecasting so that it only asks for the forecasts the chosen models need. Module 7 is where both steps 2 and 4 happen. **[D]**

**Moving around:**
- You can go back to any earlier module at any time.
- If a change invalidates later work, the affected modules get a **stale** marker and a note saying what to revisit (FR-0.8). Example: you change the ownership interest from minority to controlling after Module 6 has run. Module 6 is then marked stale, because the DDM verdict changes.

### A2. How every question screen behaves

| Element | Behaviour |
|---|---|
| Question | One per screen when the answer changes later questions. Grouped only for independent facts. |
| "Why we ask" | One or two lines, with a source tag. |
| "How it affects the valuation" | Names the engine rules or calculations the answer feeds (rule IDs from Part B). |
| "I don't know" | Opens the concept explanation. You can then answer, or leave it as **Unresolved**. |
| Next step | Always shown at the bottom. |

Below, **Sets** names the *fact* the answer stores. Facts are the only thing the engine reads.

### A3. Module 1: Valuation objective

| ID | Question | Answer type / options | Shown when | Sets |
|---|---|---|---|---|
| Q1.1 | Company identity | Grouped form: company name\*, ticker, exchange, industry, country, reporting currency, valuation date\* | Always | `company.*` |
| Q1.2 | What is the purpose of this valuation? | Public equity research · Buy/hold/sell · Market expectations · M&A or other corporate action · Fairness opinion · Private company · Portfolio management · Corporate strategy · Investor communication · Academic case study | Always | `purpose` |
| Q1.3 | What ownership interest is being valued? | Minority stake · Controlling stake · 100% of equity · Whole enterprise (debt + equity) | Always | `interest` |
| Q1.3a | What kind of buyer is it? | Strategic (expects synergies) · Financial (e.g., private equity) · Don't know | `purpose = M&A` | `buyer_type` |
| Q1.3b | Is the opinion about the price paid to minority shareholders? | Yes · No | `purpose = fairness opinion` | `fairness_minority` |
| Q1.4 | Who will read this analysis? | Self/study · Investment committee · Client · Board · Regulator/court · Other | Always | `audience` |
| Q1.5 | Investment horizon | Under 1 year · 1–3 years · 3–5 years · Over 5 years | `purpose` ∈ {equity research, buy/hold/sell, portfolio} | `horizon` |
| Q1.6 | Is the stock publicly traded? | Yes · No | Ticker left empty and purpose ≠ private company | `listed` |
| Q1.7 | Current share price (optional) | Number + source + date | `listed = yes` | `market_price` |

Why Q1.2 is asked: the purpose decides the definition of value and the perspective **[R17 p2]**. The explanation screen lists the reading's applications, each mapped to a purpose **[R17 p3–p4]**.

Consistency checks run at the end of Module 1:
- **CC1**: `purpose = M&A` with `interest = minority stake`. The app asks: "Is this a minority investment in a target, or are you valuing control?"

### A4. Module 2: Understand the business

| ID | Question | Options | Shown when | Sets |
|---|---|---|---|---|
| Q2.1 | Describe the business model and main revenue sources | Free text (grouped) | Always | `profile.model`, `profile.revenue` |
| Q2.2 | How many distinct business segments? | 1 · 2 · 3 or more · Don't know | Always | `segments_count` |
| Q2.3 | Do the segments have **different business models and risk characteristics**? | Yes · No · Don't know | `segments_count ≥ 2` | `segments_diverse` **[R17 p6]** |
| Q2.4 | List the segments | Table: name, industry, % revenue, % profit | `segments_count ≥ 2` | `segments[]` |
| Q2.5 | Stage of the business | Early stage · High growth · Mature · Declining | Always | `growth_stage` |
| Q2.6 | Current profitability | Profitable · Around break-even · Loss-making | Always | `profitability` |
| Q2.7 | Can earnings growth be estimated with reasonable confidence? | Yes · Partly · No | Always | `earnings_growth_estimable` **[R17 p7]** |
| Q2.8 | How stable are earnings? | Stable · Cyclical · Volatile | Always | `earnings_stability` |
| Q2.9 | Dividend history | None · Irregular · Stable · Growing · Recently cut | Always | `dividends` **[R17 p7]** |
| Q2.10 | Is dividend policy clearly linked to earnings or cash generation? | Yes · No · Don't know | `dividends` ∈ {stable, growing} | `dividend_link` [CFA] |
| Q2.11 | Recent free cash flow (operating cash flow minus capital spending) | Mostly positive · Mostly negative · Mixed · Don't know | Always | `fcf_sign` [CFA] |
| Q2.12 | Financial leverage, and is a significant change expected? | Low/Moderate/High + Yes/No (grouped) | Always | `leverage`, `leverage_change` [CFA] |
| Q2.13 | Are intangible assets significant to the value of the business? | Significant · Moderate · Minor | Always | `intangibles` **[R17 p7]** |
| Q2.14 | Which describes the asset base best? | Natural resources · Financial institution · Real estate / holding company · Asset-heavy operating · Asset-light | Always | `asset_type` **[R17 p6]** for natural resources |
| Q2.15 | Cost structure, capital intensity, growth drivers, geographic exposure, competitive positioning | Grouped short answers | Always | `profile.*` (descriptive; feeds the profile and report, not the engine) |
| Q2.16 | Distress screen: tick any that apply | Recurring losses · Covenant breach or waiver · Refinancing difficulty within 12 months · Auditor going-concern note · Distressed credit rating · **None of these** · Don't know | Always | `going_concern_doubt` = yes if any is ticked, no if "None", unknown if "Don't know" [CFA] |

Output: the **preliminary business profile** card (template-built, FR-2.3), the list of unanswered questions, and the visible **characteristic flags**. You can override any flag.

### A5. Module 3: Valuation assumptions

| ID | Question | Options | Behaviour | Sets |
|---|---|---|---|---|
| Q3.1 | Going-concern assumption | Going concern · Liquidation · Orderly liquidation · Uncertain | If `going_concern_doubt = yes`, the app shows the distress signals you ticked and asks you to reconsider. It never changes the answer itself. | `going_concern` **[R17 p2]** |
| Q3.2 | Definition of value | Intrinsic · Fair market value · Investment value · Undetermined | Suggested default, which you must confirm. Intrinsic for most investment decisions **[R17 p2]**. Investment value for M&A with a strategic buyer **[R17 p2]**. Fair market value for fairness opinions and private-company appraisals [CFA]. | `value_definition` |
| Q3.3 | Buyer-specific synergies | Identified and quantifiable · Identified, not quantifiable · None | `value_definition = investment` | `synergies` **[R17 p2]** |
| Q3.4 | Confirm the valuation perspective | Minority · Controlling · Enterprise · Other | Pre-filled from Q1.3. **CC7** fires if you change it to something inconsistent. | `perspective` |
| Q3.5 | Summary screen | — | Shows "price ≠ intrinsic value" **[R17 p1–p2]**. "Uncertain" and "Undetermined" go into the Unresolved list. | — |

Consistency checks:
- **CC2**: `going_concern = going concern` while `going_concern_doubt = yes`.
- **CC3**: `value_definition = intrinsic` with a strategic M&A buyer. Suggests investment value.
- **CC6**: `value_definition = investment` with `synergies = none`. Note: without buyer-specific factors, investment value is close to intrinsic or fair market value.

### A6. Module 4: Industry and competitive analysis

| ID | Question | Options | Sets |
|---|---|---|---|
| Q4.1–Q4.5 | One screen per force **[R17 p4]**, each with 2–4 guiding questions [S]. Example for new entrants: "Are there scale economies, high capital requirements, regulation or strong brands that keep entrants out?" | Low · Medium · High · Insufficient information + evidence + source | `force.<name>` |
| Q4.6 | Generic strategy **[R17 p4]** | Cost leadership · Product differentiation · Focus (cost) · Focus (differentiation) · Unclear [S] | `strategy` |
| Q4.7 | Evidence of execution over time **[R17 p4]** | Strong · Mixed · Weak · Insufficient information + evidence | `execution` |

**Attractiveness rule [D]**:
- Each force scores Low = +1, Medium = 0, High = −1. A "high" force is a strong threat or strong bargaining power, so it is bad for profitability.
- Total ≥ +2 → **Attractive**. Total ≤ −2 → **Unattractive**. Otherwise **Moderate**.
- If two or more forces are "Insufficient information", the result is **Insufficient information**.

The output is worded as long-term profitability **[R17 p4]**.

**Effect:** Module 4 does **not** change method verdicts (Decision E4). It feeds the Module 7 forecast warnings (FR-4.5) and the report.

### A7. Module 5: Quality of financial statement information

Three grouped screens, because the items are independent of each other (FR-0.5):
- **Part A**: categories A1–A5 **[R17 p4–p5]**
- **Part B**: warning signs B1–B10 **[R17 p5]**
- **Part C**: supplementary checks C1–C2 [CFA]

The item list is in spec §3, Module 5. Each item is classified (default: *Insufficient information*). Evidence is required for any warning or concern.

**Aggregation [D]** sets `quality_overall`, using the first rule that matches:
1. Any item is *Significant concern* → **significant**
2. Any item is *Potential warning sign* → **some_warning**
3. Half or more of the items are *Insufficient information* → **insufficient**
4. Otherwise → **clean**

It also sets `offbs_flag` if A5 is a warning or concern, and `earnings_flag` if any of A1–A3 is.

### A8. Module 6, step 6.0: Data inventory (grouped)

These describe *what data you have*, which is the second of the reading's three criteria **[R17 p7]**.

| ID | Question | Options | Shown when | Sets |
|---|---|---|---|---|
| Q6.1 | Years of historical financial statements available | None · 1–2 · 3 or more | Always | `data_history` |
| Q6.2 | Confidence in your ability to forecast | High · Medium · Low | Always | `data_forecast` |
| Q6.3 | Dividend history available? | Yes · No | `dividends` ≠ none | `data_dividends` |
| Q6.4 | Comparable companies | Good (3 or more close peers) · Weak · None · Don't know | Always | `data_comps` |
| Q6.5 | Comparable transactions (recent deals) | Yes · No | `purpose = M&A` | `data_transactions` [S] |
| Q6.6 | Segment-level financial data | Yes · Partial · No | `segments_count ≥ 2` | `data_segments` |
| Q6.7 | Market values for major assets | Yes · Partial · No · Don't know | Always | `data_asset_values` |
| Q6.8 | Are book values reliable (clean accounting, few unrecorded assets)? | Yes · No · Don't know | Always | `data_book_reliable` |

**Typical length.** About 55 questions exist; a typical case shows 35–45 of them, because of the skips. Estimated time: 25–40 minutes for a real company, 10–15 minutes for a textbook vignette.

---

## Part B: Methodology decision engine

### B1. How it works (plain English)

1. **Every method is checked against the reading's three criteria** **[R17 p7]**: (1) does it fit the company's characteristics? (2) is the data good enough? (3) does it suit the purpose? These are the three **dimensions**: Company (C), Data (D) and Purpose (P).
2. **Each rule is a simple "if this answer, then this effect" statement**, with a reason and a source tag. The possible effects:

   | Effect | Points | Meaning |
   |---|---|---|
   | Decisive support | +3 | Reserved for cases where the reading singles out a method (e.g., SOTP is especially useful for conglomerates **[R17 p6]**). |
   | Strong support | +2 | |
   | Support | +1 | |
   | Concern | −1 | |
   | Strong concern | −2 | |
   | BLOCK | — | Method is not appropriate. You can still override it, with a written rationale. |
   | Gate | — | The method needs this fact. If it is unknown, the verdict is "Need more information". |

3. **Points are added up per dimension, then into a total.** The app always shows each rule that fired. A number never appears on its own (FR-6.3).

### B2. Verdict algorithm

Applied to each method, in this order:

| Step | Test | Verdict |
|---|---|---|
| 1 | Any BLOCK rule fired | **Not appropriate** (can be overridden) |
| 2 | Any gate fact is unknown | **Need more information** (names the facts) |
| 3 | Any one dimension total is below 0 | **Use with caution** (names the dimension and the rules) |
| 4 | Total below +1 | **Use with caution** ("nothing positively supports this method here") |
| 5 | Otherwise the method is **eligible** | → steps 6–7 |
| 6 | Eligible, with the **highest total**, total ≥ +3, and Data dimension ≥ +1 | **Primary** (ties → all primary) |
| 7 | Every other eligible method | **Supporting / cross-check** |

If no method reaches step 6, the board shows **"No method clearly fits yet"**, plus the information-gap list (B6). You can still promote a supporting method to primary, with a rationale.

*Update 2026-12-09 (audit finding F3, option a):* the banner now names the cause.
- If the best-fitting methods fit well enough (total ≥ +3), but a statement-quality rule (G3 or R-D3) pulled their
  Data dimension below +1, it reads **"Adjust the reported figures first"**. It names those methods and explains
  that collecting more information will not help.
- If their data is weak for another reason, it reads **"Improve the data first"**.
- Otherwise the original text stays.

### B3. Global rules (apply to every going-concern model: DDM, FCFE, FCFF, RI, multiples)

| ID | If | Then | Reason | Source |
|---|---|---|---|---|
| G1 | `going_concern` ∈ {liquidation, orderly liquidation} | BLOCK | These models assume the company keeps operating | [R17 p2] |
| G2 | `going_concern = uncertain` | P −1 | The going-concern question is unresolved; run only as an explicit survival scenario | [R17 p2] / [D] |
| G3 | `quality_overall = significant` | D −1 (RI: see R-D3 instead) | Reported numbers feed the model and need adjustment first | [R17 p4] |
| G4 | `segments_count ≥ 2` and `segments_diverse = yes` | C −1 | One discount rate and one growth rate must blend divisions with different risk characteristics | [R17 p6] reasoning, [CFA] |

### B4. Method rules

**Dividend discount model (DDM)**: gate facts: `dividends`, `perspective`, `going_concern`

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| D-C1 | C | Dividends stable or growing | +2 | [R17 p7] |
| D-C2 | C | Dividend policy linked to earnings | +1 | [CFA] |
| D-C3 | C | Dividends irregular or recently cut | −1 | [CFA] |
| D-C4 | C | No dividends | BLOCK | [R17 p7], [CFA] |
| D-C5 | C | Mature business | +1 | [CFA] |
| D-C6 | C | Earnings growth not estimable | −1 | [R17 p7] |
| D-C7 | C | Going-concern doubt = yes | BLOCK: future dividends cannot be forecast when survival is in question | [CFA] |
| D-D1 | D | Dividend history available | +1 | [D] |
| D-D2 | D | Forecast confidence high / low | +1 / −1 | [D] |
| D-P1 | P | Minority perspective | +1 | [CFA] |
| D-P2 | P | Controlling or enterprise perspective | **BLOCK**: a controlling owner can set dividend policy, so a cash-flow model is more appropriate | **[R17 p7]** |

**Free cash flow to equity (FCFE)**: gate facts: `fcf_sign`, `perspective`, `going_concern`

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| E-C1 | C | FCF positive / negative / mixed | +2 / −2 / 0 | [CFA] |
| E-C2 | C | No or irregular dividends, or dividends not linked to earnings | +1: equity holders are entitled to more than the dividends paid | [R17 p5–p6] |
| E-C3 | C | Leverage high | −1 | [CFA] |
| E-C4 | C | Significant leverage change expected | −1 | [CFA] |
| E-C5 | C | Earnings growth estimable yes / no | +1 / −1 | [R17 p7] |
| E-C6 | C | Financial institution | −1: free cash flow is hard to define for financial firms | [CFA] |
| E-D1 | D | History 3+ years / none | +1 / −2 | [D] |
| E-D2 | D | Forecast confidence high / low | +1 / −1 | [D] |
| E-P1 | P | Minority or controlling perspective | +1: cash-flow models suit both, and suit control better than DDM | [R17 p7] |

**Free cash flow to the firm (FCFF)**: gate facts: `fcf_sign`, `perspective`, `going_concern`

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| F-C1 | C | FCF positive / negative / mixed | +2 / −1 / 0 | [CFA] |
| F-C2 | C | High-growth stage and earnings growth estimable yes or partly | +2: a multi-stage FCFF can value firms whose cash flows turn positive later | [CFA] |
| F-C3 | C | Leverage high, or a significant change expected | +1: FCFF is less sensitive to capital-structure changes | [CFA] |
| F-C4 | C | No dividends | +1 | [CFA] |
| F-C5 | C | Earnings growth not estimable | −1 | [R17 p7] |
| F-C6 | C | Financial institution | −1 | [CFA] |
| F-D1 | D | History 3+ years / none | +1 / −2 | [D] |
| F-D2 | D | Forecast confidence high / low | +1 / −1 | [D] |
| F-P1 | P | Controlling or enterprise perspective | **+2** | **[R17 p7]** |
| F-P2 | P | Purpose M&A or fairness opinion | +1 | [CFA] |

**Residual income (RI)**: gate facts: `data_book_reliable`, `going_concern`

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| R-C1 | C | No dividends; FCF negative | +1 each | [R17 p5–p6] lists RI; reasoning [CFA] |
| R-C2 | C | Financial institution | +2: book values are meaningful | [CFA] |
| R-C3 | C | Earnings growth estimable yes / no | +1 / −1 | [R17 p7] |
| R-C4 | C | Intangibles significant | −1: unrecorded intangibles make book value explain little | [CFA] |
| R-C5 | C | Loss-making | −1: residual income stays negative until ROE exceeds the cost of equity | [CFA] |
| R-D1 | D | Book values reliable yes / no | +1 / −2 | [CFA] |
| R-D2 | D | History 3+ years | +1 | [D] |
| R-D3 | D | Quality significant / some_warning | −2 / −1: RI depends directly on accounting numbers | [R17 p4], [CFA] |

**Relative valuation (multiples)**: gate fact: `data_comps`

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| M-C1 | C | Profitable | +1 (loss-making: 0, with advisory AV8) | [CFA] |
| M-C2 | C | Cyclical earnings | −1 (normalise; AV7) | [CFA] |
| M-C3 | C | Diverse multi-segment | −1: no single peer group | [R17 p6] |
| M-D1 | D | Comparables good / weak / none | +1 / −1 / **BLOCK** | [R17 p6] |
| M-P1 | P | Purpose is equity research, buy/hold/sell, portfolio, M&A, fairness opinion, private company or market expectations | +1: price is compared with comparable stocks | [R17 p3] |
| — | — | Always | Advisory AV11: relative ≠ intrinsic | [R17 p6] |

**Asset-based valuation**: gate fact: `data_asset_values`

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| A-C1 | C | Natural resources | +2 | **[R17 p6]** |
| A-C2 | C | Financial institution or real estate / holding company | +1 | [CFA] |
| A-C3 | C | Asset-heavy operating / asset-light | +1 / −1 | [CFA] |
| A-C4 | C | Intangibles significant | −2 | [R17 p7] criterion, [CFA] |
| A-C5 | C | Going-concern doubt = yes | +1 | [CFA] |
| A-D1 | D | Asset market values yes / partial / no | +2 / 0 / −2 | [R17 p6] (market value of assets) |
| A-P1 | P | Going concern = liquidation, orderly liquidation or uncertain | +1 | [R17 p2] |

**Sum-of-the-parts (SOTP)**: gate facts: `segments_count`, plus `segments_diverse` if there are 2 or more segments

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| S-C1 | C | One segment | BLOCK | [R17 p6] |
| S-C2 | C | 3+ diverse segments / 2 diverse / segments not diverse | **+3** / +2 / −1 | **[R17 p6]**: especially useful for conglomerates |
| S-D1 | D | Segment data yes / partial / no | +2 / 0 / −2 | [D] |
| S-P1 | P | Diverse segments, and purpose is equity research, buy/hold/sell or portfolio | +1: tests whether a conglomerate discount exists | [R17 p6] |
| S-P2 | P | Purpose M&A or corporate strategy | +1: break-ups, divestitures, spin-offs | [R17 p3] |

**Liquidation value**: gate fact: `going_concern`

| ID | Dim | If | Effect | Source |
|---|---|---|---|---|
| L-C1 | C | Going-concern doubt = yes | +2 | [R17 p2] |
| L-C2 | C | Loss-making | +1 | [CFA] |
| L-C3 | C | Going concern, and doubt = no | BLOCK: available by override as a floor value | [R17 p2] |
| L-D1 | D | Asset market values yes / no | +1 / −1 | [D] |
| L-D2 | D | At least 1 year of financials (liabilities known) | +1: liquidation value is **net of liabilities** | [R17 p2] |
| L-P1 | P | Going concern = liquidation or orderly liquidation / uncertain | **+3** / +1 | [R17 p2] |

### B5. Advisories

Advisories never change a verdict. They appear on the verdict board and in Module 7.

| ID | Trigger | Advisory | Source |
|---|---|---|---|
| AV1 | Controlling or enterprise perspective | Consider a control premium | [CFA] |
| AV2 | Private company / not listed | Consider a discount for lack of marketability; consider an illiquidity discount for thin trading | [CFA] |
| AV3 | Investment value with synergies | Value the stand-alone business and the synergies separately; label synergies as buyer-specific | [R17 p2] |
| AV4 | Fairness opinion | Use at least two methods; focus on the price received by minority shareholders | [R17 p3] |
| AV5 | Market price available | Run "Reading the market": what growth does the price imply? | [R17 p3] |
| AV6 | Diverse multi-segment | Explain any conglomerate discount: capital inefficiency, endogenous factors, or measurement error | [R17 p6] |
| AV7 | Cyclical earnings | Normalise earnings across the cycle before using P/E | [CFA] |
| AV8 | Loss-making | Use sales-based multiples (P/S, EV/Sales); P/E is not meaningful | [CFA] |
| AV9 | Quality significant, or `offbs_flag` | Adjust reported figures (e.g., treat off-balance-sheet obligations as debt) | [CFA] |
| AV10 | M&A with comparable transactions | Add precedent-transaction multiples as a cross-check | [S] |
| AV11 | Multiples selected | A relative value is not an intrinsic value; peers may themselves be mispriced | [R17 p6] |
| AV12 | Going concern uncertain | Run liquidation value as the downside and a going-concern model as an explicit scenario | [R17 p2], [D] |
| AV13 | Always | Using several models and examining the differences shows how assumptions and perspective drive value | [R17 p7] |

### B6. "Collect more information" mode and information-gap ranking (FR-6.8)

**Critical facts:** purpose, perspective, going concern, dividends, FCF sign, earnings growth estimable, segment count, profitability.

**Trigger:** three or more critical facts are unknown, "uncertain" or "undetermined", **or** no method reaches Primary. In that case the board opens with **"Collect more information first"**. The method verdicts still sit below it.

**Gap ranking [D]:**
- For each unknown fact, the engine re-runs itself once for every possible answer to that fact.
- It reports whether the answer would change the Primary recommendation.
- Facts that would change it are listed first, as "Most valuable to find out".

Example message: "If book values are reliable, Residual income becomes Supporting; if not, it becomes Use with caution."

### B7. Configuration

All rules in B3–B5 live in `config/reading17/rules.yaml`, one entry per rule ID: condition, dimension, effect, reason text and source tag. The interview questions in Part A live in `config/reading17/interview.yaml`. Adding a new reading means adding a folder; the code does not change. **[D]**

---

## Part C: Hand-worked test traces

Notation: **C / D / P** are the dimension totals; **Σ** is the overall total. These are the expected outputs for the Stage 5 automated tests.

### C1. Scenario 1: Mature dividend payer
*Equity research · minority · going concern · dividends stable and linked to earnings · profitable · growth estimable · stable earnings · FCF positive · moderate leverage, no change · intangibles significant (brands) · asset-light · mature · 1 segment · no distress. Data: 3+ years, high forecast confidence, dividend history, good comparables, no asset values, reliable book values, quality clean.*

| Method | C | D | P | Σ | Verdict | Deciding rules |
|---|---|---|---|---|---|---|
| **DDM** | +4 | +2 | +1 | **7** | **Primary** | D-C1, D-C2, D-C5; D-D1, D-D2; D-P1 |
| FCFE | +3 | +2 | +1 | 6 | Supporting | E-C1, E-C5 |
| FCFF | +2 | +2 | 0 | 4 | Supporting | F-C1 |
| Multiples | +1 | +1 | +1 | 3 | Supporting | M-C1, M-D1, M-P1 |
| Residual income | 0 | +2 | 0 | 2 | Supporting | R-C3 offset by R-C4 |
| Asset-based | −3 | −2 | 0 | — | Use with caution | A-C3, A-C4, A-D1 |
| SOTP | — | — | — | — | Not appropriate | S-C1 (one segment) |
| Liquidation | — | — | — | — | Not appropriate | L-C3 (healthy going concern) |

### C2. Scenario 2: High growth, limited earnings
*Buy/hold/sell · minority · going concern · no dividends · loss-making · growth estimable partly · volatile earnings · FCF negative · low leverage · intangibles significant · asset-light · high growth · 1 segment · no distress. Data: 3+ years, medium forecast confidence, good comparables, no asset values, reliable book values, quality clean.*

| Method | C | D | P | Σ | Verdict | Deciding rules |
|---|---|---|---|---|---|---|
| **FCFF** | +2 | +1 | 0 | **3** | **Primary** | F-C1 (−1), F-C2 (+2), F-C4 (+1); F-D1 |
| Residual income | 0 | +2 | 0 | 2 | Supporting | R-C1 ×2 offset by R-C4, R-C5 |
| Multiples | 0 | +1 | +1 | 2 | Supporting + AV8 (sales-based) | M-D1, M-P1 |
| FCFE | −1 | +1 | +1 | — | Use with caution | E-C1 (−2): FCFE likely negative |
| Asset-based | −3 | −2 | 0 | — | Use with caution | A-C3, A-C4, A-D1 |
| DDM | — | — | — | — | Not appropriate | D-C4 (no dividends) |
| SOTP | — | — | — | — | Not appropriate | S-C1 |
| Liquidation | — | — | — | — | Not appropriate | L-C3 |

### C3. Scenario 3: Diversified conglomerate
*Equity research · minority · going concern · 4 segments, diverse · dividends stable and linked · profitable · growth estimable · stable earnings · FCF positive · moderate leverage · intangibles moderate · asset-heavy · mature · no distress. Data: 3+ years, medium forecast confidence, dividend history, weak comparables, segment data yes, asset values partial, reliable book values, quality clean.*

| Method | C | D | P | Σ | Verdict | Deciding rules |
|---|---|---|---|---|---|---|
| **SOTP** | +3 | +2 | +1 | **6** | **Primary** + AV6 | S-C2 (+3), S-D1, S-P1 |
| DDM | +3 | +1 | +1 | 5 | Supporting | D-C1, D-C2, D-C5, G4 (−1) |
| FCFE | +2 | +1 | +1 | 4 | Supporting | E-C1, E-C5, G4 |
| FCFF | +1 | +1 | 0 | 2 | Supporting (consolidated cross-check) | F-C1, G4 |
| Residual income | 0 | +2 | 0 | 2 | Supporting | R-C3, G4 |
| Asset-based | +1 | 0 | 0 | 1 | Supporting | A-C3 |
| Multiples | 0 | −1 | +1 | — | Use with caution | M-C3, M-D1 (weak comps) |
| Liquidation | — | — | — | — | Not appropriate | L-C3 |

### C4. Scenario 4: Financially distressed company
*Buy/hold/sell · minority · going concern uncertain · distress signals ticked · dividends recently cut · loss-making · growth not estimable · volatile earnings · FCF negative · high leverage, change expected · intangibles minor · asset-heavy · declining · 1 segment. Data: 3+ years, low forecast confidence, weak comparables, partial asset values, book reliability unknown, quality some_warning.*

| Method | C | D | P | Σ | Verdict | Deciding rules |
|---|---|---|---|---|---|---|
| **Liquidation** | +3 | +1 | +1 | **5** | **Primary** + AV12 | L-C1, L-C2, L-D2, L-P1 |
| Asset-based | +2 | 0 | +1 | 3 | Supporting (Data = 0, so it cannot be Primary; get asset market values) | A-C3, A-C5, A-P1 |
| FCFF | −1 | 0 | −1 | — | Use with caution: run only as a survival scenario | F-C1, F-C5, G2 |
| FCFE | −5 | 0 | 0 | — | Use with caution | E-C1, E-C3, E-C4, E-C5, G2 |
| Multiples | 0 | −1 | 0 | — | Use with caution | M-D1 (weak), G2 |
| Residual income | — | — | — | — | **Need more information** | Gate: book-value reliability unknown |
| DDM | — | — | — | — | Not appropriate | D-C7 (distress) |
| SOTP | — | — | — | — | Not appropriate | S-C1 |

The "Collect more information" banner also appears here, because `going_concern = uncertain` is a critical unresolved assumption. The gap list ranks "going-concern assumption" first: if you answer *going concern*, FCFF's G2 penalty is removed; if you answer *liquidation*, every going-concern model is blocked.

### C5. Scenario 5: Controlling-interest acquisition
*M&A · controlling · strategic buyer · investment value · synergies quantifiable · going concern · dividends stable and linked · profitable · growth estimable · stable earnings · FCF positive · moderate leverage, change expected (acquirer will refinance) · intangibles moderate · asset-light · mature · 1 segment. Data: 3+ years, high forecast confidence, good comparables, comparable transactions yes, no asset values, reliable book values, quality clean.*

| Method | C | D | P | Σ | Verdict | Deciding rules |
|---|---|---|---|---|---|---|
| **FCFF** | +3 | +2 | +3 | **8** | **Primary** + AV1, AV3 | F-C1, F-C3; F-P1 (+2), F-P2 |
| FCFE | +2 | +2 | +1 | 5 | Supporting | E-C1, E-C4 (−1), E-C5; E-P1 |
| Residual income | +1 | +2 | 0 | 3 | Supporting | R-C3; R-D1, R-D2 |
| Multiples | +1 | +1 | +1 | 3 | Supporting + AV10 (precedent transactions) | M-C1, M-D1, M-P1 |
| Asset-based | −1 | −2 | 0 | — | Use with caution | A-C3, A-D1 |
| DDM | — | — | — | — | **Not appropriate** | **D-P2: control → owner sets dividend policy [R17 p7]** |
| SOTP | — | — | — | — | Not appropriate | S-C1 |
| Liquidation | — | — | — | — | Not appropriate | L-C3 |

### C6. Sensitivity checks (does the engine respond to purpose and data?)

| Test | Change | Expected result |
|---|---|---|
| T1 | Scenario 1 re-run as a controlling M&A (strategic buyer) | DDM moves Primary → **Not appropriate** (D-P2). FCFF becomes **Primary** (Σ 7). FCFE stays Supporting (Σ 6). |
| T2 | Scenario 1, comparables → "Don't know" | Multiples → **Need more information** |
| T3 | Scenario 1, comparables → "None" | Multiples → **Not appropriate** (M-D1) |
| T4 | Scenario 3, segment data → "No" | SOTP → **Use with caution** (Data −2). DDM becomes **Primary** (Σ 5). The gap list says segment data would restore SOTP. |
| T5 | Scenario 4, going concern → "Liquidation" | All going-concern models → **Not appropriate** (G1). Liquidation Σ 7, Primary. |
| T6 | Scenario 2, intangibles → "Minor" | Residual income rises to Σ 3 and **ties FCFF, so both are Primary**: with few unrecorded intangibles, book value becomes a credible anchor. Asset-based stays *Use with caution*: the business is asset-light and there are no asset market values. |
| T7 | Reset between every scenario | No fact from the previous scenario is present (FR-R.8) |

---

## Part D: Decisions requiring your approval

| # | Decision | My recommendation |
|---|---|---|
| E1 | **Scoring style**: small integer points per rule (−2 to +3, plus BLOCK and Gate), always shown with reasons. Primary = the highest eligible total. | Approve. It is simple enough to audit by hand, as Part C shows. |
| E2 | **DDM under control** is *Not appropriate* (BLOCK, overridable), not merely "caution". The page says a cash-flow model "may be more appropriate". | BLOCK. The override lets you keep a DDM with a written rationale. |
| E3 | **Going concern "uncertain"** puts a caution on all going-concern models and promotes liquidation value. | Approve. This is the conservative reading of LOS 17.b. |
| E4 | **Industry analysis (Module 4) does not change method verdicts.** It only challenges forecasts. | Approve. The reading's model-selection criteria (17.h) don't include industry attractiveness. |
| E5 | **Model selection comes before detailed forecasting** in the app (the reading lists forecasting first). | Approve, for usability. The report will still present the five steps in the reading's order. |

---

## How to review this stage without programming

1. Pick one scenario in Part C and re-add the points yourself using the rule tables in B4. Each total should match.
2. Ask yourself whether any verdict in Part C would surprise a CFA examiner. If so, tell me which one. The fix is usually one rule's points.
3. Answer E1–E5. "All agree" is fine.
