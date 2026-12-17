# 24. Stage A4: comparable companies, done properly (design)

> **Status: K1-K11 approved 17 December 2026; A4a and A4b built (sections 12 and 13).**
> - **Plan:** docs/15 A4.
> - **Rules carried forward:**
>   - multiples need named, sourced peers (F8, docs/20);
>   - the app proposes only from data and you make every judgement (F2);
>   - no WACC proposal for banks (F3), and so no enterprise-value multiples for banks either;
>   - checks flag, never correct (P8);
>   - free, confirmed sources only, otherwise "not on file" (H3);
>   - "do not mechanically average valuation estimates" (original brief).
> - **Curriculum:** the market-based valuation reading (price and enterprise-value multiples) in Book 3 or 4, which
>   you have not sent yet. This design follows the Level II syllabus as I know it. When the book arrives I will check
>   it against the notes and list any difference for you.

## 1. What is wrong today

The multiples method (Module 6) takes a table of **bare numbers**. Each row is a name and a multiple, and the app
applies the median.

Nothing in it records:
- **who** the peers are, and **why** they were chosen;
- **where** each number came from, and **when**;
- whether the numbers are on the **same basis** (same year, same kind of earnings, equity measures against price and
  enterprise measures against enterprise value);
- **why** the company should trade at, above or below its peers.

A reader cannot check or challenge any of it. That is the gap this stage closes.

## 2. What A4 adds, in one picture

```
Peer table (named, with a reason each)
   │  every number fetched (dated, linked) or typed (with source and date)
   ▼
Multiples computed by the app from the parts (price, shares, earnings, book, sales, EBITDA, debt, cash)
   │  basis checks flag mismatches; stated rules exclude meaningless values
   ▼
Peer statistics: median, mean, harmonic mean, quartiles      ← you choose the benchmark, with a reason
   │
   ▼
Side-by-side fundamentals (company vs peer median)           ← evidence for a premium or discount
Justified multiple from the case's own r and g               ← cross-check (forecasted fundamentals)
Regression of the multiple on growth (8+ peers only)          ← evidence, never the answer
Peers against their own history                              ← are the peers themselves expensive?
   │
   ▼
Your premium or discount, with a reason                       → value per share (relative value)
   │
   ▼
Thesis audit rows T15-T18, report appendix, decision log, recorded-call fingerprint
```

## 3. The peer table

