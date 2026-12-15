# Management confidence model: design for approval

Version 1.0 (approved) · 11 December 2026 · First step towards a combined sentiment + fundamental view

> **Status: approved 11 December 2026** ("Approve all, build"): decisions N1-N7 as recommended in section 9.
> Stage S2 (the model, without screens) is built; see section 11 and
> [10_confidence_model_results.md](10_confidence_model_results.md).

## 1. What it does, in one paragraph

You paste or upload an earnings-call transcript. The app splits it into **prepared remarks** (management reporting
the quarter) and **Q&A** (analysts' questions, then management's answers). It then scores how **confident**
management's language is. The score measures how certain, specific and direct the words are, *not* whether
management is right, honest or optimistic. Every point of the score comes from a visible rule, and the words that
earned it are highlighted, the same principle as the method engine in Module 6.

## 2. Where it fits

| | |
|---|---|
| Place in the app | A new **supplementary** module, "10. Management confidence", listed in the sidebar below the nine Reading 17 modules. It is outside the Reading 17 process, so it is labelled "CFA, supplementary" like the CAPM/WACC helpers. |
| Effect on the valuation | **None in this stage.** It does not change any value, verdict or recommendation. A later stage will show it next to the fundamental results (section 10), and will never change a value automatically. |
| Report | An optional section "Management confidence (supplementary)" in the PDF, plus an Excel sheet with every scored answer. It appears only if a transcript was analysed. |
| Session rules | Unchanged. The transcript lives in the case only. New analysis erases it, and Save case includes it only if you choose to save. Nothing is stored on a server or sent anywhere. |

## 3. Confidence is not the same as sentiment

| Measure | Question it answers | Example |
|---|---|---|
| **Confidence** (this model) | How certain and specific is management? | "Margins **will** fall to **11%** in **Q3**" is negative news, stated with **high** confidence. |
| Sentiment / tone (later) | Is the news good or bad? | The same sentence has **negative** tone. |

Keeping the two apart avoids a common mistake: treating upbeat language as confidence, or cautious language as
bad news. Tone can be added as a second, separate score later (section 10).

## 4. How a transcript is read

1. **Split by speaker.** Transcripts usually mark speakers ("Jane Doe -- Chief Financial Officer", "Operator",
   "Analyst, Bank X"). The app detects these lines and shows a table you can correct: each speaker gets a role,
   **Management**, **Analyst** or **Operator**. Wrong roles would give wrong results, so the table is always shown.
2. **Find the sections.** Prepared remarks are management speaking before the first analyst question. Each analyst
   question is paired with the management answer(s) that follow it.
3. **Exclude boilerplate.** The safe-harbour paragraph ("forward-looking statements ... risks and uncertainties") is
   written by lawyers and full of "may" and "could". It is detected, shown as excluded, and never scored. Operator
   lines are not scored either.
4. **Very short answers** (under 15 words) are listed but marked "too short to score". A rate based on 6 words
   would be noise.

## 5. The scoring rules (per management answer)

Word lists are written for this app, stored in a YAML file you can read and edit, and grouped by category:

| Category | Examples (the full lists are in the YAML file) | Direction |
|---|---|---|
| **Hedges** | may, might, could, possibly, perhaps, we think, we believe, hopefully, approximately, somewhat, uncertain, unclear | lowers confidence |
| **Boosters** | will, definitely, clearly, certainly, confident, committed, already, on track, firmly | raises confidence |
| **Non-answer phrases** | "too early to say", "we don't comment on", "we don't give guidance on", "we'll get back to you", "as I said earlier" | lowers confidence |
| **Specific facts** | numbers, percentages, amounts, dates and periods (2027, Q3, next quarter) | raises confidence |
| **Negation** | "not", "no", "never" within three words before a booster turns it into a hedge ("**not** confident") | flips the word |

Four components, then one index from 0 to 100:

