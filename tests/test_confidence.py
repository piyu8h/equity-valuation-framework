"""Management-confidence model (Module 10, Stage S2): scoring rules, transcript reading, labelled practice set.
Design: docs/09_management_confidence_design.md. Every expected value below was worked out by hand."""
import io
from pathlib import Path

import pytest
import yaml

from evf.nlp.confidence import analyse_call, score_text
from evf.nlp.settings import CONFIG_PATH, build_config, load_config
from evf.nlp.text import expand, phrase_key, tokenize
from evf.nlp.transcript import build_call, parse_transcript, read_transcript

ROOT = Path(__file__).resolve().parents[1]
CFG = load_config()
SAMPLE = (ROOT / "config" / "nlp" / "sample_transcript.txt").read_text(encoding="utf-8")
LABELLED = yaml.safe_load((ROOT / "tests" / "confidence_labelled.yaml").read_text(encoding="utf-8"))

Q = "What growth do you expect next year, and how much of it is already in the order book?"
A = ("We will deliver 6% to 8% organic growth in 2027. Our order backlog is up 14%, and we have already "
     "secured 80% of next year's volume.")
B = ("Well, it's a bit early to say. We think demand could possibly improve, but there are a lot of moving parts, "
     "so we need to see how things develop.")


def cats(score):
    return [(m.category, m.text) for m in score.matches]


# ---------------- the worked example in the design document (section 5) ----------------
def test_worked_example_answer_a():
    s = score_text(A, Q)
    assert s.words == 26 and (s.boosters, s.hedges, s.nonanswers, s.figures) == (2, 0, 0, 6)
    assert s.key_words == ["growth", "expect", "next", "year", "already", "order", "book"]
    assert s.keys_used == ["growth", "next", "year", "already", "order"]
    assert (s.c1, s.c2, s.c4) == (20, 15, 0)                       # 3 x 7.7 = 23 -> cap 20; 4 x 23.1 -> cap 15
    assert s.c3 == pytest.approx(20 * 5 / 7 - 10)                  # +4.29
    assert s.index == pytest.approx(89.29, abs=0.01) and s.band == "confident"


def test_worked_example_answer_b():
    s = score_text(B, Q)
    assert s.words == 29 and (s.boosters, s.hedges, s.nonanswers, s.figures) == (0, 5, 1, 0)
    assert ("nonanswer", "early to say") in cats(s) and ("hedge", "see how things develop") in cats(s)
    assert (s.c1, s.c2, s.c3, s.c4) == (-20, 0, -10, -15)
    assert s.index == 5 and s.band == "cautious"


# ---------------- individual rules ----------------
def test_contractions_and_possessives():
    assert expand("don't") == ["do", "not"] and expand("we'll") == ["we", "will"] and expand("won't") == ["will", "not"]
    assert expand("it's") == ["it", "is"] and expand("year's") == ["year"]
    assert phrase_key("we don't comment") == phrase_key("we do not comment") == ("we", "do", "not", "comment")


def test_tokens_keep_figures_whole():
    assert [t.text for t in tokenize("Q3 revenue was $1.24 billion, up 9%.")] == ["Q3", "revenue", "was", "$1.24",
                                                                                   "billion", "up", "9%"]


def test_negation_turns_a_booster_into_a_hedge_but_will_not_stays_confident():
    s = score_text("To be honest we are not confident about the second half volumes in the European business at all.")
    assert ("negated", "confident") in cats(s) and s.hedges == 1 and s.boosters == 0
    s = score_text("We will not hit the original target this year, and we will book the full charge in the fourth quarter.")
    assert s.boosters == 2 and s.hedges == 0                       # confident bad news is still confident language


def test_longest_phrase_wins_and_words_count_once():
    s = score_text("It is too early to say what the final number looks like for the region this year overall.")
    assert cats(s).count(("nonanswer", "too early to say")) == 1 and s.hedges == 0
    s = score_text("We'll see how the rest of the season develops before changing the plan for the stores.")
    assert ("hedge", "We'll see") in cats(s) and s.boosters == 0   # not the booster "will"


