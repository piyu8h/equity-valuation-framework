# 22. The whole Level II curriculum in the framework: map and macro approaches (draft)

> **Status: draft for approval (17 December 2026).**
> - **Scanned so far:** SchweserNotes 2026 Book 1 (Quantitative Methods and Economics) and Book 5 (Portfolio
>   Management and Ethics).
> - **Not yet scanned:** Books 2-4. Their rows in section 2 are marked "awaiting the book" and say only what the
>   readings are generally about, not what the notes say.
> - **Built:** nothing from this document yet.
> - **How the notes are used:** summarised in my own words, with reading and LOS references; nothing is copied.

## 1. The objective, restated

The framework started as Reading 17 (equity valuation). Your main objective is wider: **the whole Level II
curriculum, applied to a real company in one research case**.

This combines with the 16 December objective: **every conclusion traceable, reproducible and independently
challengeable**. Each curriculum topic should therefore do one of three jobs:

| Job | Meaning | Example |
|---|---|---|
| **Evidence** | Supplies a number or a range, with its source and date, that sits beside your judgement | Potential GDP growth beside your long-term growth |
| **Check** | Flags an inconsistency; never corrects | A USD discount rate applied to rupee cash flows |
| **Challenge** | Gives the Thesis Auditor (A9) a question to ask you | "The price implies a 4.1% equity risk premium; you use 7.25%. Why is the market wrong?" |

A topic that does none of the three does not belong in the framework, however interesting. For example, ETF
mechanics and VaR limits are portfolio tools, not single-company research.

## 2. Map of the Level II topics

| Topic | Readings (2026) | Where it fits | Status |
|---|---|---|---|
| Quantitative Methods | 1 Multiple regression, 2 Time series, 3 Machine learning, 4 Big data | **Evidence:** regression of peer multiples on growth and margins (A4). **Check:** trend and unit-root caution before extrapolating history (page 11). Module 10 already uses text analysis | Scanned (table of contents) |
| Economics | 5 Currency exchange rates, 6 Economic growth | **Macro approaches**, section 3: M2, M8 | Scanned |
| Financial Statement Analysis | Intercorporate investments, pensions, multinational operations, banks, earnings quality and similar | Module 5 (statement quality), the official check, page 11 adjustments | Awaiting Book 2 |
| Corporate Issuers | Capital structure, payout policy, cost of capital, ESG, M&A and similar | WACC (A7a), D0 and payout, the conglomerate discount | Awaiting the book |
| Equity Valuation | The equity readings (Reading 17 and the valuation-model readings) | The core of the framework: Modules 1-9 | Partly built |
| Fixed Income | Term structure, credit analysis and similar | Cost of debt, credit spread evidence for the required return (M1) | Awaiting the book |
| Derivatives, Alternative Investments | Pricing and valuation of forwards, options and swaps; real estate, private capital and similar | Mostly outside single-company equity research. Private company valuation may matter | Awaiting the book |
| Portfolio Management | 34 Economics and investment markets, 35 Active management, 36 ETFs, 37 Multifactor models, 38 Market risk, 39 Backtesting and simulation | Macro approaches (section 3), scenario discipline (M6) and the track record (M7, M10). Readings 36 and 38's VaR limits: out of scope | Scanned |
| Ethics | 40-42 Code and Standards | Section 4: the Standards the framework already supports, and what the auditor can check | Scanned (table of contents); the Standards themselves are public |

## 3. Macro approaches found, and what each would do here

### M1. The required return built up from its parts (Reading 34, LOS a, d, e, f, h)
- **What the reading says.** A discount rate is the real risk-free rate, plus expected inflation, plus a premium for
  inflation uncertainty (rising with maturity), plus a credit spread, plus an equity premium on top.
  - The break-even inflation rate (nominal minus inflation-indexed yield) is expected inflation plus that inflation
    premium.
  - Value changes only through these rates, the cash flows or the premiums.
- **Here.** The evidence for the required return (A3a shows only CAPM today) gains a build-up from dated market
  data:
  - US: 10-year inflation-indexed yield (real rate), break-even inflation, and a corporate credit spread, all on FRED.
  - India: an indexed-bond yield is not reliably available free, so the box would say so and invent nothing.
