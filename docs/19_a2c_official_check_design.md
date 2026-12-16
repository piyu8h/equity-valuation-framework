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

## 12. A2c-2 and A2c-3 as built (16 December 2026)

### A2c-3: reading the annual report's PDF (approved 16 December 2026)

**The decision.** ITC (and HDFC Bank) publish their statements only as PDFs. You approved letting the app read the PDF
**as a draft you confirm line by line**. This amends doc 17's simplified P2 ("you type them; no PDF reading") for this one
use. A misread figure is still caught, because every figure is compared with Yahoo's.

**How it works** (Company data, step 2, *Read them from the report's PDF*):
- **Getting the PDF.** Upload the financial-statements part of the annual report, or paste its link from the company's
  site. The app downloads a linked file once, under its honest name, from public https addresses only. Upload is the
  fallback if a site refuses.
- **Finding the figures.** The app finds the statement pages (balance sheet, statement of profit and loss, statement
  of cash flows) and reads the ten lines. On each line it takes the trailing figures, skips note numbers, and reads
  dashes as nil. Where a line also prints subtotals, it takes the item's own figure. It also reads the two year ends
  from "as at" or "year ended" (never the signing date), the unit (crore, lakh, millions) and the basis.
- **Two lines are added up:** tax (current plus deferred, where there is no total) and debt (non-current plus current
  borrowings). Outflows are stored as positive amounts.
- **What it shows.** The table is filled in with the page of the file and the printed label for each line. A line it
  cannot find is left empty and named ("not found: type it"); nothing is invented. Discontinued operations are named
  in a warning.
- **Your confirmation.** **Save** is refused until every line that holds a figure is ticked *Checked*. Clearing a figure
  you do not want needs no tick. The report lists where each official figure was read.

**ITC, real file** (Consolidated Financial Statements 2026 from itcportal.com, downloaded with your permission and kept
in `audit/`, out of the repository):
- All ten lines were found, for both years (FY2026 and FY2025), in crore, consolidated.
- 16 of 20 figures match Yahoo exactly.
- **Revenue differs by 13%.** ITC's revenue from operations includes excise duty (11,045 crore in FY2026, shown as an
  expense line); Yahoo's figure is lower.
- **Total debt differs by definition.** Yahoo also counts lease liabilities: 2,186 + 213 crore of leases = Yahoo's
  2,399 crore.
- Both differences are left for you to decide in the case.

### A2c-2: SEC EDGAR (US companies)

- **The contact address (E1).** Read from the secrets file as `sec_contact_email`, or from the environment variable
  `EVF_SEC_CONTACT`; never from the code. Until it is set, step 2 says "the SEC check is off: no contact address is
  set" and offers typing.
- **To set it.**
  - On your computer: create `.streamlit/secrets.toml` (already kept out of GitHub) with the line
    `sec_contact_email = "your-project-address@example.com"`.
  - On the website: share.streamlit.io, the app's *Settings*, *Secrets*: paste the same line.
- **Fetching.** *Fetch the 10-K figures from SEC EDGAR* makes two requests, one at a time: the SEC's ticker list, then
  the company's facts. Requests carry the app's name and the contact address, as the SEC asks.
- **Twenty page-11 lines** map to US GAAP tags in order of preference (`config/data/official.yaml`, `edgar:`). Debt is
  the sum of long-term debt (non-current and current), commercial paper and short-term borrowings.
- **Which figures are used.** Only annual 10-K figures for the frozen data's fiscal year ends; for income and cash
  flow lines, only full-year periods (330 to 380 days). The latest filing wins (E7), and each figure shows its tag,
  form, filing date and accession number. Lines with no tag found are named "no official equivalent".
- **The comparison** is the same as for India (1%, your choice, a reason to keep Yahoo).
- **Not yet tested against the real SEC:** that needs the contact address. It will be tested with Microsoft once you
  send it.

**Tests.** 14 new, in `tests/test_pdf_and_edgar.py`:
- **Reader:** an invented statements PDF and the line-splitting rules. A missing line is never invented, and a file
  with no statements is refused plainly.
- **Ticking and the report:** the tick rule, clearing a figure, and the report table.
- **Links:** https and public addresses only.
- **ITC's real file:** this test runs only where `audit/` exists.
- **EDGAR, with an invented SEC answer:** a restatement, a quarter and a 3-month figure ignored, the contact in every
  request, an unknown ticker refused, and the page with and without a contact.
