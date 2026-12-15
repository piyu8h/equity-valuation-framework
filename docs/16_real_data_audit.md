# 16. Real-data audit: four real companies through the framework (15 December 2026)

> **What this is:** a test of the framework, not a valuation of the companies. ITC, Infosys, HDFC Bank and Microsoft
> were fetched from Yahoo Finance (yfinance), with bond yields from FRED and country risk premiums from Damodaran,
> and run through the app's **own** method engine, page 11 ratios and Module 7 calculators, unchanged. The inputs are
> mechanical, sourced choices made to expose weaknesses. They are not anyone's judgement, and **nothing here is
> investment advice**.
>
> **Reproducible:** `tools/real_data_fetch.py` froze every number, with its source and fetch time, into
> `audit/real_data_snapshot.json`; `tools/real_data_audit.py` reads only that file and writes the full numbers to
> `audit/real_data_audit_results.md`. Rerunning gives the same answer. (The snapshot holds Yahoo data, so it is kept
> out of the public repository.)

## 1. The verdict in one paragraph

The **structure holds**: the engine chose sensible methods for all four companies, the calculators worked, and the
page 11 ratios computed for the three non-banks. The framework **cannot yet be trusted with real data unattended**,
though. Each company needed two to four decisions that the app neither makes nor flags: which book value, which
dividend, which currency, whether a year is distorted. And the single-stage models could not explain any of the
four share prices with sensible long-run numbers. That points to multi-stage, market-implied valuation (A3) as the
key methodology gap.

## 2. What worked

| Area | Result |
|---|---|
| Data availability | Prices, shares, 4 years of all three statements and full dividend history for all four; share counts agree within 0.3% across three Yahoo figures |
| Method engine (Module 6) | ITC: DDM primary. Infosys and Microsoft: FCFE primary. HDFC Bank: DDM and residual income primary, FCFF and FCFE "use with caution". All four match the Reading 17 guidance |
| Page 11 ratios | 114-122 of 128 cells calculated for ITC, Infosys and Microsoft |
| Calculators | Every model ran; the existing warnings (growth above the cap, terminal value share) fired where expected |

## 3. What broke, by severity (10 high, 5 medium)

### Data you cannot take at face value (fix in A2)

| # | Finding | Evidence |
|---|---|---|
| 1 | **Yahoo's beta is unusable for 3 of 4** | ITC -0.10, Infosys 0.02, HDFC Bank 0.34 on Yahoo; computed from 5 years of weekly prices: 0.62, 0.83, 1.06 (standard errors 0.07-0.11). Microsoft matches (1.06 vs 1.08) |
| 2 | **Currency mismatch** | Infosys's statements are in US dollars and its price in rupees (USD/INR 92.1). The app has no conversion, so mixing them is wrong by a factor of 92 |
| 3 | **Three different dividends** | ITC: 8.00 (Yahoo trailing), 14.50 (paid in the last 12 months), 16.00 (Yahoo forward). Infosys trailing shows 0.53. A DDM value moves one-for-one with D0 |
| 4 | **Two book values that disagree** | HDFC Bank: balance-sheet equity ₹8,167bn vs Yahoo's per-share book value × shares ₹6,094bn (-25%). ROE is 8.9% on one, about 11.6% on the other. Only the annual report can settle it |
| 5 | Two "EBIT"s | Yahoo's EBIT is 9-11% above operating income (it adds non-operating income). The audit used operating income |
| 6 | 4 years, not 5 | Page 11 has five columns; one stays empty for every company |
| 7 | Mismatched dates | The equity risk premium is from January 2026, the bond yields from October (India) and December (US) 2026 |

### Accounting events the app cannot see (fix in A2/A3)

| # | Finding | Evidence |
|---|---|---|
| 8 | **One-off profits** | ITC FY2025: net income ₹347.5bn, but pre-tax income less tax is ₹200.4bn. About ₹147bn comes from outside continuing operations (the hotels demerger year). ROE jumps to 48% and payout falls to 51% for that year only |
| 9 | **Merger break** | HDFC Bank's total assets +71% in FY2024 (merger with HDFC Ltd). Revenue growth of 65% compares two different companies |
| 10 | **Unusual base year** | Microsoft's capex was 35% of revenue in FY2026 against 18% before. On that year the price implies 7.8% perpetual cash-flow growth; with capex at its earlier share, 6.0%. The base year alone decides the answer, and nothing lets you normalise it |

