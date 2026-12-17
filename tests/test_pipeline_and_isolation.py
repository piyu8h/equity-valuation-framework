"""End-to-end (non-UI) tests: every scenario values, reports and exports; reset leaves no trace (FR-R.8)."""
import io

import pytest
from openpyxl import load_workbook

from evf.analysis import analyse
from evf.config_loader import load_pack
from evf.examples import build_case, load_examples
from evf.report.builder import build_report, to_markdown
from evf.report.export import to_excel, to_pdf
from evf.session.state import CASE_KEY, get_case, load_case_bytes, reset_session, save_case_bytes

PACK = load_pack("reading17")
EX = load_examples("reading17")

# Primary method each practice case must actually value (not just recommend)
PRIMARY_VALUED = {"s1": "ddm", "s2": "fcff", "s3": "sotp", "s4": "liquidation", "s5": "fcff", "s6": "ddm"}


def _excel_text(data: bytes) -> str:
    wb = load_workbook(io.BytesIO(data), read_only=True)
    parts = []
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            parts += [str(v) for v in row if v is not None]
    return "\n".join(parts)


@pytest.mark.parametrize("sid", sorted(EX))
def test_practice_case_values_reports_and_exports(sid):
    case = build_case(PACK, EX[sid])
    case.interpretation = {"approach": "primary", "approach_label": "Rely on the primary method",
                           "approach_rationale": "test", "thesis": "t", "conclusion": "c"}
    an = analyse(PACK, case)
    prim = an.outcomes[PRIMARY_VALUED[sid]]
    assert prim.result.ok, (sid, prim.result.missing, prim.result.errors)
    assert prim.result.value_per_share is not None
    if sid == "s4":
        # Going concern "uncertain": the headline is the forced-sale downside (audit F1). Forced equity is
        # negative, so shareholders get 0 per share; the orderly 0.87 is reported as the alternative.
        assert prim.result.extra["headline"] == "forced" and prim.result.value_per_share == 0
        assert prim.result.extra["range"][1] == pytest.approx(130 / 150)
        assert prim.sens is not None
    else:
        assert prim.result.value_per_share > 0
        assert prim.sens is not None and prim.tornado
    case.interpretation["point_estimate"] = prim.adjusted_value
    rep = build_report(PACK, case, an)
    # case 6 also brings a transcript and figures: appendices 15 (Module 10) and 16 (page 11). Every case with a
    # price and a growth or rate input gets "what the price implies" (A3b); s4 (asset-based only) has none. Every
    # case gets the Thesis audit (A9b).
    n = 20 if sid == "s6" else (17 if sid == "s4" else 18)
    n += 1 if sid in ("s1", "s2", "s5") else 0           # A4a: cases using multiples get the comparables appendix
    assert [s.number for s in rep.sections] == list(range(1, n))
    assert rep.sections[-1].title == "Appendix: decision log"            # A7a: always last when there are entries
    md = to_markdown(rep)
    assert EX[sid]["facts"]["company_name"] in md
    pdf = to_pdf(rep)
    assert pdf[:4] == b"%PDF" and len(pdf) > 2000
    xl = to_excel(PACK, case, an, rep)
    assert "Engine trace" in load_workbook(io.BytesIO(xl), read_only=True).sheetnames


def test_reset_clears_everything_in_the_store():
    store = {}
    case = get_case(store)
    case.facts.update(EX["s1"]["facts"])
    store["w:" + case.case_id + ":company_name"] = "Steadfast"   # simulated widget state
    store["w:" + case.case_id + ":tbl:upload"] = b"uploaded bytes"  # simulated upload buffer
    store["confirm_reset"] = True
    old_id = case.case_id
    new = reset_session(store)
    assert list(store.keys()) == [CASE_KEY]
    assert new.case_id != old_id and new.is_empty() and new.nav["module"] == "m1"


def test_sequential_cases_never_contaminate_each_other():
    """Run all five cases one after another with a reset in between, checking every output for leaks."""
    store = {}
    previous_markers: list[str] = []
    for sid in ["s1", "s2", "s3", "s4", "s5"]:
        case = get_case(store)
        assert case.is_empty(), f"case not empty before {sid}"
        built = build_case(PACK, EX[sid])
        case.facts, case.selection, case.inputs = built.facts, built.selection, built.inputs
        an = analyse(PACK, case)
        rep = build_report(PACK, case, an)
        outputs = to_markdown(rep) + _excel_text(to_excel(PACK, case, an, rep)) + save_case_bytes(case).decode()
        for marker in previous_markers:
            assert marker not in outputs, f"{marker!r} leaked into {sid}"
        previous_markers.append(EX[sid]["facts"]["company_name"])
        previous_markers.append(EX[sid]["facts"]["ticker"])
        reset_session(store)


def test_save_and_load_roundtrip_gets_fresh_id():
    case = build_case(PACK, EX["s3"])
    data = save_case_bytes(case)
    loaded = load_case_bytes(data)
    assert loaded.facts == case.facts and loaded.inputs == case.inputs
    assert loaded.case_id != case.case_id


def test_load_rejects_foreign_files():
    with pytest.raises(ValueError):
        load_case_bytes(b'{"hello": 1}')


def test_hidden_answers_are_pruned():
    from evf.interview.flow import prune_hidden
    facts = dict(EX["s1"]["facts"])
    facts["dividends"] = "none"          # dividend_link question is no longer shown
    removed = prune_hidden(PACK, facts)
    assert "dividend_link" in removed and "data_dividends" in removed
