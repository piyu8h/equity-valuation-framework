# 18. A2 live company data: design (15 December 2026)

> **Status: approved 15 December 2026** (all seven decisions in section 10). **A2a built** (section 11); next: A2b. It follows plan A2 (doc 15), the
> lessons of the real-data audit (doc 16) and the eight approved execution protocols P1-P8 (doc 17).

## 1. In one paragraph

You type a ticker (ITC.NS, MSFT). The app fetches the company's price, shares, 4-5 years of statements, dividends
and price history, plus bond yields and risk premiums. It runs the audit's checks on them and shows the result as a
**draft**: every number dated and sourced, every problem flagged. For US companies the draft is compared with the
official SEC filing automatically; for Indian companies, with figures you enter from the annual report. You then
choose, number by number, what goes into your case. What you bring in is **frozen** into the case, so the
valuation reproduces later even when the live data changes. The app proposes inputs such as beta and the required
return **with their evidence**, but you decide. It automates the evidence, never the judgement.

## 2. What you will see

A new sidebar panel, **Real company (live data)**, next to *Practice cases*, opens a new page **Company data**. The
page has five steps, in order:

| Step | What happens | Protocol |
|---|---|---|
| 1. Fetch | Ticker in; company snapshot, statements, dividends, 5 years of weekly prices (company and its market index), bond yield and currency rate fetched. Each source shows *fetched*, *failed (reason)* or *not available* | P1 |
| 2. Checks | The audit's checks run on the draft (section 5). Each flag says what it found, why it matters and what you can do | P8 |
| 3. Official check | US: the draft is compared with SEC EDGAR filings. India: you enter figures from the annual report into a short template (or skip, and the case says *not checked against official figures*). Differences above 1% appear side by side | P2 |
| 4. Choose | Three groups, each with its own button: **Module 1 facts** (name, currency, price, shares), **page 11 history** (the statements), **Module 7 starting values** (dividend, cash flows, book value, debt, cash). Nothing enters the case without your click | — |
| 5. Proposals | Beta, risk-free rate, equity risk premium, required return and growth history are shown **with their evidence**, for you to accept, change or reject in Modules 3 and 7. They are never defaults | — |

## 3. Sources

| Data | Source | Status |
|---|---|---|
| Price, shares, statements, dividends, price history, currency rates | Yahoo Finance via yfinance 1.8.0 | **Unofficial**, labelled as such; checked in the audit (doc 16) |
| US official statements | SEC EDGAR "company facts" (free, official, structured) | Needs a contact address in each request (decision D3) |
| Indian official statements | Annual report or quarterly results, typed into a template by you | The exchanges' own data (NSE, BSE) will be tried **honestly** at the start of A2a: if a site refuses automated access, as NPCI does, the template stays the route. **No disguising, ever** |
| 10-year government bond yields | FRED (US Federal Reserve data), as already used for the growth limit | Free, no key |
| Equity risk premium, country risk | Damodaran's annual table (January 2026) | Updated once a year: stored in a dated settings file, like the growth limits, not fetched each time |

## 4. Proposals, with their evidence (from the audit)

| Input | Proposal | Why not Yahoo's own figure |
|---|---|---|
| Beta | Calculated by the app: 5 years of weekly returns against the home index (Nifty 50 for India, S&P 500 for the US), with standard error and R²; the Blume-adjusted value (0.67 × raw + 0.33) shown beside it; Yahoo's figure shown for comparison | Yahoo gave ITC -0.10, Infosys 0.02 and HDFC Bank 0.34; the computed values are 0.62, 0.83 and 1.06 |
| Required return (equity) | CAPM: risk-free (local 10-year yield, less the country default spread where the yield includes one) + beta × equity risk premium, every part dated | Yahoo gives none |
| Current dividend D0 | Sum of dividends paid in the last 12 months, from the dividend history, with the payments listed | Yahoo's "trailing" and "forward" figures gave ITC 8.00, 14.50 and 16.00 |
| Growth history | 3- and 5-year growth of revenue, earnings and dividends; ROE × retention per year, labelled *one year, not a long-run rate* | One year's sustainable growth gave 27% for Microsoft: useless as a perpetual rate |
| Operating profit | Operating income | Yahoo's "EBIT" adds non-operating income (9-11% higher) |
| Payout | Dividends **and** buybacks, shown separately | Infosys returned 125% of net income; dividends alone show 64% |

