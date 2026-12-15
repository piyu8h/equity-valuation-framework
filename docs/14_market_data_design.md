# 14. Event-impact model with live data: design (stage E)

> **Status: draft for approval, version 2 (15 December 2026).** Replaces version 1 (a general "retail-investment
> overview"). At your request the centre is now a **critical-thinking model for market events**, for example "what
> did a Fed rate surprise do to Indian markets, investments and prices?". Online data, news and the NPCI/AMFI retail
> figures exist to serve that model. Nothing is built yet; decisions D1-D9 are in section 8.

## 1. In one paragraph

You pick an event (a Fed decision, an RBI decision, a US inflation release, an oil shock, or your own). The app
measures how unusual it was, then walks a **chain of cause and effect** from that event to Indian markets: US rates,
the dollar and the rupee, foreign money in and out of India, the Nifty and its sectors, the stock in your case, and,
more slowly, retail investing and payments. At each link it shows what the data did, whether that was a real move or
ordinary noise, what else happened at the same time, and what happened after similar events in the past. Finally it
shows what the rate change would do to **your own valuation** from Module 7. You record your judgement at each link.
It never predicts, and it never claims to prove cause.

## 2. The model, step by step

### Step 1. The event and the surprise
- **Event:** type, date, and (for central banks) the decision.
- **Surprise = what happened minus what was expected.** Markets move on surprises, not on decisions they already
  expected. You enter the expectation (for example "consensus: hold at 4.00%") and its source. Next to it the app shows a
  **market measure of surprise**: how far the US 2-year Treasury yield moved on the day, compared with its normal
  daily move. The app never invents the expectation itself.

### Step 2. The chain of cause and effect (the critical-thinking part)
A map of links, each with the direction theory predicts, the data that tests it, and the window it needs. Example for a
**hawkish Fed surprise** (rates higher than expected), kept in `config/events/channels.yaml` so you can edit it:

| # | Link | Theory predicts | Tested with | Window |
|---|---|---|---|---|
| 1 | Fed surprise → US yields | 2-year yield up | US 2-year and 10-year yields (FRED) | Same day |
| 2 | US yields → dollar | Dollar index up | Dollar index (Yahoo) | 1-5 days |
| 3 | Dollar → rupee | Rupee weaker (USD/INR up) | USD/INR (Yahoo) | 1-5 days |
| 4 | Rate gap → foreign money | FPIs sell Indian equity and debt | Daily net FPI flows (NSDL) | 1-20 days |
| 5 | Foreign selling → Indian shares | Nifty down | Nifty 50, Sensex (Yahoo) | 1-5 days |
| 6 | Sectors differ | Banks and rate-sensitive stocks fall more; IT exporters partly cushioned by the weaker rupee | Bank Nifty, Nifty IT (Yahoo) | 1-5 days |
| 7 | Your stock | Depends on its sector, its debt and how much of its revenue is earned in dollars | The stock in your case (Yahoo), against the Nifty | 1-5 days |
| 8 | Global spillover | Other markets fall too | S&P 500 and other indices (Yahoo) | Same day |
| 9 | Retail investors (slow) | SIP inflows steady; lump-sum flows and new demat accounts may slow; payments barely affected | AMFI and NSDL/CDSL monthly, NPCI UPI (files you upload) | Next 1-2 months |
| 10 | Your valuation | Higher risk-free rate raises the required return, so value falls | Module 7 calculator re-run (as P7 on page 12) | Not a market test |

A dovish surprise uses the same links with the signs reversed.

### Step 3. Measure: real move or noise?
For each series the app compares the change over the window with that series' **normal move over the previous 120
trading days**. A move counts as **unusual** when it is beyond 2 normal moves (the threshold is set in the config).
For your stock it also shows the move **beyond what the Nifty explains** (abnormal return, using a market model fitted
before the event), so a market-wide fall is not mistaken for news about the company.

### Step 4. Verdict on each link
One of: *consistent with the theory*, *opposite to the theory*, *too small to tell* (inside normal noise), or
*not measurable yet* (for example, the monthly figure is not out). The app sets the verdict by the fixed rule; you add
your reading and a note, as on page 12.

### Step 5. What else happened? (confounders)
News headlines in the same window (GDELT), grouped by theme: RBI, oil, Indian elections or budget, the company's own
news. They are shown as dated headlines with links, flagged "other events in this window: judge before crediting the
Fed". The app never decides which event caused the move.

### Step 6. Compare with history
The Fed's target-rate history (FRED) gives every past decision date. For each one the app computes the same chain
of moves, so you can see, for example, "after the last 12 surprises in this direction the Nifty moved between -2.1%
and +0.8% over 5 days". It always shows how many events there were, and with fewer than 8 it warns that the history is
too short to lean on.

### Step 7. Into your valuation
The rate change feeds your risk-free rate, then your required return, then your Module 7 value: "with the 2-year
yield up 0.25 points and passed fully into your required return, your DDM value goes from 78.35 to X". This is a
sensitivity, not a forecast, and it never changes your case.

**What the model cannot do:** it cannot prove the Fed caused a move, predict the next one, or say whether to buy or
sell. Free data is daily, so it cannot see what happens within the day.

## 3. "Real time", honestly

| Need | Free source | Delay |
|---|---|---|
| Prices of indices, stocks, rupee, dollar | Yahoo Finance (unofficial) | About 15 minutes during trading; end of day reliably |
| US yields and Fed target rate | FRED (official, free, no key) | Daily |
| Foreign (FPI) flows into India | NSDL FPI Monitor (official) | Daily, next day |
| News | GDELT (open) | About 15 minutes |
| Retail: SIP, AUM, demat accounts, UPI | AMFI, NSDL/CDSL, NPCI (official files you download; NPCI's site blocks scripts and the app will not get round that) | Monthly |
| Tick-by-tick prices | Zerodha Kite Connect (₹500 a month; may not be shown on a public website) | Live, on your own computer only |

For measuring the effect of an event, **daily data is enough**: the model compares days and weeks, not seconds.

## 4. Data sources, checked on 15 December 2026

All responded from this computer today: Yahoo (Nifty 50, Bank Nifty, Nifty IT, S&P 500, dollar index, USD/INR),
FRED (US 2-year and 10-year yields, Fed target rate), AMFI daily NAV file, NSDL FPI Monitor, GDELT (needs about 5
seconds between requests). NPCI blocks scripts (found in the "NPCI website status" session). Yahoo is unofficial
and limits heavy use, and limits shared cloud servers such as Streamlit's more often, so every chart has an upload
fallback.

## 5. Where it lives and how it is built

- **A new supplementary page 13, "Events and markets"**, reached from page 11 (fundamental analysis) and from the
  sidebar. Page 11 is already long; a tab inside it is the alternative (D7).
- `evf/data/`: one adapter per source returning the same record (values, unit, source, link, date of the data,
  time fetched, status). Missing data stays missing. Memory cache only (prices 1 hour, daily data 1 day, monthly
  data 1 week); nothing written to disk; no keys in code.
- `evf/events/`: the model (surprise, windows, normal moves, abnormal return, verdicts, history, valuation link),
  with no Streamlit in it, like the other engines.
- `config/events/`: event types, the chains of links, thresholds, news themes.
- **Tests never use the internet**: recorded data for one worked Fed example in `tests/fixtures/`, so results are
  the same every run.
- Report appendix and Excel sheet, only after the page was used, as with pages 10-12.

## 6. Stages

| Stage | What gets built | What you can test |
|---|---|---|
| **E1** | Data layer (Yahoo, FRED, NSDL FPI) and the measuring engine: surprise, windows, noise test, abnormal return. One worked Fed example with recorded data | No screen yet: a check script prints the chain for the worked example, as with S5a |
| **E2** | Page 13: pick an event, the chain with verdicts and charts, your readings, the valuation link | Choose the worked Fed example, then a real recent Fed date, and read the chain |
| **E3** | History of past Fed and RBI decisions; news confounders (GDELT) | "After past surprises like this one…" with the number of events; dated headlines in the window |
| **E4** | Retail link: upload NPCI, AMFI and demat files; the before-and-after months | Upload NPCI's UPI table and AMFI's monthly file; see link 9 |
| **E5** (optional) | Zerodha on your own computer | Only if you subscribe |

Then update the website.

## 7. How the brief's rules apply

| Rule | In this stage |
|---|---|
| Do not fabricate missing information | Missing or failed data is shown as missing, with the reason |
| No critical assumption without confirmation or a label | You enter the expectation; the market measure sits beside it, labelled. Valuation what-ifs never change the case |
| Never infer misconduct | News is context only; no labels from headlines |
| Do not mechanically average | No single "impact score"; each link has its own verdict |
| Never hardcode API keys | None needed for E1-E4; Zerodha's would come from secrets only |
| Do not store case information | Memory cache only |

## 8. Decisions for you

| # | Decision | Recommendation |
|---|---|---|
| D1 | Make the event-impact model the centre; online data, news and retail figures serve it | Approve |
| D2 | Surprise = your expected decision versus the actual one, with the market measure (US 2-year yield move) shown beside it. The app never invents the expectation | Approve |
| D3 | Daily data from free sources (Yahoo, FRED, NSDL, GDELT); no paid live feed now | Approve |
| D4 | "Unusual" = beyond 2 normal daily moves of the previous 120 trading days; editable in the config | Approve |
| D5 | Retail data (NPCI, AMFI, demat) by uploading the official files, compared month before and month after, labelled slow and mixed with other causes | Approve |
| D6 | News only as dated headlines with links, to flag other events in the window | Approve |
| D7 | A new page 13 "Events and markets", linked from page 11 (not a tab inside page 11) | Approve |
| D8 | Zerodha later (E5), your own computer only | Approve |
| D9 | Build in order E1-E4, with a report and your approval after each | Approve |

## Sources consulted

- Zerodha: [charges for Kite APIs](https://support.zerodha.com/category/trading-and-markets/kite-api/articles/what-are-the-charges-for-kite-apis);
  [free personal APIs](https://zerodha.com/z-connect/updates/free-personal-apis-from-kite-connect)
- Yahoo limits: [yfinance discussion 2431](https://github.com/ranaroussi/yfinance/discussions/2431)
- GDELT terms: [About GDELT](https://www.gdeltproject.org/about.html)
- FRED series used: DGS2, DGS10, DFEDTARU (fred.stlouisfed.org)
- NPCI site access: the linked "NPCI website status" session (11 December 2026)
