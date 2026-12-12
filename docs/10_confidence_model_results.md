# Management confidence model: Stage S2 results

Generated 2026-12-12 12:41 by `tools/run_confidence_check.py` (double-click `run_confidence_check.bat`). Do not edit by hand. Design: [09_management_confidence_design.md](09_management_confidence_design.md).

All text below is **fictional**. The scores describe language only: how certain, specific and direct the words are, never intent or honesty.

## 1. Worked example from the design (section 5)

*Question:* What growth do you expect next year, and how much of it is already in the order book?

| Answer | Words | Boosters | Hedges | Non-answers | Figures | C1 | C2 | C3 | C4 | Index | Band |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 26 | 2 | 0 | 0 | 6 | +20.0 | +15.0 | +4.3 | +0.0 | **89.3** | Confident language |
| | words found: booster *will*; figure *6%*; figure *8%*; figure *2027*; figure *14%*; booster *already*; figure *80%*; figure *next year's* | | | | | | | | | | |
| B | 29 | 0 | 5 | 1 | 0 | -20.0 | +0.0 | -10.0 | -15.0 | **5.0** | Cautious or indirect language |
| | words found: hedge *a bit*; nonanswer *early to say*; hedge *think*; hedge *could*; hedge *possibly*; hedge *see how things develop* | | | | | | | | | | |

## 2. Labelled practice set (30 fictional answers)

**29 of 30 answers (97%) land in the band a person gave them. Gross errors (confident read as cautious, or the reverse): none.**

The answers and labels were written before the model was first run ([tests/confidence_labelled.yaml](../tests/confidence_labelled.yaml)) and were not changed afterwards.

**Run history (kept honest).**
- First run: 28 of 30. **C08** missed because *"the 15th of May"* was read as the hedge *may*. **M09** was scored *cautious* (labelled *mixed*).
- Fix: a general rule that *may* right after *in / of / by / until ...* or next to a number is the month (`may_as_month_after` in `config/nlp/confidence.yaml`). This change was made **after** seeing the first run, so the current score on this set is slightly flattering.
- M09 was left as a miss. The answer never uses the question's key words (*pricing, model, revenue*) and has three hedges, so *cautious* is a defensible reading. The disagreement is about labels, not a bug.

| Labelled → scored | confident | mixed | cautious |
|---|---|---|---|
| **confident** | 10 | 0 | 0 |
| **mixed** | 0 | 9 | 1 |
| **cautious** | 0 | 0 | 10 |

| ID | Label | Model | Agree | Index | C1 | C2 | C3 | C4 | Boost/Hedge/Non-ans/Fig |
|---|---|---|---|---|---|---|---|---|---|
| C01 | confident | confident | yes | 77.4 | +9.1 | +15.0 | +3.3 | +0.0 | 1/0/0/4 |
| C02 | confident | confident | yes | 79.8 | +18.2 | +15.0 | -3.3 | +0.0 | 2/0/0/7 |
| C03 | confident | confident | yes | 88.3 | +20.0 | +15.0 | +3.3 | +0.0 | 3/0/0/5 |
| C04 | confident | confident | yes | 75.0 | +20.0 | +15.0 | -10.0 | +0.0 | 3/0/0/3 |
| C05 | confident | confident | yes | 81.7 | +20.0 | +15.0 | -3.3 | +0.0 | 2/0/0/4 |
| C06 | confident | confident | yes | 73.2 | +18.2 | +15.0 | -10.0 | +0.0 | 2/0/0/4 |
| C07 | confident | confident | yes | 82.1 | +11.1 | +15.0 | +6.0 | +0.0 | 1/0/0/5 |
| C08 | confident | confident | yes | 70.0 | +0.0 | +15.0 | +5.0 | +0.0 | 0/0/0/4 |
| C09 | confident | confident | yes | 78.8 | +18.8 | +15.0 | -5.0 | +0.0 | 2/0/0/3 |
| C10 | confident | confident | yes | 90.0 | +20.0 | +15.0 | +5.0 | +0.0 | 3/0/0/4 |
| M01 | mixed | mixed | yes | 58.3 | -10.0 | +15.0 | +3.3 | +0.0 | 1/2/0/3 |
| M02 | mixed | mixed | yes | 53.3 | -15.0 | +15.0 | +3.3 | +0.0 | 0/2/0/2 |
| M03 | mixed | mixed | yes | 57.8 | +0.0 | +11.1 | -3.3 | +0.0 | 1/1/0/1 |
| M04 | mixed | mixed | yes | 52.8 | -8.8 | +15.0 | -3.3 | +0.0 | 0/1/0/4 |
| M05 | mixed | mixed | yes | 53.9 | -9.1 | +15.0 | -2.0 | +0.0 | 1/2/0/3 |
| M06 | mixed | mixed | yes | 48.3 | -20.0 | +15.0 | +3.3 | +0.0 | 0/4/0/3 |
| M07 | mixed | mixed | yes | 63.0 | +0.0 | +15.0 | -2.0 | +0.0 | 1/1/0/2 |
| M08 | mixed | mixed | yes | 57.5 | +0.0 | +10.8 | -3.3 | +0.0 | 0/0/0/1 |
| M09 | mixed | cautious | **no** | 35.0 | -20.0 | +15.0 | -10.0 | +0.0 | 0/3/0/2 |
| M10 | mixed | mixed | yes | 61.7 | +0.0 | +15.0 | -3.3 | +0.0 | 0/0/0/3 |
| X01 | cautious | cautious | yes | 18.6 | -10.7 | +14.3 | -5.0 | -30.0 | 0/1/2/1 |
| X02 | cautious | cautious | yes | 20.0 | -20.0 | +0.0 | -10.0 | +0.0 | 0/4/0/0 |
| X03 | cautious | cautious | yes | 0.0 | -10.3 | +0.0 | -10.0 | -30.0 | 0/1/2/0 |
| X04 | cautious | cautious | yes | 5.0 | -20.0 | +0.0 | -10.0 | -15.0 | 0/3/1/0 |
| X05 | cautious | cautious | yes | 20.0 | -20.0 | +0.0 | -10.0 | +0.0 | 1/4/0/0 |
| X06 | cautious | cautious | yes | 19.7 | -10.3 | +0.0 | -5.0 | -15.0 | 1/2/1/0 |
| X07 | cautious | cautious | yes | 11.7 | -20.0 | +0.0 | -3.3 | -15.0 | 0/3/1/0 |
| X08 | cautious | cautious | yes | 20.3 | +10.3 | +0.0 | -10.0 | -30.0 | 1/0/2/0 |
| X09 | cautious | cautious | yes | 20.0 | -20.0 | +0.0 | -10.0 | +0.0 | 0/6/0/0 |
| X10 | cautious | cautious | yes | 25.0 | -20.0 | +0.0 | -5.0 | +0.0 | 0/6/0/0 |