- **Challenge.** The price's implied required return minus the risk-free rate is the premium the market asks. A3b
  shows it (section 5).

### M2. Long-term growth limited by the economy's potential growth (Reading 6, LOS b, c, e)
- **What the reading says.** Over the long run, aggregate earnings cannot grow faster than the economy, because
  profits' share of GDP cannot rise forever. Potential GDP growth (from growth accounting: labour, capital and
  productivity) is therefore the long-run limit.
  - The Grinold-Kroner model splits expected equity-market return into dividend yield, inflation, real earnings
    growth, the change in shares outstanding, and the change in the P/E.
- **Here, a second ceiling for long-term growth:** nominal potential growth (real potential GDP growth plus expected
  inflation), dated and sourced, beside today's bond-yield ceiling.
  - US: the CBO's potential GDP (on FRED).
  - India: an IMF or RBI medium-term estimate, only if a free, dated source is confirmed.
- **Later.** A Grinold-Kroner check of the equity risk premium used in CAPM.

### M3. Business-cycle context (Reading 34, LOS d, f, g, i, j)
- **What the reading says.**
  - The yield curve's slope tracks the cycle; an inverted curve has often come before recessions.
  - Credit spreads widen in downturns, more for cyclical sectors.
  - Cyclical companies' earnings move with the cycle; defensive ones' do not.
  - Multiples rise in expansions and fall in contractions, because the equity premium moves the other way.
  - The cyclically adjusted P/E (CAPE) smooths this.
- **Here.**
  - A dated "cycle context" panel: the term spread and a credit spread, with their history range.
  - A new Module 4 question: cyclical or defensive?
  - Checks (flag only):
    - a cyclical company whose Bear case keeps every year's growth positive;
    - a multiple taken at a cycle peak with no adjustment (with A4).
  
  It never forecasts the cycle.

### M4. Only expectations move prices (Reading 34 LOS b; Reading 37 LOS d)
- **What the readings say.** Prices already reflect expected values. Only the *surprise*, actual minus consensus,
  moves them. Macroeconomic factor models are built on surprises, not levels.
- **Here, two uses:**
  - **(a)** It is the reason A3b exists: the price is read as a set of expectations, and your view is stated as a
    difference from them.
  - **(b)** A rule for the event model (A8): a macro release counts only as a surprise against a dated consensus.
    With no consensus on file, there is no verdict.

### M5. Reverse stress testing (Reading 38, LOS f, h, i)
- **What the reading says.** Sensitivity analysis moves one factor a little. Scenario analysis moves several factors
  a lot, either historical (a real past episode) or hypothetical. Reverse stress testing starts from an
  unacceptable outcome and works back to the factor changes that would cause it.
- **Here.**
  - A3b's break-even values are a reverse stress test of your conclusion: the outcome is "the conclusion flips", and
    the app finds the driver value that causes it.
  - Report wording becomes "break-even value (reverse stress test)". The football field's ±10% ranges are
    "sensitivity", and Bear/Bull are "hypothetical scenarios".

### M6. Historical scenarios (Reading 39, LOS e, h)
- **What the reading says.** A strategy's risk and return differ between regimes (recession or expansion, high or
  low volatility). A historical scenario replays a real period. Regime start and end dates are only known
  afterwards.
- **Here (A3c).**
  - A scenario can be marked **historical**, with a named period and the dated factor changes of that period, for
    example India's 2013 rate and rupee shock, or 2020.
  - The company's own figures in that period, from page 11, become evidence for the Bear case.
  - A **hypothetical** scenario needs a reason, as now.

### M7. Backtesting errors applied to the track record (Reading 39, LOS d)
- **What the reading says.** Survivorship bias, look-ahead bias (using data not available at the time) and data
  snooping are common backtest errors. Point-in-time data prevents the first two.
- **Here.** The track record already keeps every call, misses included (no survivorship). The data is frozen with
  dates (point-in-time).
  - New auditor challenge: any input dated *after* the call's valuation date.
  - New track-record rule: report every call, never a selection.

