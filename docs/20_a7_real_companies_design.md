# 20. Stage A7 design: real companies, recorded calls and a track record

> Status: **approved** (16 December 2026: F1-F9 as recommended; A7a being built). Implements A7 of the analyst-grade plan (doc 15) in the
> order you chose (A2 → A7 → A3 …). Nothing here is built yet.

## 1. In one paragraph

A2 lets the app fetch, check and bring in a real company's figures. A7 uses that to value **real companies end to
end**: you make every judgement, and the app records each one with its reason. It adds three things the framework
lacks:

1. A **recorded call**: on the day you conclude, the app freezes your value, the price, your inputs and your claims,
   and fingerprints them so later edits show.
2. A **review screen**: after 3, 6 and 12 months it compares the call with what happened, misses included.
3. A **decision log**: every override and assumption in one dated list.

Judgement cannot be proven by code. It can only be shown through reasoning others can inspect and calls that are
checked later; that is what this stage provides.

## 2. What a real company still needs today (dry run, 16 December 2026)

Run on the four companies frozen for the audit, after the A2 imports and the usual decisions:

| Company | Methods tried | Filled by the app | Still yours |
|---|---|---|---|
| ITC | DDM two-stage, FCFE, FCFF | D0, r, net income, D&A, capex, working capital, net borrowing, EBIT, tax rate, debt, cash, shares | g1, n, g2; WACC for FCFF |
| Infosys | FCFF, DDM, P/E | the same | g1, n, g2, WACC; the peer multiples |
| HDFC Bank | DDM, residual income, P/B | D0, r, book value per share | g1, n, g2; expected ROE and g for residual income; peer P/B |
| Microsoft | FCFF, FCFE, EV/EBITDA | the same, plus EBITDA and net debt | g1, n, g2, WACC; the peer multiples |

**What this shows:**
- **Growth and duration are always yours.** That is right: they are judgements. A3 will add evidence-based Bear, Base
  and Bull ranges; until then page 11's history and the forecast check are the evidence.
- **WACC is the one gap the app can help with honestly.** Everything it needs is already frozen in the case, so A7
  proposes it (section 4).
- **Multiples need named peers.** That is A4. Until then a multiple is used only if you type the peers with their names
  (section 7).

## 3. The companies (decision F1)

| Company | Why it is a good worked case | Methods it exercises |
|---|---|---|
| **ITC** (India) | Steady dividend payer, a one-off year (hotels demerger, FY2025) and a conglomerate | DDM, FCFE, FCFF; checks C5 and C9 |
| **Microsoft** (US) | Large buybacks (a dividend model misses them), an unusual capex year | FCFF and FCFE; checks C7 and C9; payout including buybacks |
| **HDFC Bank** (optional third) | A bank: free cash flow is not meaningful; a merger break (2023) | DDM, residual income, P/B; checks C6 and C10 |

Infosys is left out: its Yahoo statements are in US dollars against a rupee price (check C1). That is a useful test
case, but a distraction in a first worked case.

## 4. The WACC proposal (decision F3)

The same pattern as beta and D0 in A2b: a proposal with its evidence; you choose, with a reason.

| Part | From the frozen data | Shown as evidence |
|---|---|---|
| Cost of equity | Your CAPM choice (A2b) | already in the case |
| Pre-tax cost of debt | Interest expense / average total debt (latest two years) | both figures and years; flagged if below the risk-free rate or above 20% |
| Tax rate | Effective rate: tax / pre-tax income | the same figure as Module 7 |
| Weights | Equity at **market value** (price × shares); debt at **book value**, labelled as a proxy because no market value is fetched | the two amounts, the date |

- You can accept it, change any part, or keep your own WACC.
- For a bank (C10 confirmed) the proposal is not offered: WACC and FCFF are not meaningful for a bank.

## 5. The recorded call (decision F4)

When your conclusion is written (Module 8), a new button, **Record this call**, freezes:

- **Context:** the date and time, the app version, the company, the data snapshot's fetch time and the official-check
  source.
- **The numbers:** the market price and its date; each method's value and role; your concluded value and approach.
- **The inputs:** every input with its source tag and note, and every decision with its reason (the decision log at
  that moment).
