# 17. Execution protocols: record and review (15 December 2026)

> **Status: decided 15 December 2026** (section 4): all eight approved as amended; P2 in the simplified form of
> section 3a (approved the same day). Each protocol was checked against the code as it is,
> the real-data audit (doc 16), the plan (doc 15) and the rules of your original brief.

## 1. The protocols as you gave them

| # | Task | Execution mode | Latency strategy |
|---|---|---|---|
| P1 | Financial data fetching | Parallel | Fetch independent sources concurrently |
| P2 | Filings extraction | Parallel | Parse documents in background |
| P3 | Historical financials | Cached | Reuse validated datasets |
| P4 | Peer identification | Parallel + analyst review | Predefined peer universe |
| P5 | DCF calculation | Deterministic | Instant recalculation |
| P6 | Sensitivity analysis | Deterministic | Vectorized computation |
| P7 | AI research memo | Async | Run after evidence collection |
| P8 | QA checks | Automated | Execute immediately after model updates |

## 2. The main observation

The table is written around **speed**. For this framework, speed is rarely the limit:

- **Calculation is already fast**: one full recalculation (value, 5×5 sensitivity grid and tornado) takes
  **0.56 milliseconds**, measured on 15 December 2026.
- **The real limits are elsewhere**: the data sources' rate limits (GDELT allows one request every 5 seconds;
  Yahoo blocks heavy users and shared cloud servers), the free hosting (the app sleeps when idle and has no
  always-on background workers), and above all **correctness**: the audit needed two to four judgement calls per
  company on the data alone.

So the review keeps the useful idea in each protocol and adds the guard that analyst grade needs.

## 3. Review, protocol by protocol

| # | Protocol | Where the framework stands | Concern | Recommendation |
|---|---|---|---|---|
| P1 | Parallel data fetching | No live fetching in the app yet (A2). The audit fetched sequentially with pauses: about a minute for four companies | Parallel requests to the **same** source trigger its rate limits; Yahoo may block the website's shared server | **Adopt, amended**: parallel *across* sources, polite *within* each source (one request at a time, pauses, time-outs). Each source fails on its own, and partial results are shown as partial |
| P2 | Filings extraction in background | No filings source yet. US: SEC EDGAR gives structured data (no document parsing). India: no free official API; annual reports are PDFs | PDF parsing is error-prone. The audit found one-off items, minority interests and merger breaks that a parser would pass through silently. Free hosting has no persistent background jobs. EDGAR also needs a contact in each request (decision D4 of doc 15, still open) | **Adopt narrowly, later**: structured filings first (EDGAR); PDF extraction only as a draft that you confirm line by line; "background" means within your session only |
| P3 | Cached, validated historical financials | The audit froze its data into a snapshot, and the app's history table is saved in the case file | A **shared** cache on the public website would store and redistribute Yahoo data to other users (Yahoo's terms) and keep data beyond the session (your brief). "Validated" must mean something specific | **Adopt, amended**: (a) in-memory cache per session, with expiry (prices about 1 hour, statements until the next filing); (b) a "validated dataset" is the frozen snapshot inside **your saved case**, with the audit-style checks passed or resolved by you, and your resolutions recorded. No shared server-side store |
| P4 | Peers: parallel, analyst review, predefined universe | Comparables are bare numbers today (A4) | A predefined universe hides its own choices. Yahoo's sector labels are crude: ITC is filed under "Tobacco", but it is a conglomerate | **Adopt, amended**: a documented universe (source and date), candidates ranked by stated criteria (industry, size, growth, margins, debt), and **you approve each peer with a reason**. The app never finalises the list |
| P5 | Deterministic DCF, instant recalculation | **Already true**: the calculators are pure functions, tested (225 tests), and recalculate on every change | "Deterministic" also needs the same *data*: with live data, the same inputs today and tomorrow can differ | **Adopt (in place)** and define it fully: same inputs + same data snapshot + same app version → same value, recorded in the report stamp (A1). Add the independent Excel check (A6) |
| P6 | Deterministic, vectorised sensitivity | Deterministic already; 0.56 ms per full recalculation | Vectorising would mean a **second copy of every formula**, which could quietly disagree with the first, to save time nobody notices. The review's real complaint is that the ranges are **arbitrary** (±10%), not slow | **Adopt "deterministic"; do not vectorise now.** Revisit only if Monte Carlo or large scenario grids are added and measured to be slow. Fix the ranges instead (A3: evidence-based scenarios) |
| P7 | AI research memo, async after evidence | The app deliberately **never writes the thesis or conclusion**: they come from the analyst (report design, original brief) | An AI-written memo is exactly the reviewer's "generic narrative risk", and it would leave "analyst judgement: unproven" unanswered. It also needs an AI service key (never in code, and it costs money), and public stock-specific memos raise the SEBI question (doc 15) | **Do not adopt as author.** Two safe alternatives: **(a) AI as critic**: after you write the memo, it flags claims with no number, source or date, contradictions with your model, and missing risks (extends A5's checker); **(b) AI evidence summary**: facts only, each with its source, labelled AI-generated, never the thesis. Both run after evidence collection, as proposed |
| P8 | Automated QA after every model update | Calculator errors and warnings already run on every change; the 225 tests and 4 check scripts run on request | The audit's data checks (beta, currency, dividends, book value, one-offs, breaks) are not in the app yet. QA must never "fix" silently | **Adopt, amended**: in-app checks run after every data load and model change, built from the audit's findings and the A3 consistency rules. They **flag, never correct**; each flag needs your resolution or stays visible in the report. Tests also run on every push (A1) |

