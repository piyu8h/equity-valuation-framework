# Tone model and combined view: Stage S5a results

Generated 2026-12-15 23:05 by `tools/run_tone_check.py` (double-click `run_tone_check.bat`). Do not edit by hand. Design: [12_combined_view_design.md](12_combined_view_design.md).

All text and figures below are **fictional**. Tone describes words (is the news told as good or bad?), never the business or anyone's intent.

## 1. Labelled practice set (30 fictional answers)

**29 of 30 answers (97%) get the label a person gave them. Gross errors (positive read as negative, or the reverse): none.**

**Run history (kept honest).**
- Before the set was written, six general words were added after reading the practice call's prepared remarks, which the first word list scored as *too few tone words* although they are plainly upbeat: *delivered, delivering, on schedule, on budget, on time, secured*.
- First run on the labelled set: **23 of 30**, no gross errors. Six of the seven misses were short answers with exactly two clear tone words, which the design's minimum of three left unscored.
- Changes: the minimum was lowered from **3 to 2 tone words** (a change from design section 4), and five general words were added: *overrun, overruns, softened, softening, destocking*.
- Second run: **29 of 30**. The labels were not changed. Because the set was used for this tuning, 29 of 30 overstates how the model will do on new text.
- Remaining miss: **T18** (*pleased* vs *delays*, *disappointing*) reads negative (−0.33); a reader called it mixed. Not a gross error.

| Label → model | positive | mixed | negative | too_few |
|---|---|---|---|---|
| positive | 9 | 0 | 0 | 0 |
| mixed | 0 | 5 | 1 | 0 |
| negative | 0 | 0 | 9 | 0 |
| too_few | 0 | 0 | 0 | 6 |

| Id | Label | Model | Agree | + | − | Net | Tone words found |
|---|---|---|---|---|---|---|---|
| T01 | positive | positive | yes | 5 | 0 | +1.00 | + *strong*; + *robust*; + *ahead of plan*; + *pleased*; + *progress* |
| T02 | positive | positive | yes | 4 | 0 | +1.00 | + *delivered*; + *record*; + *benefits*; + *upside* |
| T03 | positive | positive | yes | 4 | 0 | +1.00 | + *recovery*; + *improved*; + *favourable*; + *gained* |
| T04 | positive | positive | yes | 3 | 0 | +1.00 | + *won*; + *accretive*; + *excellent* |
| T05 | positive | positive | yes | 3 | 0 | +1.00 | + *on schedule*; + *on budget*; + *encouraged* |
| T06 | positive | positive | yes | 4 | 0 | +1.00 | + *expanded*; + *better*; + *solid*; + *exceeded* |
| T07 | positive | positive | yes | 3 | 0 | +1.00 | + *healthy*; + *stronger*; + *upgraded* |
| T08 | positive | positive | yes | 3 | 0 | +1.00 | + *successfully*; + *outstanding*; + *opportunities* |
| T09 | negative | negative | yes | 0 | 4 | -1.00 | − *weak*; − *declined*; − *pressure*; − *worse* |
| T10 | negative | negative | yes | 0 | 3 | -1.00 | − *impairment*; − *disappointing*; − *headwinds* |
| T11 | negative | negative | yes | 0 | 3 | -1.00 | − *delayed*; − *shortages*; − *overrun* |
| T12 | negative | negative | yes | 0 | 3 | -1.00 | − *lost*; − *difficult*; − *challenging* |
| T13 | negative | negative | yes | 0 | 4 | -1.00 | − *softened*; − *destocking*; − *slowed*; − *slowdown* |
| T14 | negative | negative | yes | 0 | 3 | -1.00 | − *litigation*; − *penalty*; − *problems* |
| T15 | negative | negative | yes | 0 | 3 | -1.00 | − *strong*; − *behind schedule*; − *missed* |
| T16 | negative | negative | yes | 1 | 2 | -0.33 | − *disruptions*; − *eroded*; + *recovery* |
| T17 | mixed | mixed | yes | 2 | 2 | +0.00 | + *strong*; − *pressure*; + *solid*; − *challenges* |
| T18 | mixed | negative | **no** | 1 | 2 | -0.33 | + *pleased*; − *delays*; − *disappointing* |
| T19 | mixed | mixed | yes | 1 | 1 | +0.00 | + *improved*; − *weaker* |
| T20 | mixed | mixed | yes | 2 | 2 | +0.00 | + *excellent*; − *impairment*; − *risks*; + *opportunities* |
| T21 | mixed | mixed | yes | 1 | 1 | +0.00 | − *pressure*; + *encouraged* |
| T22 | mixed | mixed | yes | 1 | 1 | +0.00 | − *headwinds*; + *tailwinds* |
| T23 | too_few | too_few | yes | 0 | 0 | - | none |
| T24 | too_few | too_few | yes | 0 | 0 | - | none |
| T25 | too_few | too_few | yes | 0 | 0 | - | none |
| T26 | too_few | too_few | yes | 0 | 0 | - | none |
| T27 | too_few | too_few | yes | 0 | 0 | - | none |
| T28 | too_few | too_few | yes | 0 | 0 | - | none |
| T29 | positive | positive | yes | 2 | 1 | +0.33 | − *problem*; + *better*; + *delighted* |
| T30 | negative | negative | yes | 0 | 2 | -1.00 | − *pleased*; − *restructuring* |

## 2. Fictional sample earnings call (Kestrel Ridge Industrial Corp.)

Tone sits next to confidence: they answer different questions (design section 3 of the confidence design).