| Component | Rule | Range |
|---|---|---|
| C1 Certainty balance | 3 x (boosters per 100 words - hedges per 100 words) | -20 to +20 |
| C2 Specificity | 4 x (numbers and dates per 100 words) | 0 to +15 |
| C3 Responsiveness | 20 x (share of the question's key words that the answer uses) - 10 | -10 to +10 |
| C4 Non-answers | -15 for each non-answer phrase | 0 to -30 |
| **Confidence index** | 50 + C1 + C2 + C3 + C4, kept between 0 and 100 | 0 to 100 |

**These weights are starting values chosen for clarity, not estimated from data.** They are in the YAML file, so
they can be changed without programming. The app says so on screen.

Reading the index: **70 or more** confident language · **40-69** mixed · **under 40** cautious or indirect language.

### Worked example (fictional)

*Analyst:* "What growth do you expect next year, and how much of it is already in the order book?"

| | Answer A | Answer B |
|---|---|---|
| Text | "We **will** deliver **6%** to **8%** organic growth in **2027**. Our order backlog is up **14%**, and we have **already** secured **80%** of next year's volume." | "Well, it's **a bit** **early to say**. We **think** demand **could possibly** improve, but there are a lot of moving parts, so we need to **see how things develop**." |
| Words | 26 | 29 |
| Boosters / hedges | 2 / 0 | 0 / 5 (a bit, think, could, possibly, see how things develop) |
| C1 Certainty | 3 x (7.7 - 0) = 23, capped at **+20** | 3 x (0 - 17.2) = -52, capped at **-20** |
| C2 Specificity | 6 figures (5 numbers and "next year") = 23.1 per 100 words, x 4 = 92, capped at **+15** | **0** |
| C3 Responsiveness | 5 of 7 key words used (growth, next, year, already, order): **+4** | 0 of 7: **-10** |
| C4 Non-answers | **0** | "early to say": **-15** |
| **Index** | 50 + 20 + 15 + 4 = **89, confident** | 50 - 20 + 0 - 10 - 15 = **5, cautious / indirect** |

## 6. What you see on screen

1. **Summary:** confidence of the prepared remarks, confidence in the Q&A, and the **gap** between them. A fall from
   scripted remarks to unscripted answers is often the most informative signal.
2. **Answer table:** each question, who answered, the index and C1-C4, sortable. The lowest scores are listed as
   **"Answers to revisit"**.
3. **Answer view:** the question and answer, with hedges, boosters, non-answers and figures highlighted in different
   colours, and the points each one earned.
4. **Chart:** confidence answer by answer through the call.
5. **Limits box**, always visible (section 7).

## 7. Guardrails (from your project rules)

| Rule | How the model respects it |
|---|---|
| Never infer misconduct without evidence | The app describes **language**, never intent. It says "less specific" or "did not use the question's key words", never "evasive", "misleading" or "hiding". Cautious language has innocent reasons: legal advice, real uncertainty, a speaker talking in a second language, or company culture. |
| Do not fabricate missing information | Only text you provide is analysed. The app never fetches, completes or invents transcript text. The practice transcript is **fictional** and labelled as such. |
| Not investment advice | Confidence is not evidence of value. **Over**-confidence is itself a known risk (CFA behavioural finance). The score is a prompt for follow-up questions, not a signal to buy or sell. |
| Compare like with like | A score means most next to the **same company's** earlier calls or the **same speaker**. Industries and executives differ in style. The screen says this. |
| Copyright | You paste transcripts you have access to. The app processes them in memory for your session only and never republishes them. No real transcripts are bundled with the app. |

## 8. How it will be tested

- **Rule tests:** each word category, negation, number detection, boilerplate exclusion and speaker splitting gets
  its own automatic test with hand-checked answers, like the calculator tests.
- **Labelled practice set:** about 30 fictional answers written to be clearly confident, mixed or cautious. The test
  checks that the model puts them in the right order, and every result is recorded in a results file.
- **Honest limit:** that proves the rules work as designed. It does **not** prove accuracy on real calls, because no
  labelled real-call dataset is involved. The documentation will say so.
- **No-code checks for you:** `run_tests.bat`, plus loading the fictional practice transcript in the app and
  checking the highlighted words.

## 9. Decisions needed

| ID | Decision | Options | My recommendation |
|---|---|---|---|
| **N1** | **Kind of model** | **(a)** Transparent word-and-rule model (this document) · **(b)** A pre-trained finance language model (FinBERT) · **(c)** The Claude API reads the Q&A and rates each answer with quoted reasons | **(a)** now. It is explainable point by point, free, works offline and on the free Streamlit website, and is fully testable. (b) needs about 1-2 GB of extra libraries, may not fit the free website, and is a black box that measures tone rather than confidence. (c) is the most nuanced, but needs a paid API key, sends transcripts to an outside service, and was deferred in D4. Either can be added later as an optional second opinion beside (a). |
| **N2** | **Transcript input** | Paste text · upload .txt · upload .pdf | **All three.** PDF reading adds one small free library (`pypdf`). |
| **N3** | **Speaker roles** | Automatic only · automatic plus an editable table | **Automatic plus editable table.** Transcript formats vary, and a wrong role silently corrupts the scores. |
| **N4** | **Where it lives** | New supplementary Module 10 · inside Module 5 or 8 | **Module 10.** It stays clearly separate from the Reading 17 process and doesn't disturb the tested modules. |
| **N5** | **First build scope** | One call (prepared remarks vs Q&A) · several calls over time | **One call first.** A multi-quarter trend is the next step (section 10), once one call works. |
| **N6** | **Word lists** | Our own lists · the Loughran-McDonald finance dictionary | **Our own lists**, informed by the published research categories (hedges, boosters, uncertainty). The Loughran-McDonald dictionary is the academic standard, but its terms are aimed at research use and your code repository is public. |
| **N7** | **Link to the valuation** | Show side by side, never change values · adjust values or weights by the score | **Side by side only**, in a later stage. Adjusting values mechanically would break your rule against mechanical averaging and give a weak signal too much power. |

## 10. Roadmap after approval

| Stage | Content | You test with |
|---|---|---|
| **S1** (done) | Design | Read and approve |
| **S2** (done) | Transcript reader, speaker split, scoring rules, word-list file, automatic tests, labelled practice set | `run_tests.bat` |
| **S3** (done) | Module 10 screens, highlighting, chart, report section and Excel sheet, fictional practice transcript; then update the website | The app, locally and online |
| **FA** (next, added 11 Dec 2026 at your request) | A separate **fundamental-analysis page**: the company's own figures over several years (growth, margins, returns, leverage, cash conversion), entered or uploaded by you, never fetched or invented. Design document and approval first, like S1 | Read and approve, then the app |
| **S4** (later) | Trend across several calls; a separate tone (sentiment) score | The app |
| **S5** (done 12-15 Dec 2026; see doc 12) | Combined view: fundamental value (Modules 7-8) next to management confidence and tone, with interpretation guidance | The app |

## 11. Stage S2 build notes (11 December 2026)

- **Built:** `evf/nlp/` (settings, text, transcript, confidence) and `config/nlp/confidence.yaml`, exactly the rules of
  section 5. The code reproduces the worked example above: A = 89.3, B = 5.0.
- **Worked example corrected while building:** the draft counted 3 hedges in Answer B and 5 figures in Answer A. Applying
  the word lists strictly gives **5 hedges** (*a bit* and *see how things develop* are listed hedge phrases) and
  **6 figures** (*next year* is a period). Both parts were already at their caps, so the indexes do not change.
- **One rule added after the first test run:** *may* is read as the month, not a hedge, after *in / of / by / until ...*
  or next to a number ("the 15th of May"). Disclosed in the results file.
- **Practice material:** 30 labelled fictional answers (`tests/confidence_labelled.yaml`) and a fictional earnings call
  (`config/nlp/sample_transcript.txt`, Kestrel Ridge Industrial Corp.). No real transcripts are bundled.
- **Results:** 29 of 30 labelled answers land in the band a person gave them, with no gross errors; 25 automatic
  tests. Re-run any time with `run_confidence_check.bat`.
- **Honest limits:** not yet measured on real calls; weights are starting values; the reader expects common layouts
  ("Name -- Title" lines, "Name:" lines or a participants list) and asks you to choose a role when it cannot tell.

## 12. Stage S3 build notes (11 December 2026)

- **Module 10 screen** (`evf/ui/page_confidence.py`), listed under *Supplementary* in the sidebar. It has: paste,
  .txt/.pdf upload, or the fictional practice transcript; an editable role table; a summary with remarks, Q&A and
  gap; a chart; an answer table; answers to revisit; each answer with its words highlighted (colour plus a letter tag)
  and the points worked out; and a limits box that is always visible.
- **Case storage:** the transcript, its label and your role choices are part of the case (`CaseState.transcript`).
  New analysis erases them; Save case includes them; scores are always recomputed, never stored.
- **Report and workbook:** section 15 *Appendix: management language on the earnings call* and two Excel sheets
  (*Confidence summary*, *Confidence answers*), only when a transcript was analysed. The valuation sections are
  unchanged (tested).
- **Fixed in passing:** the PDF character clean-up table was saved with garbled characters, so dashes, minus signs,
  curly quotes and arrows printed as "?" in every PDF report. It now maps them to plain equivalents (tested).
- **Ordering decision (11 Dec 2026):** the separate fundamental-analysis page (stage FA) comes after S3 and before the
  combined view S5, because S5 needs both halves.
