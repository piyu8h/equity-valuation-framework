# 19. Stage A2c design: the official check (India and the US alike)

> Status: **approved** (16 December 2026: E1-E8 as recommended; A2c-1 being built). Builds on protocol P2 as you simplified it (doc 17,
> section 3a) and on decisions D2 and D3 of doc 18. Nothing here is built yet.

## 1. In one paragraph

Yahoo's figures are a *draft*: unofficial and sometimes wrong (the audit, doc 16, found wrong dividends, a missing
gross profit, mixed currencies). A2c compares that draft with the company's **official filed figures**. For a US
company the app fetches them from the SEC's EDGAR system; for an Indian company you type them from the annual report
into a short table, because the exchanges refuse scripts (doc 18, section 11). The app then shows every line and year
side by side. Where the two differ by more than 1% you choose which figure to use, and **your choice and its source**
are recorded in the case and the report. Nothing changes without a click, and nothing is corrected silently.

## 2. The same three steps for both markets (P2, approved)

| Step | India | US |
|---|---|---|
| 1. Draft | Yahoo (A2a, done) | Yahoo (A2a, done) |
| 2. Official figures | **You type them** from the annual report into a table on the page (or upload the same table as Excel) | **Fetched automatically** from SEC EDGAR "company facts" (the figures companies file in their 10-K, in machine-readable form) |
| 3. Compare and confirm | Side by side; above 1% you choose; recorded | same |

Only step 2 differs. The comparison, the choices, the report and the tests are shared.

## 3. India: the official-figures table

**Which figures (decision E2).** Ten lines, chosen because the valuation methods depend on them most and the audit found
errors in them:

| # | Line | Where in an Indian annual report |
|---|---|---|
| 1 | Revenue | Statement of profit and loss: *Revenue from operations* |
| 2 | Net income | *Profit for the year attributable to owners* |
| 3 | Pre-tax income | *Profit before tax* (after exceptional items) |
| 4 | Income tax expense | *Total tax expense* |
| 5 | Total assets | Balance sheet: *Total assets* |
| 6 | Book value of equity | *Equity attributable to owners* (without non-controlling interests) |
| 7 | Total debt | *Borrowings*, non-current plus current |
| 8 | Operating cash flow | Cash flow statement: *Net cash from operating activities* |
| 9 | Capital expenditure | *Purchase of property, plant and equipment* (and intangibles) |
| 10 | Dividends paid | *Dividends paid* (financing activities) |

The other eleven page-11 lines stay as Yahoo gave them, unless you edit them in the history table as now.

**Years (E3).** The latest year is required; earlier years are optional. An annual report shows two years (current and
previous), so one report gives two years.

**Units and basis (E6): the two traps in Indian reports.**
- **Units.** Indian reports are usually in **₹ crore** (1 crore = 10 million), sometimes in lakh or millions. You pick
  the unit from a list and the app converts to millions, showing both. A wrong unit would make every line differ by 10x,
  and the app says so in plain words ("all lines differ by about 10x: check the unit").
- **Consolidated or standalone.** Indian companies publish both, and Yahoo uses consolidated figures. You state which
  one you typed. If you type standalone figures, the comparison still runs, but the page explains that differences are
  expected and come from the subsidiaries.

**Source fields.** The document (for example "ITC Annual Report 2025-26"), the page numbers and, optionally, a link.
These go into each figure's note and the report.

## 4. US: SEC EDGAR "company facts"

- **What it is.** The SEC publishes every figure a US company files in its 10-K as structured data
  (`data.sec.gov/api/xbrl/companyfacts`), free, with no key. Microsoft's revenue, net income, assets and so on come
  with the period, the form (10-K), the filing date and the filing number.
- **Mapping.** Each history line maps to official accounting names (US GAAP tags) in order of preference, held in
  config like the Yahoo rows. For example, Revenue: *Revenues*, then *RevenueFromContractWithCustomerExcludingAssessedTax*.
  Only annual 10-K figures for the same fiscal year-ends as the draft are used.