| Passage | Confidence | Tone | + | − | Net | Tone words found |
|---|---|---|---|---|---|---|
| Prepared remarks | 76.8 | Positive | 6 | 0 | +1.00 | + *delivered*; + *strong*; + *record*; + *secured*; + *on schedule*; + *on budget* |
| Answer 1: *Good morning, and congratulations on the quarter. Can you quantify how…* | 86.2 | Too few tone words | 0 | 0 | - | none |
| Answer 2: *Thanks. And on margins, is 17% sustainable into next year?* | 40.7 | Positive | 2 | 0 | +1.00 | + *improvement*; + *favourable* |
| Answer 3: *Hi, thanks for taking my question. There were press reports that you a…* | 0.0 | Too few tone words | 0 | 0 | - | none |
| Answer 4: *Thank you. What is your exposure to the distributor that entered admin…* | 18.9 | Negative | 1 | 2 | -0.33 | − *exposure*; − *difficult*; + *recovery* |
| Answer 5: *Good morning. Just to confirm, the buyback is still planned for the fo…* | too short | Too few tone words | 0 | 0 | - | none |
| **All answers (pooled)** | 36.5 | Mixed | 3 | 2 | +0.20 | |

- Answers 1, 3, 5 have too few tone words to read their tone.
- The safe-harbour paragraph (*risks and uncertainties*) is excluded before scoring, as for confidence.
- Answer 2 (margins) shows why the two measures are kept apart: **positive words, mixed confidence**.

## 3. Combined view: worked example (design section 7)

Teaching inputs (made up, labelled as such): DDM two-stage, D0 = 2.10, g1 = 18% for 5 years, g_L = 4%, r = 9%. Value **78.35** per share; teaching price **62.00**; perceived mispricing **+26.4%**.

| Topic | Answers (placed by) | Confidence | Tone | Ratios (first → last, trend) | Assumptions |
|---|---|---|---|---|---|
| Growth and demand | Q1 (question: revenue) | 86.2 | too few tone words (0) | Revenue growth 6.1% → 8.3% (rising); Revenue growth, average a year (CAGR) 7.5% → 7.5% (-); EPS growth 9.9% → 15.3% (rising) | ddm g1 18.0% vs Sustainable growth (g = b x ROE): above (9.5% to 13.3% (5 yr)); ddm g1 18.0% vs Revenue growth: above (6.1% to 8.6% (4 yr)); ddm g2 4.0% vs Revenue growth: below (6.1% to 8.6% (4 yr)); ddm g2 4.0% vs Revenue growth, average a year (CAGR): below (7.5% (1 yr)) |
| Margins and costs | Q2 (question: margins) | 40.7 | positive (+1.00: 2 positive, 0 negative) | Gross margin 32.8% → 34.5% (rising); EBITDA margin 19.2% → 20.8% (rising); EBIT margin 14.4% → 16.4% (rising) | - |
| Cash flow and working capital | Q4 (question: administration) | 18.9 | negative (-0.33: 1 positive, 2 negative) | Operating cash flow / net income 1.13 → 1.09 (stable); Free cash flow 150 → 310 (rising); Free cash flow / net income 0.45 → 0.55 (rising) | - |
| Debt and financing | - | - | - | Debt / equity 0.92 → 0.47 (falling); Net debt / EBITDA 2.17 → 0.88 (falling); Interest coverage 6.12 → 12.34 (rising) | - |
| Shareholder returns | Q5 (question: buyback) | - | too few tone words (0) | Payout ratio 44.8% → 37.6% (falling); Retention ratio (b) 55.2% → 62.4% (rising); Dividend per share growth 6.7% → 10.5% (rising) | ddm g1 18.0% vs Dividend per share growth: above (6.7% to 10.5% (4 yr)) |
| Other questions | Q3 (none) | 0.0 | too few tone words (0) | - | - |

**Pointers** (each ends with a question; none is a verdict):

- **P2** (Growth and demand): Your high-growth rate g1 of 18.0% is above the company's history on this topic (highest: 13.3%). Management sounded confident here (confidence 86), but confident words are not evidence. Is there a specific source, such as a plant or a contract, behind the above-history rate?
- **P4** (Cash flow and working capital): Downbeat words (net tone -0.33: 1 positive, 2 negative) while the figures on this topic rose: free cash flow / net income 0.45 to 0.55. Is management signalling a turn the figures do not show yet?
- **P5** (whole call / valuation): Management was much less certain answering questions (confidence 36.5) than in the prepared remarks (76.8), a gap of -40.3. Module 10 lists the answers to revisit. Which of them would you follow up?
- **P7** (whole call / valuation): Your concluded value is +26% against the market price. Your high-growth rate g1 of 18.0% (Dividend discount model) is above the company's history (nearest edge: 13.3%). With it at 13.3%, the same model gives 64.80 per share (+5% against the price). Perceived mispricing = actual mispricing + valuation error (R17). How much of the gap is the company, and how much is this input?

**Changes from the design, found while building** (for your approval):
- **P7** re-runs the same model with the input at the nearest edge of its history, instead of naming the input with the largest tornado swing. In this example the tornado's largest swing is the required return r (65.9 to 96.3), so the original rule would never name g1. With g1 at 13.3% (the top of its history) the model gives the figure above, so most of the +26% gap depends on the above-history part of g1. The design's illustration used 12%; the rule uses the history edge.
- An assumption counts as **above history** only when it is above **every** history it is compared with on that topic (for P1, P2) or overall (for P7). g1 = 10% is above revenue growth but within dividend and sustainable growth, so no pointer.
- A Module 7 assumption appears under the topic of the ratio it is compared with. g1 in a dividend model is compared with dividend-per-share growth too, so it also appears under *Shareholder returns*.
- Module 5 classification: an unanswered check now reads *not classified yet* (on page 11 too), instead of Module 5's internal default *insufficient information*.
