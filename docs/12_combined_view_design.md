# Combined view (sentiment + fundamentals + valuation): design for approval

Version 1.0 (approved) · 12 December 2026 · Stage S5 of the plan in
[09_management_confidence_design.md](09_management_confidence_design.md) (section 10) and
[11_fundamental_analysis_design.md](11_fundamental_analysis_design.md) (section 11)

> **Status: approved 12 December 2026** ("Approve all, build"): decisions C1-C8 as recommended in section 9.
> Stage S5a (tone model, topic finder, pointer rules; no screens) is built; see section 11 and
> [13_tone_and_combined_results.md](13_tone_and_combined_results.md). The four changes in section 11 were approved on
> 15 December 2026 ("Approve, build S5b"). Stage S5b (page 12) is built and live; see section 12.

## 1. What it does, in one paragraph

A new page, **"12. Combined view"**, puts the three things the app now knows about a company on one screen:
**what you concluded** (the valuation, Modules 7-8), **what the figures show** (page 11), and **how management
talked** (Module 10: how confident, and, new in this stage, whether the tone was positive or negative). It then
lines them up **topic by topic** (growth, margins, cash and working capital, debt, shareholder returns) so you can
see where they agree and where they pull apart. Each row is a description with its evidence, never a verdict. There is
**no combined score** and the page **never changes a value**: the conclusion stays yours, and your notes go into the
report.

## 2. Why it is built this way

You asked for "a model that factors in the sentimental and fundamental analysis". There are two ways to "factor in":

| Way | What it means | Problem |
|---|---|---|
| **Blend** | Turn language, ratios and valuation into one number or adjust the value by the language score | Breaks your rule *"Do not mechanically average valuation estimates"*, and lets a weak signal (words) move a value without your judgement. Already ruled out in decision N7. |
| **Line up** (this design) | Show the three side by side, joined at the topics where they meet, with rules that *point at* agreements and tensions | You still decide what it means. Every pointer can be traced to a word, a ratio or an input. |

The research on management language supports the second way: tone and hedging carry some information, but it is
noisy, depends on the industry and the speaker, and is best used as a reason to look harder, not as a signal on its
own.

## 3. Where it fits

| | |
|---|---|
| Place in the app | A **supplementary** page, "12. Combined view", under Module 10 and page 11 in the sidebar. Module 8 gets a one-line link to it; nothing else in Modules 1-9 changes. |
| What it needs | **Any two** of the three parts. With one part, the page says which ones are missing and where to add them. |
| Effect on the valuation | **None.** No input, value, verdict or recommendation changes. |
| Report | An appendix "Combined view (supplementary)" and an Excel sheet, only when the page has at least two parts and you opened it. |
| Session rules | Unchanged. Your notes live in the case only; New analysis erases them; Save case includes them. |

## 4. New in this stage: a tone score (decision C3)

The confidence score asks *how certain* management sounds. Tone asks *whether the news is good or bad*. Section 3 of
the confidence design keeps them apart on purpose. "Margins will fall to 11% in Q3" is **confident** and **negative**.
Without tone, the combined view would have no "sentiment" half, so this stage adds it, built exactly like the
confidence model:

| | |
|---|---|
| Method | Word lists written for this app, in a YAML file you can read: **positive** (growth, strong, record, improved, ahead of plan, win...) and **negative** (decline, weak, loss, pressure, delay, impairment, headwind...). |
| Negation | "not", "no", "never" within three words before a tone word flips it ("**not** strong" counts as negative). The same rule the confidence model uses. |
| Score | Net tone = (positive − negative) / (positive + negative), from −1 to +1, for the prepared remarks, the Q&A, and each answer. Shown as **positive** (above +0.2), **mixed**, or **negative** (below −0.2), always with the counts. |
| Too little to judge | Fewer than 3 tone words in a passage: "too few tone words", not a score. |
| Boilerplate | Excluded, as for confidence. |
| Checks | A labelled practice set of fictional answers (like the 30 for confidence) and automatic tests. Results published in a results file. |
| Limits (shown on screen) | Word counts miss sarcasm, context and industry jargon ("liability" is neutral for an insurer). Tone is a description of the words, not of the business. |

The **multi-call trend** (comparing several quarters) stays in the later stage S4.

## 5. What you see on screen

