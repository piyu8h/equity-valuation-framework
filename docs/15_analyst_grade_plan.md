# 15. Towards analyst grade: diagnosis and plan (stage A)

> **Status: draft for approval (15 December 2026).** Responds to the review you shared:
> methodology "moderate credibility", presentation "strong ambition", analyst-grade validation "unproven".
> Each weakness below was checked against the code, not taken on trust. This plan **absorbs the stage E design
> (doc 14)**: live data and the event-impact model become stages A2 and A8. Nothing is built yet.

## 1. The review, checked against the code

| Review says | What the code actually does | Fair? |
|---|---|---|
| **Bear/Base/Bull potentially arbitrary** | There are **no scenarios at all**. The ranges on the football-field chart are mechanical: the sensitivity grid moves rates by ±0.5 and ±1 point and tables by ±10% and ±20% (`registry._axis_values`); the tornado moves every input by ±10%. None of these is tied to the company's history, its peers or the economy | Yes, and understated |
| **Excel automation: useful engineering** | The workbook is a **record of values** (pandas writes numbers): no formulas, so it cannot be audited or changed the way an analyst's model can | Yes |
| **Comparable companies: placeholder** | The multiples method takes a list of **bare numbers**, with no peer names, no reason for choosing them, no check that the multiples are on the same basis, and no adjustment for growth, risk or margins. It applies the median | Yes |
| **Investment memo: generic narrative risk** | The app never writes the thesis (good), but it gives the analyst a **blank box**: nothing asks for falsifiable claims, the price's implied expectations, catalysts, or what would change the view | Partly: the risk is real, the cause is the missing structure |
| **Live financial data: not established** | **None.** Everything is typed, uploaded or fictional. Stage E (doc 14) is designed, not built | Yes |
| **Reproducibility: claimed, not verified** | 203 tests and 4 check scripts exist, but they **only run on this computer**. An outside reader cannot see them run, and a report does not record which version of the app, settings or data produced it | Yes: true from the outside |
| **Analyst judgement: unproven** | Every practice case is **fictional**. No real company has been valued end to end, and no call has been recorded and checked later | Yes |
| Methodology: moderate credibility | Formulas are hand-checked (doc 02, 130 scenario checks), but against our own calculations only, with no second, independent implementation | Fair |

## 2. The plan: what changes, and how we will know it worked

Each stage ends with **evidence an outsider can check**, not a claim.

### A1. Reproducibility you can see (first, because everything else relies on it)
- **GitHub Actions**: every push runs all tests and checks on GitHub's own servers, with a pass/fail badge on the
  project's front page. Anyone can open the run log.
- **Report stamp**: each report and workbook records the app version (commit), a fingerprint of the settings files,
  the case file's fingerprint, and the date and source of every fetched number.
- **Golden files**: the report numbers for each practice case are stored; any change to a value fails the tests
  until it is explained.
- **Proof:** the public badge, and a test that loads a saved case and gets identical numbers.

### A2. Live data layer (stage E1 from doc 14, extended for valuation)
- Market data: Yahoo (unofficial, labelled), US rates from FRED, FPI flows from NSDL, AMFI fund prices.
- **Company filings**: SEC EDGAR's official free API for US companies. For Indian companies there is no free
  official API: you upload figures from the annual report (with a template), or use Yahoo, labelled unofficial.
- **Cross-checks**: where two sources give the same figure (for example Yahoo and EDGAR revenue), differences above 1%
  are flagged, not resolved silently.
- Fetched numbers are **frozen into the case** when used, so a saved case reproduces even after the data changes.
- **Proof:** every fetched number in the report shows source, date and fetch time; tests run offline on recorded data.

### A3. Evidence-based Bear / Base / Bull scenarios, plus market-implied expectations
- A scenario is a **coherent set of drivers** (growth path, margin, reinvestment, required return, long-term
  growth), not one input nudged by 10%.
- Each driver's Bear and Bull values start from **evidence**: the company's own history (for example its 10th and
  90th percentile years on page 11), the peer range (A4), and the macro shock from the event model (for example,
  rates up 1 point). Any departure needs a written reason.
- **Consistency checks**: growth must be funded (growth = ROE × retention, or reinvestment × return on capital),
  long-term growth no higher than the economy's, margins not above the company's or peers' best without a reason.
- **Reverse valuation**: what growth is the current price assuming? This is the analyst's real starting point:
  "the market expects 14% a year; I think 9%, because…".
- Probabilities are optional, set and justified by you, and the base case is always shown on its own (D3).
- **Proof:** no scenario number without a source or reason; the consistency checks pass on all cases.

### A4. Comparable companies, done properly
- Peer table with **names and tickers**, fetched data (price, market value, earnings, book value, EBITDA,
  enterprise value) with dates, and a **written reason for each peer** (industry, size, growth, margins, debt).
- **Basis checks**: same period (trailing or forward) for all peers; enterprise-value multiples only with
  enterprise-value measures; negative or meaningless multiples excluded with a stated rule.