## 5. The checks (protocol P8: flag, never correct)

| # | Check | Rule (editable in a settings file) | What you can do |
|---|---|---|---|
| C1 | Currency | Statement currency differs from price currency (Infosys: US dollars against rupees) | Convert at the fetched rate (rate and date recorded), or keep separate |
| C2 | Beta | Yahoo's beta differs from the computed one by more than 2 standard errors, or is below 0.2 | Choose which, with a reason |
| C3 | Dividend | Yahoo's trailing dividend differs from the last 12 months' payments by more than 5% | Choose; the payments are listed |
| C4 | Book value | Balance-sheet equity and Yahoo's book value per share × shares differ by more than 5% (HDFC Bank: 25%) | Choose; the annual report decides |
| C5 | One-off year | Net income differs from pre-tax income less tax by more than 10% (ITC FY2025) | Mark the year as one-off: it is then excluded from averages and trends, and the choice is recorded |
| C6 | Structural break | Total assets or revenue change by more than 50% in a year (HDFC Bank merger) | Mark the break: trends start after it |
| C7 | Unusual base year | Capex, margin or working capital as a share of revenue more than 1.5× its 4-year median (Microsoft capex) | Normalise to the median, or keep, with a reason |
| C8 | Missing years | Fewer than 5 years (all four audit companies had 4) | The empty column stays empty and marked missing: never filled in |
| C9 | Dates | Inputs of very different dates (risk premium January, yields December) | Shown; you accept or replace |
| C10 | Bank or insurer | Yahoo's sector says financial | Proposes *financial institution* for Module 4, for you to confirm |

Each flag needs your answer or stays visible in the report.

## 6. Freezing and the report stamp (P3, P5)

- What you bring in is stored in the case as a **data snapshot**: each value, its source, the period it covers and
  the fetch time. *Save case* writes it into your file, as today. Nothing is stored anywhere else.
- Fetched data is held in memory during your session only (prices about 1 hour, statements until you close),
  never shared between users.
- The report gains a **stamp**: app version, data snapshot date and sources, and your check decisions. Same inputs
  + same snapshot + same app version → same value.
- New source tag: **External source (live)** with source and fetch time, beside the existing tags.

## 7. The one real risk: the website's server may be refused

Yahoo often refuses requests from shared cloud servers like the one Streamlit's free hosting uses. This cannot be
tested before the code exists. The plan:

1. The first build step ships a small hidden probe to the website and checks it.
2. If Yahoo refuses the website, the fallback is **fetch on your computer, use anywhere**: the app on your computer
   fetches and you save the case; the website loads the saved case file. The checks and snapshot work the same.
3. Never: proxies, disguised browsers or any other way around a refusal.

FRED and EDGAR are public government services and are expected to work from the website.

## 8. How it is built (no change of architecture)

- A new package `evf/data/` without Streamlit, like the calculators: one module per source, plus `checks.py`,
  `proposals.py` and `snapshot.py`. Settings in `config/data/` (sources, check limits, index per exchange, cache
  times, risk premiums).
- Sources are fetched side by side, one request at a time within each source, with time-outs (P1). A failed source
  never blocks the others.
- Tests run **offline** on recorded responses: EDGAR data (public, US government) and invented Yahoo-shaped data.
  Yahoo's real data stays out of the public repository, as the audit's does.
- Existing pages change only where they receive the imported values and show the new source tag.

## 9. Sub-stages, each ending with a report, a no-code test and your approval

| Stage | Delivers | Test without code |
|---|---|---|
| **A2a** Fetch and check | The Company data page, steps 1-2, read-only; the website probe; NSE/BSE tried honestly | Type ITC.NS and MSFT: see the draft and the flags the audit found |
| **A2b** Bring in and freeze | Steps 4-5, the snapshot, the stamp, the new source tag, Save case with the snapshot | Bring ITC into a case, save it, reload it tomorrow: the same values |
| **A2c** Official check | Step 3: EDGAR for US, the template for India, side-by-side differences | Microsoft against EDGAR; ITC with five figures typed from its annual report |