- **Up to three claims and three triggers,** written by you. Each claim is something checkable ("operating margin
  stays above 35% in FY2027"); each trigger is something that would change your view ("two quarters of cigarette
  volume decline"). A5 will give these more structure; for now they are short text fields.
- **A fingerprint:** a code computed from all of the above (SHA-256). If anything in the call is changed later, the
  fingerprint no longer matches and the review screen says so.

**Where it lives.** In the case, so *Save case* writes it to your file. Nothing is stored anywhere else (your original
brief). A case can hold several calls; recording again adds a new call and never replaces an old one.

**No buy or sell.** The call records value against price. It contains no recommendation wording, and the framework
never writes one (section 8).

## 6. The review screen (decision F5)

Open a saved case, and the new **Track record** view lists its calls with their review dates (3, 6 and 12 months).
For each review:

| Part | How |
|---|---|
| Price now | Fetched on your computer, or typed with its source and date on the website (D5) |
| Price return since the call, and dividends received | From fetched dividends, or typed |
| Value against price, then and now | The gap at the call and today. Did the price move towards your value? Shown plainly; one call proves nothing either way |
| Each claim | You mark it **held**, **failed** or **too early**, with the evidence (a figure and its source) |
| Each trigger | **Hit** or **not hit**, with the evidence; a hit asks whether the view changed |
| Fingerprint | "Unchanged since recording", or "edited after recording" |

- Reviews are **added, never edited**: the misses stay visible.
- A summary across calls (how many claims held or failed) appears once there are at least five reviewed calls.
  Before that it would mean nothing.

## 7. The decision log (decision F6)

One table, in the app and as a report appendix, built from what the case already records:

- unresolved assumptions;
- Module 6 overrides with their rationale;
- inputs tagged *Illustrative assumption*;
- live-data decisions and proposal choices;
- official-figure choices;
- adjustments;
- the interpretation.

Each row shows the item, the decision, the reason and the date. Decisions recorded from A2 onwards already carry a
date. Older ones (Module 6 overrides, adjustments) will get dates from now on; earlier entries show "date not
recorded" rather than a made-up date.

**Multiples in the worked cases (F8).** A multiple is used only if you type each peer's name and multiple, with the
source and date in the note. Otherwise the cases use the absolute methods. Proper comparables come with A4, and the
cases are revised then.

## 8. Publishing the worked cases (decision F7): the careful part

Doc 15 planned to publish the cases in the public repository. Two things argue for caution:

1. **Yahoo's data.** A saved case holds the frozen snapshot: five years of weekly prices and statements. Publishing
   it redistributes Yahoo's data, which this project already decided not to do (the `audit/` folder is kept out of the
   repository for that reason).
2. **India's research-analyst rules.** Publishing a value against the price for an Indian listed company may, in
   substance, look like research or a recommendation under SEBI's Research Analyst Regulations, which require
   registration. I am not a lawyer and cannot tell you where the line is. It is a question for SEBI's rules or a
   professional before anything stock-specific goes public. (As a CFA candidate, the CFA Institute's rules on
   referring to the programme also apply: "CFA Level II candidate", not "CFA".)

**Recommendation:**
- **Keep the worked cases and calls private by default,** in your saved case files.
- **Publish only each call's fingerprint and date** in the repository: a public, timestamped proof that the call
  existed unchanged, which reveals neither the company's figures nor your value.
- **Reveal a full case later, if you decide to,** after checking the rules. The fingerprint then proves it was not
  changed after the fact.
- The methodology, the code and the tests stay public as now.

## 9. How it is built (no change of architecture)

- `CaseState.calls: list`, with a default, so older case files still load (as with `live_data`).
- `evf/track/call.py`: record, fingerprint, verify, add a review. No Streamlit. `evf/track/log.py`: the decision log
  from the case.
- `evf/data/importer.py`: the WACC proposal next to beta and D0.
- UI:
  - Module 8 gains *Record this call* (claims and triggers).
  - A new sidebar entry, *Track record*, holds the review screen.
  - Module 9 gains the decision-log appendix and a calls appendix.
- Tests: offline. Record a call, change an input and see the fingerprint fail. Reviews add up and never edit. The log
  is built from a practice case. The WACC proposal is checked on invented figures and refused for a bank.

## 10. Sub-stages

| Stage | Delivers | Test without code |
|---|---|---|
| **A7a** | WACC proposal and decision log | ITC: choose the WACC with a reason; open the decision log and the report appendix |
| **A7b** | Recorded call and review screen | Record a call on a practice case, save, reload, review it with a typed price; edit an input and see "edited after recording" |
| **A7c** | The worked cases: **your** sessions, with a short guide per company listing each judgement to make and the evidence the app shows. I check consistency and explain; I never choose the values | ITC and Microsoft valued end to end, calls recorded, fingerprints published |

After A3, A4 and A5 the cases are revised; each revision is a new call, dated, so the improvement is visible.

## 11. Decisions for you