1. **Three summary cards** side by side:
   - **Your conclusion** (Modules 7-8): the concluded value or range, the market price, the perceived mispricing,
     and the approach you chose. *If Module 8 is not done:* the method values from Module 7, labelled "no conclusion
     yet".
   - **The figures** (page 11): five headline ratios with their trends (revenue growth, EBIT margin, ROE, operating
     cash flow / net income, net debt / EBITDA) and the number of forecast-check rows above or below history.
   - **Management's language** (Module 10): confidence in the remarks and in the Q&A, the gap, and the tone of each.
2. **Topic table**, the core of the page. One row per topic; for each row the evidence from each part:

   | Topic | What management said | What the figures show | What you assumed |
   |---|---|---|---|
   | Growth and demand | Answers that discuss it, with confidence and tone | Revenue and EPS growth, trend | g1, g, g_L against history |
   | Margins and costs | ... | Gross, EBIT and net margin | (margin inputs, where a method has one) |
   | Cash flow and working capital | ... | OCF / net income, DSO, DIO, cash conversion cycle | FCFE / FCFF inputs |
   | Debt and financing | ... | Debt / equity, net debt / EBITDA, interest coverage | WACC, required return |
   | Shareholder returns | ... | Payout, sustainable growth, DPS growth | Dividend inputs, ROE (residual income) |
   | Other questions | Answers on topics with no ratio (a disposal, a lawsuit) | none | none |

   Topics are found by **topic words** in the analyst's question and the answer (a YAML list: "margin", "pricing",
   "cost" lead to *Margins*; "receivables", "inventory", "working capital", "customer credit" lead to *Cash flow and
   working capital*, and so on). The table shows which words placed an answer in a topic, and you can move an answer
   to another topic or out of all of them.
3. **Pointers**: short sentences under a row when a listed pattern appears (section 6). Each pointer names its
   evidence and ends with a question for you, never a conclusion.
4. **Your reading**: for each row with a pointer, an optional choice *consistent / in tension / not relevant* and a
   one-line note. These go to the report as your words.
5. **Limits box**, always visible: the three parts measure different things; agreement is not proof; language scores
   are rough; nothing here is investment advice.

## 6. The pointer rules

Each rule is in a YAML file with its wording, so you can read and change it. Pointers say **"worth a look"**, never
"warning", and never use words such as *misleading*, *evasive* or *aggressive*.

| # | Pattern | Pointer (example wording) |
|---|---|---|
| P1 | Your assumption on a topic is **above** history, and management's answers on that topic are **cautious** (confidence below 40) | "Your forecast is above the company's history on this topic, and management's answers on it were cautious. What supports the higher rate?" |
| P2 | Your assumption is above history, and management's answers are **confident** | "Management sounded confident here, but confident words are not evidence. Is there a specific source (a plant, a contract) behind the above-history rate?" |
| P3 | Tone on a topic is **positive** while the matching ratio is **falling** | "Upbeat words, falling ratio. Is the improvement still to come, and is it in your forecast?" |
| P4 | Tone on a topic is **negative** while the matching ratio is **rising** | "Cautious tone, rising ratio. Is management signalling a turn the figures don't show yet?" |
| P5 | Q&A confidence is **much lower** than the remarks (gap of −25 or more) | "Management was much less certain answering questions than in the script. The answers to revisit are listed in Module 10." |
| P6 | A topic has a **Module 5 link** from page 11 (C1, C2, B9) and an analyst asked about it | "Analysts asked about this, and page 11 links it to quality check C2. Your Module 5 classification: (shown)." |
| P7 | The **perceived mispricing** is large (beyond ±15%) and rests mainly on an input that is above history | "Most of the gap to the market price comes from this input, which is above the company's history. R17: perceived mispricing = actual mispricing + valuation error." |

P7 uses the Module 8 sensitivity (the tornado) that already exists, so "rests mainly on" means "the input with the
largest swing in the tornado".

## 7. Worked example (fictional: Kestrel Ridge Industrial Corp.)

The same invented company as the Module 10 practice call and the page 11 practice figures. The valuation inputs are
**made-up teaching values**: DDM two-stage, D0 = 2.10, g1 = 18% for 5 years, g_L = 4%, r = 9%, which gives **78.35**
per share (calculated by the app). Teaching market price: 62.00. Perceived mispricing: **+26%**.