### M8. Currencies: consistency, not forecasting (Reading 5, LOS e, f, g, m)
- **What the reading says.**
  - The parity conditions link interest rates, inflation and exchange rates. The international Fisher effect says
    nominal rate differences reflect expected inflation differences.
  - Forecasting spot rates with parity works poorly in the short run.
  - There are known warning signs of a currency crisis.
- **Here.**
  - **A check:** cash flows and discount rate must be in the same currency. A USD required return on rupee cash flows
    is flagged, with the Fisher conversion (the inflation differential) shown as evidence. This extends check C1.
  - **For emerging-market cases:** the crisis warning signs become a Bear-case prompt. They are listed with sources;
    the app gives no verdict.

### M9. Factor models as a second view of the required return (Reading 37, LOS a, c, d)
- **What the reading says.** Arbitrage pricing theory prices an asset from its sensitivities to several factors times
  each factor's premium. Fundamental factor models use size, value, leverage and growth.
- **Here (later, optional).**
  - A factor-model required return beside CAPM, using free published factor premiums: Fama-French for the US; IIM
    Ahmedabad's factor library for India, if confirmed.
  - Shown as evidence only, never averaged with CAPM.

### M10. Judging your own calls (Reading 35, LOS b, c, d)
- **What the reading says.** Skill is measured against risk taken: the information ratio. The fundamental law links
  it to the information coefficient (how well forecasts match outcomes) and breadth (the number of independent
  calls).
- **Here.** With enough recorded calls, the track record reports:
  - the hit rate;
  - the correlation between your forecast gaps and the realised returns (an information coefficient);
  - the number of calls (breadth).
  
  It states clearly that a few calls prove little.

### Out of scope
- ETF mechanics (Reading 36).
- VaR, position limits and capital allocation (Reading 38, LOS a-e, j-l). These are portfolio risk management,
  not company research.

## 4. Ethics: what the framework already does, and what the auditor can check

The Standards are the Code and Standards of Professional Conduct (Readings 40-42).

| Standard | Already in the framework | The auditor could check |
|---|---|---|
| V(A) Diligence and reasonable basis | Evidence beside each judgement; official check; flags | Any conclusion with a driver "beyond the evidence" and a one-word reason |
| V(B) Communication: separate fact from opinion | Every report item labelled Fact, Estimate, Assumption or Analyst judgement | Any claim with no label or source |
| V(C) Record retention | Case file, decision log, recorded calls with fingerprints | A report produced from an unsaved case |
| I(C) Misrepresentation | Nothing fabricated; missing stays missing; "not on file" says so | Data copied from an unofficial source without its label |
| I(B) Independence and objectivity | The app proposes from data only; you decide | (Your own matter; the app cannot check it) |
| III(B) Fair dealing, VI Conflicts | Out of scope (firm practice) | Prompt only: disclose holdings in the report |

## 5. Effect on the current work (A3b)

A3b (being built now) takes three things from the scan:
1. **Wording (M4, M5).** "What the price implies" shows the market's expectations. "Break-even values (reverse
   stress test)" shows where your conclusion fails.
2. **The market's premium (M1).** When the case has frozen beta data, the implied required return is turned into the
   **equity risk premium the price implies**, set against the one you use.
3. **Labels (M5).** The mechanical ±10% ranges are called sensitivity, and Bear/Bull hypothetical scenarios (A3c
   finishes this).

## 6. Decisions for you

| # | Decision | Recommendation |
|---|---|---|
| H1 | Adopt the objective: the whole Level II curriculum in one research case, each topic as evidence, check or challenge (section 1); topics that are none of these stay out | Approve |
| H2 | Macro order: M1 and M2 (evidence for r and the growth ceiling) into A3c; M3 (cycle context) and M4(b) (surprises only) into A8; M5 now in A3b; M6 in A3c; M7 and M10 into the auditor and track record; M8 as a check now-ish; M9 later | Approve |
| H3 | Data: FRED (free, dated) for US macro series; for India, only sources confirmed free and script-friendly, otherwise "not on file". Never a typed-in macro number without its source | Approve |
| H4 | Send Books 2-4 when ready; I scan each the same way and extend this map before building from it | Approve |
| H5 | Ethics mapping (section 4) becomes part of the auditor's checks (A9) | Approve |
