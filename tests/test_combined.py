"""Stage S5a: topic finder, the three parts and pointer rules P1-P7. Design: docs/12_combined_view_design.md."""
import copy
import json
from pathlib import Path

import pytest

from evf.analysis import analyse
from evf.combined.view import (OTHER, build_combined, build_combined_settings, in_sentence, load_combined_settings,
                               place_question)
from evf.config_loader import load_pack
from evf.fundamentals.ratios import load_settings, sample_rows
from evf.nlp.case_link import sample_text
from evf.session.state import load_case_bytes, new_case, save_case_bytes

ROOT = Path(__file__).resolve().parents[1]
PACK = load_pack("reading17")
ST = load_combined_settings()
Y = list(load_settings().years)


def kestrel(g1=18, price=62.0, conclude=True, transcript=True, figures=True):
    """The design's worked example (section 7): teaching inputs, labelled as such in the design."""
    c = new_case()
    c.facts["market_price"] = price
    c.selection = {"ddm": {"selected": True, "role": "primary"}}
    c.inputs = {"ddm": {"mode": "two_stage", "params": {"two_stage": {
        k: {"value": v} for k, v in {"d0": 2.10, "g1": g1, "n": 5, "g2": 4, "r": 9}.items()}}}}
    if figures:
        c.historicals = sample_rows()[0]
    if transcript:
        c.transcript = {"text": sample_text(), "source": "x", "label": "", "roles": {}}
    an = analyse(PACK, c)
    if conclude:
        c.interpretation = {"approach": "primary", "approach_label": "Rely on the primary method",
                            "point_estimate": an.outcomes["ddm"].adjusted_value}
    return c, an


def ptrs(view, pid=None):
    return [p for p in view.pointers if pid is None or p.id == pid]


def row(view, tid):
    return next(t for t in view.topics if t.id == tid)


# ---------------- settings and topic finder ----------------
def test_settings_validation():
    raw = copy.deepcopy(ST.__dict__)
    import yaml
    base = yaml.safe_load((ROOT / "config" / "combined" / "combined.yaml").read_text(encoding="utf-8"))
    bad = copy.deepcopy(base)
    bad["topics"][0]["ratios"].append("no_such_ratio")
    with pytest.raises(ValueError, match="unknown ratio"):
        build_combined_settings(bad)
    bad = copy.deepcopy(base)
    bad["topics"][1]["id"] = bad["topics"][0]["id"]
    with pytest.raises(ValueError, match="used twice"):
        build_combined_settings(bad)
    bad = copy.deepcopy(base)
    bad["topics"][0]["direction_ratios"] = ["roe"]
    with pytest.raises(ValueError, match="direction ratios"):
        build_combined_settings(bad)
    bad = copy.deepcopy(base)
    del bad["pointers"]["P7"]
    with pytest.raises(ValueError, match="P7"):
        build_combined_settings(bad)
    assert raw


def test_practice_call_questions_land_in_the_designed_topics():
    view = build_combined(PACK, *kestrel())
    placed = {t.id: [(a.number, a.placed_by, a.words) for a in t.answers] for t in view.topics}
    assert placed == {"growth": [(1, "question", ["revenue"])], "margins": [(2, "question", ["margins"])],
                      "cash": [(4, "question", ["administration"])], "debt": [],
                      "returns": [(5, "question", ["buyback"])], OTHER: [(3, "none", [])]}


def test_question_first_then_answer_then_other():
    assert place_question("How are receivables and margins?", "Fine.", ST)[:2] == (["margins", "cash"], "question")
    assert place_question("Any update there?", "Inventory is down.", ST)[:2] == (["cash"], "answer")
    assert place_question("And the CEO search?", "Ongoing.", ST)[:2] == ([OTHER], "none")
    assert place_question("What about the sale of the unit?", "No comment.", ST)[0] == [OTHER]   # sale != sales


def test_user_moves_override_and_can_clear():
    c, an = kestrel()
    c.combined = {"topics": {"3": ["margins"], 4: []}}
    view = build_combined(PACK, c, an)
    assert [(a.number, a.placed_by) for a in row(view, "margins").answers] == [(2, "question"), (3, "you")]
    assert [a.number for a in row(view, OTHER).answers] == [4]


def test_in_sentence():
    assert in_sentence("High-growth rate g1 (% a year)") == "high-growth rate g1"
    assert in_sentence("ROE (%)") == "ROE" and in_sentence("EBIT margin") == "EBIT margin"


# ---------------- the worked example (design section 7) ----------------
def test_worked_example_parts_and_mispricing():
    view = build_combined(PACK, *kestrel())
    assert view.parts == {"valuation": True, "figures": True, "language": True} and view.ready
    v = view.valuation
    assert v.methods[0][3] == pytest.approx(78.3527, abs=1e-3) and v.mispricing == pytest.approx(78.3527 / 62 - 1,
                                                                                                  abs=1e-4)


def test_worked_example_pointers():
    view = build_combined(PACK, *kestrel())
    assert sorted((p.id, p.topic) for p in view.pointers) == [("P2", "growth"), ("P4", "cash"), ("P5", None),
                                                                ("P7", None)]
    p2 = ptrs(view, "P2")[0]
    assert "high-growth rate g1 of 18.0%" in p2.text and "highest: 13.3%" in p2.text and "confidence 86" in p2.text
    p7 = ptrs(view, "P7")[0]
    assert "+26% against the market price" in p7.text and "nearest edge: 13.3%" in p7.text
    assert float(p7.evidence[1]) == pytest.approx(64.80, abs=0.01) and "(+5% against the price)" in p7.text
    assert "-40.3" in ptrs(view, "P5")[0].text
    assert "the figures on this topic rose: free cash flow / net income 0.45 to 0.55" in ptrs(view, "P4")[0].text


