# 21. Stage A3: evidence-based scenarios and what the price implies (design)

> **Status: draft for approval (16 December 2026).** Nothing is built yet. It follows the end-user review you shared
> on 16 December 2026 (section 1). Decisions G1-G9 are in section 9.

## 1. The review, and what it changes

The review asked to **keep the framework but change its objective**:

> Not another AI stock recommendation generator, but a financial research system in which every conclusion is
> **traceable, reproducible and independently challengeable**.

It named one feature as the possible defining one: an **Investment Thesis Auditor** that tries to *disprove* the
conclusion before the report is published.

Most of what exists already points this way:
- **Traceable:** source tags, the decision log, the official check, and "where each figure was read".
- **Reproducible:** frozen data, the app version stamp, and fingerprinted calls.
- **Challengeable:** checks that flag but never correct, and the AI acting only as a critic (doc 17).

What has been missing is the **challenge itself**: nothing yet asks "what would have to be true for this conclusion
to be wrong?" A3 builds the evidence a challenge needs (the Bear case, what the price implies, the break-even value of
each driver). The auditor then uses it (section 7). So A3 is designed as the auditor's foundation, not as
presentation. In line with the review, there is no polishing in this stage.

Every A3 number must meet three tests:

| Test | In A3 |
|---|---|
| **Traceable** | Every Bear, Base and Bull value shows the evidence beside it and your reason. A value outside the evidence is labelled so |
| **Reproducible** | The evidence is computed from the frozen data and your decisions, so the same case gives the same ranges. Scenarios are saved in the case and included in a recorded call's fingerprint |
| **Challengeable** | For each driver the app shows the value at which your conclusion flips (break-even) and what the price implies. A reader can see how far your view is from the market's, and from the evidence |

## 2. What exists today, and why it is not enough

| Today | Problem |
|---|---|
| **Football field and sensitivity grid:** rates moved by ±0.5 and ±1 point, tables by ±10% and ±20% | Mechanical: not tied to the company, its history or the economy (doc 15, section 1) |
| **Tornado:** every input moved by ±10% | A 10% move in the discount rate and a 10% move in a growth rate are not equally likely |
| **"Reading the market"** (Module 8): the growth rate that makes each model equal to the price, all else fixed | Only growth, and only one model at a time. It is not tied to your scenarios, and the report does not use it |
| **Forecast check** (page 11): your growth against the lowest and highest year in history | The right idea, but only for your base inputs, and only as a note |

These stay; they are not wrong. In the report they are relabelled **mechanical sensitivity**, so no one mistakes them
for scenarios.

## 3. A scenario is a coherent set of drivers

**One Bear, one Base and one Bull per case**, shared by all the methods you selected, so that "Bear" means the same
world in the DDM and the FCFF. Each method takes the drivers it uses:

| Driver | Used by | Base comes from |
|---|---|---|
| Near-term growth (g1, or g for a single-stage model) | DDM, FCFE, FCFF, RI | Module 7, unchanged |
| Years of high growth (n) | FCFE, FCFF (two-stage) | Module 7 |
| Long-term growth (g2) | FCFE, FCFF, DDM two-stage | Module 7 |
| Required return on equity (r) | DDM, FCFE, RI | Module 7 |
| WACC | FCFF | Module 7 |
| Return on equity (ROE) | Residual income | Module 7 |

- **The Base is always your Module 7 inputs, never changed by A3.**
- **Bear and Bull are yours:** each value is typed with a reason. A driver you leave empty takes the Base value, and
  the scenario says so ("WACC as Base").
- **Multiples** (until A4) and asset-based methods are shown with their Base value only, labelled "no scenario until
  A4" for multiples.

## 4. The evidence shown beside each driver (shown, never typed in for you)

All of it comes from the frozen data and your earlier decisions, with its source and dates:

| Driver | Evidence |
|---|---|
| Near-term growth | Page 11 history: revenue, earnings per share and dividend per share growth, as lowest, median and highest year. With five years, percentiles would be false precision, so none are shown. Years you marked one-off (C5) or before a break (C6) are left out, and the app says which. Also **sustainable growth** (retention × ROE) for each year |
| Long-term growth | The currency's long-run ceiling (the government bond yield in `growth_limits.yaml`, dated). **Only a ceiling:** no long-run inflation or GDP figure is on file, and none is invented |
| Required return | The CAPM range from A2b: the 5-year and 2-year betas and the adjusted beta, with ±1 standard error. Risk-free rate and equity risk premium with their dates and sources |
| WACC | The A7a proposal, with its cost-of-debt flags (below the risk-free rate, above 20%) |
| ROE | Page 11 ROE history: lowest, median and highest, with the same exclusions |
| Years of high growth | No company history measures this. The box asks for a reason only |
| Peers | **Comes with A4** (shown as an empty row, so the gap is visible) |
| Macro shock (rates +1 point, and so on) | **Comes with A8** (an empty row) |