| Topic | Management (Module 10, real scores of the practice call) | Figures (page 11) | Your assumption | Pointer |
|---|---|---|---|---|
| Growth and demand | Q1, the Monterrey plant's revenue: confidence **86** | Revenue growth 6.1% to 8.6%, rising | g1 = 18%: **above** all history (sustainable growth 9.5% to 13.3%) | **P2**, and **P7** (with g1 = 12% the same model gives 61.43, close to the price) |
| Margins and costs | Q2, "is 17% sustainable?": confidence **41** | EBIT margin 14.4% to 16.4%, rising | no margin input in a DDM | none (no assumption to compare) |
| Cash flow and working capital | Q4, exposure to a distributor in administration: confidence **19** | OCF / net income above 1 in every year; DSO falling (60.8 to 54.6 days) | none | none, but the answer is listed under the topic so you see it |
| Shareholder returns | Q5, the buyback: too short to score | Payout 37.6%; DPS growth 6.7% to 10.5% | none | none |
| Other questions | Q3, the reported coatings sale: confidence **0** ("we don't comment on market rumours") | none | none | none |
| Whole call | Remarks **76.8**, Q&A **36.5**, gap **−40.3** | | | **P5** |

What the page would *not* say: that the stock is cheap, that management is hiding something, or that 18% is wrong. It
would say that the +26% gap rests on one above-history input, that management's confidence on growth is not evidence
for it, and that the Q&A was much less certain than the script. Your note might read: *"In tension: the Monterrey
plant adds about $180 million (management, Q1), roughly 3.7% of Y0 revenue. That lifts growth for one year, but not to
18% a year for five years. The rest is my assumption; see sensitivity."*

The tone column will be filled with real values once the tone model is built (stage S5a); none are invented here.

## 8. Guardrails (from your project rules)

| Rule | How the page respects it |
|---|---|
| Do not mechanically average valuation estimates | No combined score, no blended value, no weights from language. |
| Never infer misconduct without evidence | Pointers describe patterns and ask questions. Banned-word tests (as for Module 10 and page 11) check the wording. |
| Never make a critical assumption silently | Nothing changes Module 7 or 8. Your reading is optional and stays in your words. |
| Do not fabricate missing information | A missing part is shown as missing; a topic with no evidence says "no evidence on this topic". |
| Session reset | Notes and topic moves live in the case; New analysis erases them (tested). |
| Not investment advice | Stated in the limits box and the report appendix. |

## 9. Decisions for your approval

| ID | Decision | Options | My recommendation |
|---|---|---|---|
| **C1** | **How to combine** | **(a)** Line up topic by topic with pointer rules (this document) · **(b)** A combined "conviction score" · **(c)** Adjust the value by the language score | **(a).** (b) and (c) break your no-averaging rule and decision N7. |
| **C2** | **Where it lives** | New supplementary page 12 · a section inside Module 8 | **Page 12**, with a one-line link from Module 8. Module 8 stays as tested and as Reading 17 describes it. |
| **C3** | **Tone (sentiment) score** | **(a)** Add a transparent tone score now (section 4) · **(b)** Wait for stage S4 and show confidence only · **(c)** FinBERT or the Claude API for tone | **(a).** Without tone the page has no sentiment half, which was your original request. Same method as confidence: explainable, free, works on the free website. (c) has the costs set out in N1. |
| **C4** | **Topics** | The five topics in section 5 plus "Other" · fewer · user-defined | **The five plus Other**, with editable topic words in YAML and a per-answer override on screen. |
| **C5** | **Pointer rules** | P1-P7 (section 6) · fewer · none (side by side only) | **P1-P7.** Each is a question, not a verdict, and each can be switched off in the YAML. |
| **C6** | **Your reading** | Optional choice and note per pointer · required · none | **Optional.** Module 8 already requires a rationale; making this required too would add a second compulsory step to a supplementary page. |
| **C7** | **Practice case** | **(a)** Add "Practice 6: Kestrel Ridge (fictional)" with the call, the figures and teaching valuation inputs · **(b)** No new case; load the three parts separately | **(a).** One click shows the whole page working. Labelled fictional and "Illustrative assumption", like the other five. |
| **C8** | **Report** | Appendix + Excel sheet when at least two parts exist · page only | **Appendix + Excel sheet**, after the Module 10 and page 11 appendices. |

