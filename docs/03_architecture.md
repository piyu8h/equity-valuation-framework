# Stage 3: Technical Architecture (short note)

Version 1.0 · 7 December 2026 · Implements spec v0.2 and design doc v1.0 (E1–E5 approved)

## 1. Layers

```
app.py                      Streamlit entry point. Draws the sidebar and routes to module pages.
│
├── evf/ui/                 USER INTERFACE: Streamlit widgets only, no finance logic
│     sidebar.py            progress, New Analysis (with confirmation), Save/Load case, unresolved list
│     widgets.py            the generic question renderer (one step = one screen)
│     pages_interview.py    Modules 1–5
│     page_methods.py       Module 6 (data inventory + verdict board + selection/overrides)
│     page_valuation.py     Module 7 (calculators, data tables, adjustments)
│     page_interpret.py     Module 8 (dashboard, differences, sensitivity, mispricing, reading the market)
│     page_report.py        Module 9 (preview + PDF/Excel export)
│
├── evf/interview/flow.py   INTERVIEW LOGIC: which steps are visible, derived facts,
│                           consistency checks, unresolved assumptions, module status
├── evf/engine/             DECISION ENGINE: rule evaluation, verdicts, advisories, gap ranking
├── evf/calcs/              FINANCIAL CALCULATIONS: pure functions (DDM, FCFE, FCFF, RI,
│                           multiples, asset-based, liquidation, SOTP, sensitivity, implied)
├── evf/report/             REPORT GENERATION: report model → Markdown preview, PDF, Excel
├── evf/session/state.py    SESSION MANAGEMENT: the single CaseState container, reset, save/load
└── evf/config_loader.py    loads a reading's YAML pack
config/reading17/
      interview.yaml        every question (Part A of the design doc)
      rules.yaml            every engine rule and advisory (Part B)
      content.yaml          glossary, concept explanations, checklist, methods text, module intros
tests/                      automated tests: engine scenarios (Part C), calculators, reset/isolation
```

**Dependency rule:** `ui` → `interview`, `engine`, `calcs`, `report`, `session`. The non-UI layers never import Streamlit. That keeps them testable without a browser.

## 2. Key design choices

| Choice | Why |
|---|---|
| **One case container.** All case data lives in `st.session_state["case"]`, a `CaseState` object. | Reset is a single, complete operation (FR-R.4). |
| **Widget keys include the case ID** (e.g., `w:3f9a…:company_name`), and reset deletes *every* session key. | Streamlit remembers widget values by key. A new case ID guarantees fresh widgets: no carry-over through the UI layer. |
| **Nothing is written to disk.** Uploads are read in memory; PDF and Excel are built in memory. | No temporary files to clean up (FR-R.5). The only persistence is a Save Case download you trigger yourself (FR-R.7). |
| **Data-driven interview and rules (YAML).** | A future reading is a new folder under `config/` (NFR-3). |
| **Calculators take a plain dictionary of inputs and return a result object** with formula, steps and warnings. | Sensitivity and tornado analysis reuse any calculator by re-running it with altered inputs. |
| **Inputs are edited in tables** with *Value · Provenance · Note* columns. | Every number carries a provenance tag (FR-0.7) without clutter. |
| **Libraries:** Streamlit, pandas, PyYAML, openpyxl, fpdf2, Altair (comes with Streamlit), pytest | All free and pure Python. fpdf2 needs no external PDF software. |
| **Claude API not included in the MVP** (D4). The report and profile are template-driven. | Fully usable offline (NFR-4). An optional AI layer can be added later in `evf/ai/` without touching the rest. |

## 3. Case data model (summary)

As built (`evf/session/state.py`). Stage 3 simplified the planned model: evidence and checklist answers are
facts, engine results and calculator results are recomputed on every screen instead of being stored, and
comparables are input-table rows.

```
CaseState
  case_id, created_at, reading ("reading17")
  facts            {fact_id: value}         ← every interview answer, incl. evidence text and checklist classes (Modules 1-5, 6.0)
  nav              {"module": id, "step": {module: index}}
  selection        {method: {"selected": bool, "role": primary|supporting, "override_reason": str}}
  selection_basis  {method: engine verdict when selected}   ← flags "needs revisiting" if answers later change a verdict
  inputs           {method: {"mode", "params": {mode: {key: {value, provenance, note}}}, "rows": {mode: [...]}}}
  historicals      table rows (line items x years)
  adjustments      control premium / DLOM / illiquidity + rationale + methods applied to
  interpretation   conclusion approach, weights, point estimate, rationale, thesis, conclusion, analyst text
  report           reserved for report options (unused; the analyst's report text is in interpretation)
```
Engine results, calculator results, sensitivity and the report are recomputed from this object by
`evf/analysis.py`, so the screens, the PDF and the Excel workbook always show the same numbers.

## 4. Additions in Stages 5-7