## 3. Fictional sample call (`config/nlp/sample_transcript.txt`)

### Speakers found

| Speaker | Role | Why | Turns | Words |
|---|---|---|---|---|
| Operator | Operator | named 'Operator' | 7 | 118 |
| Lena Brooks | Management | listed under management in the participants list | 1 | 70 |
| Dana Whitfield | Management | listed under management in the participants list | 5 | 205 |
| Rohan Mehta | Management | listed under management in the participants list | 4 | 134 |
| Tom Alvarez | Analyst | listed under analyst in the participants list | 2 | 31 |
| Priya Nair | Analyst | listed under analyst in the participants list | 1 | 25 |
| Marcus Feld | Analyst | listed under analyst in the participants list | 1 | 14 |
| Elena Sousa | Analyst | listed under analyst in the participants list | 1 | 14 |

### Summary

- Prepared and closing remarks: **76.8** (Confident language), 204 words; C1 +11.8, C2 +15.0, C4 +0.0.
- Q&A, mean of 4 scored answers: **36.5**.
- Gap (Q&A minus remarks): **-40.3** points.
- Answers to revisit: Q3, Q4.
- Answer 5 is too short to score.
- 1 paragraph of legal boilerplate (safe-harbour / non-GAAP) was left out and not scored.

| Q | Analyst | Answered by | Words | Index | Band | C1 | C2 | C3 | C4 | Key words used |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Tom Alvarez | Dana Whitfield | 37 | 86.2 | Confident language | +16.2 | +15.0 | +5.0 | +0.0 | 6 of 8 |
| 2 | Tom Alvarez | Rohan Mehta | 42 | 40.7 | Mixed | -14.3 | +15.0 | +5.0 | -15.0 | 3 of 4 |
| 3 | Priya Nair | Dana Whitfield | 23 | 0.0 | Cautious or indirect language | -13.0 | +0.0 | -10.0 | -30.0 | 0 of 6 |
| 4 | Marcus Feld | Rohan Mehta, Dana Whitfield | 47 | 18.9 | Cautious or indirect language | -12.8 | +0.0 | -3.3 | -15.0 | 2 of 6 |
| 5 | Elena Sousa | Rohan Mehta | 3 | - | too short to score (under 15 words) | +0.0 | +0.0 | - | +0.0 | 0 of 6 |

## 4. What these results do and do not show

- They show the rules work **as designed** on clear, fictional examples, and that the transcript reader finds speakers, roles, Q&A pairs and boilerplate correctly in a standard layout.
- They do **not** measure accuracy on real earnings calls: no labelled set of real calls was used. Weights are starting values, not estimated from data.
- Scores mean most when compared with the **same company's** earlier calls or the same speaker.