## 4. Your decisions

| # | Protocol | Recommendation | Your decision |
|---|---|---|---|
| P1 | Data fetching | Adopt, amended (parallel across sources, polite within) | **Approved** |
| P2 | Filings extraction | Adopt narrowly, later (EDGAR first; PDF drafts you confirm) | **Approved, simplified** (India and US equally): see 3a |
| P3 | Historical financials | Adopt, amended (session cache + validated snapshot in your case) | **Approved for now**; a different method later for public use (see 3b) |
| P4 | Peer identification | Adopt, amended (documented universe, you approve each peer) | **Approved** |
| P5 | DCF calculation | Adopt (already in place) + report stamp + Excel check | **Approved** |
| P6 | Sensitivity analysis | Deterministic yes; vectorised no (for now) | **Approved** |
| P7 | AI research memo | Not as author; AI as critic and/or evidence summary | **Approved: AI as critic** |
| P8 | QA checks | Adopt, amended (flag, never correct) | **Approved** |

## 3a. P2 simplified (approved): "company figures", the same three steps for India and the US

You found P2 confusing and asked for a simpler version that treats Indian and US stocks equally. The idea is
"draft, check, confirm", identical for both markets; only the official source differs.

| Step | What happens | India | US |
|---|---|---|---|
| 1. Draft | The app fetches 4-5 years of statements automatically | Yahoo Finance (unofficial) | Yahoo Finance (unofficial) |
| 2. Official check | The draft is compared with the company's official filed figures | Figures from the annual report or quarterly results, entered with a template (exchange XBRL filings to be tried in A2; if the exchange blocks scripts, as NPCI does, the template stays the route) | SEC EDGAR "company facts": official and structured, fetched automatically |
| 3. You confirm | Any difference above 1% is shown side by side; you choose, and your choice is recorded in the case | same | same |

- **No background PDF parsing.** That was the confusing and error-prone part.
- Every check from the audit (currency, beta, dividends, book value, one-off years, mergers) runs on both markets
  alike.
- **Open point (D4 of doc 15):** EDGAR asks each program for a contact address. Not your personal email: a project
  address you choose, decided when A2 starts.

## 3b. Caching for public use (your note, for later)

You plan to keep completed analyses stored for a particular piece of research once the framework is public. This is
recorded as a **future deployment decision**. When it comes, it needs: your explicit "save" (your brief allows
storage only on request), user accounts so people see only their own work, storing the *numbers used* rather than
Yahoo's raw feeds (Yahoo's terms), and the SEBI question (doc 15) if stored analyses of named stocks become public.

## 5. Where each lands in the plan (doc 15)
P1, P3 → A2 (live data). P2 → A2 (EDGAR) and later. P4 → A4. P5 → in place; A1 stamp, A6 Excel. P6 → A3 (ranges).
P7 → A5 (memo checker). P8 → A2 (data checks), A3 (consistency checks), A1 (tests on every push).