After A2: A7 (real companies valued end to end), as you chose.

## 10. Decisions for you

| # | Decision | Recommendation | Your decision |
|---|---|---|---|
| D1 | Where it lives: a sidebar panel opening a new **Company data** page (the events page of doc 14 moves to page 14) | Approve | **Approved** |
| D2 | Indian official figures: your template by default; NSE/BSE tried honestly, dropped if they refuse scripts | Approve | **Approved** |
| D3 | EDGAR contact address: a project address you create (for example a new email for the framework), never your personal one; until then, A2c's US check is off | Approve; you choose the address at A2c | **Approved** |
| D4 | Beta: the app's own 5-year weekly beta against the home index, with Blume-adjusted and Yahoo's beside it | Approve | **Approved** |
| D5 | If Yahoo refuses the website: fetch on your computer, load the saved case on the website | Approve | **Approved** |
| D6 | Check limits as in section 5, editable in settings | Approve | **Approved** |
| D7 | Build A2a → A2b → A2c, each approved before the next | Approve | **Approved** |

## 11. A2a as built (15-16 December 2026)

**What exists.** The sidebar panel *Real company (live data)* opens the page **Company data (live)**: ticker in;
sources with their status; company details; the ten checks; the statements as a draft for page 11; proposals for
beta, required return, D0, growth and payout, each with its evidence; and a *Connection test*. Read-only: a test
confirms the case is unchanged. Code in `evf/data/` (no Streamlit), settings in `config/data/live_data.yaml`,
page `evf/ui/page_company_data.py`, tests `tests/test_live_data.py` (28, offline, invented companies).

**Finding 1: honest identification costs Yahoo's summary figures.** yfinance, by default, presents itself to Yahoo as
a Chrome browser. The app replaces that with a plain session that names the app. Yahoo then answers prices,
statements, dividends, shares and the statement currency, but **refuses its company-summary endpoint (HTTP 401)**:
its own beta, book value per share, trailing dividend and sector. Following section 7 (never around a refusal), the
app works without them, and four checks now compare the app's own figures with other evidence:

| Check | Designed as | Built as |
|---|---|---|
| C2 Beta | Yahoo's beta against the computed one | 5-year against 2-year beta (more than 2 standard errors apart), a beta below 0.2, or R² below 0.05 |
| C3 Dividend | Yahoo's trailing dividend against the last 12 months' payments | Dividends declared in the fiscal year against the cash-flow statement's dividends per share |
| C4 Book value | Balance-sheet equity against Yahoo's book value per share × shares | Shareholders' equity against total equity including minority interests |
| C10 Bank or insurer | Yahoo's sector | The shape of the statements: no current assets, gross profit or operating income |

The real-data audit (doc 16) fetched its snapshot with yfinance's default, browser-like setting. That snapshot is a
one-off, kept off the public repository; the audit tool is not rerun as it is.

**Finding 2: NSE and BSE refuse honest scripts.** One plain request each, naming the app: NSE did not answer (time-out),
BSE answered *403 Forbidden*. As decided (D2), Indian official figures come from your template in A2c.

**Finding 3: nothing on disk.** yfinance normally keeps small technical caches (time zones, cookies) on disk; the app
switches them to memory-only, so the "nothing stored" rule (P3) holds.

**Real companies through the page** (15 December 2026, 10-18 seconds each):

| Company | Flags | Matches the audit |
|---|---|---|
| ITC | C5 one-off FY2025 (+147bn), C8 four years, C9 dates | Yes: finding 8 |
| Infosys | C1 USD statements (USD/INR 92.05), C3 dividend timing (-7%), C8, C9 | Yes: finding 2 |
| HDFC Bank | C3, C4 minority interests (+12%), C6 merger (+71% assets), C8, C9, C10 bank shape | Yes: findings 9 and 11 |
| Microsoft | C7 capex 34.9% of revenue against 18.1%, C8, C9 | Yes: finding 10 |

