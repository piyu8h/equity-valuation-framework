"""Stage S2 results for the management-confidence model: writes docs/10_confidence_model_results.md.

Runs (1) the worked example from the design, (2) the 30-answer labelled practice set and (3) the fictional
sample earnings call, and writes every score with its parts so a reader can check the rules by hand.
Exit code 1 if the labelled set falls below 90% agreement or has a gross error.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from evf.nlp.confidence import analyse_call, score_text  # noqa: E402
from evf.nlp.settings import load_config  # noqa: E402
from evf.nlp.transcript import ROLE_LABELS, build_call, parse_transcript  # noqa: E402

OUT = ROOT / "docs" / "10_confidence_model_results.md"
LABELS = ["confident", "mixed", "cautious"]


def f(x, nd=1):
    return "-" if x is None else f"{x:+.{nd}f}" if nd else f"{x:.0f}"


def idx(x):
    return "-" if x is None else f"{x:.1f}"


def main() -> int:
    cfg = load_config()
    lines = ["# Management confidence model: Stage S2 results", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M} by `tools/run_confidence_check.py` (double-click "
             "`run_confidence_check.bat`). Do not edit by hand. Design: "
             "[09_management_confidence_design.md](09_management_confidence_design.md).", "",
             "All text below is **fictional**. The scores describe language only: how certain, specific and direct "
             "the words are, never intent or honesty.", ""]

    # 1. worked example
    q = "What growth do you expect next year, and how much of it is already in the order book?"
    ex = {"A": "We will deliver 6% to 8% organic growth in 2027. Our order backlog is up 14%, and we have already "
               "secured 80% of next year's volume.",
          "B": "Well, it's a bit early to say. We think demand could possibly improve, but there are a lot of moving "
               "parts, so we need to see how things develop."}
    lines += ["## 1. Worked example from the design (section 5)", "", f"*Question:* {q}", "",
              "| Answer | Words | Boosters | Hedges | Non-answers | Figures | C1 | C2 | C3 | C4 | Index | Band |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, t in ex.items():
        s = score_text(t, q, cfg)
        lines.append(f"| {k} | {s.words} | {s.boosters} | {s.hedges} | {s.nonanswers} | {s.figures} | {f(s.c1)} | "
                     f"{f(s.c2)} | {f(s.c3)} | {f(s.c4)} | **{idx(s.index)}** | {s.band_label} |")
        lines.append(f"| | words found: " + "; ".join(f"{m.category} *{m.text}*" for m in s.matches) +
                     " | | | | | | | | | | |")
    lines.append("")

    # 2. labelled set
    data = yaml.safe_load((ROOT / "tests" / "confidence_labelled.yaml").read_text(encoding="utf-8"))
    rows, agree, gross = [], 0, []
    confusion = {a: {b: 0 for b in LABELS} for a in LABELS}
    for k, it in data.items():
        s = score_text(it["answer"], it["question"], cfg)
        ok = s.band == it["label"]
        agree += ok
        confusion[it["label"]][s.band] += 1
        if {it["label"], s.band} == {"confident", "cautious"}:
            gross.append(k)
        rows.append(f"| {k} | {it['label']} | {s.band} | {'yes' if ok else '**no**'} | {idx(s.index)} | {f(s.c1)} | "
                    f"{f(s.c2)} | {f(s.c3)} | {f(s.c4)} | {s.boosters}/{s.hedges}/{s.nonanswers}/{s.figures} |")
    n = len(data)
    lines += ["## 2. Labelled practice set (30 fictional answers)", "",
              f"**{agree} of {n} answers ({agree / n:.0%}) land in the band a person gave them. Gross errors "
              f"(confident read as cautious, or the reverse): {len(gross) or 'none'}.**", "",
              "The answers and labels were written before the model was first run "
              "([tests/confidence_labelled.yaml](../tests/confidence_labelled.yaml)) and were not changed afterwards.", "",
              "**Run history (kept honest).**",
              "- First run: 28 of 30. **C08** missed because *\"the 15th of May\"* was read as the hedge *may*. "
              "**M09** was scored *cautious* (labelled *mixed*).",
              "- Fix: a general rule that *may* right after *in / of / by / until ...* or next to a number is the month "
              "(`may_as_month_after` in `config/nlp/confidence.yaml`). This change was made **after** seeing the first "
              "run, so the current score on this set is slightly flattering.",
              "- M09 was left as a miss. The answer never uses the question's key words (*pricing, model, revenue*) "
              "and has three hedges, so *cautious* is a defensible reading. The disagreement is about labels, not a bug.",
              "", "| Labelled → scored | confident | mixed | cautious |", "|---|---|---|---|"]
    for a in LABELS:
        lines.append(f"| **{a}** | " + " | ".join(str(confusion[a][b]) for b in LABELS) + " |")
    lines += ["", "| ID | Label | Model | Agree | Index | C1 | C2 | C3 | C4 | Boost/Hedge/Non-ans/Fig |",
              "|---|---|---|---|---|---|---|---|---|---|"] + rows + [""]

    # 3. sample call
    text = (ROOT / "config" / "nlp" / "sample_transcript.txt").read_text(encoding="utf-8")
    p = parse_transcript(text, cfg)
    call = build_call(p, None, cfg)
    r = analyse_call(call, cfg)
    lines += ["## 3. Fictional sample call (`config/nlp/sample_transcript.txt`)", "",
              "### Speakers found", "", "| Speaker | Role | Why | Turns | Words |", "|---|---|---|---|---|"]
    for sp in p.speakers.values():
        lines.append(f"| {sp.name} | {ROLE_LABELS[sp.role]} | {sp.reason} | {sp.turns} | {sp.words} |")
    rm = r.remarks
    lines += ["", "### Summary", "",
              f"- Prepared and closing remarks: **{idx(rm.index)}** ({rm.band_label}), {rm.words} words; "
              f"C1 {f(rm.c1)}, C2 {f(rm.c2)}, C4 {f(rm.c4)}.",
              f"- Q&A, mean of {len(r.scored_answers)} scored answers: **{idx(r.qa_index)}**.",
              f"- Gap (Q&A minus remarks): **{f(r.gap)}** points.",
              f"- Answers to revisit: {', '.join(f'Q{a.pair.number}' for a in r.revisit) or 'none'}."] + \
             [f"- {n_}" for n_ in r.notes] + \
             ["", "| Q | Analyst | Answered by | Words | Index | Band | C1 | C2 | C3 | C4 | Key words used |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in r.answers:
        s = a.score
        lines.append(f"| {a.pair.number} | {a.pair.analyst} | {', '.join(a.pair.answerers) or '-'} | {s.words} | "
                     f"{idx(s.index)} | {s.band_label or s.note} | {f(s.c1)} | {f(s.c2)} | {f(s.c3)} | {f(s.c4)} | "
                     f"{len(s.keys_used)} of {len(s.key_words)} |")
    lines += ["", "## 4. What these results do and do not show", "",
              "- They show the rules work **as designed** on clear, fictional examples, and that the transcript "
              "reader finds speakers, roles, Q&A pairs and boilerplate correctly in a standard layout.",
              "- They do **not** measure accuracy on real earnings calls: no labelled set of real calls was used. "
              "Weights are starting values, not estimated from data.",
              "- Scores mean most when compared with the **same company's** earlier calls or the same speaker.", ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Labelled set: {agree} of {n} agree; gross errors: {len(gross)}. Sample call: remarks {idx(rm.index)}, "
          f"Q&A {idx(r.qa_index)}, gap {f(r.gap)}. Written to {OUT.relative_to(ROOT)}")
    return 0 if (agree / n >= 0.9 and not gross) else 1


if __name__ == "__main__":
    sys.exit(main())