- **More lines than India.** EDGAR is automatic, so every line that maps cleanly is checked (about 15 of the 21). The
  rest are shown as "no official equivalent" and left alone.
- **Restated figures (E7).** A later 10-K sometimes restates an earlier year. The app uses the latest filed figure for
  each year and shows which filing it came from.
- **The contact address (E1, approved as D3).** The SEC asks every program to name itself and give a contact email in
  each request, and limits programs to 10 requests a second (the app needs two per company). The address must be a
  **project address you create**, never your personal email.
  - **Where it is kept.** In a secrets file on your computer (`.streamlit/secrets.toml`, already kept out of the
    public repository) and in the website's *Secrets* setting on share.streamlit.io, which you paste in yourself. It is
    never written into the code or the repository.
  - **Until it is set,** the US check shows "off: no contact address set" and everything else works.
- **Website risk.** Whether EDGAR answers the website's shared server is tested at build time, as with Yahoo. If it
  refuses, the same route applies (D5): check on your computer, save, open on the website.

## 5. The comparison

| Result | Rule | What you see |
|---|---|---|
| **Matches** | Within 1% (P2 threshold), or both empty | Green tick; nothing to do |
| **Differs** | More than 1% apart | Both figures side by side, the gap in % and in money, and the official source (page or filing). **You choose**: official, or keep Yahoo with a reason |
| **Official only** | Yahoo had no figure | The official figure is offered to fill the gap |
| **Yahoo only** | No official figure entered or filed | Shown as "not checked"; it stays a draft figure |
| **Definition differs** | Lines whose meaning differs by source: total debt (leases included or not), cash (short-term investments included or not) | Shown with the reason, so you are not asked to call it an error |

Choosing **official** is the default suggestion but is never applied without your click. Keeping Yahoo where the
figures differ needs a reason, as with the A2b decisions. You can also **accept all official figures** in one click;
the click and its time are recorded for each line.

## 6. What a choice changes (E5)

- **The figures used everywhere.** Confirmed official figures replace the draft figures in the frozen data's view: the
  checks C1-C10 run again on the corrected figures. The history table (page 11 and Module 7) is updated if you brought
  it in, and the Module 7 starting values are recalculated. For each one you press the A2b button again, so you see what
  changes.
- **Source tags.** An official figure keeps the existing tag *External source*, with a note naming the document and
  page (India) or the filing number and date (US). Yahoo figures you kept stay *External source (live)*.
- **The report.** The live-data appendix gains a table: line, year, Yahoo, official, gap, your choice, reason, source.
  It also says what was **not** checked (lines without an official figure). A case where the latest year has no
  official check at all says so in the report's data limitations.
- **Saved case.** The official figures and your choices are saved with the frozen data, so the check reproduces.

## 7. What A2c does not do

- **No reading of PDFs.** You type the Indian figures; the app does not extract them from documents (doc 17, P2).
- **No quarterly figures.** Annual only, like the rest of the framework.
- **No scraping of NSE or BSE.** They refuse scripts, and the app does not get around a refusal.
- **No silent fixes.** The checks flag; you decide.

## 8. How it is built (no change of architecture)

- `config/data/official.yaml`: the ten Indian lines with their annual-report wording, the units list, the EDGAR tags per
  line, the "definition differs" lines and the 1% threshold.
- `evf/data/edgar.py`: ticker to SEC company number, then company facts. Honest name plus contact address, one request
  at a time, in-memory only. No Streamlit.
- `evf/data/official.py`: parse the Indian table (typed or Excel), convert units, compare, apply choices. No Streamlit.
- The Company data page gains **step 2b, Official check**, between the decisions and bringing figures in.
- An Excel template for the Indian table is downloadable from the page, like the existing templates.
- Tests: offline, with an invented EDGAR answer and invented Indian figures, including the crore and standalone traps.

## 9. Sub-stages (E8)

