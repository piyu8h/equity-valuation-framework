# Equity Valuation Intelligence Framework

A guided, beginner-friendly app for CFA Level II **Reading 17, "Equity Valuation: Applications and Processes"** (LOS 17.a-h).
It walks you through the five-step valuation process one question at a time and recommends valuation methods with
transparent, rule-by-rule reasoning. It then runs the methods you choose, helps you interpret the results and writes a
14-section research report (PDF, Excel or Markdown).

> Educational tool. Not investment advice. Practice cases use invented companies and numbers.

---

## 1. Start the app on Windows (no coding needed)

| Step | What to do | How often |
|---|---|---|
| 1 | Double-click **`setup_windows.bat`**. If Python is missing, it offers to install Python 3.12 for you. It then installs the app's libraries (a few minutes, needs internet). | Once |
| 2 | Double-click **`run_app.bat`**. A black window opens, and a few seconds later your browser opens at `http://localhost:8501`. | Every time |
| 3 | When you have finished, close the black window. That stops the app. | Every time |

The setup puts a private copy of the libraries in `%LOCALAPPDATA%\EquityValuationFramework\venv`. It does not change
other programs. To remove everything, delete that folder and this project folder.

**On a Mac or Linux:** install Python 3.12, then in a terminal opened in this folder run
`python3 -m venv .venv`, `.venv/bin/pip install -r requirements.txt` and `.venv/bin/streamlit run app.py`.

---

## 2. Using the app