| Addition | Where | Why |
|---|---|---|
| Optional `short:` name on a question field | `interview.yaml`, read by `config_loader.py` | Summaries (sidebar, report, Excel) need a self-explanatory name; the on-screen label sits under a question and can be terse |
| `illustrative_inputs()` + DRAFT reason | `evf/analysis.py`, `evf/report/builder.py` | The report stays DRAFT while teaching values remain |
| `input_label()` | `evf/calcs/registry.py` | Missing inputs are shown by name, not by code, in every output |
| Welcome panel text | `content.yaml` → `welcome` | Orientation for first-time users, editable without code |
| Scenario runner | `tools/run_scenarios.py` | Stage 5: drives the real app through all five scenarios in one session with confirmed resets; writes `docs/05_scenario_test_results.md` |
| Setup, start and test files | `setup_windows.bat`, `run_app.bat`, `run_tests.bat`, `requirements*.txt`, `.streamlit/config.toml` | Stage 7: install and run without programming |

No architectural change was needed in Stages 5-7.

## 5. Addition: management-confidence model (supplementary, from 2026-12-11)

A new non-UI package, built under the same dependency rule: no Streamlit inside, so it is tested without a browser.
Design and decisions N1-N7: `docs/09_management_confidence_design.md`.

```
evf/nlp/
      settings.py      loads config/nlp/confidence.yaml (word lists, weights, bands, transcript hints)
      text.py          words, contractions, light stemming, longest-phrase matching
      transcript.py    .txt/.pdf/pasted text -> speakers + roles (with reasons) -> remarks, Q&A pairs, boilerplate
      confidence.py    C1-C4 and the 0-100 index per answer; call summary (remarks, Q&A mean, gap, answers to revisit)
config/nlp/
      confidence.yaml        everything the model uses, editable in Notepad
      sample_transcript.txt  fictional practice earnings call
```
- **Two-step reading** (`parse_transcript`, then `build_call(parsed, roles)`) lets the screen show detected roles
  and rebuild the call after the user corrects them (N3).
- **Nothing is fetched, stored or invented:** every remark and answer is a slice of the text the user supplied.
- **One new library:** `pypdf` (pure Python) to read PDF transcripts (N2).
- **Stage S3 connected it to the app:** `evf/ui/page_confidence.py` (Module 10, under *Supplementary* in the sidebar,
  outside the Reading 17 modules list so the tested flow is untouched); `CaseState.transcript` holds only what the
  user supplied (text, source, label, role choices); `evf/nlp/case_link.py` recomputes the results for the screen, the
  report appendix (section 15) and two Excel sheets. New analysis erases it like everything else.
- **Room for the next page:** the *Supplementary* group in the sidebar is where the planned fundamental-analysis page
  (stage FA) will go, without changing the Reading 17 modules.

## 6. Addition: fundamental analysis (supplementary, from 2026-12-12)

Design and decisions FA1-FA8: `docs/11_fundamental_analysis_design.md`. Same dependency rule: no Streamlit inside.

```
evf/fundamentals/
      ratios.py        settings + the 32 ratios (per year), trends, DuPont, sign checks, Module 7 summary
      checks.py        forecast check against Module 7 assumptions; links to Module 5 checks C1, C2, B9
config/fundamentals/
      ratios.yaml          lines of the shared history table, ratio labels/formulas/meanings, trend limits
      sample_history.yaml  fictional practice figures (the design's worked example)
```
- **One shared table (FA2):** `CaseState.historicals` is used by Module 7 and by page 11 (`evf/ui/page_fundamentals.py`,
  which reuses Module 7's table panel); `CaseState.fundamentals` holds only the units choice. Line names and
  years come from `ratios.yaml`; `with_all_lines()` adds missing standard lines to older cases without touching
  what was entered.
- **Change to a tested area:** Module 7's ratio function moved into `evf/fundamentals` so there is one copy of each
  formula; a test keeps the old function as a reference and checks the results are identical on old data.

## 7. Addition: tone and the combined view (supplementary, from 2026-12-12)

Design and decisions C1-C8: `docs/12_combined_view_design.md`. Same dependency rule: no Streamlit inside.

```
evf/nlp/tone.py        tone (sentiment) per passage: positive/negative words, negation, net tone, call summary
evf/combined/view.py   topic finder, the three parts (valuation, figures, language), topic rows, pointers P1-P7
config/nlp/tone.yaml           tone word lists and thresholds
config/combined/combined.yaml  topics (words, ratios, direction ratios, Module 5 checks) and pointer wording
```
- **Tone is computed with confidence:** `analyse_transcript()` now also returns `tone`, from the same text with the
  same boilerplate removed. Confidence is unchanged (its tests and results file are unchanged).
- **Nothing is stored but the user's own choices:** `CaseState.combined` holds only topic moves and readings; the
  view is rebuilt from the case each time and never writes to another module (tested).
- **P7 what-if** re-runs a method's own calculator with one input set to the edge of its history; it is shown as
  a description, never saved, and the Module 7 inputs are untouched (tested).
- **Forecast rows carry keys:** `ForecastRow` gained `method_id`, `key` and `ratio_id` so the combined view can place
  each assumption under a topic.
- **Stage S5b connected it to the app:** `evf/ui/page_combined.py` (page 12, under *Supplementary*) only shows what
  `build_combined()` returns and stores the user's readings and topic moves; Module 10 shows tone beside confidence;
  the report gains appendix 17 and the workbook a *Combined view* sheet, only after page 12 was opened with at least
  two parts. Practice case 6 (`examples.yaml`, `extras:`) loads the practice call and figures and opens at page 12.