- **Side-by-side fundamentals**, so a premium or discount to the median is argued ("higher growth and margins
  justify +15%"), and an optional regression of the multiple on growth or margins when there are enough peers.
- **Proof:** a real peer set in a worked case (A7), every number dated and sourced.

### A5. A structured investment memo (one page, written by you)
The app supplies the structure and checks it; it never writes the words.
1. **Thesis as 3 falsifiable claims**, each tied to a driver and a number ("margin recovers to 17% by 2028").
2. **Where you differ from the market**: your value against the market-implied expectations from A3.
3. **Catalysts with dates.**
4. **Risks tied to the Bear case numbers.**
5. **What would change your mind**: measurable triggers ("if two quarters of order intake fall more than 10%").
- A checker flags **generic sentences**: a claim with no number, source or date is highlighted for you to fix.
- **Proof:** the memo is checkable line by line against the model.

### A6. A live Excel model, and a second, independent implementation
- The workbook gains **formula sheets**: inputs in labelled cells, the DDM/FCFF/FCFE/residual-income calculations,
  scenarios and sensitivity tables as Excel formulas, so the model can be audited and changed in Excel.
- Because Excel computes the value its own way, it is an **independent check on the app's Python**: a test opens
  the workbook in Excel on this computer, recalculates, and requires the same values to the cent for every case.
- **Proof:** the recalculation test, run on all practice cases (and later on the real cases).

### A7. Real companies, and a track record
- **Two or three real listed companies** valued end to end (for example one Indian and one US), every number
  sourced from filings or dated market data, with the memo, scenarios and comps. Published in the repository as
  worked cases anyone can reopen.
- A **decision log**: every override and assumption with its reason and date (largely there already; made visible).
- **Pre-recorded calls**: on the day of the memo the app records the value, price, claims and triggers. A review
  screen later compares them with what happened (after 3, 6 and 12 months), including the misses.
- **Proof:** the published cases now; the track record over time. Judgement cannot be proven by code, only by
  reasoning others can inspect and calls that are checked later. That is what this stage provides.

### A8. The event-impact model (stages E2-E4 from doc 14)
Fed or RBI surprise → rates → dollar and rupee → FPI flows → Nifty and sectors → your stock → retail investing
(NPCI, AMFI), with verdicts per link, confounding news, history and the effect on your valuation. It now also feeds
the Bear case of A3.

## 3. Order and size

| Stage | Depends on | Rough size |
|---|---|---|
| A1 Reproducibility | none | Small |
| A2 Live data | A1 | Medium |
| A3 Scenarios and implied expectations | A2 (history and peer data help, but it works on typed data too) | Large |
| A4 Comparables | A2 | Medium |
| A5 Memo | A3, A4 | Medium |
| A6 Live Excel model | A3 | Medium |
| A7 Real companies and track record | A2-A6 | Medium, plus your choice of companies |
| A8 Event-impact model | A2 | Large |

Each stage ends with a report to you, a test you can do without code, and your approval, as before.

## 3a. Revised order (your direction, 15 December 2026)

You chose **A2 first (live data through yfinance), then A7 (real companies)**. The order becomes
**A2 → A7 → A3 → A4 → A5 → A6 → A8**, with the essential part of A1 (freezing fetched data into the case and stamping
the report) built inside A2, because a recorded call on a real company must be reproducible. The public test runs
(the rest of A1) follow after A7.

**yfinance checked on 15 December 2026** (version 1.8.0, installed): ITC (India) and Microsoft (US) both return
price, shares, market value, 4-5 years of income statement, balance sheet and cash flow, and full dividend history.
Yahoo's own figures need checking: it gives ITC a beta of -0.10, which is not credible for a large company. So the
app **calculates beta itself** from price history against the Nifty 50 or S&P 500 and shows the standard error,
rather than copying Yahoo's.

**What A2 then gives a real case:**
- Look up a ticker; the app fetches the company snapshot and 4-5 years of statements and shows them, dated and
  tagged *External source (Yahoo Finance via yfinance, unofficial, fetched at…)*.
- You choose what to bring in: Module 1 facts (name, currency, price, shares), the page 11 history table, and the
  Module 7 starting values (latest dividend, FCFF, book value, debt). Nothing enters the case without your click.
- Proposed inputs with their evidence, for you to confirm or change: beta from price history, the risk-free rate
  (10-year government bond yield, with source), growth from the company's own history. They are proposals, never
  defaults.
- Sanity flags: odd Yahoo figures (negative beta, payout above 100%, missing years, currency mismatches) are shown,
  never silently corrected.
- The fetched numbers are frozen into the case, so a saved case reproduces even after the data changes.

**What A7 then adds:** two or three real companies valued end to end with today's methods, each published as a
worked case, and the recorded call (value, price, date, claims, triggers) with a review screen for 3, 6 and 12 months
later. The real cases will be **revised as A3-A5 arrive** (evidence-based scenarios, proper comparables, the
structured memo), and each revision is dated, so the improvement is visible rather than hidden.

## 4. How the brief's rules apply
Nothing here changes them: no fabricated data (missing stays missing), no critical assumption without your
confirmation or a label, no mechanical averaging (scenario weights are yours and shown separately), no hardcoded
keys, no stored case data without Save Case, no misconduct inferred from news.

## 5. Decisions for you

| # | Decision | Recommendation |
|---|---|---|
| D1 | Adopt this plan (A1-A8); it replaces doc 14's separate stage E, whose design is kept inside A2 and A8 | Approve |
| D2 | Order: A1 first (small, makes everything after it verifiable), then A2, A3, A4, A5, A6, A7, A8 | Approve |
| D3 | Scenario probabilities optional, set and justified by you; base case always shown on its own | Approve |
| D4 | For US companies, SEC EDGAR asks every program to identify itself with a contact. Use a generic project name and the project's GitHub page, not your email | Approve |
| D5 | Indian company figures by uploading from the annual report (template provided) or Yahoo labelled unofficial; no paid data | Approve |
| D6 | The GitHub repository shows the test runs publicly (it is already public for Streamlit) | Approve |
| D7 | Which real companies for A7: decided later, at stage A7 | Later |
| D8 | The decisions D1-D9 of doc 14 stand inside A2 and A8 (daily free data, NPCI by upload, no combined score, news as headlines only, Zerodha later and only on your computer) | Approve |