**Rules for your values (G4):**
- Every Bear and Bull value needs **a reason** (one line).
- A value **outside the evidence range** is allowed but labelled **"beyond the evidence"**. Its reason must say why
  (for example, "the next five years include the new excise regime; no past year had it").
- The label is stored with the value and printed in the report. It is visible, never hidden.

## 5. Consistency checks (flag only; you decide)

| Check | Flags when |
|---|---|
| **Funded growth** | Near-term growth above that scenario's sustainable growth (retention × ROE). Growth must be paid for |
| **Long-term ceiling** | Long-term growth above the currency's bond yield |
| **Defined value** | Growth at or above the required return (a constant-growth value does not exist) |
| **Direction** | Bear not below Base, or Bull not above Base, for a driver (higher growth and a lower discount rate are "better") |
| **Mixed scenario** | A Bear scenario with a Bull-direction driver, or the reverse. Sometimes right (for example, recession: lower growth, lower rates), so it needs a reason |
| **Same driver, same value** | The same driver set differently in two methods of one scenario without a reason |

The checks never change a number. An open flag stays in the report and the decision log.

## 6. What the price implies, and break-even values

**Market-implied expectations** (the analyst's real starting point, doc 15). For each selected method and each
driver, holding the others at Base:
- **Implied value of the driver:** "the price of ₹X implies near-term growth of 14%, or long-term growth of 6.1%, or
  a required return of 9.2%".
- **Your Base against it:** "you assume 9%". The gap is the claim you are making against the market.
- **More than one combination fits the price,** so the app shows one driver at a time and says so. It never presents
  one combination as *the* market view.

**Break-even values** (the challenge hook): the value of each driver at which your conclusion flips, where your
concluded value equals the price. The app then states where that value sits:
- inside or outside the evidence range;
- whether your Bear case already crosses it.

For example: *"Your conclusion (value 12% above price) fails if long-term growth is below 4.1%. That is inside your
Bear range and inside the evidence."*

The solver already exists (`registry.solve_for`); A3 extends it to every driver and every selected method.

**Probabilities (G6) are optional:**
- You set them and justify them.
- Without them there is **no blended value**.
- With them, the probability-weighted value is shown **next to** the Base, never instead of it.
- Values across methods are **never averaged** (the original rule).

## 7. The Investment Thesis Auditor (proposed as its own stage, A9; not built in A3)

**What it would do.** Before a report can be marked final, the auditor tries to disprove the conclusion and lists
each **challenge**. You must answer each one: **rebut** it with evidence, or **concede** it and change the case. The
report prints every challenge and every answer, including the conceded ones.

**Challenges it can raise from what A3 and the earlier stages provide:**
1. **The market disagrees:** the price implies X; your Base assumes Y. What evidence says the market is wrong?
2. **The conclusion is fragile:** it flips at a driver value inside the evidence or inside your own Bear case.
3. **Thin evidence:** an input is still an illustrative assumption, has no note, or is "beyond the evidence".
4. **Unfunded or impossible growth:** the consistency checks of section 5.
5. **Data you did not check:** unofficial figures, lines not in the official check, open flags (C1-C10).
6. **Stale inputs:** dates far apart (C9), or an old price.
7. **One method only:** the conclusion rests on one model, or the methods disagree widely.
8. Later, from A4 and A5: **a premium to peers without a reason**, and **claims with no number or date**.

**Rule-based first.** Every challenge comes from a rule and a number, so it is itself traceable and reproducible. An
optional AI critic could add counter-arguments later, labelled as AI, as a critic only, never writing the thesis
(doc 17). That is a separate decision when the auditor is designed.

**Why after A3.** Challenges 1 and 2, the most valuable ones, need A3's implied expectations and break-even values.
The first auditor can work with A3 and what exists now, and grows as A4 and A5 arrive. See G9 for where it goes in
the order.

## 8. How it is built, in sub-stages (no change of architecture)

| Sub-stage | Content | Proof |
|---|---|---|
| **A3a** Scenarios | Drivers, evidence panel, your Bear and Bull values with reasons, "beyond the evidence" labels, consistency checks, values per method per scenario. Stored in the case, in the decision log and in a recorded call. Report appendix | Tests on every practice case and on the real ITC case: each value has evidence or a reason; the checks fire on invented bad inputs |
| **A3b** Implied and break-even | The price-implied value of each driver per method, and break-even values with their position against the evidence and your Bear case. Module 8 shows them beside your conclusion | Tests: implied values reproduce the price (to the cent); break-evens flip the conclusion exactly |
| **A3c** Charts and report | The football field shows Bear, Base and Bull per method; the mechanical sensitivity is relabelled and kept. Report: the scenario table, evidence ranges, implied values, break-evens | Report tests; browser check |

- **Where:** a new section in Module 7 after the inputs ("Scenarios"), and Module 8's "Reading the market" extended.
- **Code:** a new `evf/scenarios/` package (no Streamlit), using `registry.run` and `solve_for` and the page 11 ratios.
- **Nothing is fetched:** A3 works on the frozen data, and on typed history for cases without live data.

## 9. Decisions for you

| # | Decision | Recommendation |
|---|---|---|
| G1 | **Adopt the review's objective** as the product's purpose: every conclusion traceable, reproducible and independently challengeable; not a recommendation generator. It is recorded in the docs now; the README and app wording change later (no polishing now) | Approve |
| G2 | One Bear, Base and Bull per case, shared by all selected methods. Base = Module 7 inputs, never changed | Approve |
| G3 | Evidence is **shown** beside each box. Bear and Bull are **typed by you**; the app does not pre-fill them, consistent with "growth rates are never filled in" | Approve (the alternative, a one-click "use the evidence low/high", is quicker but makes the history the default view) |
| G4 | Every Bear/Bull value needs a reason; a value outside the evidence is allowed and labelled "beyond the evidence" | Approve |
| G5 | The consistency checks of section 5 flag only | Approve |
| G6 | Probabilities optional; no blended value without them; with them, shown next to the Base, never instead; never averaged across methods | Approve |
| G7 | Implied values one driver at a time, with the statement that other combinations also fit; break-even values for every driver | Approve |
| G8 | Build A3a, then A3b, then A3c, each with its own report | Approve |
| G9 | **Investment Thesis Auditor as stage A9.** Design it right after A3b (it needs implied values and break-evens), before A4. It is then refined as A4 and A5 add peers and structured claims | Approve the stage and the position; its design comes for approval separately |

**Unchanged rules:** nothing fabricated (no inflation or GDP figure invented for the ceiling); no critical value
without your confirmation or an "unresolved" label; checks flag and never correct; no mechanical averaging; nothing
enters the case without a click.

## 10. A3a as built (16 December 2026)

G1-G9 approved on 16 December 2026. A3a is built; A3b (implied values and break-evens) and A3c (charts and report)
follow.

**Where.** Module 7, a new section "Scenarios" after the adjustments. Code in `evf/scenarios/scenarios.py` (no
Streamlit); page in `evf/ui/page_scenarios.py`. The values are stored in the case (`scenarios`), so Save case keeps
them.

**Drivers and how they map to each method's inputs.**

| Driver | Inputs |
|---|---|
| Near-term growth | g1 of the two-stage DDM, FCFE and FCFF |
| Years of high growth | n of the same |
| Long-term growth | g2 of the two-stage models and the explicit-forecast modes; **g of the Gordon DDM and of residual income** |
| Required return on equity | r of the DDM, FCFE and residual income |
| WACC | FCFF |
| ROE | residual income |

One refinement of section 3: a single-stage growth rate (Gordon DDM, residual income) applies forever, so it is
treated as long-term growth and held to the ceiling, not as near-term growth.

**Evidence** (shown, never filled in):
- **Growth.** Revenue, EPS, DPS and sustainable growth on page 11: lowest, median and highest year.
- **ROE.** Page 11's ROE, in the same form.
- **Years left out.** Years marked under C5 and C6 are left out and named.
- **Long-term growth.** The dated ceiling from `growth_limits.yaml`, as a ceiling only.
- **Required return.** CAPM with the 5-year beta, plus and minus one standard error, the adjusted beta and the 2-year
  beta.
- **WACC.** The A7a proposal, with the cost of equity across that range (same weights and cost of debt).
- **Without the data.** With no history or no frozen data, the box says "a reason only". No range is invented.

**Saving.**
- Nothing enters the case without the "Save scenarios" click.
- Every value needs a reason. If any is missing, nothing is saved and the message names each missing one.
- Years must be a whole number from 0 to 50; percents must be between -50 and 100.
- Each value is stored with:
  - its "beyond the evidence" label;
  - the evidence range at the time;
  - the time it was set, kept until the value or reason changes.

**Values.**
- Value per share for Bear, Base and Bull for every method, after Module 7's adjustments where they apply.
- Multiples, asset-based, liquidation and sum-of-the-parts show Base only; multiples are labelled "until A4".
- Never averaged across methods.

**Checks** (flag only):
- **Funded growth:** near-term growth above median retention × ROE. The scenario's own ROE is used when it sets one.
- **Long-term ceiling:** long-term growth above the ceiling.
- **Defined value:** long-term growth not below r, or below the WACC for FCFF.
- **Direction:** Bear better than Base, or Bull worse. The analyst's reason is quoted, since it can be right.
- **Scenario order:** a method's Bear value above its Base, or its Bull value below.
- **Same driver, same value:** different Bases for one driver across methods.
- **Base beyond the evidence:** a Module 7 value outside the evidence.

**Two refinements of section 5:**
- The "direction" and "mixed scenario" checks are one check, and it quotes the reason.
- A Bear or Bull is flagged only for values it sets itself, so it does not repeat every Base flag.

**Traceable and reproducible.**
- **Decision log.** Each value is an entry with its reason and time. The flags are entries marked "FLAG (computed
  now, flag only)": not open, and not counted as undated.