Each peer row holds:
- **Name and ticker.** Required.
- **Your reason.** At least 8 words (the same limit as the auditor's T7). It names how the peer is similar: industry,
  size, growth, margins, debt, country or accounting standard.
- **Where its numbers came from**, in one of two ways:
  - **Fetched** (works on your computer; Yahoo refuses the website's server, as found in A2a). The app fetches a short
    set for each peer:
    - prices and quote;
    - annual statements;
    - shares outstanding;
    - the exchange rate if the statements are in another currency.
    It does not fetch dividends, the index or the bond yield for peers. Requests go one at a time, with the usual
    pause. The data is frozen into the case with the fetch time, exactly like the company's own data.
  - **Typed** (works everywhere). You type the parts: price and its date, shares, net income or EPS, book value,
    sales, EBITDA, debt and cash, the financial year end, the accounting standard, and the source (an annual report
    or an exchange filing). The app computes the multiple from the parts.
- **Typed multiples alone (K4).** A multiple can still be typed without its parts, for example from a published
  table, but only with a source and date. It is labelled **"basis not checkable"**, and the auditor raises T16 for it.
- **At most 10 peers per case (K3),** which keeps the fetch light on Yahoo.
- **Peer selection is yours.** The app does **not** propose peers. There is no free, confirmed source of industry
  classifications on file. It shows each fetched peer's exchange, currency and size next to your reason, so the
  reason can be checked.

## 4. How each multiple is computed (from the parts, never taken ready-made)

| Multiple | Numerator | Denominator | Notes |
|---|---|---|---|
| P/E | market value of equity (price x shares) | net income to common shareholders | EPS-based when you type EPS |
| P/B | market value of equity | book value of common equity | the main multiple for banks |
| P/S | market value of equity | sales | for loss-makers and early-stage companies |
| EV/EBITDA | enterprise value = market value + debt - cash (+ preferred and minority interest if typed) | EBITDA = operating income + depreciation and amortisation | not for banks |
| EV/Sales | enterprise value | sales | not for banks |
| Dividend yield (D/P) | dividends per share | price | shown as evidence only |

**Rules, each printed in the report next to the peers it affected:**
1. **Earnings basis (K5).** Fetched numbers are the **last financial year**, because Yahoo's free statements are
   annual. Label: "trailing, last financial year (not last four quarters)". A **forward** multiple needs analysts'
   consensus forecasts. There is no free, confirmed source for those, so forward multiples are typed only, with a
   source. **The company and every peer must be on the same basis**, or the multiple is not computed.
2. **Same currency inside each multiple.** Price and statements in different currencies (for example a US listing
   of an Indian company) are converted at the fetched rate first. Multiples have no units, so peers in different
   countries can then be compared. The accounting-standard difference is flagged (rule 5).
3. **Meaningless values are excluded by rule, never by eye:**
   - P/E with zero or negative earnings shows "NM: earnings not positive". The curriculum's alternative is shown
     next to it: earnings yield (E/P), which can be ranked even when negative.
   - P/B with negative book value shows "NM".
   - EV/EBITDA with zero or negative EBITDA shows "NM".
4. **Outliers are flagged, not removed.** A peer more than 3 times the median, or less than a third of it, gets a
   flag. You keep it or exclude it, with a reason. That decision is logged.
5. **Flags (basis checks):**
   - financial year ends more than 6 months apart;
   - price older than 30 days (the auditor's limit);
   - a different accounting standard from the company (Ind AS, IFRS or US GAAP), which you type for typed peers;
   - an enterprise-value multiple chosen for a bank or insurer (F3);
   - fewer than 3 usable peers (K3);
   - the company's own metric not positive (unchanged from today).

## 5. Peer statistics and the benchmark (K6)

The app shows four statistics:
- **median** (today's default);
- **arithmetic mean**;
- **harmonic mean** (the curriculum notes it dampens the pull of very large multiples);
- **25th and 75th percentiles.**

**You choose the benchmark, with a reason.** The default is still the median, so existing cases give the same answer.
This is a statistic of the peer multiples, not an average of valuation estimates, so it does not break the brief's
rule against mechanically averaging methods.

## 6. Premium or discount: argued, not assumed

### 6a. Side-by-side fundamentals
A table compares the company with each peer and the peer median. Each value is computed the same way as on page 11
(Module 9) from the same statements:
- revenue growth (3-year compound);
- EPS growth;
- ROE;
- net margin and EBITDA margin;
- debt to equity;
- size (market value);
- beta, where fetched.

Each line shows whether the company is above or below the peer median. The app says which way each difference
**usually** pushes the multiple, from the curriculum's drivers:
- higher growth: higher multiple;
- higher risk: lower;
- higher ROE (for P/B): higher;
- higher margin (for P/S): higher.

It does not turn these into a number.

### 6b. Justified multiple from the case's own numbers (the "forecasted fundamentals" approach)
Next to the peer median, the app shows the multiple the case's own assumptions imply:
- **justified forward P/E** = payout ratio / (r - g);
- **justified P/B** = (ROE - g) / (r - g);
- **justified P/S** = net margin x payout x (1 + g) / (r - g).

These use the r, g, ROE and payout already chosen in Modules 6 and 7, and only those. If one is not chosen, the
line reads "not on file".

This links the relative method to the intrinsic ones. If the peers trade at 30x and your own numbers justify 18x,
either the peers are expensive or your inputs are conservative, and the report shows both.

### 6c. Regression (K7)
The app regresses the peer multiple on **one** driver (EPS growth for P/E, ROE for P/B, net margin for P/S), using
Book 1's multiple-regression reading. It shows:
- the slope;
- R²;
- the t-statistic;
- the company's fitted multiple.

It runs **only with 8 or more usable peers**, and always shows the warnings Book 1 gives:
- small samples;
- relationships that shift over time;
- correlated drivers when more than one is used (multicollinearity), which is why A4 uses one driver.

It is **evidence for your premium, never the value itself.**

### 6d. Are the peers themselves expensive? (K8)
A relative value is only as good as the peers' prices (R17 p6; AV11). For fetched peers, the app recomputes each
peer's multiple at **each of the last four financial year ends**, using that year's price and that year's average
shares. It then shows the **peer median then and now**.

If today's median is above all four past values, the auditor raises T18. This also covers docs/22's macro item: "a
multiple taken at a cycle peak with no adjustment".

### 6e. Your premium or discount
You enter a **percentage premium or discount to the benchmark** (0 is allowed) and a **reason**. The value per share
is the benchmark x (1 + premium) x the company's metric, converted from enterprise value to equity for EV multiples.
This replaces today's anonymous "scale" control for multiples. The sensitivity chart still moves it ±10% and ±20%.

## 7. Cyclical companies: normalised earnings (K9)

If the interview says earnings are cyclical (rule M-C2), a P/E on one year's earnings is misleading. The app shows
the curriculum's two normalised EPS figures from the company's own history (page 11):
- the **average EPS** over the years on file;
- the **average ROE x current book value per share.**

You choose which EPS to use, with a reason, the same way as any other judgement. Peers are flagged as "not
normalised" when cyclical.

## 8. The Thesis Auditor gains four rows (J2 said A4 would add rows)

| Rule | Title | Level | Raised when |
|---|---|---|---|
| T15 | Premium or discount without a reason | material | a premium or discount other than 0 has no reason, or the side-by-side table points the other way on every driver |
| T16 | Peers not on the same basis | material | any basis flag in section 4 rule 5, or any typed multiple without its parts |
| T17 | Too few or unnamed peers | material | fewer than 3 usable peers, or any peer without a name or reason (old cases included) |
| T18 | The peers may be expensive | minor | today's peer median is above all four past year-end medians |

The limits (3 peers, 6 months, 3x outlier, 8 peers for regression) go in the settings file and are printed in the
report, like J3.

## 9. Traceability

- **Case:** a new `comparables` part holds:
  - the peers (name, ticker, reason, source, frozen data or typed parts, exclusions with reasons);
  - the chosen multiple and benchmark;
  - the premium and its reason.
  Saved, loaded and reset like the rest.
- **Report:** a new appendix, "Comparable companies", containing:
  - the peer table with every number's source and date;
  - the rules and which peers they excluded;
  - the statistics;
  - the side-by-side table;
  - the justified multiple;
  - the regression, if run;
  - the history check;
  - your premium and its reason.
- **Decision log:** each peer added or removed, each exclusion, the benchmark choice and the premium, all dated.
- **Recorded call:** the comparables are inside the fingerprint, so changing a peer afterwards breaks it.
- **Old cases.** A saved case with today's bare-number table still loads. The rows become typed peers with "source
  not recorded", and the auditor raises T17 until you name and source them. Nothing is silently upgraded.

## 10. How it is built

| Stage | What | Proof |
|---|---|---|
| **A4a** | Peer table (fetched or typed), multiples from parts, the rules and basis flags, statistics, benchmark choice, premium with reason, the method using it, old-case conversion, report appendix, log, call fingerprint | Tests: hand-checked multiples for a typed peer set; each NM and basis rule; same answer as today for an old case with the median and no premium; a bank refused EV/EBITDA; fetch tested with the fake Yahoo, never the network |
| **A4b** | Side-by-side fundamentals, justified multiples, regression, peers' history, normalised EPS, auditor rows T15-T18 | Tests: the justified P/E against a textbook-style example worked by hand; the regression against a hand calculation; each auditor row raised and cleared |
| **A7 revisit** | Your worked cases use real peer sets: HDFC Bank on P/B against other private banks; Microsoft on EV/EBITDA. ITC is a cigarettes, FMCG, hotels and paper group, so rule M-C3 (no single peer group) applies, and sum-of-the-parts with a peer set per segment is the honest route | Done by you, with the guide |

## 11. Decisions for you

| # | Decision | Recommendation |
|---|---|---|
| K1 | A4 as described: named peers with a reason each; every multiple computed from dated, sourced parts; basis checks that flag; your benchmark and premium with reasons | Approve |
| K2 | The app never proposes peers (no free, confirmed industry source); it shows facts next to your reason | Approve |
| K3 | Limits: at least 3 usable peers (fewer: T17), at most 10 per case | Approve |
| K4 | A typed multiple without its parts is allowed with a source and date, labelled "basis not checkable" (T16) | Approve |
| K5 | Fetched basis is the last financial year (Yahoo's free statements are annual); forward multiples typed only, with a source; company and peers on the same basis or no value | Approve |
| K6 | Show median, mean, harmonic mean and quartiles; you choose the benchmark (default median) with a reason | Approve |
| K7 | Regression on one driver, only with 8+ peers, always as evidence, never as the value | Approve |
| K8 | Peers' own history: multiples at the last four year ends (fetched peers only); T18 when today is above all four | Approve |
| K9 | Normalised EPS (average EPS; average ROE x book) offered when earnings are cyclical, chosen by you with a reason | Approve |
| K10 | Auditor rows T15-T18 and the limits in section 8 | Approve, or strike rows |
| K11 | Build A4a, then A4b, each with its own report; then you redo the worked cases' multiples | Approve |

## 12. A4a as built (17 December 2026)

**Architecture.** One data path. The peers live in the case (`case.comparables`) and the rules live in
`evf/comparables/model.py`, which does not import Streamlit. `analysis.method_inputs` asks it for the multiples
method's rows, so the page, the report, the decision log, the sensitivity charts and a recorded call all use the same
peers.
- **`config/comparables/comparables.yaml`:** the limits: 3 to 10 peers, a 6-month year-end gap, 30-day price age,
  3x outlier and 8-word reasons. The report prints the file's fingerprint.
- **`evf/comparables/model.py`:**
  - the peer shape;
  - multiples computed from parts (P/E, P/B, P/S, EV/EBITDA, EV/Sales), with the NM rules (zero or negative
    denominator, with E/P shown for a loss);
  - the basis rule (a peer on another basis is not used);
  - no enterprise-value multiples for a bank (F3);
  - flags (reason, source, basis not stated, price date, year end, accounting standard, outlier, typed multiple
    without parts);
  - statistics (median, mean, harmonic mean, quartiles);
  - benchmark and premium;
  - `problems()` for the guide and the page;
  - `snapshot()` for recorded calls.
- **`evf/comparables/fetch.py`:**
  - a light Yahoo fetch per peer: prices and quote, statements, shares, statement currency, and the exchange rate
    only when needed;
  - one request at a time with the pause;
  - the latest year's parts derived once, in millions of the price currency, with the Yahoo row each came from;
  - statements in another currency with no rate stay missing.
- **`evf/calcs/models.py`:** the multiples model reads the context keys `_benchmark`, `_premium` and `_bank`. They are
  added only when they differ from the default, so old cases give exactly the value they gave before.
- **`evf/ui/page_comparables.py`:** the panel that replaces the bare table in Module 7:
  - the company's basis, accounting standard and year end;
  - fetch by tickers;
  - a peers table (name, ticker, reason, source, standard, basis, exclusion reason);
  - a figures table for typed peers;
  - the computed table with status and flags;
  - the statistics;
  - the benchmark and premium, each with a reason;
  - the open problems.
- **Old cases and the Excel template.** Bare-number rows are read as typed peers ("source not recorded") without
  changing them. The button "Keep them as typed peers" copies them into the case for completing. The template's
  Comparables sheet now adds typed peers.
- **Report:** a new appendix, "Comparable companies", after "what the price implies".
- **Decision log:** area "Comparable companies".
- **Recorded call:** `comparables` is added when A4 peers exist. A fetched peer's raw data is recorded by its hash.
- **Worked-case guide:** lists the open problems.

**Not in A4a (A4b, as designed):**
- side-by-side fundamentals;
- justified multiples;
- regression;
- the peers' own history;
- normalised EPS;
- auditor rows T15-T18.

Until then, the open problems show in Module 7, the report and the guide, but they do not keep the report in DRAFT.

**Testing.** As agreed on 17 December, A4a has no tests of its own; reviewers will check it later. The existing suite
still passes (402). Four tests changed only for the new appendix's numbering and the scenario note's wording. The four
check scripts are unchanged. A smoke run rendered Module 7 with typed and fetched peers (fake Yahoo) without errors.

## 13. A4b as built (17 December 2026)

**`evf/comparables/evidence.py`** (no Streamlit; evidence only, never a value):
- **Side by side** (6a):
  - drivers: compound revenue growth, latest EPS growth, ROE, net margin, EBITDA margin, debt to equity, and size
    (context only);
  - the company's figures come from page 11, after any years left out in Company data;
  - a fetched peer's frozen statements are laid out as a page 11 table and run through the same ratio functions;
  - a typed peer gives its latest-year ratios from its figures, plus optional typed sales and EPS growth;
  - each driver shows above, below or in line (within 10% of the median), and whether it usually pushes this
    multiple towards a premium or a discount.
  The curriculum's drivers by multiple:
  - growth up and debt down: every multiple up;
  - ROE: P/B;
  - net margin: P/S;
  - EBITDA margin: EV/Sales.
- **Justified multiple** (6b), from Module 7's own inputs only:
  - r from residual income, the DDM or FCFE;
  - g from the single-stage DDM or residual income, or else the long-term g, labelled;
  - ROE from residual income, or else page 11;
  - payout and net margin from page 11.
  The formulas:
  - P/E = payout x (1 + g) / (r - g), or payout / (r - g) on a forward basis;
  - P/B = (ROE - g) / (r - g);
  - P/S = net margin x payout x (1 + g) / (r - g).
  A missing input gives "not on file". Enterprise-value multiples have no simple form; the FCFF value is their
  intrinsic counterpart.
- **Regression** (6c): ordinary least squares of the multiple on one driver:
  - P/E on EPS growth;
  - P/B on ROE;
  - P/S on net margin;
  - EV/EBITDA on revenue growth;
  - EV/Sales on EBITDA margin.
  It runs only with 8 or more usable peers (`min_regression_peers`). It shows the slope, R², the slope's t-statistic
  and the company's fitted multiple, always with Book 1's cautions.
- **The peers' own history** (6d), for fetched peers:
  - the multiple at each of the last 4 year ends (`history_years`), from that year's statements, the adjusted
    weekly close on or before the year end, and that year's diluted or basic average shares (or the share count);
  - the median at each year end, set against today's median of the same peers;
  - labelled approximate (adjusted closes, and today's exchange rate for statements in another currency).
- **Normalised EPS** (7): shown when Module 2 says earnings are cyclical, for P/E:
  - the average EPS over the years on page 11;
  - average ROE x current book value per share.
  A button puts the chosen one into the company's EPS (provenance Calculated, with its note and date). The click is
  the analyst's choice.

**Thesis Auditor rows T15-T18** (`config/audit/rules.yaml`; `auditor._comparables`):
- **T15** (material): a premium or discount with no reason; or a reasoned one where at least two drivers point the
  other way and none supports it.
- **T16** (material): any basis flag on a peer that is not excluded (typed multiple without parts, basis not
  stated, price date, year end or accounting standard).
- **T17** (material): fewer usable peers than the minimum, or a peer with no reason (old bare-number peers
  included).
- **T18** (minor): today's median of the fetched peers is above every past year-end median.

As with T1-T14, material ones keep the report in DRAFT and block recording a call until answered (J4, J5). So the
practice cases, whose peers are old bare numbers, now carry T16 and T17 until the peers are completed.

**Module 7:** an expander, "Evidence for a premium or discount", sits between the statistics and your benchmark and
premium. **Report:** the comparables appendix prints the side-by-side table, the justified multiple with its inputs,
the regression or why it did not run, the peers' history and the normalised EPS.

**Testing.** As agreed, A4b has no tests of its own. The existing 402 tests pass unchanged. A smoke run rendered Module
7 with fetched peers, page 11 history and cyclical earnings without errors. On that case the justified P/E (8.68x)
matched a hand calculation from the sample history's payout.