def test_whatif_matches_running_the_model_by_hand():
    edge = max(t.high for t in build_combined(PACK, *kestrel()).forecast if t.key == "g1")
    c, an = kestrel(g1=edge * 100)
    assert an.outcomes["ddm"].adjusted_value == pytest.approx(64.80, abs=0.01)


# ---------------- each rule on its own ----------------
def test_p1_when_answers_on_the_topic_are_cautious():
    c, an = kestrel()
    c.combined = {"topics": {"1": [OTHER], "4": ["growth"]}}         # only the cautious answer (19) on growth
    view = build_combined(PACK, c, an)
    assert [p.id for p in row(view, "growth").pointers] == ["P1", "P4"] and "confidence 19" in ptrs(view, "P1")[0].text
    p4 = ptrs(view, "P4")[0].text                                    # one P4 naming both rising ratios
    assert "revenue growth 6.1% to 8.3%; EPS growth 9.9% to 15.3%" in p4


def test_no_p1_p2_in_the_middle_band():
    c, an = kestrel()
    c.combined = {"topics": {"4": ["growth"]}}                       # mean of 86 and 19 = 53: neither
    assert not [p for p in row(build_combined(PACK, c, an), "growth").pointers if p.id in ("P1", "P2")]


def _falling_margin_rows():
    lines = {r["Line item"]: [r[y] for y in Y] for r in sample_rows()[0]}
    lines["Gross profit"] = [1300, 1300, 1330, 1350, 1400]
    return [{"Line item": k, **dict(zip(Y, v))} for k, v in lines.items()]


def test_p3_and_p6_upbeat_margin_words_falling_margin():
    c, an = kestrel()
    c.historicals = _falling_margin_rows()
    view = build_combined(PACK, c, an)
    got = {p.id: p.text for p in row(view, "margins").pointers}
    assert set(got) == {"P3", "P6"}
    assert "the figures on this topic fell: gross margin 36.1% to 29.1%" in got["P3"]
    assert "check B9" in got["P6"] and "not classified yet" in got["P6"]
    c.facts["chk_B9"] = "warning"
    assert "Potential warning sign" in {p.id: p.text for p in row(build_combined(PACK, c, an), "margins").pointers}["P6"]


def test_disabled_pointer_is_not_shown():
    import yaml
    raw = yaml.safe_load((ROOT / "config" / "combined" / "combined.yaml").read_text(encoding="utf-8"))
    raw["pointers"]["P5"]["enabled"] = False
    view = build_combined(PACK, *kestrel(), st=build_combined_settings(raw))
    assert not ptrs(view, "P5") and ptrs(view, "P7")


def test_no_p7_without_conclusion_or_small_gap_or_long_term_rate_below():
    assert not ptrs(build_combined(PACK, *kestrel(conclude=False)), "P7")
    assert not ptrs(build_combined(PACK, *kestrel(price=75.0)), "P7")             # +4.5%: within 15%
    view = build_combined(PACK, *kestrel(g1=10, price=40.0))     # g1 above revenue growth but within DPS growth
    assert not ptrs(view, "P7") and not ptrs(view, "P2")            # and sustainable growth: not "above history"



# ---------------- parts missing, and safety ----------------
def test_two_parts_needed_and_missing_parts_named():
    view = build_combined(PACK, *kestrel(transcript=False, figures=False))
    assert not view.ready and view.missing == ["the company's figures (page 11)",
                                               "an earnings-call transcript (Module 10)"]
    view = build_combined(PACK, *kestrel(transcript=False))
    assert view.ready and not ptrs(view, "P5") and not [p for t in view.topics for p in t.pointers]
    view = build_combined(PACK, new_case(), None)
    assert view.parts == {"valuation": False, "figures": False, "language": False}


def test_building_the_view_never_changes_the_case():
    c, an = kestrel()
    before = json.dumps({"i": c.inputs, "p": c.interpretation, "h": c.historicals, "f": c.facts, "t": c.transcript,
                         "c": c.combined}, sort_keys=True, default=str)
    build_combined(PACK, c, an)
    after = json.dumps({"i": c.inputs, "p": c.interpretation, "h": c.historicals, "f": c.facts, "t": c.transcript,
                        "c": c.combined}, sort_keys=True, default=str)
    assert before == after


def test_pointer_wording_never_concludes():
    texts = [p["text"] for p in ST.pointers.values()]
    c, an = kestrel()
    c.historicals = _falling_margin_rows()
    texts += [p.text for p in build_combined(PACK, c, an).pointers]
    joined = " ".join(texts).lower()
    for word in ("misleading", "evasive", "aggressive", "manipulat", "fraud", "lying", "hiding", "warning",
                 "buy", "sell", "undervalued", "overvalued", "cheap"):
        assert word not in joined, word
    assert all(t.rstrip().endswith("?") for t in texts)


def test_reset_save_and_old_files():
    c, _ = kestrel()
    c.combined = {"topics": {"3": ["margins"]}, "readings": {"growth:P2": {"choice": "in tension", "note": "x"}}}
    back = load_case_bytes(save_case_bytes(c))
    assert back.combined == c.combined
    raw = json.loads(save_case_bytes(new_case()))
    raw["case"].pop("combined", None)
    assert load_case_bytes(json.dumps(raw).encode()).combined == {}
    e = new_case()
    e.combined = {"topics": {"1": []}}
    assert not e.is_empty()


def test_combined_package_never_imports_streamlit():
    for f in (ROOT / "evf" / "combined").glob("*.py"):
        assert "streamlit" not in f.read_text(encoding="utf-8"), f.name
    assert "streamlit" not in (ROOT / "evf" / "nlp" / "tone.py").read_text(encoding="utf-8")