- **Report.** An appendix "Scenarios (Bear, Base, Bull)" when at least one value is saved.
- **Recorded call.** The values, reasons, labels, values per method and flags are kept in the call, inside its
  fingerprint. Calls with no scenarios keep their earlier shape.
- **Guide.** The worked-case guide gains a "Scenarios" step.

**Proof.** `tests/test_scenarios.py` (22 tests):
- the evidence equals the page 11 ranges and the CAPM range from the frozen data;
- a scenario's value equals the model run directly with the same inputs;
- Base is never changed;
- each check fires on invented bad inputs, and a coherent scenario raises none;
- the scenarios survive save and load, and reach the log, the report and the call's fingerprint;
- the Module 7 page renders and saves.

The full suite is 364 tests, and the four check scripts are unchanged.

**Not done in A3a:** probabilities (G6) come with A3c. Implied values and break-evens are A3b. The football-field
chart still shows the mechanical ranges until A3c.

## 11. A3b as built (17 December 2026)

**Where.** Module 8, "Reading the market (R17 p3): what the price implies". This replaces the old growth-only table.
The report gains an appendix, "What the price implies, and break-even values", for every case with a market price
and a method that has a growth, duration, return, WACC or ROE input. Code: `evf/scenarios/implied.py` (no
Streamlit), using `registry.solve_for`.