def test_figure_runs_and_periods():
    s = score_text("Revenue rose to 1.2 billion dollars, margin gained 200 basis points, and Q3 beat next quarter plans.")
    figs = [m.text for m in s.matches if m.category == "figure"]
    assert figs == ["1.2 billion", "200 basis points", "Q3", "next quarter"]


@pytest.mark.parametrize("text, month", [
    ("The launch is confirmed for the 15th of May and every retailer has already placed an order with us.", True),
    ("Deliveries start in May at the new plant, and the first three customers have signed their contracts.", True),
    ("We may launch the product later in the year, depending on how the retailers respond to the samples.", False),
])
def test_may_month_or_hedge(text, month):
    s = score_text(text)
    assert (("figure", "May") in cats(s)) is month
    assert (s.hedges >= 1) is (not month)


def test_short_answers_are_not_scored():
    s = score_text("Yes, that's right.", "Is the buyback still planned for the fourth quarter?")
    assert not s.scored and s.index is None and "too short" in s.note


def test_question_without_key_words_counts_zero():
    s = score_text("We delivered record results across every region this quarter and we are fully on track for the year.",
                   "Thanks, and congratulations to the team.")
    assert s.key_words == [] and s.c3 == 0 and "no key words" in s.note


def test_config_rejects_a_word_in_both_lists():
    raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    raw["boosters"] = raw["boosters"] + ["may"]
    with pytest.raises(ValueError, match="both hedge and booster"):
        build_config(raw)


def test_nlp_package_never_imports_streamlit():
    for f in (ROOT / "evf" / "nlp").glob("*.py"):
        assert "streamlit" not in f.read_text(encoding="utf-8"), f.name


# ---------------- transcript reading ----------------
def test_sample_call_speakers_and_roles():
    p = parse_transcript(SAMPLE)
    roles = p.detected_roles()
    assert roles == {"Operator": "operator", "Lena Brooks": "management", "Dana Whitfield": "management",
                     "Rohan Mehta": "management", "Tom Alvarez": "analyst", "Priya Nair": "analyst",
                     "Marcus Feld": "analyst", "Elena Sousa": "analyst"}
    assert not p.warnings


def test_sample_call_sections_pairs_and_boilerplate():
    call = build_call(parse_transcript(SAMPLE))
    assert [(s, label) for s, label, _ in call.remarks] == [
        ("Lena Brooks", "prepared remarks"), ("Dana Whitfield", "prepared remarks"),
        ("Rohan Mehta", "prepared remarks"), ("Dana Whitfield", "closing remarks")]
    assert len(call.boilerplate) == 1 and "forward-looking statements" in call.boilerplate[0][1]
    assert "forward-looking" not in call.remarks_text                      # never scored
    assert [(q.analyst, q.answerers) for q in call.pairs] == [
        ("Tom Alvarez", ["Dana Whitfield"]), ("Tom Alvarez", ["Rohan Mehta"]), ("Priya Nair", ["Dana Whitfield"]),
        ("Marcus Feld", ["Rohan Mehta", "Dana Whitfield"]), ("Elena Sousa", ["Rohan Mehta"])]


def test_sample_call_scores():
    r = analyse_call(build_call(parse_transcript(SAMPLE)))
    assert r.remarks.band == "confident"
    bands = [a.score.band for a in r.answers]
    assert bands == ["confident", "mixed", "cautious", "cautious", ""]     # answer 5 is too short to score
    assert [a.pair.number for a in r.revisit] == [3, 4] and r.gap < 0
    assert any("too short" in n for n in r.notes) and any("boilerplate" in n for n in r.notes)


def test_user_role_correction_changes_the_call():
    p = parse_transcript(SAMPLE)
    call = build_call(p, {"Marcus Feld": "unknown"})
    assert "Marcus Feld" not in [q.analyst for q in call.pairs]
    assert any(u[0] == "Marcus Feld" for u in call.unscored)