Computed betas match the audit: ITC 0.62, Infosys 0.83, HDFC Bank 1.06, Microsoft 1.08. C9 flags every company
because the risk-premium table is dated January 2026; refreshing that table is a settings change.

**Finding 4: the website's server is refused by Yahoo, as feared (section 7).** Tested on the live website on 16 December
2026 after publishing: Yahoo answered *Too Many Requests, rate limited* within one second, on the first request from
the freshly restarted server; FRED answered (10 seconds). So, as decided (D5): live Yahoo data works with the app on
your computer, and the website explains this instead of retrying. From A2b, a case saved on your computer carries its
frozen data to the website. No proxy or disguise will be used.

## 12. A2b as built (15 December 2026)

**What it does.** After a fetch, *Freeze into my case* stores the data exactly as fetched in the case (and in a saved
case file). From then on the page shows the frozen data and makes no new request; *Fetch fresh data* goes back to the
live view, and freezing again clears the decisions (anything already brought into modules stays).

| Step | What you do | What changes in the case |
|---|---|---|
| 2. Decisions | For each flag: pick a choice and give a reason (required) | Recorded with the time. C10 *confirm* also sets Module 2's asset type to financial institution. C2 and C3 are decided by the beta and D0 choices |
| 3. Proposals | Choose beta (5-year, 2-year, adjusted) and D0 (last 12 months, fiscal year, cash-flow statement), with a reason | Recorded; r = risk-free + your beta x premium |
| 4a. Module 1 | *Bring into Module 1* | Name, ticker, exchange, currency, country, listed, price, its source and date. Industry and valuation date stay yours |
| 4b. History | *Bring into the history table* | Page 11 / Module 7 history replaced (asks first if it had figures), tagged *External source (live)*, units millions |
| 4c. Module 7 | *Bring into Module 7* | Latest-year values into the selected methods only: shares, r, D0, net income, D&A, capex, working-capital change, net borrowing, EBIT (operating income), tax rate, debt, cash, FCFE0, FCFF0, book value per share, multiples' company metrics, net debt, liabilities. Never: g, g1, g2, n, ROE, WACC, synergies, costs |

**How each "then" promise is kept.**

| Check | Decision | Effect |
|---|---|---|
| C1 currency | convert / keep separate | Convert: history and Module 7 amounts at the fetched rate (rate and date in the note). Keep: Module 7 amounts are not brought in (said on the page) |
| C4 equity | shareholders' / total | Chooses the equity in book value per share and P/B |
| C5 one-off | mark / keep | Mark: that year's page 11 ratios become n/m with your reason, ratios needing it too (growth into the next year); trends use the other years. If the latest year is marked, Module 7 net income = pre-tax income less tax, tagged *Calculated* |
| C6 break | mark / keep | Mark: years before the break are left out of page 11's ratios and trends |
| C7 unusual year | normalise / keep | Normalise: Module 7 capex (or EBIT) at its median share of revenue, tagged *Calculated* with the median in the note |
| C8, C9 | leave / enter; accept / replace | Recorded for the report |

Page 11 leaves years out only while the history brought in from the snapshot is in the case; the figures themselves
are never changed. **The report** gets an appendix: fetch and freeze times, app version (and today's version if
different), each source's status, every check with its result, finding and your decision and reason, open flags
listed as such, the beta/r/D0 choices, and which groups were brought in. New source tag: *External source (live)*.

**Tests and checks.** 19 new tests (273 in all), offline with invented data; the scenario, use-case, confidence and
tone checks are unchanged. On the computer with real ITC data: freeze, three decisions, all three groups brought in;
page 11 shows FY2025 left out; the report appendix lists the decisions and the two open flags (C8, C9); Module 7 DDM
receives D0 14.50 and r 10.81% while g stays empty, so the model waits for your growth assumption.

**Found and fixed during the browser test.** Page 11 failed when the import stored the units as "millions of INR"
(its units box accepts only fixed values). The import now stores "millions", page 11 tolerates any older value, and a
new test opens pages 11, 7, 9 and 12 after a full import.