**What it shows**, for each selected method and each driver it uses, holding the other inputs at Base:
- **The driver value at which the method's value equals the price.** This is after Module 7's adjustments, so the
  value the method reports is the one that equals the price.
- **Years of high growth** are solved as the first whole year at which the value crosses the price.
- **No fit.** With no value inside the model's limits, it says so. For example, long-term growth is searched only
  below the required return or WACC.
- **The same number is the method's break-even:** where its verdict (above or below the price) flips. It is found as
  a reverse stress test (docs/22 M5).
- **"Your Base minus break-even":** how far your input is from that point.
- **Against the evidence:** inside it, beyond it, or no evidence on file.
- **Your scenarios:** whether the case on the other side of the price already reaches it (Bear when the Base is
  above the price, Bull when below), or that none is saved yet.
- **The challenge in words,** for the primary methods:
  - your concluded value against the price;
  - where each verdict flips;
  - which break-evens lie inside the evidence ("the evidence alone does not rule out the market's view").
- **The equity risk premium the price implies** (docs/22 M1): (implied required return − risk-free) ÷ your chosen
  beta, beside the premium the case uses. It appears only when the case has frozen beta data and a chosen beta;
  otherwise nothing is assumed.

**Stated on the page and in the report:**
- one driver at a time;
- many combinations fit the same price, so none is "the" market's view (G7).

**Proof.** `tests/test_implied.py` (14 tests):
- Case s1's Gordon model gives g = 2.42/54 = 4.48%, which matches the hand calculation.
- Every implied value, put back into its model, reproduces the price, for all five practice cases with drivers.
- The years break-even is the first whole year that crosses the price.
- Adjustments are respected.
- "No solution" is said plainly.
- The scenario text follows saved Bear values.
- The premium needs a chosen beta.
- The report and the Module 8 panel render.

**Changes to existing tests.**
- Three tests that count appendix numbers were updated for the new appendix.
- One track-record test had a fixed date ("today" 16 March 2027) that became wrong when the calendar moved past 16
  December. It now takes the due date from the call itself. This was a fault in the test, not the app.

The full suite is 378 tests, and the four check scripts are unchanged.