| # | Decision | Recommendation | Your decision |
|---|---|---|---|
| F1 | Companies: ITC and Microsoft; HDFC Bank as an optional third | Approve | **Approved** |
| F2 | You make every judgement (growth, duration, WACC choice, ROE, roles, conclusion); the app proposes only from data, and I never choose the values | Approve | **Approved** |
| F3 | WACC proposal from the frozen data, as in section 4, not offered for banks | Approve | **Approved** |
| F4 | Recorded call as in section 5: in the case file only, fingerprinted, never replaced | Approve | **Approved** |
| F5 | Reviews at 3, 6 and 12 months, added and never edited; claims marked held, failed or too early with evidence; summary only after five reviewed calls | Approve | **Approved** |
| F6 | Decision log in the app and the report; "date not recorded" for older entries, never an invented date | Approve | **Approved** |
| F7 | Cases private by default; only fingerprints and dates published; full cases revealed later only after you check SEBI's rules | Approve | **Approved** |
| F8 | Multiples in the worked cases only with named, sourced peers until A4 | Approve | **Approved** |
| F9 | Build A7a → A7b → A7c, each with its own report | Approve | **Approved** |

## 12. A7a as built (16 December 2026)

**WACC proposal** (Company data, step 4, after beta, required return and D0):
- The parts are shown with their evidence: cost of equity from your beta choice; pre-tax cost of debt = interest
  expense / average total debt of the latest two years; tax rate = tax / pre-tax income (the same as Module 7's);
  equity weight at market value (price x shares); debt weight at book value, labelled a proxy.
- Flags, shown and never corrected: cost of debt below the risk-free rate, above 20%, or debt that more than doubled or
  halved in the latest year (the average then misstates the cost).
- Not offered: for a bank or insurer (C10 confirmed), before C10 or C1 is decided, before a beta is chosen, or when
  the price, shares, debt, pre-tax income or interest is missing. The page says which.
- Your choice (use it, or set your own in Module 7) needs a reason. *Use* brings it into the FCFF model with the step 5
  starting values, tagged *Calculated*, with the formula in the note. Growth and expected ROE are still never filled.
- Real data, 16 December 2026: ITC 10.67% (debt 0.6% of value; flagged: debt rose from 2,848 to 23,994 million in
  FY2026); Microsoft 9.27% (from the audit snapshot); HDFC Bank refused as a bank; Infosys waits for the C1 decision.

**Decision log** (sidebar button *Decision log*, and the report's last appendix):
- One table: area, item, decision, when, reason. Sources: unresolved assumptions, Module 6 overrides, Module 7
  judgements (growth, years, required return, WACC, ROE) and illustrative assumptions, Company data decisions, open
  flags, proposals, imports, official-figure choices, adjustments, the conclusion.
- Dates are now kept for Module 6 overrides, Module 7 inputs, adjustments and the conclusion: the time is set when
  the decision changes and kept while it does not. Older entries and practice cases say "date not recorded".
- A judgement without a note says so: the reason belongs in Module 7's Note / source column.

**Tests.** 13 new (302 in all): the WACC parts on invented figures, the refusals, the flag above 20%, the log's
sources and dates, open flags, save and load, the report appendix, both pages. Practice-case reports now end with the
decision-log appendix, so the section-count checks count the 14 main sections and the appendices after them. The
four check scripts are unchanged (130/130, 174/174, 29/30 and 29/30 with no gross errors).

**Browser test (on the computer, real ITC).** Fetched and froze ITC; the WACC box waited for a beta; chose the
adjusted beta (0.75, r 10.71%); the WACC appeared at 10.67% with the debt flag; chose it with a reason; the step 5
starting values listed it. The decision log showed the two proposals with dates and the eight open interview
items. Practice case 1 showed 21 illustrative assumptions, all "date not recorded". Two fixes came from this test:
undecided Company data flags now appear as open entries, and the column widths keep the date visible.

**Next: A7b**, the recorded call and the review screen.

## 13. A7b as built (16 December 2026)

**Recording** (end of Module 8, *Record this call*):
- Possible once the case has a company name, a market price, a calculated value, a concluded value and its rationale;
  the panel says what is missing.
- Shows what will be recorded (value against price), takes up to three claims and three triggers, and asks you to
  confirm that a call is never changed. A refusal keeps what you typed.
- Frozen in `case.calls`: time, app version, practice flag, company, ticker, currency, price with date and source, the
  frozen-data stamp (when there is one), every method's value and role, the conclusion with its rationale, the
  report's draft reasons at that moment, every input of the selected methods with its source tag and note, the
  decision log, claims and triggers.
- Fingerprint: SHA-256 of all of that (sorted JSON). Empty cells are stored as empty, so a saved and reloaded case
  gives the same fingerprint. Recording again adds call 2; nothing is replaced.

**Track record** (sidebar button *Track record (n)*):
- Each call shows "unchanged since recording" or "edited after recording", the methods, claims, triggers, the full
  fingerprint (to publish, F7), and its review dates (3, 6, 12 months; a month-end call falls back to the last day of
  the month).
- *Add a review*: price (fetched with one button on your computer: the latest daily close and dividends with an
  ex-date after the call, Yahoo unofficial, refused if the currency differs; or typed with its date and source),
  dividends, each claim held, failed or too early (evidence needed unless too early), each trigger hit or not (if hit:
  evidence and whether your view changed), and a note. Each review has its own fingerprint, tied to the call's.
- A review point (3, 6, 12 months) can be recorded once; a review before its due date is marked *early*; interim
  reviews can be added at any time. Reviews are never edited.
- Shown per review: price return, total return with dividends, value against price at the call and now, and whether
  the price moved towards or away from your value.
- *Across calls*: counts from the latest review of each real, reviewed, unchanged call, shown only from five. Other
  saved case files can be added to the count; they are only read.

**Report**: an appendix lists each call (value, price, gap, fingerprint and whether it is unchanged), its claims and
triggers, and a table of reviews, or the due dates when there is none. It comes before the decision log, which now
also lists recorded calls and reviews.

**Tests.** 21 new (323 in all): what a call needs, the fingerprint across save and load, edits detected (value,
price, claim text, a review), later case changes not touching a call, adding never replacing, due dates, returns and
gaps, the review rules, early and interim reviews, the five-call summary without practice calls, reading other case
files, the report appendix and decision log, and the Module 8 and Track record pages (including a refused recording
keeping its text). The four check scripts are unchanged.

**Browser test (on the computer).** Practice case 1: wrote a conclusion rationale; recording without the confirmation
box was refused; the first attempt also wiped the typed claim and trigger, which was fixed and retested. Recorded
call 1 (value USD 46.22 against price USD 52.00, -11.1%); the Track record page showed it unchanged with its
fingerprint and the dates 2027-03-16, 06-16 and 12-16. A 3-month review with a claim marked held and no evidence was
refused; with evidence it was added, marked early, with price USD 48.00: price return -7.7%, value against price
-3.7% now, moved towards the value. The report's appendix showed the call and review. The price fetch was tried
separately for ITC (latest close INR 298.70).

**Next: A7c**, the worked cases (ITC and Microsoft), valued by you with a guide per company.

## 14. A7c as built (16 December 2026)

**Your answers (16 December 2026):**
- The worked cases are done **in the app, with a guide**. You make each judgement in your own session.
- **HDFC Bank is added** as the third case.
- ITC's official figures come from its investor site: the app reads the PDF and you check each line (A2c-3, docs/19
  section 12).

**Worked case guide** (sidebar button; `evf/track/guide.py`, `evf/ui/page_guide.py`, `config/guides.yaml`):
- **Company notes.** For ITC, Microsoft and HDFC Bank: why each is a useful case, the methods it exercises, and what
  to watch, with the judgement each point asks of you. ITC's notes include the hotels demerger gain of 15,583 crore,
  excise duty in revenue, leases in debt, the conglomerate question and payout consistency. Facts quoted are from the
  company's own filings. **No values are proposed.**
- **Start with...** One button per company opens Company data with the ticker typed in. You press *Fetch*; nothing is
  fetched for you.
- **Checklist.** Every step in order: Company data (freeze, official check, flags, proposals, bring figures in),
  Modules 1-8, the decision log's open entries, recording the call, saving the case, publishing only the fingerprint,
  and the reviews. Each step shows its status (done, open, to do, your step), with details such as "4 choices open"
  or "3 flags undecided". A button opens the next step.
- **Consistency.** Flags only:
  - Module 7's required return or WACC differs from your Company data choice. That can be right, and then the note
    should say why.
  - Growth is at or above the required return.
  - Multiples are selected (named, sourced peers, F8).
- The guide reads the case and never changes it (tested).

**Fingerprints.** After you record a call and save the case, send me the fingerprint and date (Track record page).
With your yes, I add them to a public list in the repository: the fingerprint and date only, never the case (F7).

**Tests.** 5 new: the three companies' notes, the checklist of an empty and a flagged case (the case is unchanged),
the consistency flags, and the page with its *Start* button (ticker typed in, not fetched).

**Browser test (on the computer, real ITC):**
- The guide's *Start with ITC* opened Company data with ITC.NS typed in. Fetched and frozen.
- Step 2: the link to ITC's consolidated statements was pasted, and the app read all ten lines.
- Saving with no ticks was refused and named all ten lines. With nine ticks it named only Revenue. With all ten,
  20 figures were saved.
- Result: 16 match, Revenue differs (-13.0%), Total debt differs by definition. The choices are left open for you.
- **Found and fixed:** the document, pages and link boxes stayed empty after reading the PDF; they now fill in.
- The guide then showed ITC's notes and the checklist as open: 4 choices, 3 flags, proposals not decided.

**What remains for A7c is your part:** value ITC, Microsoft and HDFC Bank in the app, record each call, save each case,
and send me the fingerprints. Microsoft's official check needs the SEC contact address (A2c-2).
