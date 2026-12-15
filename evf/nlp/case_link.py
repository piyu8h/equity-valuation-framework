"""Link between the case (CaseState.transcript) and the confidence model, shared by the screen and the exports.

The case stores only what the user supplied: the transcript text, where it came from, an optional call label, and
the user's role choices. Everything else is recomputed here, so a saved case can never hold stale scores.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from evf.nlp.confidence import CallResult, analyse_call
from evf.nlp.settings import ConfidenceConfig, load_config
from evf.nlp.tone import CallTone, tone_call
from evf.nlp.transcript import Call, ParsedTranscript, build_call, parse_transcript

SAMPLE_PATH = Path(__file__).resolve().parents[2] / "config" / "nlp" / "sample_transcript.txt"
SAMPLE_SOURCE = "Fictional practice transcript (Kestrel Ridge Industrial Corp.)"

LIMITS = [
    "It measures **language** (how certain, specific and direct the words are), never intent or honesty. Cautious "
    "wording has innocent reasons: legal advice, real uncertainty, a second language, company culture.",
    "Confidence is **not evidence of value**, and over-confidence is itself a known risk. Use the scores as prompts "
    "for follow-up questions, not as a signal to buy or sell.",
    "Scores mean most next to the **same company's** earlier calls or the **same speaker**. Styles differ by industry "
    "and executive.",
    "The rules were checked on fictional examples only, not measured on real calls. The weights are starting values.",
    "**Tone** (is the news told as good or bad?) is a separate count of listed words. It misses sarcasm and context "
    "('liability' is neutral for an insurer), and good news told cautiously is still good news.",
]


@dataclass
class TranscriptAnalysis:
    parsed: ParsedTranscript
    call: Call
    result: CallResult
    roles: dict                  # the roles actually used (detected, then the user's choices on top)
    tone: CallTone | None = None  # tone (sentiment) of the same scored text, stage S5a


def sample_text() -> str:
    return SAMPLE_PATH.read_text(encoding="utf-8")


def analyse_transcript(t: dict | None, cfg: ConfidenceConfig | None = None) -> TranscriptAnalysis | None:
    """None when the case holds no transcript text."""
    if not t or not (t.get("text") or "").strip():
        return None
    cfg = cfg or load_config()
    parsed = parse_transcript(t["text"], cfg)
    detected = parsed.detected_roles()
    chosen = {k: v for k, v in (t.get("roles") or {}).items() if k in detected}
    call = build_call(parsed, chosen, cfg)
    return TranscriptAnalysis(parsed, call, analyse_call(call, cfg), {**detected, **chosen}, tone_call(call))