def test_inline_format_operator_introductions_and_position():
    text = ("Operator: Welcome to the call. I will now turn the call over to Sam Kerr.\n"
            "Sam Kerr: Thanks. Revenue grew 5% and we will deliver the full-year plan of 12% growth in earnings.\n"
            "Operator: Our first question comes from Ana Ruiz. Please go ahead.\n"
            "Ana Ruiz: What margin do you expect for next year in the services business?\n"
            "Sam Kerr: Services margin will be 22% next year, as the price increases are already signed with customers.\n"
            "Operator: Our next question comes from the line of Joe Park.\n"
            "Joe Park: Can you size the restructuring charge?\n"
            "Sam Kerr: It is too early to say, and we don't give guidance on charges until the plan is approved.\n")
    p = parse_transcript(text)
    sp = p.speakers
    assert sp["Sam Kerr"].role == "management" and "operator" in sp["Sam Kerr"].reason
    assert sp["Ana Ruiz"].role == "analyst" and sp["Joe Park"].role == "analyst"
    call = build_call(p)
    assert len(call.pairs) == 2 and call.pairs[1].answer.startswith("It is too early")


def test_prose_lines_are_not_mistaken_for_speakers():
    text = ("Operator\nWelcome to the call.\n\n"
            "Jane Doe -- Chief Executive Officer\n"
            "Thanks. Before the numbers,\n"
            "Ben Ito, our CFO, will walk you through\n"
            "the segment detail in a moment. Total Revenue\n"
            "was up 4% in the quarter.\n")
    p = parse_transcript(text)
    assert list(p.speakers) == ["Operator", "Jane Doe"]
    assert "Ben Ito, our CFO" in p.turns[1].text


def test_unknown_speakers_are_flagged_for_the_user():
    p = parse_transcript("Alex Moro:\nWe had a decent quarter overall and the outlook is unchanged for now.\n"
                         "Question-and-Answer Session\n"
                         "Kim Lo:\nHow is demand?\nAlex Moro:\nDemand is fine.\n")
    assert p.speakers["Alex Moro"].role in ("management", "unknown")
    assert p.speakers["Kim Lo"].role == "unknown" and "please choose" in p.speakers["Kim Lo"].reason


def test_read_txt_and_pdf():
    assert read_transcript("Operator\r\nHello’s\r\n\r\n\r\n\r\nPage 2 of 9\r\n".encode("utf-8"), "a.txt") == \
        "Operator\nHello's"
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    for line in SAMPLE.splitlines()[:40]:
        pdf.multi_cell(0, 5, line.encode("latin-1", "replace").decode("latin-1") or " ",
                       new_x="LMARGIN", new_y="NEXT")
    text = read_transcript(bytes(pdf.output()), "call.pdf")
    assert "Dana Whitfield -- Chief Executive Officer" in text
    assert parse_transcript(text).speakers["Dana Whitfield"].role == "management"


def test_read_rejects_unsupported_and_empty_files():
    with pytest.raises(ValueError, match=".txt or .pdf"):
        read_transcript(b"x", "call.docx")
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    with pytest.raises(ValueError, match="No text"):
        read_transcript(bytes(pdf.output()), "scan.pdf")


# ---------------- labelled practice set (design section 8) ----------------
def _labelled_results():
    return {k: (it["label"], score_text(it["answer"], it["question"])) for k, it in LABELLED.items()}


def test_labelled_set_agreement_and_order():
    res = _labelled_results()
    agree = sum(1 for label, s in res.values() if s.band == label)
    assert len(res) == 30 and agree >= 27                                  # at least 90% in the labelled band
    means = {lab: sum(s.index for l2, s in res.values() if l2 == lab) / 10 for lab in ("confident", "mixed", "cautious")}
    assert means["confident"] > means["mixed"] > means["cautious"]


def test_labelled_set_has_no_gross_errors():
    """A clearly confident answer never lands in 'cautious', and a cautious one never in 'confident'."""
    for k, (label, s) in _labelled_results().items():
        assert not (label == "confident" and s.band == "cautious"), k
        assert not (label == "cautious" and s.band == "confident"), k
