"""Stage S5a: the tone (sentiment) model. Design: docs/12_combined_view_design.md, section 4."""
from pathlib import Path

import pytest
import yaml

from evf.nlp.case_link import analyse_transcript, sample_text
from evf.nlp.tone import build_tone_config, load_tone_config, pooled, score_tone

ROOT = Path(__file__).resolve().parents[1]
CFG = load_tone_config()


def cats(s):
    return [(m.category, m.text) for m in s.matches]


def test_counts_and_net_tone():
    s = score_tone("A strong quarter with record orders, although pricing pressure remains.")
    assert cats(s) == [("positive", "strong"), ("positive", "record"), ("negative", "pressure")]
    assert s.net == pytest.approx(1 / 3) and s.label == "positive" and s.label_text == "Positive"


def test_negation_flips_positive_words_only():
    s = score_tone("We are not pleased, and it was not a weak quarter for the group.")
    assert cats(s) == [("negated", "pleased"), ("negative", "weak")]       # "not weak" keeps its listing
    assert s.negative == 2 and s.label == "negative"
    assert cats(score_tone("Margins were less favourable."))[0][0] == "negated"


def test_negation_window_is_three_words():
    assert cats(score_tone("It was not very strong."))[0][0] == "negated"                 # 2 words before
    assert cats(score_tone("It was not, in all honesty, strong."))[0][0] == "positive"   # 4 words before


def test_longest_phrase_wins_and_counts_once():
    s = score_tone("The project is ahead of plan and on budget.")
    assert cats(s) == [("positive", "ahead of plan"), ("positive", "on budget")]


def test_thresholds_and_too_few_words():
    assert score_tone("Strong in Europe, weak in Asia.").label == "mixed"           # net 0
    one = score_tone("The quarter was strong.")
    assert not one.scored and one.label_text == "Too few tone words" and "too few" in one.summary()
    assert score_tone("Yes, that's right.").tone_words == 0
    assert score_tone("Strong, strong, strong and weak.").net == pytest.approx(0.5)


def test_label_boundary_is_strict():
    cfg = build_tone_config({**CFG.raw, "net_tone": {"positive_above": 0.5, "negative_below": -0.5}})
    assert score_tone("Strong, strong, strong and weak.", cfg).label == "mixed"     # exactly +0.5


def test_direction_words_are_not_tone_words():
    s = score_tone("Revenue increased and costs rose, while debt fell and margins grew.")
    assert s.tone_words == 0


def test_pooled_counts_all_words_together():
    a, b = score_tone("Strong and robust demand."), score_tone("Weak pricing.")
    p = pooled([a, b])
    assert (p.positive, p.negative) == (2, 1) and p.net == pytest.approx(1 / 3)


def test_config_validation():
    with pytest.raises(ValueError, match="both positive and negative"):
        build_tone_config({**CFG.raw, "negative": list(CFG.raw["negative"]) + ["strong"]})
    with pytest.raises(ValueError, match="missing"):
        build_tone_config({k: v for k, v in CFG.raw.items() if k != "negators"})
    with pytest.raises(ValueError, match="negative_below"):
        build_tone_config({**CFG.raw, "net_tone": {"positive_above": -0.5, "negative_below": 0.5}})


def test_offsets_point_at_the_words():
    text = "We delivered a record quarter."
    for m in score_tone(text).matches:
        assert text[m.start:m.end] == m.text


def test_sample_call_tone_and_boilerplate_left_out():
    ta = analyse_transcript({"text": sample_text(), "source": "x", "label": "", "roles": {}})
    t = ta.tone
    assert (t.remarks.positive, t.remarks.negative, t.remarks.label) == (6, 0, "positive")
    assert "risks" not in [m.text for m in t.remarks.matches]          # safe-harbour paragraph excluded
    assert [a.label or None for a in t.answers] == [None, "positive", None, "negative", None]
    assert (t.qa.positive, t.qa.negative, t.qa.label) == (3, 2, "mixed")
    assert t.notes == ["Answers 1, 3, 5 have too few tone words to read their tone."]


def test_tone_and_confidence_are_separate():
    """The margin answer: positive words, cautious delivery (design section 3)."""
    ta = analyse_transcript({"text": sample_text(), "source": "x", "label": "", "roles": {}})
    assert ta.tone.answers[1].label == "positive" and ta.result.answers[1].score.band == "mixed"


def _labelled():
    items = yaml.safe_load((ROOT / "tests" / "tone_labelled.yaml").read_text(encoding="utf-8"))["items"]
    return [(it, score_tone(it["text"]).label or "too_few") for it in items]


def test_labelled_set_agreement():
    res = _labelled()
    assert len(res) == 30
    assert sum(got == it["label"] for it, got in res) >= 27


def test_labelled_set_has_no_gross_errors():
    assert not [it["id"] for it, got in _labelled() if {it["label"], got} == {"positive", "negative"}]