| Module | Reading 17 process step | What happens |
|---|---|---|
| 1. Valuation objective | 1. Understand the business | Purpose, ownership interest, audience, market price |
| 2. Understand the business | 1 | Business model, life cycle, dividends, cash flow, leverage, distress screen |
| 3. Valuation assumptions | 1 | Going concern vs liquidation, definition of value, perspective (minority or controlling) |
| 4. Industry & competition | 1 | Porter's five forces with evidence, strategy and execution |
| 5. Financial statement quality | 1 | Checklist: No concern / Potential warning / Significant / Insufficient information. Never infers misconduct. |
| 6. Methodology selection | 3. Select the model | Every method is scored on **C**ompany fit, **D**ata, **P**urpose. Every point comes from a visible rule. Overrides need a written reason. |
| 7. Valuation execution | 2 + 4. Forecast and value | Calculators for DDM, FCFE, FCFF, residual income, multiples, asset-based, sum-of-the-parts and liquidation. Every input is tagged with its source. **Scenarios (stage A3a):** one Bear and one Bull for the whole case, typed by you with a reason for each driver (growth, years of high growth, long-term growth, required return, WACC, ROE), beside the evidence from page 11, the frozen beta data and the long-run ceiling; values outside it are labelled *beyond the evidence*, and the checks flag unfunded growth, growth above the ceiling or the required return, Bear better than Base and different Bases for one driver. **Comparable companies (stage A4a):** the multiples method takes named peers, each with your reason and a source, fetched from Yahoo on your computer (frozen into the case) or typed from a filing. The app computes each multiple from its parts, excludes meaningless values by stated rules, flags basis problems (year ends, stale prices, accounting standards, outliers) and shows the median, means and quartiles; you choose the benchmark and any premium or discount, each with a reason. Old bare-number peers still give the same answer until you complete them. **Evidence (stage A4b):** the company against each peer on growth, ROE, margins and debt, with the way each usually pushes the multiple; the multiple your own r, g, ROE, payout and margin justify; a regression of the multiple on one driver (8 or more peers only); the fetched peers' multiples at their last four year ends against today; and normalised EPS for cyclical earnings. Evidence only: the premium stays yours. |
| 8. Interpretation | 5. Apply the conclusions | Football-field chart, sensitivity grid and tornado, mispricing, reading the market. Values are never averaged automatically. **What the price implies (stage A3b):** for each method and each growth, duration, return, WACC or ROE input, the value the price needs (one driver at a time), which is also where that method's verdict flips (a reverse stress test); each placed against the evidence and your Bear or Bull case, and, with frozen beta data, the equity risk premium the price implies. |
| 9. Research report | 5 | 14 sections, each item labelled Fact, Estimate, Assumption or Analyst judgement. Download as PDF, Excel or Markdown. |
| 10. Management confidence | Supplementary (not Reading 17) | Paste or upload (.txt/.pdf) an earnings-call transcript. Scores how confident management's **language** is in the prepared remarks and in each Q&A answer, with every scoring word highlighted. Never changes the valuation; adds an appendix to the report when used. A fictional practice transcript is included. |
| 11. Fundamental analysis | Supplementary (wider CFA) | 32 ratios in eight families from the company's own figures (shared with Module 7's history table), with trends, a DuPont breakdown, a check of your Module 7 growth and ROE assumptions against the history, and links to the Module 5 checklist. Never changes the valuation. Fictional practice figures included. |
| 12. Combined view | Supplementary | Your valuation, the company's figures (page 11) and management's language (Module 10: confidence and tone) lined up topic by topic, with pointers that name their evidence and ask you a question, and room for your own reading. No combined score; never changes a value. |
| Company data (live) | Supplementary (stages A2a-A2c, A7a) | Type a real ticker (ITC.NS, MSFT): price, shares, statements and dividends from Yahoo (unofficial), bond yields from FRED, ten checks built from the real-data audit, and proposals (beta, required return, D0, WACC) with their evidence. Then: *Freeze* the data into your case, compare it with the official figures (an Indian company: the app reads the annual report's PDF, uploaded or linked, and you tick each line after checking its page, or you type them; a US company: fetched from its 10-K at SEC EDGAR once the project's SEC contact address is set; differences above 1% side by side, you choose), decide on each flag with a reason, choose beta, D0 and the WACC, and bring figures in with one button per group (Module 1 facts, the page 11 history table, Module 7 starting values for the selected methods). Growth rates and expected ROE are never filled in; the WACC only if you chose the proposal. Years you mark one-off (C5) or before a break (C6) are left out of page 11's ratios and trends. The report gets an appendix with the data stamp, every check and your decisions. Fetching works on your computer (Yahoo refuses the website's shared server); a saved case carries its frozen data, so it opens on the website too. Opened from the sidebar panel *Real company (live data)*. |
| Decision log | Supplementary (stage A7a) | Every judgement, override, assumption and choice in the case in one table, with its reason and when it was made: unresolved assumptions, Module 6 overrides, growth, required-return and WACC inputs, illustrative assumptions, Company data decisions and proposals, official-figure choices, adjustments and the conclusion. Open entries (no answer or no reason) are counted; entries made before dates were kept say "date not recorded", never an invented date. Also the report's last appendix. Opened from the sidebar button *Decision log*. |
| Track record | Supplementary (stage A7b) | At the end of Module 8, *Record this call* freezes the conclusion: the price, every method's value, your concluded value, every input with its source, the decision log, and up to three claims and three triggers in your words, with a SHA-256 fingerprint that shows any later edit. Calls are added, never replaced, and kept only in the case (*Save case* writes them to your file). The *Track record* page lists each call, checks its fingerprint, shows the 3, 6 and 12-month review dates, and adds reviews: today's price (fetched on your computer or typed with its source), dividends, price and total return, value against price then and now, each claim held, failed or too early with evidence, each trigger hit or not. Reviews are never edited. A summary across calls (other saved case files can be added, read only) appears from five reviewed real calls. Practice-case calls are marked and never counted. The report gets an appendix with every call and review. Value against price only: no buy or sell wording. |
| Investment memo | Supplementary (stage A5a) | One page between Modules 8 and 9. The app prints the facts (value, price, the gap, what the price implies, Bear and Bull, the peers' benchmark); you write the opinions in fixed shapes: up to three claims (driver, target, by when, where it is checked, one sentence), where you differ from the market, catalysts with dated sources, risks tied to a saved Bear driver, and triggers (measure, above or below a threshold, by when, where to watch). A rule-based checker (config/memo/memo.yaml) flags a claim or trigger with no number or date, a catalyst with no date source, a risk not tied to the Bear case, vague words with no number and a memo over 350 words; it never rewrites. Each claim is checked against your own model (stage A5b): Base, Bear and Bull, the page 11 history and the peer median, and a claim outside them needs an explanation. A recorded call takes its claims and triggers from the memo, and reviews pre-mark a claim whose date has not come as too early. The memo is the report's first page and a one-page PDF. Module 9 keeps the recommendation and conclusion; its earlier free-text thesis, catalysts and risks are kept and shown for copying. |
| Thesis audit | Supplementary (stage A9a) | The auditor tries to disprove your conclusion before the report is final. Twenty-two written rules (config/audit/rules.yaml) applied to the case's own numbers raise challenges: the market disagrees (what the price implies), a break-even inside the evidence, your own Bear case crossing the price or no Bear case at all, unfunded or impossible growth, values beyond the evidence, thin reasons, teaching values, unchecked company data, stale or look-ahead dates, one method or methods far apart, currency, the basis of the conclusion (Standard V(A) and V(B)), disclosure of holdings, and, for comparable companies (stage A4b), a premium without a reason or against every driver, peers not on a common basis, too few or unnamed peers, a peer group priced above its own history, and, for the investment memo (stage A5b), a claim or trigger with no number or date, a claim that differs from your own model without an explanation, risks and catalysts without numbers or dates, and opinion written as fact. You rebut each (evidence of at least 15 words and its source) or concede it (what you changed); answers are added, never edited, and asked again when the numbers move. While a material challenge is unanswered the report stays DRAFT and a call cannot be recorded. Every challenge and answer, conceded ones and those no longer raised included, is printed in the report's appendix *Thesis audit* with the rules file's fingerprint, entered in the decision log, and kept inside a recorded call's fingerprint (stage A9b). It never changes a number. Opened from the sidebar button *Thesis audit*, from Module 8, or from the worked-case guide. |
| Worked case guide | Supplementary (stage A7c) | Every judgement a real case needs, in order: Company data (freeze, official check, flags, proposals, bring figures in), Modules 1-8, the decision log, recording the call, saving the case and publishing only the fingerprint. Each step shows where its evidence is and whether it is done or open, with a button to the next one. Notes for the worked cases (ITC, Microsoft, HDFC Bank) say what to watch and which judgement each point asks of you. A consistency check compares Module 7's required return and WACC with your Company data choices and flags growth at or above the required return. It never sets or proposes a value. |

**Tips**
- **"I don't know"** is always allowed. The app explains the concept and lists the item under *Unresolved assumptions* in the sidebar.
- **Practice cases** (sidebar): six fictional cases. Cases 1-5 open at Module 6, so you can see the whole flow in two
  minutes; case 6 (Kestrel Ridge) also loads a practice earnings call and five years of figures and opens at page 12.
- **Source tags:** User-provided, External source, Calculated, Illustrative assumption. The report stays marked **DRAFT** while
  any illustrative input, unresolved critical assumption or missing conclusion remains.

## 3. Your data and privacy

- **Nothing is stored.** The case lives only in your browser session. Refreshing or closing the tab erases it, and so does
  **New analysis** (which asks for confirmation first and offers to save).
- **Save case to file** (sidebar) downloads a `.json` file to your computer. **Load a saved case** reads it back into a
  fresh, empty case.
- Reports and workbooks are built in memory and downloaded straight to you. The app writes no files of its own.
- No AI service is called. The app works fully offline once set up. An optional Claude API add-on was deferred
  (decision D4), and no API key is needed or stored anywhere.

## 4. Checking that it works

Double-click **`run_tests.bat`**. It runs:
1. **402 automated tests:** hand-calculated formula checks, the method engine against the hand traces in `docs/02`,
   reset and isolation, save/load, exports, every screen for every practice case, the audit fixes, and the
   management-confidence model and Module 10 (scoring rules, transcript reading, labelled practice set, screen,
   reset, save/load, report appendix), fundamental analysis (every ratio, DuPont, edge cases, forecast check, page 11), and the tone model and combined
   view (tone rules, labelled tone set, topic finder, pointer rules P1-P7, page 12, practice case 6), and the real-data
   audit fixes (growth limit per currency, bank ratios shown as n/m), and live company data (fetching with a failed
   source, the ten checks, proposals, the read-only Company data page; all offline, on invented companies).
2. **The five Stage 5 scenarios**, run through the app one after another with **New analysis + confirmation** between
   each (130 checks). The results are rewritten to `docs/05_scenario_test_results.md`.

It ends with **ALL TESTS PASSED** or **SOME TESTS FAILED**.

## 5. Changing the content without programming

All wording, questions and rules live in plain-text YAML files in `config/reading17/`:

| File | What it contains |
|---|---|
| `interview.yaml` | Every question, its options, the "Why we ask" and "How it affects the valuation" text, and the "I don't know" help |
| `rules.yaml` | The method engine: each rule's condition, effect (-2 to +3 or BLOCK), reason and source, plus the thresholds |
| `content.yaml` | Concept explanations, checklist items, method descriptions, the welcome panel |
| `examples.yaml` | The six practice cases |
| `../fundamentals/ratios.yaml` | Fundamental ratios: the history table's lines, ratio labels, formulas and meanings, trend limits, and the ratios shown as n/m for banks and insurers |
| `../data/official.yaml` | The official check: the ten lines typed from an annual report and where to find them, report units (crore, lakh...), the 1% threshold, lines whose definition differs by source, and the SEC EDGAR tags for each line |
| `../audit/rules.yaml` | The Thesis Auditor's rules T1-T14 (title, level, question) and limits (5% gap, 8-word reasons, 30-day price, 50% method spread, 15-word rebuttals) |
| `../guides.yaml` | The worked-case guide (A7c): notes for ITC, Microsoft and HDFC Bank: what to watch and the judgement each asks of you (no values) |
| `../data/live_data.yaml` | Live company data: how the app names itself to sources, market index for beta, bond-yield series per currency, risk premiums (dated), Yahoo rows per history line, and the limits of checks C1-C10 |
| `../calcs/growth_limits.yaml` | Long-run growth limit per currency (the 10-year government bond yield, dated, from FRED) used by the Module 7 warning |
| `../nlp/confidence.yaml` | Management-confidence model: hedge, booster and non-answer word lists, weights, bands, transcript hints |
| `../nlp/tone.yaml` | Tone (sentiment) model: positive and negative word lists, negation, thresholds |
| `../combined/combined.yaml` | Combined view: topics and their words, ratios and Module 5 checks; pointer rules P1-P7 and their wording |

Open them in Notepad. **Indentation matters**, so copy the layout of a neighbouring entry. After any change, run
`run_tests.bat`. If an edit breaks the format, the tests fail straight away and name the file and line.
Restart the app (close the black window, run `run_app.bat` again) to see your change.

## 6. Putting it online

See **`docs/07_deployment.md`** for step-by-step instructions to publish the app free on Streamlit Community Cloud
(no command line needed: you upload the files on the GitHub website).

## 7. Documents

| Document | Contents |
|---|---|
| `docs/01_requirements_specification.md` | Stage 1: requirements, traceability to LOS 17.a-h, decisions D1-D10 |
| `docs/02_interview_flow_and_decision_engine.md` | Stage 2: question flow, every engine rule, hand-worked traces of the five scenarios |
| `docs/03_architecture.md` | How the code is organised and why |
| `docs/05_test_report.md` | Stage 5: test approach, results and findings |
| `docs/05_scenario_test_results.md` | Stage 5: generated check-by-check results |
| `docs/07_deployment.md` | Stage 7: online deployment |
| `docs/08_use_case_audit.md` | Audit of ten further use cases: findings and status (re-run with `run_use_case_audit.bat`) |
| `docs/08_use_case_audit_results.md` | Audit: generated check-by-check results |
| `docs/09_management_confidence_design.md` | Management-confidence model (supplementary): design, rules, decisions N1-N7 |
| `docs/10_confidence_model_results.md` | Management-confidence model: generated results (re-run with `run_confidence_check.bat`) |
| `docs/11_fundamental_analysis_design.md` | Fundamental-analysis page (supplementary): design, decisions FA1-FA8 (approved), build notes |
| `docs/12_combined_view_design.md` | Combined view (supplementary): design, decisions C1-C8 (approved), build notes |
| `docs/13_tone_and_combined_results.md` | Tone model and combined view: generated results (re-run with `run_tone_check.bat`) |
| `docs/14_market_data_design.md` | Event-impact model and live data: design (absorbed into doc 15) |
| `docs/15_analyst_grade_plan.md` | Towards analyst grade: the review checked against the code, and the plan A1-A8 |
| `docs/16_real_data_audit.md` | Real-data audit: ITC, Infosys, HDFC Bank and Microsoft through the framework, and what broke |
| `docs/17_execution_protocols.md` | Execution protocols P1-P8: reviewed and decided |
| `docs/18_a2_live_data_design.md` | Live company data (A2): design, decisions, and what A2a found when built |
| `docs/19_a2c_official_check_design.md` | The official check (A2c): compare Yahoo's draft with the annual report (India, A2c-1; read from its PDF, A2c-3) and SEC EDGAR (US, A2c-2) |
| `docs/23_a9_thesis_auditor_design.md` | The Investment Thesis Auditor (A9): challenges T1-T14, answers, what it holds back; with an as-built section |
| `docs/25_a5_memo_design.md` | The investment memo (A5): facts by the app, structured opinions, the checker; with an as-built section |
| `docs/24_a4_comparables_design.md` | Comparable companies (A4): named, sourced peers, multiples from parts, basis rules, benchmark and premium; with an as-built section |
| `docs/22_curriculum_map.md` | The whole Level II curriculum in the framework (draft): each topic as evidence, check or challenge; macro approaches from Economics and Portfolio Management (M1-M10); Ethics mapping |
| `docs/21_a3_scenarios_design.md` | Scenarios (A3): the product's objective (traceable, reproducible, challengeable), Bear/Base/Bull on evidence, implied values and break-evens, the Thesis Auditor proposal (A9); with an as-built section |
| `docs/20_a7_real_companies_design.md` | Real companies (A7): WACC proposal and decision log (A7a), recorded calls and reviews (A7b), worked cases (A7c); with an as-built section for each |

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `run_app.bat` says the app is not set up | Run `setup_windows.bat` first. |
| Setup stops at "Installing libraries" | Check your internet connection; company networks sometimes block `pypi.org`. Run setup again. |
| "Port 8501 is already in use" | The app is already running in another black window. Use that browser tab, or close the other window. |
| The browser did not open | Open `http://localhost:8501` yourself. |
| A YAML change broke the app | Run `run_tests.bat`: the error names the file and line. Undo the last change there. |

## 9. Project layout (for the curious)

```
app.py                  entry point (Streamlit)
config/reading17/       all questions, rules and teaching content (YAML)
evf/engine/             method-selection engine (pure rules, no UI)
evf/calcs/              valuation calculators, sensitivity, CAPM/WACC helpers
evf/interview/          question flow, derived facts, consistency checks
evf/report/             report builder, PDF and Excel export
evf/session/            the single case object, reset, save/load
evf/ui/                 the screens
tests/                  automated tests;  tools/run_scenarios.py  Stage 5 runner
```