| Stage | Delivers | Needs from you | Test without code |
|---|---|---|---|
| **A2c-1** India | The table, units and basis, the comparison, choices, the report table. The shared engine | Nothing | ITC: type five figures from its 2025-26 annual report in ₹ crore; see matches, one deliberate typo flagged, choose, check the report |
| **A2c-2** US | EDGAR fetching and mapping on the same engine | The project contact address (E1) | Microsoft: the 10-K figures appear on their own; compare with Yahoo |

India first fits your priority and needs nothing from you. A2c-2 can start as soon as the address exists.

## 10. Decisions for you

| # | Decision | Recommendation | Your decision |
|---|---|---|---|
| E1 | The SEC contact address: create a project email (for example a new address used only for this framework) and give it to me when A2c-2 starts. Kept in secrets, never in the repository | Approve; create it whenever convenient | **Approved** |
| E2 | India: the ten lines of section 3 (the other eleven stay Yahoo's) | Approve | **Approved** |
| E3 | Latest year required, earlier years optional | Approve | **Approved** |
| E4 | 1% threshold (from P2), plus "definition differs" for debt and cash, so they are not treated as errors | Approve | **Approved** |
| E5 | Official figures used only after your click; keeping Yahoo against a differing official figure needs a reason; "accept all" allowed and recorded | Approve | **Approved** |
| E6 | Indian units (crore, lakh, millions, thousands) converted to millions; consolidated or standalone stated | Approve | **Approved** |
| E7 | EDGAR: latest filed figure for each year, with the filing shown | Approve | **Approved** |
| E8 | Build A2c-1 (India) first, then A2c-2 (US) when the address exists, each with its own report | Approve | **Approved** |

## 11. A2c-1 as built (16 December 2026)

**Where.** Company data page, after freezing: **Step 2, Official check** (the steps after it are renumbered: 3
decisions, 4 proposals, 5 bring figures in). It works for any company: for a US company you can type the 10-K figures
until EDGAR arrives in A2c-2.

**How it works.**
- You choose the unit (crore by default) and basis, name the document and pages, and type into a ten-line table, one
  column per fiscal year, latest first. Or download the Excel template, fill it and upload it. The latest year is
  required.
- The comparison table shows every line and year: Yahoo, official (both in millions), the gap and the result.
  *Differs* and *definition differs* (debt) and *official only* need a choice; keeping Yahoo needs a reason.
  *Use all official figures* fills every figure not yet decided; a figure where you kept Yahoo stays as decided.
- Chosen official figures are applied to a **copy** of the frozen data: the ten checks run again on them, and the step
  5 buttons bring the corrected figures into page 11 and Module 7. The frozen snapshot is never changed. A history line
  whose every figure is official is tagged *External source*; otherwise it stays *External source (live)* and its note
  lists the official years and the document.
- Warnings: a unit mistake ("Yahoo's figures are about 10 times yours: check the unit") and standalone figures
  (differences expected from subsidiaries).
- The report appendix lists the official check line by line: Yahoo, official, gap, result, and which figure was used
  and why ("OPEN" where a choice is missing). Without an official check it says the figures are Yahoo's unofficial
  draft.

**Tests.** 16 new tests (289 in all), offline with invented figures in crore, including the unit trap, standalone
basis, the Excel round trip, a one-off year corrected by the official figure (check C5 then passes), and saving the
case. Scenario, use-case, confidence and tone checks are unchanged.

**Browser test with ITC (on the computer).** The five figures typed were **Yahoo's own latest-year figures converted to
crore, not read from ITC's annual report**, with one deliberate typo in revenue (75,213.28 instead of 78,213.28 crore).
Result: four matches, revenue flagged at +4.0%. Keeping Yahoo without a reason was refused; with a reason it was
recorded, and the report showed the line with the reason.

**Found and fixed during the browser test.** *Use all official figures* would have overruled a figure where you had
kept Yahoo with a reason. It now fills only undecided figures (and a test checks this).

**Next: A2c-2 (US, SEC EDGAR)** when the project contact address exists (E1).
