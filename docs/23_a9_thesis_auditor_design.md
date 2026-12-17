# 23. Stage A9: the Investment Thesis Auditor (design)

> **Status: J1-J9 approved 17 December 2026; A9a and A9b built (sections 10 and 11).**
> - **Origin:** the end-user review of 16 December ("an auditor that attempts to disprove the recommendation before
>   the report is published").
> - **Approved before this:** G9 (docs/21) placed it here, after A3b and before A4. H5 (docs/22) added the Ethics
>   checks.
> - **Decisions:** J1-J9 in section 9.

## 1. What it is

The auditor **tries to disprove your conclusion** before the report can be final. It lists **challenges**. Each
challenge:
- comes from a **written rule** applied to **the case's own numbers**;
- says **what would make your conclusion wrong**;
- asks **one question**.

You answer each challenge in one of two ways:
- **Rebut:** give the evidence that it does not apply, with its source.
- **Concede:** accept it, and say what you changed (or will change) in the case.

The report prints **every challenge and every answer, conceded ones included**. A reader then sees not only your
conclusion but what was thrown at it and how it held up. That makes the conclusion **independently challengeable**:
anyone can rerun the same rules on the saved case and get the same challenges.

**What it is not:**
- not a second opinion;
- not a score;
- not a recommendation.

It never changes a number, never decides for you, and never says "buy" or "sell".

## 2. Where it lives

- **A new sidebar page, "Thesis audit",** placed after Module 8. It shows a short summary first ("4 challenges: 2
  material unanswered, 1 rebutted, 1 conceded"), then each challenge with its numbers, its source and the answer
  boxes.
- **Module 8** shows the count and a button to the page.
- **The worked-case guide** gains the step "Answer the auditor's challenges".

## 3. The challenges (rule-based; each traceable to a rule and a number)

**Material** challenges hold the report in draft (J4). **Minor** ones are printed but do not hold anything. Limits in
*italics* are settings in a config file (`config/audit/rules.yaml`), proposed in J3.

| ID | Challenge | Fires when | Comes from | Level |
|---|---|---|---|---|
| **T1** | **The market disagrees.** "At today's price the market implies near-term growth of 12.2%; you assume 18.0%. What evidence says the market is wrong?" | A market price exists and the conclusion differs from it by more than *5%* | A3b, primary method; the driver furthest from its break-even in the evidence's terms | Material |
| **T2** | **Fragile conclusion.** "Your conclusion flips at long-term growth 2.4%, inside the evidence (at most 4.9%)." | A primary method's break-even lies inside the evidence | A3b | Material |
| **T3** | **Your own Bear case disagrees.** "Your own Bear case already gives a value below the price." | The saved scenario on the other side of the price reaches it | A3a, A3b | Material |
| **T4** | **No downside tested.** "No Bear case is saved, so nothing tests what could go wrong." | A value above the price with no Bear case (or below it with no Bull case) | A3a | Material |
| **T5** | **Impossible or unfunded growth.** Growth above sustainable growth, above the long-run ceiling, or not below the required return | Any A3a check of those kinds, Base or scenario | A3a checks | Material |
| **T6** | **Beyond the evidence.** "Base near-term growth 18% is beyond the evidence (6.1% to 17.9%)." | A Base or scenario value outside the evidence | A3a | Material for a Base value of a primary method; minor otherwise |
| **T7** | **Thin reasons.** "The reason for Bear WACC is 2 words." | A judgement's reason or note is shorter than *8 words*, or repeats another reason word for word | Decision log | Minor |
| **T8** | **Teaching values still in use.** | An input is still an illustrative assumption | Existing draft rule | Material |
| **T9** | **Data you did not check.** Company data with no official check; official-check choices open; open flags (C1-C10) | Company data frozen and any of these | A2c, A2b | Material |
| **T10** | **Stale or out-of-order dates.** The price is more than *30 days* older than today. Or, for a recorded call, an input dated after the call (look-ahead, docs/22 M7) | Dates in the case and the data stamp | Module 1, data stamp | Material |
| **T11** | **One method, or methods far apart.** Only one method valued, or the highest and lowest values differ by more than *50%* of the lowest | Module 7 results | Analysis | Material for one method; minor for the spread |
| **T12** | **Currency mismatch.** The required return or WACC is in a different currency from the cash flows (docs/22 M8) | Module 1 currency against the frozen data's currency, and check C1's decision | A2b C1 | Material |
| **T13** | **Ethics V(A) and V(B): reasonable basis and fact versus opinion.** No written rationale for the conclusion, or a conclusion text with no figure or source | Module 8 | Ethics Standards (docs/22 section 4) | Material |
| **T14** | **Ethics: disclosure.** "Do you, or anyone the report is for, hold or trade this stock? Say so in the report." | Always, once per case | Ethics Standards (docs/22 section 4) | Material (a one-line answer is enough) |

**To come with later stages:**
- **A4:** a premium or discount to peers with no stated reason.
- **A5:** memo claims with no number or date.
- **A8:** a macro event the case ignores.

Each is a new row; the mechanism stays the same.

## 4. Answers

**A rebuttal** needs two things:
- **Evidence:** at least *15 words*, saying what the market or the rule misses.
- **A source:** a document, page, link or dataset with its date.

**A concession** needs **what you changed**. For example: "lowered Base growth to 14% in Module 7". The auditor reruns
on the next visit. If the challenge no longer fires, it is marked **resolved by the change** and stays in the record.

**A changed challenge is asked again.** Each answer is stored with a fingerprint of the challenge's numbers. If the
numbers move (you change an input, the price changes), the old answer is marked **"answered for earlier numbers"**
and shown with the new numbers to answer again. It is never silently carried over.

**Answers are added, never edited.** A new answer is added on top; the earlier one stays in the record with its date.
This works like call reviews (docs/20 F5).

## 5. What it holds back (J4, J5)

- **The report stays "DRAFT"** while any material challenge is unanswered. The existing draft reasons gain "N
  material challenges unanswered (Thesis audit)".
- **Recording a call** (A7b) needs every material challenge answered. That is when it matters most: a call is
  frozen. A minor challenge never blocks anything.
- **Nothing else is held back.** You can always see every number and every page.

## 6. Traceable and reproducible

- **Stored** in the case as `audit`: the answers only. The challenges are recomputed from the case, so the same
  saved case always gives the same challenges.
- **Decision log:** each answer is an entry (rebutted or conceded, with its date). An unanswered material challenge
  is an **OPEN** entry.
- **Report appendix "Thesis audit":**
  - a table with every challenge, its rule, its numbers, the answer and its date, and its state (unanswered,
    rebutted, conceded, resolved by the change, or answered for earlier numbers);
  - a line naming the rules file and its fingerprint, so a reader knows which rules were applied.
- **Recorded call:** the challenges and answers at that moment go into the call's fingerprint.

## 7. Rules first; AI later and only as a critic (J6)

- **In A9, every challenge comes from a rule.** That keeps it reproducible and checkable: the same case gives the
  same challenges, and the rule is written down.
- **An AI critic could come later** as a separate decision. It would be:
  - labelled as AI and never material;
  - shown as "counter-arguments to consider";
  - unable to write your thesis or answers (doc 17's rule: the AI acts only as a critic).

## 8. How it is built

| Sub-stage | Content | Proof |
|---|---|---|
| **A9a** | `evf/audit/` package (no Streamlit): the rules T1-T14 read from `config/audit/rules.yaml`, challenge fingerprints, answers, states. The "Thesis audit" page. The draft reason and the call blocker | Tests: each rule fires on an invented case and stays quiet on a clean one; changed numbers re-ask; answers are added, never replaced; the report stays draft and the call is blocked until material challenges are answered |
| **A9b** | Report appendix, decision log entries, recorded-call fingerprint, guide step, Module 8 summary | Tests: save and load keep the answers; the appendix lists every challenge and answer; a call's fingerprint breaks if an answer is edited |

## 9. Decisions for you

| # | Decision | Recommendation |
|---|---|---|
| J1 | The auditor as described: rule-based challenges, each answered by rebuttal (evidence and source) or concession (what changed); all printed, conceded ones included | Approve |
| J2 | The catalogue T1-T14 (section 3), with A4, A5 and A8 adding rows later | Approve, or strike rows you disagree with |
| J3 | The starting limits, kept in a settings file and printed in the report: conclusion vs price gap 5% (T1); reasons under 8 words (T7); price older than 30 days (T10); methods more than 50% apart (T11); rebuttal at least 15 words with a source | Approve (these are flags' thresholds, not valuation inputs; you can change them later) |
| J4 | Material challenges unanswered keep the report marked DRAFT | Approve |
| J5 | Recording a call needs every material challenge answered | Approve |
| J6 | No AI in A9; an AI critic is a later, separate decision, as a labelled critic only | Approve |
| J7 | A changed challenge (its numbers moved) is asked again; old answers stay in the record, never edited | Approve |
| J8 | T14 (disclosure of holdings) asked once per case; the answer is printed in the report | Approve |
| J9 | Build A9a, then A9b, each with its own report, before A4 | Approve |

## 10. A9a as built (17 December 2026)

**Code.**
- `evf/audit/auditor.py` (no Streamlit): the rules T1-T14, challenge fingerprints, answers and states.
- `config/audit/rules.yaml`: titles, levels, questions and the J3 limits. It is validated on load, and its
  fingerprint is kept for the report (A9b).
- `evf/ui/page_audit.py`: the page, opened from the sidebar button "Thesis audit (N open)".

**How each rule reads the case.**

| Rule | What it reads |
|---|---|
| T1 | Module 8's point estimate against the price, with A3b's implied values for the primary methods |
| T2, T3, T4 | A3b's rows for the primary methods: break-evens inside the evidence, and the scenario on the other side of the price (crossing it, or not saved) |
| T5 | The A3a checks "funded", "ceiling" and "defined" |
| T6 | "Base beyond the evidence" (material when a primary method uses the driver) and saved Bear/Bull values labelled beyond the evidence (minor) |
| T7 | Decision-log reasons for method overrides, Module 7 judgements and adjustments, scenarios, Company data proposals and the conclusion: reasons under 8 words, missing notes, and the same reason given for different choices |
| T8 | The existing illustrative-inputs rule |
| T9 | Company data frozen but not compared with official figures, official-check choices open, or flags undecided |
| T10 | Price older than 30 days or undated; for recorded calls, a price date or fetch time after the call (look-ahead) |
| T11 | One valued method (material); values more than 50% apart (minor) |
| T12 | Module 1 currency missing (minor) or different from the frozen price currency (material) |
| T13 | A point estimate with no rationale, or a written conclusion with no figure |
| T14 | Always; answered with a plain disclosure |

**Keys and fingerprints.**
- Each challenge has a key (rule and subject, for example "T2|ddm"). The key stays the same while the numbers move.
- Each challenge also has a fingerprint of its key and text. The text carries the numbers, so the fingerprint
  changes when they do.
- To make the subjects stable, A3a's check flags gained a "subject" (method or driver).

**Answers.**
- **Added to `case.audit["answers"]`, never replaced.** The latest answer for a key counts.
- **Rebut:** evidence of at least 15 words and a source.
- **Concede:** what changed.
- **T14:** a plain answer.

**States.**
- Unanswered.
- Answered for earlier numbers (the fingerprint differs): asked again.
- Rebutted, conceded or answered.
- Answers to challenges no longer raised are listed as "resolved by the change" (conceded) or "no longer raised".

**What it holds back.**
- **The report:** draft reason "N material challenges unanswered (Thesis audit)" (J4).
- **Recording a call:** a blocker naming the count (J5).
- Minor challenges never block anything.

**Speed.** The settings pack is passed in, not re-read. A review takes about 0.01 s per practice case, so the
sidebar count costs almost nothing.

**Proof.** `tests/test_audit.py` (19 tests):
- each rule fires on an invented or practice case with its own numbers, and stays quiet when the cause is removed;
- the rules file is validated;
- the answer rules hold, and answers are added, never replaced;
- moved numbers re-ask, and resolved challenges stay on record;
- answers survive save and load, and the challenges reproduce;
- the draft label and the call blocker work, and minor challenges never block;
- nothing changes a number;
- the page saves an answer.

The call-recording tests now answer the auditor first (`answer_all` in `tests/test_track_record.py`). The full suite
is 397 tests, and the four check scripts are unchanged.

**A9b (next):**
- the report appendix "Thesis audit" (every challenge and answer, the rules file's fingerprint);
- decision-log entries;
- challenges and answers inside a recorded call's fingerprint;
- the guide step and the Module 8 summary.

## 11. A9b as built (17 December 2026)

- **Report appendix "Thesis audit"** (every report):
  - the rules file's fingerprint and the limits;
  - the counts;
  - a table of every challenge with its level, numbers, state, latest answer (evidence and source, or what changed)
    and date;
  - a second table of earlier challenges no longer raised: "resolved by the change" when conceded.
- **Decision log** (area "Thesis audit"):
  - every answer ever given, dated, marked current, superseded by a later answer, answered for earlier numbers,
    resolved by the change, or no longer raised;
  - each open material challenge as an OPEN entry;
  - each open minor one as a flag, which is not counted as open or undated.
  - The auditor's own T7 rule reads the log without these entries (`decision_log(..., with_audit=False)`), so the
    two never call each other in a loop.
- **Recorded call:** `audit` holds the rules fingerprint, the limits, every challenge with its state and latest
  answer, and those no longer raised. All of it is inside the call's fingerprint, so editing an answer afterwards
  breaks it.
- **Worked-case guide:** the step "Answer the auditor's challenges" before recording.
- **Module 8:** a summary line (warning while material challenges are open) and a button to the page, above
  "Record this call".

**Proof.** 5 more tests in `tests/test_audit.py`:
- the log shows superseded and current answers and open and minor items, and adds no undated entries;
- the appendix carries the fingerprint, a rebuttal with its source, unanswered items and T14;
- resolved challenges stay in the report;
- a call's fingerprint breaks when an answer is edited;
- the guide step and the Module 8 summary and button work.

Existing tests updated:
- appendix numbers, since every report now has the audit appendix;
- the empty-case log test, which now allows the minor "no currency" flag.

The full suite is 402 tests.
