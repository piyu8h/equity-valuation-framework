# Equity Valuation Intelligence Framework
## Stage 1: Functional Requirements Specification

| Item | Value |
|---|---|
| Version | 0.2 (draft for approval; verified against your pages) |
| Date | 4 December 2026 |
| Foundation reading | Reading 17, *Equity Valuation: Applications and Processes* (LOS 17.a–17.h), as presented in your **SchweserNotes** pages |
| Status | **Draft.** Every curriculum item has been checked against the 7 page photos you sent. |

---

## 0. Source status (read first)

**Source used.** Seven photographed pages of Reading 17, Module 17.1. Their format (Exam Focus, Professor's Note) shows they come from **SchweserNotes**, a third-party study guide, not the CFA Institute curriculum text. The pages run continuously from LOS 17.a to 17.h with no gaps.

Page references below use reading order:

| Ref | Content |
|---|---|
| p1 | Exam Focus; LOS 17.a |
| p2 | 17.b; 17.c; 17.d (start; valuation process step 1) |
| p3 | Valuation process steps 2–5; applications |
| p4 | Portfolio-management execution; 17.e; start of quality of financial statements |
| p5 | Quality categories; ten warning signs; start of 17.f |
| p6 | Absolute and relative models; 17.g |
| p7 | 17.h |

**What changed from v0.1.** §2.3 lists every correction. The main ones:
- the pages number the LOS differently from your brief;
- the warning-sign list has ten items, several of which I had wrongly marked as supplementary;
- a few concepts I had attributed to this reading are not on these pages and are now tagged as supplementary.

**Tags.**

| Tag | Meaning |
|---|---|
| **[R17]** | On your Reading 17 pages. Verified, with page reference. |
| **[CFA]** | From wider CFA Level II material (e.g., the DDM, FCF and multiples readings, or Standards of Practice). **Not on your Reading 17 pages.** Treated as supplementary to this reading. |
| **[S]** | Supplementary knowledge from outside the CFA material (e.g., precedent-transaction conventions, football-field charts, post-2019 lease accounting). |
| **[D]** | Design decision for the app, not a finance concept. |

The app's teaching text will paraphrase these pages, not reproduce them.

---

## 1. Purpose, users and scope

### 1.1 Purpose
Turn the reading's valuation *process* into a guided, reusable workflow. The five steps the reading lists **[R17, p2–p3]**:

1. Understand the business.
2. Forecast company performance.
3. Select the appropriate valuation model.
4. Convert the forecasts into a valuation.
5. Apply the valuation conclusions.

The app's nine modules map onto these five steps (§2.2).

### 1.2 Primary user
A CFA Level II candidate with limited programming experience, using the app for curriculum case studies (vignette-style) and real-company research.

### 1.3 Design stance [D]
The app behaves like a senior analyst interviewing a junior analyst. It gathers purpose, context and evidence before it values anything, and it says when it does not have enough information.

The reading's Professor's Note says the tools are the same whatever the scenario **[R17, p2]**. The app reflects this: the *purpose* changes the perspective, the definition of value and which tools are preferred. It does not change which tools exist.

### 1.4 In scope for the MVP
- Modules 1–9 as specified in §3.
- A deterministic, rule-based methodology engine. It works with no internet and no API key.
- Valuation calculators:
  - DDM (Gordon growth and two-stage)
  - FCFE
  - FCFF
  - residual income (see Decision D9)
  - relative multiples
  - asset-based valuation
  - sum-of-the-parts
  - liquidation value
- "Reading the market" (implied expectations), sensitivity tables, a report preview, and export to PDF and Excel.
- New Analysis / Reset with full data isolation; optional Save Case to a file you download (off by default).

### 1.5 Out of scope for the MVP
- Automatic download of live market or financial data (D3).
- User accounts, multi-user hosting, cloud storage of cases.
- Claude-API narrative drafting (designed as an optional add-on; D4).

---

## 2. Curriculum traceability

### 2.1 LOS → concepts → app features (LOS numbering as on your pages)

| LOS | Concept (paraphrased) | Tag | Where it lives in the app |
|---|---|---|---|
| 17.a | **Valuation**: estimating an asset's value either (1) with a model built on the variables the analyst believes drive fundamental value, or (2) by comparison with the observable market value of similar assets. | [R17, p2] | Module 1 intro; glossary |
| 17.a | **Intrinsic value (IV)**: the value assigned by someone with a complete understanding of the asset's or issuing firm's characteristics. Because markets are not perfectly informationally efficient, prices can diverge from IV. | [R17, p1] | Module 3B; Module 8 |
| 17.a | Analysts seeking positive risk-adjusted returns look for securities where their IV estimate differs from the market price. | [R17, p1] | Module 8 |
| 17.a | **Perceived mispricing** = actual mispricing + valuation error: IV_analyst − Price = (IV_actual − Price) + (IV_analyst − IV_actual). | [R17, p1] | Module 8 "Potential mispricing" panel, with the decomposition shown |
| 17.a | A catalyst that could make price converge to value. | [CFA] | Module 8; Module 9 thesis (labelled supplementary) |
| 17.b | **Going concern assumption**: the company keeps operating as a business rather than going out of business. The valuation models in this topic area all rest on it. | [R17, p2] | Module 3A |
| 17.b | **Liquidation value**: what the assets would fetch if sold separately, **net of the company's liabilities**. Relevant when continued operation cannot be assumed. | [R17, p2] | Module 3A; liquidation calculator |
| 17.b | **Orderly liquidation value**: the value of the assets if they can be sold over time to obtain better prices. | [R17, p2] | Module 3A; liquidation calculator (recovery-rate scenarios) |
| 17.c | **Intrinsic value** is the most relevant definition for an analyst valuing public equities, and for most investment decisions. | [R17, p2] | Module 3B default suggestion (user must confirm) |
| 17.c | **Fair market value**: the price at which a hypothetical willing, informed and able seller would trade with a willing, informed and able buyer. It is similar to *fair value* for financial reporting. | [R17, p2] | Module 3B |
| 17.c | A company's market price should reflect fair market value over time, **if** the market is confident that management acts in equity investors' interests. | [R17, p2] | Module 3 note: price ≠ value |
| 17.c | **Investment value**: the value to a particular buyer. It depends on that buyer's needs and expectations and on perceived synergies with the buyer's existing assets. More appropriate for acquisitions. | [R17, p2] | Module 3B; M&A path |
| 17.c | The analyst should know the purpose of the valuation before choosing the definition of value. | [R17, p2] | Module 1 → Module 3 link |
| 17.d | **Applications**: stock selection; reading the market (inferring the expectations built into prices); projecting the value of corporate actions (mergers, acquisitions, divestitures, MBOs, recapitalisations); fairness opinions (fairness of the price received by **minority shareholders** in a merger or acquisition); planning and consulting; communication with analysts and investors; valuation of private businesses; portfolio management (valuation matters most in its planning and execution steps). | [R17, p3–p4] | Module 1 purpose list; Module 6 rules; Module 8 "Reading the market" |
| 17.d | Equity valuation process: the five steps (§1.1). | [R17, p2–p3] | Progress indicator; §2.2 |
| 17.e | **Porter's five forces**: threat of new entrants; threat of substitutes; buyer power; supplier power; rivalry among existing competitors. Their interaction determines the industry's attractiveness, meaning its long-term profitability. | [R17, p4] | Module 4 |
| 17.e | **Generic strategies**: cost leadership (lowest-cost producer); product differentiation (features or services that command a premium price); focus (either strategy applied within one industry segment). Then judge how well the strategy has been executed over time. | [R17, p4] | Module 4 strategy step |
| 17.e | **Quality of financial statement information**: valuation is built on financial reports, so the analyst examines the income statement, balance sheet and notes. Firms with more transparent earnings tend to have higher market values. Important results of management discretion often show up only in the footnotes. | [R17, p4] | Module 5 |
| 17.e | **Quality-of-earnings categories**: premature income recognition; reclassifying gains and non-operating income; expense recognition and losses; amortisation, depreciation and discount rates; off-balance-sheet issues. | [R17, p4–p5] | Module 5 checklist, part A |
| 17.e | **Ten warning signs** of poor earnings quality and of negative earnings surprises. | [R17, p5] | Module 5 checklist, part B |
| 17.f | **Absolute valuation**: estimates intrinsic value from the asset's own investment characteristics, without regard to other firms. Examples: present-value models, meaning DDM, free cash flow and residual income; and **asset-based** models (sum of the market values of assets owned or controlled, commonly used for natural-resource firms). | [R17, p5–p6] | Module 6 categories; Module 7 calculators |
| 17.f | **Relative valuation**: value relative to other assets, most commonly via price multiples (e.g., P/E against comparable firms). A stock that looks overvalued relative to peers is not necessarily overvalued on an intrinsic basis, and vice versa. | [R17, p6] | Module 6; Module 7 multiples; Module 8 caveat |
| 17.g | **Sum-of-the-parts value** (also called breakup value or private market value): value each division separately and add them up. Most useful when divisions have different business models and risk characteristics, as in a conglomerate. | [R17, p6] | Module 6; Module 7 SOTP calculator |
| 17.g | **Conglomerate discount**: the amount by which market value under-represents sum-of-the-parts value, a markdown applied to firms operating in several unrelated industries. Three explanations: (1) internal capital inefficiency; (2) endogenous (internal) factors, e.g., unrelated acquisitions made to hide poor performance; (3) research measurement errors, i.e., the discount may not really exist. | [R17, p6] | Module 8 SOTP interpretation |
| 17.h | **Model-selection criteria**: does the model (1) fit the company's characteristics (e.g., does it pay dividends? can earnings growth be estimated? does it have significant intangible assets?); (2) suit the quality and availability of input data; (3) suit the purpose of the analysis? | [R17, p7] | Module 6: the three dimensions |
| 17.h | For a purchase of a **controlling interest**, a cash-flow model may be more appropriate than a dividend model, because the controlling owner can set dividend policy. | [R17, p7] | Module 6 rule; test scenario 5 |
| 17.h | The analyst need not use only one model. Comparing the values from several models shows how each model's assumptions and the analysis's perspective affect the estimates. | [R17, p7] | Module 6 multi-select; Module 8 difference analysis |
| — | Control premium, discount for lack of marketability, illiquidity discount | [CFA] | Module 7 adjustments step |
| — | Formulas and mechanics of DDM, FCFE, FCFF, residual income and multiples | [CFA] | Module 7 calculators |
| — | Research report content and standards (separate fact from opinion; disclose key assumptions and risks) | [CFA] (Standards of Practice, other readings) | Module 9 |
| — | Precedent-transaction multiples; football-field chart; scenario weighting | [S] | Modules 7–8 |

### 2.2 Valuation process → modules

| Process step [R17] | Modules |
|---|---|
| 1. Understand the business | 1 Objective · 2 Business · 3 Assumptions · 4 Industry · 5 Statement quality |
| 2. Forecast performance | 7 Forecast inputs |
| 3. Select the model | 6 Methodology engine |
| 4. Convert forecasts to a valuation | 7 Execution |
| 5. Apply the conclusions | 8 Interpretation · 9 Report |

### 2.3 Corrections after checking the pages

| # | v0.1 said | The pages say | Change made |
|---|---|---|---|
| 1 | LOS numbering from your brief: 17.f = statement quality, 17.g = absolute/relative + SOTP | **17.e** = industry/competitive analysis **and** quality of financial statement information; **17.f** = absolute vs relative models; **17.g** = SOTP and conglomerate discount | App follows the pages (D2) |
| 2 | Accounting "fair value" shown as a do-not-confuse contrast to fair market value | The two are described as **similar** | Module 3 text corrected |
| 3 | Liquidation value = assets sold individually | Assets sold separately **net of liabilities** | Liquidation calculator deducts liabilities |
| 4 | Applications included share-based payment | Not on the pages. The pages add *reading the market*, *planning and consulting*, *communication with analysts and investors*, *portfolio management* | Purpose list and Module 8 updated |
| 5 | Fairness opinion = general opinion on a price | Specifically, the fairness of the price paid to **minority shareholders** in a merger or acquisition | Module 1 explanation updated |
| 6 | Auditor changes, declining margins, management turnover, executive pay marked [S] | All four are in the **ten warning signs** | Now [R17]; five more signs added |
| 7 | Residual income not in scope | Listed as an absolute (present-value) model | Added to engine; calculator per D9 |
| 8 | Catalyst, control premium, marketability and illiquidity discounts tagged as this reading | Not on these pages | Re-tagged [CFA] |
| 9 | Valuation definition included liquidation proceeds | Two routes only: a fundamental model, or comparison with similar assets | Text corrected |

---

## 3. Functional requirements by module

Requirement IDs (FR-x.y) will be used in testing.

### Cross-cutting requirements (apply to every module)

| ID | Requirement |
|---|---|
| FR-0.1 | Each question screen shows: **the question**, **why it is asked**, **how the answer affects the valuation**, and the **next step**. |
| FR-0.2 | Every question that drives later decisions offers **"I don't know"**. Choosing it opens a plain-language explanation of the concept, with its LOS and page reference; the user can then answer or leave it unresolved. |
| FR-0.3 | An unanswered critical item becomes an **Unresolved Assumption**. Unresolved assumptions are listed in a persistent sidebar panel, in the Module 8 dashboard and in the report. They are never silently filled. |
| FR-0.4 | Adaptive flow: questions are skipped or added based on earlier answers (e.g., dividend-policy questions only if the company pays dividends; segment questions only if it has more than one segment). |
| FR-0.5 | One question per screen when the answer changes later questions. Compact grouped forms only for independent facts. |
| FR-0.6 | A **progress indicator** shows modules 1–9, grouped under the five process steps, each with a state: not started, in progress, complete, or has open items. |
| FR-0.7 | Every number carries a **provenance tag**: `User-provided` · `External source` (with source name and date) · `Calculated` · `Illustrative assumption` · `Unresolved`. The tag shows as a badge in tables and in exports. |
| FR-0.8 | Every earlier answer stays **editable**. When an edit makes later results stale (e.g., the purpose changes from minority to control), those results are flagged "stale" and the user is told what to revisit. |
| FR-0.9 | A **glossary and "Learn" panel** gives the explanation and source tag of every term used on the screen. |
| FR-0.10 | **No fabricated financial data.** If an input is missing, the calculation is not run and the user is told what is missing. |
| FR-0.11 | **No inference of misconduct.** The pages call these items *warning signs*, which is not evidence of wrongdoing. Findings use neutral classifications (Module 5). |

### Module 1: Valuation objective

| ID | Requirement |
|---|---|
| FR-1.1 | Collect: company name; ticker and exchange (optional for private companies); industry; country; reporting currency; valuation date. |
| FR-1.2 | Ask for the **purpose** as a single choice. Each option names the reading's application it maps to: |
| | • Public equity research → stock selection [R17] |
| | • Buy / hold / sell decision → stock selection [R17] |
| | • Market expectations (what is the price implying?) → reading the market [R17] *(addition to your list; D10)* |
| | • M&A or other corporate action → projecting the value of corporate actions [R17] |
| | • Fairness opinion → fairness opinions (minority shareholders' price) [R17] |
| | • Private company valuation → valuation of private business [R17] |
| | • Portfolio management → portfolio management [R17] |
| | • Corporate strategy → planning and consulting [R17] |
| | • Investor communication → communication with analysts and investors [R17] *(addition; D10)* |
| | • Academic case study [D] |
| FR-1.3 | Ask the **intended audience**: self/study, investment committee, client, board, regulator/court, other. |
| FR-1.4 | Ask the **ownership interest** being valued: minority (non-controlling) stake, controlling stake, 100% of equity, or the whole enterprise. |
| FR-1.5 | Ask the **investment horizon** only where relevant (buy/hold/sell, portfolio management). |
| FR-1.6 | Run **consistency checks**. Example: "M&A" with "minority stake" triggers a clarifying question. |
| FR-1.7 | Output: a **Valuation Objective Summary** card, shown on every later screen. |

### Module 2: Understand the business

| ID | Requirement |
|---|---|
| FR-2.1 | Adaptive interview on: business model; revenue sources; segments (number, names, share of revenue and profit, *whether they have different business models and risk characteristics* [R17]); cost structure; capital intensity; competitive positioning; growth drivers; geographic exposure; **intangible assets (significant or not)** [R17]; **dividend history** [R17]; **whether earnings growth can be estimated** and earnings stability [R17]; profitability status; financial health (leverage, any doubt about continued operation). |
| FR-2.2 | Structured answer types plus a free-text evidence box (e.g., "Dividend history: none / irregular / stable / growing / recently cut"). |
| FR-2.3 | Generate a **preliminary business profile** from a template. It is not AI-written in the MVP. |
| FR-2.4 | List the **unanswered questions** and the modules each one affects. |
| FR-2.5 | Set **characteristic flags** for the engine, e.g., `pays_dividends`, `earnings_growth_estimable`, `significant_intangibles`, `multi_segment_diverse`, `loss_making`, `natural_resource_assets`, `going_concern_doubt`, `cyclical`. The user can see and override every flag. |

### Module 3: Valuation assumptions

| ID | Requirement |
|---|---|
| FR-3.1 | **A. Going concern**: going concern · liquidation · orderly liquidation · uncertain. Each option has its [R17, p2] explanation. If Module 2 flags `going_concern_doubt`, the app *asks* the user to reconsider; it never changes the answer itself. |
| FR-3.2 | **B. Definition of value**: intrinsic · fair market · investment value · undetermined. The app suggests a default from the purpose [R17, p2]: intrinsic for most investment decisions, investment value for acquisitions. The user must confirm it. |
| FR-3.3 | **C. Ownership perspective**: minority · controlling · enterprise value · other. The explanation covers the control point from [R17, p7] (a controlling owner sets dividend policy) and, tagged [CFA], the control premium. |
| FR-3.4 | A permanent note explains that **market price is not intrinsic value**, using the [R17] points: prices diverge from IV when markets are not fully efficient, and price tends towards fair market value only if the market trusts management. |
| FR-3.5 | "Uncertain" and "undetermined" become Unresolved Assumptions. Module 6 then favours methods that are robust to them, or recommends collecting more information. |

### Module 4: Industry and competitive analysis

| ID | Requirement |
|---|---|
| FR-4.1 | Each of the five forces [R17] gets 2–4 guiding questions, e.g., entry barriers, scale economies, switching costs, substitutes, buyer and supplier concentration, industry growth. The question wording is tagged [S]: the pages name the forces but give no sub-questions. |
| FR-4.2 | Rate each force Low / Medium / High / Insufficient information, with **evidence** text and an optional source. |
| FR-4.3 | Generic strategy [R17]: cost leadership · product differentiation · focus (cost or differentiation) · unclear [S]. Then ask about the **evidence of execution over time** [R17]. |
| FR-4.4 | Generate an **industry attractiveness assessment** (Attractive / Moderate / Unattractive), framed as long-term profitability [R17], with a visible rule showing each force's contribution. |
| FR-4.5 | Link forward: high rivalry or a weak position is flagged against optimistic forecasts in Module 7. |

### Module 5: Quality of financial statement information

| ID | Requirement |
|---|---|
| FR-5.1 | Each checklist item says what to look for, where to find it (the pages point to the footnotes and disclosures), and why it matters for the valuation. |
| FR-5.2 | Classification for each item: **No concern identified · Potential warning sign · Significant concern · Insufficient information**. Default: Insufficient information. |
| FR-5.3 | Evidence text is **required** for "Potential warning sign" and "Significant concern". |
| FR-5.4 | Summary: counts by classification, the items affecting the valuation, and suggested analytical adjustments (e.g., normalise earnings, treat off-balance-sheet obligations as debt) [CFA]. Neutral wording only. |
| FR-5.5 | Findings feed Module 6's "data quality" dimension. |

**Part A: Quality-of-earnings categories [R17, p4–p5]**

| # | Item | What to look for |
|---|---|---|
| A1 | Accelerating or premature income recognition | Sales recorded or billed before shipment or customer acceptance; **bill-and-hold** arrangements |
| A2 | Reclassifying gains and non-operating income | Peripheral gains reported as operating income, which can hide weaker continuing operations |
| A3 | Expense recognition and losses | Delayed expense recognition; capitalised expenses; operating expenses classified as non-operating; discretionary reserves (bad debts, litigation provisions) |
| A4 | Amortisation, depreciation and discount rates | Choice of methods and lives; pension discount-rate choice deferring expense |
| A5 | Off-balance-sheet issues | Special purpose entities (sales booked to an SPE; assets or liabilities obscured); leases structured to keep liabilities off the balance sheet. [S] note: under IFRS 16 and ASC 842 most leases are now on the balance sheet, which narrows this issue. |

**Part B: The ten warning signs [R17, p5]**

| # | Warning sign |
|---|---|
| B1 | Past regulatory (SEC) violations or late filings |
| B2 | Related-party transactions |
| B3 | Excessive loans to officers, employees or directors |
| B4 | Poor disclosures: segment information, accounting assumptions and policies, inadequate discussion of negative factors |
| B5 | High management or director turnover |
| B6 | Consulting services provided by the audit firm |
| B7 | Disputes with, or changes in, auditors |
| B8 | Executive compensation tied to profitability or stock price |
| B9 | Declining margins or market share |
| B10 | Pressure to meet debt covenants or earnings expectations |

**Part C: Supplementary checks [CFA, financial statement analysis]**: operating cash flow persistently below net income; receivables or inventory growing faster than revenue.

All 13 items in your brief are covered by Parts A and B.

### Module 6: Methodology selection engine (core module)

| ID | Requirement |
|---|---|
| FR-6.1 | Evaluate each method against the reading's **three criteria** [R17, p7]: company characteristics · quality and availability of input data · purpose of the analysis. The three example questions on the page (dividends? estimable earnings growth? significant intangibles?) are asked explicitly. |
| FR-6.2 | Methods evaluated, grouped as on the pages [R17, p5–p6]: |
| | • Absolute, present value: DDM · FCFE · FCFF · residual income |
| | • Absolute, asset-based: asset-based valuation · liquidation value |
| | • Relative: price and enterprise-value multiples |
| | • Sum-of-the-parts |
| FR-6.3 | Each method gets one verdict: **Primary · Supporting / cross-check · Use with caution · Not appropriate · Need more information**. No numeric score is shown without its reasons. |
| FR-6.4 | Every verdict shows a **rule trace**: the specific answers that triggered it, with source tags. Example: "DDM: Not appropriate. Purpose = controlling acquisition (Module 1). A controlling owner can set dividend policy, so a cash-flow model is more appropriate [R17, p7]." |
| FR-6.5 | For each method show: why it is suitable · supporting characteristics · required inputs (and which are already provided) · key assumptions · weaknesses · when it is inappropriate. |
| FR-6.6 | Several methods may be selected, at least one of them primary. The screen states the [R17, p7] reason for using more than one. |
| FR-6.7 | **Override**: the user can choose a method marked "Not appropriate" or "Use with caution" by typing a rationale. Overrides appear in the report. |
| FR-6.8 | If too many critical inputs are unresolved, the main output is a **"Collect more information" list** instead of a forced recommendation. |
| FR-6.9 | Rules live in a **YAML configuration file**, so they can be reviewed and extended for future readings. |

Indicative rules (the full decision table comes in Stage 2):

| Method | Favoured when | Disfavoured when |
|---|---|---|
| DDM | Pays dividends [R17]; dividends track earnings capacity [CFA]; minority perspective | No or irregular dividends [R17]; **control perspective** [R17] |
| FCFE | Positive, forecastable FCF; stable capital structure [CFA] | FCFE persistently negative; big expected change in leverage [CFA] |
| FCFF | **Control perspective** [R17]; enterprise view; high or changing leverage [CFA] | No visibility on operating cash flows |
| Residual income | No dividends or negative FCF, but reliable book values and estimable earnings [CFA] | Poor accounting quality (Module 5 concerns); unreliable book value [CFA] |
| Relative multiples | Comparable firms exist; positive, meaningful base [R17 / CFA] | No true peers; whole peer group possibly mispriced (relative ≠ intrinsic) [R17]; negative earnings for P/E [CFA] |
| Asset-based | Natural-resource firms [R17]; asset-heavy firms or financial firms; distress [CFA] | **Significant intangible assets** [R17 criterion; reasoning CFA] |
| Sum-of-the-parts | Several divisions with **different business models and risk characteristics** [R17]; conglomerate discount question [R17]; break-up or M&A | Single segment; no segment data |
| Liquidation | Going concern cannot be assumed [R17]; liquidation or orderly liquidation chosen in Module 3 | Healthy going concern (still available as a floor value) |

### Module 7: Valuation execution

| ID | Requirement |
|---|---|
| FR-7.1 | Show only the calculators for the methods selected in Module 6, as expandable sections. |
| FR-7.2 | Structured input tables: historical revenue, profitability and cash flows (3–5 years); balance sheet items; shares outstanding; dividends; forecast assumptions; discount rates (required return on equity; WACC and its components); terminal growth; comparable-company multiples; segment data; asset market values; liquidation recovery rates and liabilities. |
| FR-7.3 | Data entry by typing, or by uploading a **provided Excel/CSV template**. Uploaded files are held in memory for the current session only. |
| FR-7.4 | Each calculator shows the formula, the inputs used (with provenance tags), the result, and a plain explanation of what the result means. |
| FR-7.5 | Validation guards: terminal growth ≥ discount rate is blocked; implausible terminal growth gets a warning; a negative multiple base gets a warning; terminal value above a configurable share of total value gets a warning. |
| FR-7.6 | **Adjustments step** [CFA]: optional control premium, discount for lack of marketability and illiquidity discount. Each needs a percentage and a rationale; each step is shown separately. |
| FR-7.7 | If required inputs are missing, the calculator shows "Cannot calculate: missing X, Y" and produces no number. |
| FR-7.8 | **Illustrative values** (e.g., a teaching default for the equity risk premium) appear only if the user turns them on. They are badged "Illustrative assumption" everywhere. |

### Module 8: Valuation interpretation

| ID | Requirement |
|---|---|
| FR-8.1 | Dashboard of value per share by method, as a range chart [S] with the market price shown when it is provided. |
| FR-8.2 | **No mechanical averaging.** Conclusion options: a primary method, a range, or explicit weights. Every option needs a written rationale. |
| FR-8.3 | **Difference analysis** [R17, p7]: where methods disagree, explain whether the gap comes from *assumptions*, *methodology or perspective* (absolute vs relative, control vs minority) or *data quality* (Module 5). |
| FR-8.4 | **Sensitivity analysis**: two-way tables (discount rate × terminal growth; multiple × base metric) and a tornado ranking of the key drivers. |
| FR-8.5 | **Perceived mispricing panel** [R17, p1]: the estimate minus price, decomposed into actual mispricing and valuation error, with the main sources of possible valuation error. The wording is always "potential mispricing". |
| FR-8.6 | Lists: key assumptions; sources of uncertainty; important risks; unresolved assumptions. |
| FR-8.7 | **Reading the market** [R17, p3]: solve for the expectation implied by the current price (e.g., the growth rate implied by a constant-growth model, or the multiple implied by peers) and compare it with the analyst's forecast. The formulas are tagged [CFA]. |
| FR-8.8 | For SOTP: show the gap between market value and sum-of-the-parts value, and ask the user which of the three explanations of the discount applies, with evidence [R17, p6]. |

### Module 9: Research report generator

| ID | Requirement |
|---|---|
| FR-9.1 | Sections: executive summary; purpose and scope; company overview; industry analysis; competitive positioning; statement-quality assessment; valuation assumptions; selected methodologies (with overrides); results; sensitivity; investment thesis; risks; conclusion; references and data limitations. |
| FR-9.2 | Every statement is labelled **Fact · Estimate · Assumption · Analyst judgement**. Numbers keep their provenance badges. |
| FR-9.3 | In-app preview. The analyst writes the thesis and conclusion, with template prompts; the app does not invent them. |
| FR-9.4 | Export to **PDF** (formatted report) and **Excel** (inputs, calculations, sensitivity tables and a provenance column). |
| FR-9.5 | While critical assumptions are unresolved, the report shows a "Draft: unresolved assumptions" banner. |
| FR-9.6 | The references section names the source edition (SchweserNotes, Reading 17) and every external data source with its date. |

---

## 4. Session reset and data isolation (non-negotiable)

| ID | Requirement |
|---|---|
| FR-R.1 | A **New Analysis** button is always visible in the sidebar. |
| FR-R.2 | If a case is active, a confirmation dialog names the company and warns that all case data will be erased. If Save Case is enabled, it offers to save first. |
| FR-R.3 | Reset clears: company information, interview responses, assumptions, flags, financial inputs, uploaded files, calculation outputs, overrides, report content and export buffers. |
| FR-R.4 | All case data lives in **one** session-state container. Reset replaces it with a fresh object built from the configuration. No module may keep its own cache of case data. |
| FR-R.5 | Uploaded files are held **in memory only** and are discarded on reset. Any temporary file (e.g., during PDF build) goes in a per-case temp folder that reset deletes. |
| FR-R.6 | After reset the app opens at Module 1 with empty fields. No defaults are carried over from the previous case. |
| FR-R.7 | Nothing is written to disk unless the user clicks **Save Case**, which downloads a case file to their own computer. **Load Case** restores a saved file, after a reset. |
| FR-R.8 | An automated **contamination test** runs case A, resets, runs case B, and checks that no case-A value appears anywhere in state, outputs or exports. |

---

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | No coding needed. The app launches from a double-click script (Windows) or a hosted link. |
| NFR-2 | Python + Streamlit, in modular packages: `ui/`, `interview/`, `engine/`, `calcs/`, `report/`, `session/`, `config/`. |
| NFR-3 | Educational content, questions and decision rules live in YAML config. Each config item carries its source tag and page reference, and a new reading is added as a new config pack. |
| NFR-4 | Fully functional **offline and without an API key**. |
| NFR-5 | Optional Claude API add-on. The key comes from an environment variable or Streamlit secrets; it is never hard-coded, logged or exported. |
| NFR-6 | Calculations are pure functions with unit tests, kept separate from the UI. |
| NFR-7 | Plain-English UI; every finance term links to the glossary. |
| NFR-8 | Built for laptop screens; mobile is not a target. |

---

## 6. Acceptance tests (Stage 5 preview)

| # | Scenario | Purpose / perspective | Expected primary | Expected supporting | Expected "not appropriate" or "caution" |
|---|---|---|---|---|---|
| 1 | Mature dividend payer; stable payout linked to earnings | Public equity research, minority | DDM | FCFE; P/E and other multiples | Liquidation (not relevant to a healthy going concern) |
| 2 | High growth, little current earnings, no dividends | Buy/hold/sell, minority | FCFF (multi-stage), or FCFE if leverage is stable | EV/Sales, P/S | DDM (no dividends, R17 criterion); P/E (negative or tiny earnings) |
| 3 | Diversified conglomerate, 3+ unrelated segments | Public equity research | Sum-of-the-parts [R17] | Consolidated FCFF as a cross-check; segment multiples | Single consolidated multiple (caution); conglomerate-discount explanation required [R17] |
| 4 | Financially distressed; going concern doubtful | Any | Liquidation / orderly liquidation (net of liabilities) [R17] | Asset-based (Primary once asset market values are obtained) | DDM not appropriate; FCFF, FCFE and multiples "use with caution" (FCFF only as an explicit survival scenario); residual income "need more information" if book-value reliability is unknown |
| 5 | Controlling-interest acquisition by a strategic buyer | M&A, control | FCFF; investment value including labelled synergies [R17] | Multiples; precedent transactions [S]; control premium [CFA] | DDM, because the controlling owner sets dividend policy [R17, p7] |

For every scenario:
- **Reset, then run the next scenario.** Pass: nothing carries over (FR-R.8).
- **Change only the purpose** (e.g., re-run scenario 1 as a control acquisition). Pass: the recommendations change and the rule trace explains why.
- **Remove data** (e.g., set comparables to "Don't know" or "None"). Pass: the affected method moves to "Need more information" or "Not appropriate" respectively.
- The exact point-by-point expected results are in `02_interview_flow_and_decision_engine.md`, Part C. They are the reference for the Stage 5 automated tests.

---

## 7. Decisions requiring your approval

| # | Decision | My recommendation |
|---|---|---|
| D1 | **Source.** Your pages are SchweserNotes. Do you also have the official CFA curriculum reading? | Use the Schweser pages as the verified source, labelled as such. If you later add the official reading, I'll reconcile any differences. |
| D2 | **LOS numbering.** The pages differ from your brief (statement quality sits under 17.e; absolute/relative is 17.f; SOTP is 17.g). | Follow the pages. |
| D3 | **Financial data source** for the MVP. | Manual entry plus an Excel/CSV upload template. No automatic web data yet. |
| D4 | **Claude API** add-on. | Build it after the MVP works without it. |
| D5 | **Save Case.** | Include it, as download and upload of a file on your own computer. Off by default. |
| D6 | **Supplementary content** (precedent transactions, football-field chart, illustrative ERP). | Include it, clearly badged [S] or "Illustrative". |
| D7 | **Deployment.** Python is **not installed** on this PC. | Stage 7: a one-click Windows setup script, plus optional free hosting on Streamlit Community Cloud. |
| D8 | **Export formats.** | PDF + Excel in the MVP. |
| D9 | **Residual income.** It is on the pages but was not in your method list. | Include it in the engine and add a simple single-stage calculator. |
| D10 | **Two extra purposes** from the pages' applications list: "Market expectations (reading the market)" and "Investor communication". | Add both. |

---

## 8. How to review this stage (no programming needed)

1. Skim §2.3 (corrections) and confirm you agree.
2. Check the "Expected primary" column in §6. Do you agree as a CFA candidate?
3. Answer D1–D10. Short answers are fine, e.g. "all agree" or "D9 no".