## 10. Roadmap after approval

| Stage | Content | You test with |
|---|---|---|
| **S5-1** (done) | Design | Read and approve |
| **S5a** (done) | Tone model (word lists, negation, scores per section and answer), topic finder, pointer rules as YAML and code, labelled tone practice set, automatic tests. No screens | `run_tests.bat` and a results file |
| **S5b** (done) | Page 12, tone added to the Module 10 screen and report, practice case 6, report appendix and Excel sheet; then update the website | The app, locally and online |
| **S4** (later) | Several calls over time (trend of confidence and tone) | The app |

## 11. Stage S5a build notes (12 December 2026)

- **Built:** `evf/nlp/tone.py` with `config/nlp/tone.yaml`; `evf/combined/view.py` with `config/combined/combined.yaml`;
  a 30-answer labelled tone set (`tests/tone_labelled.yaml`, fictional); 32 new automatic tests (180 in total);
  `run_tone_check.bat`, which writes [13_tone_and_combined_results.md](13_tone_and_combined_results.md).
- **Tone results:** 29 of 30 labelled answers agree, no gross errors. The set was used to tune the model (below), so
  this overstates how it will do on new text. On the practice call: remarks positive (6 positive words, 0 negative);
  answer 2 on margins has positive words but mixed confidence, which is the reason the two measures are kept apart.
- **The worked example (section 7) runs as designed:** value 78.35, price 62.00, mispricing +26.4%; pointers P2
  (growth), P4 (cash flow), P5 (whole call) and P7.

**Changes from the approved design, for your approval:**

| # | Change | Why |
|---|---|---|
| 1 | Tone: the minimum is **2** tone words, not 3 | On the labelled set, six of seven misses were short answers with two clear tone words. With 2: 29 of 30 instead of 23 of 30, still no gross errors. |
| 2 | **P7** re-runs the same model with the above-history input at the **edge of its history**, instead of naming the input with the largest tornado swing | The tornado's largest swing is usually the required return r (in the example 65.9 to 96.3), so the original rule would rarely name the input that is above history. The new rule answers the question directly: with g1 at 13.3%, the top of its history, the model gives 64.80 (+5% against the price) instead of 78.35 (+26%). |
| 3 | "Above history" means above **every** history the assumption is compared with | g1 = 10% is above revenue growth but within dividend and sustainable growth; calling that "above history" would overstate it. |
| 4 | An unanswered Module 5 check reads **"not classified yet"** (page 11 and page 12) | Module 5 counts an unanswered check as "insufficient information" internally; showing that as your classification was wrong. This also changes page 11, which is live. |

Also: a Module 7 assumption sits under the topic of the ratio it is compared with, so g1 in a dividend model appears
under *Growth and demand* and under *Shareholder returns* (it is compared with dividend growth too).

## 12. Stage S5b build notes (15 December 2026)

- **Page 12** (`evf/ui/page_combined.py`), under *Supplementary* in the sidebar, and a link at the end of Module 8.
  It has the three cards, the topic overview table, one section per topic (what management said, what the figures
  show, what you assumed, its pointers), a place to move a question to another topic, the whole-call pointers, and
  your reading for each pointer (*consistent / in tension / not relevant* and a one-line note).
- **Tone in Module 10:** a tone line under the confidence summary, a Tone column in the answer table, and a
  *Highlight: tone words* switch when reading an answer. The Module 10 report appendix and Excel sheets show tone too.
- **Practice case 6** (Kestrel Ridge, fictional): the practice call, five years of figures and the teaching DDM inputs
  of section 7. It opens at page 12. P7 appears after you conclude in Module 8, as the design intends: the conclusion
  is yours, so the practice case does not make it for you.
- **Report and workbook:** appendix 17 *Combined view* and an Excel sheet *Combined view*, only after page 12 was opened
  with at least two parts. The valuation sections are unchanged (tested).
- **Found while testing:** moving a question updated the topic table one click late (fixed: the page redraws at once);
  dollar amounts in answers ("$180 million") would have been read as formulas on screen (escaped, tested); the
  practice-case panel said every case opens at Module 6 (now says where each opens); in the overview and assumption
  tables the most useful columns were off-screen to the right (moved first).
- **Tests:** 23 new (203 in total).