### Banks (new work needed)

| # | Finding |
|---|---|
| 11 | **Page 11 showed misleading numbers for a bank** (first step fixed 15 Dec 2026: industrial ratios now n/m when Module 4 says financial institution; bank ratios still to come): it calculated "days sales outstanding" and "operating cash flow / net income" for HDFC Bank, and treated deposits-funded borrowing as "debt". These ratios should be marked not meaningful for financial institutions, and the bank ratios are missing: net interest margin, cost to income, credit costs, capital adequacy |

### Methodology (fix in A3)

| # | Finding | Evidence |
|---|---|---|
| 12 | **Single-stage models cannot explain real prices** | The price-implied perpetual growth is 5.2-11.2% in every model and company: above the old flat 4% cap every time, and above the new currency limits (finding 13) in half the cases. With no growth, the prices imply a *permanent* ROE of 56% (ITC), 63% (Infosys), 67% (Microsoft) and 21% (HDFC Bank). Markets price a path: high returns now, fading slowly. The app has no multi-stage residual income model, no persistence factor (both in the CFA Level II residual-income reading) and no reverse valuation |
| 13 | **The growth cap ignored the currency** (fixed 15 Dec 2026) | The app warned above 4% long-run growth whatever the currency. In rupees the government bond yield is 7.4%, so it warned about almost every Indian valuation, which teaches users to ignore the warning. Now the limit is the currency's 10-year government bond yield (`config/calcs/growth_limits.yaml`, dated FRED values) |
| 14 | **"Sustainable growth" as a perpetual rate** | One year's ROE × retention gives 11.2% (Infosys) and 27.3% (Microsoft). Put into the Gordon model, that gives absurd values. A consistency check is needed (long-run growth no higher than the economy's, in the same currency) |
| 15 | **Buybacks** | Infosys returned 125% of net income in FY2026 (dividends 64% plus buybacks 61%); Microsoft 36% (20% plus 17%). A dividend-only model misses them. The engine already prefers FCFE for both, so this is about warnings and total-payout options |
| 16 | Comparables | Nothing to compare against without a peer set (A4); only the company's own P/E and P/B can be shown |

## 4. What this means for the plan

- **A2 (live data) grows.** It must include: its own beta (with standard error) instead of Yahoo's; currency
  conversion; D0 calculated from the dividend history with the source stated; a cross-check that flags when two
  sources disagree (book value, EBIT, payout); data dates on every input; and marking of one-off years and structural
  breaks, with "normalise this year" as an explicit, recorded choice by you.
- **A3 (scenarios) gets a clear first task:** multi-stage residual income with a persistence factor, and **reverse
  valuation** (what path of growth or ROE does today's price imply?) in every model. Plus a long-run growth limit
  set per currency.
- **New item: banks and insurers.** Bank ratios on page 11, and the industrial ratios marked not meaningful.
- **The use case.** Every company needed two to four judgement calls on data before any valuation judgement:
  which book value, which dividend, whether to normalise a year. That supports "automate the evidence, not the
  judgement". These calls are exactly what should be recorded, and later turned into rules you approve.

## 5. Two small fixes that need no new design (both made, 15 December 2026)

1. **Growth cap per currency**: tie the long-run growth warning to the currency's risk-free rate instead of a flat 4%.
2. **Banks on page 11**: mark margins, working-capital days, current ratio and net debt / EBITDA "not meaningful
   for a financial institution" instead of showing numbers.

## 6. Sources
Yahoo Finance via yfinance 1.8.0 (unofficial); FRED series INDIRLTLT01STM (India 10-year yield, OECD) and DGS10
(US 10-year Treasury); Aswath Damodaran, *Country Default Spreads and Risk Premiums* (updated 5 January 2026).
Full numbers: `audit/real_data_audit_results.md`.
