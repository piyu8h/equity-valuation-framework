# 25. Stage A5: the investment memo (design)

> **Status: L1-L10 approved 18 December 2026; A5a built (section 11); A5b built (section 12). A5 is done.**
> - **Plan:** docs/15 A5: "the app supplies the structure and checks it; it never writes the words."
> - **Rules carried forward:**
>   - you make every judgement (F2);
>   - a recorded call states value against price, never "buy" or "sell" (F4);
>   - no AI writes or judges the memo (J6);
>   - the auditor grows with A5 (J2, docs/23 section 3: "memo claims with no number or date");
>   - Ethics Standard V(B) (H5): distinguish fact from opinion, and state the risks.
> - **Builds on:**
>   - A3 scenarios and what the price implies;
>   - A4 comparables;
>   - A7 recorded calls and reviews;
>   - A9 Thesis audit.

## 1. What exists today, and what is wrong with it

- **Module 9** has five free-text boxes: recommendation, investment thesis, catalysts, key risks, conclusion.
- **A recorded call** takes up to three claims and three triggers, as plain text.

Nothing checks any of it. A thesis such as "strong brand, robust growth, attractive valuation" passes. It has no
number, no date and no link to the model, so a reader cannot test it and a review in 12 months cannot say whether it
held. The new objective (traceable, reproducible, challengeable) fails at exactly the point where the analyst speaks.

## 2. What the memo is

The memo is **one page, in your words, built from fixed parts**. Each part either:
- **is a fact the app prints from the case** (value, price, what the price implies, Bear and Bull values, the peers'
  benchmark), labelled *Fact* or *Estimate*; or
- **is your opinion in a structured form**, so it can be checked against the model now and against the outcome
  later, labelled *Opinion*.

That split is Standard V(B)'s "distinguish fact from opinion", made mechanical.

| Part | Who writes it | What is required |
|---|---|---|
| **0. Facts strip** | the app | Concluded value and range, price and its date, gap to price; the primary method; the driver the price implies (A3b); Bear and Bull values (A3a); peers' benchmark and your premium (A4) |
| **1. Thesis: up to 3 claims** (at least 1) | you | Each claim is **structured**: the driver, the measure, the target value and unit, the date by which it should be true, where it will be checked, and one sentence in your words |
| **2. Where you differ from the market** | the numbers by the app, the reason by you | The app prints "the price implies long-term growth of 4.5%; you assume 6.0%". You name the driver and say why the market is wrong about it |
| **3. Catalysts** (up to 3) | you | The event, its expected date (a month or quarter), the source of that date (company calendar, regulator, results date), and the claim it would prove or disprove |
| **4. Risks** (up to 3) | you | Each risk is tied to a **saved Bear driver**. The app prints that Bear value and the Bear value per share; you write how the risk happens |
| **5. What would change your mind** (up to 3 triggers) | you | The measure, the threshold and direction ("below 30%"), by when, and the source to watch |
| **6. Conclusion** | you | Kept from Module 9, plus your recommendation box (L6) |

**Size.** Your own text is limited to 350 words in all, and 40 words per claim, risk or trigger sentence. The limits
are in a settings file. One page means the reader sees the whole argument at once.

## 3. The structured claim (the core of A5)

A claim has these fields:

| Field | Example | Choices |
|---|---|---|
| Driver | Operating margin | **Model drivers** (A3a): revenue growth, years of high growth, long-term growth, required return, WACC, ROE. **Page 11 ratios** (any of the 32). **Peer-relative** (the multiple against the peer median). **Other**, with a measure you name |
| Target | 17.0 % | a number and its unit |
| By | FY2028 (year to March 2028) | a year end, a quarter or a date |
| Checked against | annual report, segment note | where a reviewer will find the outcome |
| Your sentence | "Margin recovers to 17% as input costs normalise" | at most 40 words |

The app then shows, beside each claim:
- **The model's own value for that driver:**
  - your Base;
  - your Bear and Bull, when saved;
  - the history range (page 11);
  - the peer median (A4).
- **Agreement:** whether the claim **agrees with your own model** (L4). A claim of 17% margin while the Base
  forecast implies 12% is either a mistake or an unmodelled upside. Either way, you are asked to say which.

**Calls and reviews.** A recorded call takes its claims and triggers **from the memo**, with every field kept, so the
3, 6 and 12-month reviews compare the outcome with a stated number and date. A claim whose date has not come yet is
marked "too early" without your having to choose it.

## 4. The checker (rule-based, no AI; settings in `config/memo/memo.yaml`)

| Check | Applies to | Raised when |
|---|---|---|
| **Not checkable** | claims, triggers | no number, or no date (by when) |
| **No date source** | catalysts | an expected date with nowhere it comes from |
| **Not tied to the model** | risks | no Bear driver linked, or no Bear saved at all |
| **Differs from your model** | claims on model drivers and page 11 ratios | the target is outside your own Bear-Bull range for that driver; or, with no scenarios, more than 2 percentage points (or 20%) from Base, and no explanation is written |
| **Vague wording** | every sentence | a word from the list (strong, robust, significant, attractive, well positioned, best-in-class, undervalued, compelling...) in a sentence with no number |
| **Too long** | the whole memo | more than 350 words of your text |

The checker **flags; it never rewrites** (P8). Each flag says what is missing and where to add it.

## 5. The Thesis Auditor gains four rows (J2)

| Rule | Title | Level | Raised when |
|---|---|---|---|
| T19 | Claim or trigger not checkable | material | any claim or trigger without a number or a date |
| T20 | The memo differs from your model | material | a "differs from your model" flag with no explanation |
| T21 | Risks and catalysts without numbers or dates | minor | a risk not tied to the Bear case, or a catalyst without a date source |
| T22 | Opinion written as fact (Standard V(B)) | minor | vague wording, or a memo over the length limit |

As before, material challenges keep the report in DRAFT and block recording a call until answered.

## 6. Where it lives

- **A new page, "Investment memo",** between Module 8 and Module 9. The worked-case guide gains the step "Write the
  memo". Module 9's thesis, catalysts and risks boxes move into it. Their old text is kept and shown as "your earlier
  free text", to copy from, until you write the memo; it is never deleted.
- **The case:** a new part, `case.memo`. It holds the claims, catalysts, risks and triggers, each with its fields and
  the date it was last changed.
- **Report:** the memo becomes **the report's first page**. Each line carries its label (Fact, Estimate or Opinion)
  and a small "checked against" note pointing to the appendix it rests on (scenarios, what the price implies,
  comparables, page 11).
- **Downloads:** the memo can also be downloaded on its own as a one-page PDF.
- **Decision log:** each claim, risk, catalyst and trigger, dated.
- **Recorded call:** the memo is inside the fingerprint.

## 7. What it does not do

- It does not write, suggest or complete a sentence. No AI (J6).
- It does not say whether a claim is right. It says only whether the claim is **checkable** and whether it
  **agrees with your own model**.
- It does not add "buy" or "sell". Your recommendation box is yours (L6). A recorded call still records value
  against price only (F4).

## 8. Curriculum links

- **Reading 17 (communicating valuation results).** A research report should:
  - separate facts from opinions;
  - keep forecasts, valuation and conclusion internally consistent;
  - give enough for a reader to critique the valuation;
  - state the key risks.
  The facts strip, the model check and the risks-to-Bear link put these into practice.
- **Ethics Standard V(B):** fact against opinion, and the risks and limitations.
- **Standard V(A):** a reasonable basis. Every claim must be checkable and tied to the model.
- **Book 5 (portfolio management) later.** When macro inputs arrive (docs/22 M1-M10), a claim's driver can also be a
  macro series (for example "India 10-year yield below 6.5% by March 2027").

## 9. How it is built

| Stage | What |
|---|---|
| **A5a** | The memo page and `case.memo`; the facts strip; structured claims, catalysts, risks and triggers; the checker (not checkable, no date source, not tied, vague wording, length); the report's first page and the one-page PDF; Module 9's old boxes kept as earlier text |
| **A5b** | The model check (claims against Base, Bear, Bull, history and peers); auditor rows T19-T22; recorded calls take structured claims and triggers from the memo; reviews show each claim's target and date and mark "too early" by itself; decision-log entries |

As agreed on 17 December, no new tests are written for either stage. The existing suite runs before each publish.

## 10. Decisions for you

| # | Decision | Recommendation |
|---|---|---|
| L1 | The memo as described: facts printed by the app, opinions in fixed structured parts written by you; one page | Approve |
| L2 | Claims are structured (driver, target, by when, checked against, one sentence); at least 1 and at most 3 | Approve |
| L3 | The checker's rules and limits in section 4: 350 words in all, 40 per sentence, vague-word list, 2 points or 20% tolerance against Base | Approve (thresholds for flags only; changeable in the settings file) |
| L4 | A claim on a model driver must agree with your own Bear-Bull range or Base, or carry an explanation | Approve |
| L5 | Risks must each tie to a saved Bear driver | Approve |
| L6 | Module 9's recommendation box stays (yours, labelled Opinion; Reading 17 reports carry one); the app never fills it, and recorded calls still state value against price only | Approve, or replace it with "value against price" only |
| L7 | Auditor rows T19-T22 (section 5) | Approve, or strike rows |
| L8 | A recorded call takes its claims and triggers from the memo, so a non-practice call needs a memo with at least one claim and one trigger | Approve |
| L9 | The memo is the report's first page and also a one-page PDF | Approve |
| L10 | Build A5a, then A5b, each with its own report | Approve |

## 11. A5a as built (18 December 2026)

**Architecture.**
- **`config/memo/memo.yaml`:** the limits (3 claims; 3 catalysts, risks and triggers each; 350 words; 40 per
  sentence; the A5b tolerances), the units and the vague-word list. The memo prints the file's fingerprint.
- **`evf/memo/memo.py`** (no Streamlit):
  - `case.memo` and its shape;
  - `facts()`, the facts strip: concluded value and range, price, the gap, the primary methods, what the price
    implies, Bear/Base/Bull when saved, and the peers' benchmark and premium;
  - `driver_options()`: the scenario drivers, the 32 page 11 ratios, peers, or other;
  - `bear_options()`: the saved Bear drivers;
  - `difference_options()`: the drivers whose value the price implies;
  - `claim_line()` and `trigger_line()`, which print the structured parts the same way everywhere;
  - `check()`, the checker. Its flags are "not checkable" (no number, or no four-digit year), "no date source",
    "not tied to the model", "vague wording" (only in a sentence with no digit), "too long" and "incomplete".
- **`evf/ui/page_memo.py`:**
  - the page: facts strip; claims, catalysts, risks and triggers as tables; the market difference as a driver
    choice and a text box;
  - the conclusion and recommendation shown from Module 9, with a button to edit them there (stored once);
  - the checker's flags with the word count;
  - the earlier free text;
  - a one-page PDF download.
- **Navigation:**
  - route `memo` in app.py;
  - sidebar button "Investment memo (N flags)";
  - worked-case guide step "Write the investment memo", before the Thesis audit step.
- **Module 9:** keeps the recommendation (labelled yours, Opinion; L6) and the conclusion. The thesis, catalysts and
  risks boxes are replaced by a pointer to the memo, and their earlier text is shown and kept.
- **Report:**
  - `Report.front` holds unnumbered pages before section 1. When the memo has content it is the first page, and in
    the PDF it stands on its own page. A new label, "Opinion", has its own colour.
  - Sections 11 (thesis) and 12 (risks) print the memo's structured parts when the memo has content, and the earlier
    free text otherwise. So old cases print as before.
  - `memo_report()` builds the one-page memo PDF.

**Not in A5a (A5b, as designed):**
- the model check (a claim against Base, Bear, Bull, history and the peers);
- auditor rows T19-T22;
- recorded calls taking structured claims and triggers from the memo;
- reviews showing each claim's target and date;
- decision-log entries.

Until then, memo flags show on the memo page, in the report and in the guide, but do not keep the report in DRAFT.

**Testing.** As agreed, A5a has no tests of its own. The existing 402 tests pass unchanged. A smoke run built the full
report, the memo PDF and the Excel workbook, and rendered the memo page and Module 9, with no errors.

## 12. A5b as built (18 December 2026)

**The model check (L4)** lives in `evf/memo/memo.py`, in `model_view(case, claim)`.
- **A claim on a model driver** (A3a) shows:
  - your Module 7 Base;
  - your Bear and Bull, when saved;
  - the page 11 history range, for revenue growth and ROE;
  - the peer median (A4b), when peers are in use.
- **A claim on a page 11 ratio** shows:
  - the latest year as "Base";
  - the history range;
  - Bear and Bull, when the ratio matches a model driver;
  - the peer median, for the six ratios A4b compares.
- **When a claim "differs from your model":**
  - with Bear and Bull saved, when the target is outside them;
  - otherwise, when it is more than 2 percentage points from Base (percentages), or more than 20% away (other units).
- **A new claim column, "If it differs from your model: why".** A claim that differs and has no explanation is flagged.
- **Units:** a claim in a different unit from its driver is not compared, and the page says so.
- **Where it shows:** on the memo page under each claim, and in the report's memo page as a table, "The analyst's own
  model / Agreement".

**Auditor rows T19-T22** (in `config/audit/rules.yaml`; `auditor._memo`).
- They are raised from the memo checker's flags, and only once the memo has content.
- T19 is not checkable (material); T20 differs from your model without an explanation (material); T21 is a risk not
  tied, or a catalyst with no date source (minor); T22 is vague wording or too long (minor).
- Material ones keep the report in DRAFT and block a call until they are answered.
- The auditor now has 22 rules.

**Recorded calls (L8).**
- `record_call` with no lists given takes the claims and triggers from the memo, with every field.
- The whole memo goes inside the fingerprint: every part, each claim's model view, and the flags at that moment.
- A real call needs at least one claim and one trigger in the memo (`memo_blockers`).
- Practice cases with no memo keep the earlier typed boxes, and calls recorded before A5b read as before
  (`item_text`).

**Reviews.**
- Each claim shows its target, date and where to check.
- A claim whose date has not come yet is pre-marked "too early" (`not_due`), which you can change. A year with no
  full date counts as the end of that calendar year, which is the cautious reading for a fiscal year.

**Decision log** (`log.memo_entries`).
- Each claim, the market difference, each catalyst, risk and trigger, dated.
- A claim that differs without an explanation is OPEN; the other checker flags are flags.
- Recorded calls now list structured claims as their one-line text.

**Testing.** As agreed, A5b has no tests of its own. The existing 402 tests pass. A smoke run did the following,
with no errors:
- raised T19, T20 and T21 on a sample memo;
- recorded a real call from the memo (fingerprint intact, FY2028 claim not due);
- built the report and both PDFs;
- rendered the memo, Module 8, Track record, Decision log and Thesis audit pages.

The review form showed "too early" pre-selected.
