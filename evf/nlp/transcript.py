"""Reads an earnings-call transcript and splits it into speakers, prepared remarks and Q&A pairs.

Two steps, so the screen can let the user correct roles in between (decision N3):
  parse_transcript(text)            -> ParsedTranscript: turns, speakers, a detected role (and reason) for each
  build_call(parsed, roles)         -> Call: scripted remarks, Q&A pairs, excluded boilerplate, unscored turns
The text itself is never changed, completed or invented: every part of a Call is a slice of the input.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field

from evf.nlp.settings import ConfidenceConfig, load_config
from evf.nlp.text import clean_quotes

ROLES = ("management", "analyst", "operator", "unknown")
ROLE_LABELS = {"management": "Management", "analyst": "Analyst", "operator": "Operator", "unknown": "Not sure"}

# A speaker's name: 1-5 capitalised words (initials, hyphens and apostrophes allowed, plus common particles).
_W = r"[A-Z][A-Za-z'\-]*\.?"
_NAME = rf"{_W}(?:\s+(?:{_W}|de|van|von|da|di|del|la|le|bin|al|der|den))" + r"{0,4}"
_SEP = r"(?:\s+(?:--|—|–|-)\s+|\s*,\s+|\s*;\s+)"
_LINE_SPEAKER = re.compile(rf"^(?P<name>{_NAME})(?:{_SEP}(?P<desc>.+?))?\s*:?\s*$")
_INLINE_SPEAKER = re.compile(rf"^(?P<name>{_NAME})(?:{_SEP}(?P<desc>[^:]{{1,80}}?))?\s*:\s+(?P<text>\S.*)$")
_PAGE_LINE = re.compile(r"^\s*(?:page\s+)?\d+(?:\s+of\s+\d+)?\s*$", re.I)
_ABBREV_END = ("inc.", "co.", "corp.", "ltd.", "l.p.", "llc.", "plc.", "s.a.", "n.v.", "ag.", "jr.", "sr.")
# Words that start a heading or a sentence, never a name: stops "Total Revenue" or "Thank You" becoming a speaker.
_NOT_NAME = {"thank", "thanks", "you", "good", "morning", "afternoon", "evening", "hello", "welcome", "okay", "yes",
             "no", "sure", "great", "the", "and", "i", "we", "our", "revenue", "revenues", "sales", "margin",
             "margins", "results", "outlook", "highlights", "overview", "summary", "guidance", "quarter", "total",
             "net", "gross", "operating", "financial", "financials", "segment", "segments", "update", "agenda",
             "strategy", "earnings", "call", "cash", "flow", "balance", "income", "fiscal", "full", "year",
             "first", "second", "third", "fourth", "q1", "q2", "q3", "q4", "page", "slide", "conference",
             "transcript", "end", "disclaimer", "duration", "copyright", "presentation", "question", "questions",
             "answer", "answers", "session", "remarks", "participants", "executives", "analysts", "company",
             "corporate", "other", "prepared", "management", "discussion", "operations", "business", "this",
             "that", "these", "in", "on", "for", "with", "as", "it", "if", "so", "but", "let", "now", "again"}


@dataclass
class Turn:
    index: int
    speaker: str
    descriptor: str
    text: str
    section: str | None        # heading in force when the turn started: "remarks", "qa" or None


@dataclass
class Speaker:
    name: str
    descriptor: str = ""
    group: str | None = None   # from a participants list: "management" / "analyst"
    role: str = "unknown"
    reason: str = ""
    turns: int = 0
    words: int = 0


@dataclass
class ParsedTranscript:
    turns: list[Turn]
    speakers: dict             # name -> Speaker, in order of first appearance
    warnings: list[str] = field(default_factory=list)

    def detected_roles(self) -> dict:
        return {n: s.role for n, s in self.speakers.items()}


@dataclass
class QAPair:
    number: int
    analyst: str
    question: str
    answerers: list[str] = field(default_factory=list)
    answer: str = ""


@dataclass
class Call:
    remarks: list              # [(speaker, label, text)] management scripted text, boilerplate removed
    pairs: list                # [QAPair]
    boilerplate: list          # [(speaker, paragraph)] excluded legal text
    unscored: list             # [(speaker, role, words, why)]
    warnings: list = field(default_factory=list)

    @property
    def remarks_text(self) -> str:
        return "\n\n".join(t for _, _, t in self.remarks)


# ---------------- reading files ----------------
def read_transcript(data: bytes, filename: str = "") -> str:
    """Text of an uploaded transcript (.txt or .pdf). Raises ValueError with a plain-language message."""
    name = filename.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        try:
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as exc:  # noqa: BLE001 - any PDF library error becomes a readable message
            raise ValueError(f"This PDF could not be read ({type(exc).__name__}). Try copying the text and pasting it.") from exc
        if not text.strip():
            raise ValueError("No text was found in this PDF. It may be a scanned image; paste the text instead.")
    elif name.endswith((".txt", ".text", ".md")) or not name:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
    else:
        raise ValueError("Please upload a .txt or .pdf file, or paste the text.")
    return clean_text(text)


def clean_text(text: str) -> str:
    text = clean_quotes(text).replace("\r\n", "\n").replace("\r", "\n").replace(" ", " ").replace("\t", " ")
    lines = [ln.rstrip() for ln in text.split("\n")]
    lines = [ln for ln in lines if not _PAGE_LINE.match(ln)]
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return out.strip()


# ---------------- classifying lines ----------------
def _plain(line: str) -> str:
    return re.sub(r"[\s:.\-—–*#=_]+$", "", re.sub(r"^[\s*#=_\-]+", "", line)).strip().lower()


def _heading(line: str, cfg: ConfidenceConfig) -> str | None:
    p = _plain(line)
    if not p or len(p) > 60:
        return None
    h = cfg.raw["headings"]
    for kind in ("participants_management", "participants_analyst", "participants_any", "qa", "remarks"):
        if p in [str(x).lower() for x in h[kind]]:
            return kind
    return None


def _role_name(name: str, cfg: ConfidenceConfig) -> str | None:
    n = name.lower().strip()
    r = cfg.raw["roles"]
    for role, key in (("operator", "operator_names"), ("analyst", "analyst_names"), ("management", "management_names")):
        if n in [str(x).lower() for x in r[key]]:
            return role
    return None


def _name_ok(name: str, cfg: ConfidenceConfig, allow_single: bool) -> bool:
    words = name.split()
    if any(w.lower().strip(".") in _NOT_NAME for w in words):
        return _role_name(name, cfg) is not None
    if len(words) == 1 and not allow_single:
        return _role_name(name, cfg) is not None
    return True


_TITLE_SMALL = {"of", "and", "the", "for", "at", "in", "to", "&", "de", "du", "y", "e", "und", "on", "with"}


def _prose(desc: str) -> bool:
    """A title or firm is mostly capitalised ('Chief Financial Officer', 'Analyst, Harbor Securities').
    Two or more ordinary lower-case words ('our CFO, will walk you through') means it is a sentence."""
    lower = [w for w in re.findall(r"[A-Za-z][A-Za-z'\-]*", desc) if w[0].islower() and w not in _TITLE_SMALL]
    return len(lower) >= 2


def _speaker_line(line: str, cfg: ConfidenceConfig):
    """(name, descriptor, inline_text, strength) if the line starts a speaker's turn, else None."""
    s = line.strip()
    if not s or len(s) > 400:
        return None
    m = _INLINE_SPEAKER.match(s)
    if m and _name_ok(m.group("name"), cfg, allow_single=False):
        return m.group("name"), (m.group("desc") or "").strip(), m.group("text").strip(), "strong"
    if len(s) > 120:
        return None
    m = _LINE_SPEAKER.match(s)
    if not m:
        return None
    name, desc = m.group("name").rstrip("."), (m.group("desc") or "").strip()
    if desc:
        if len(desc.split()) > 14 or _prose(desc):
            return None
        if desc.endswith((".", "?", "!")) and not desc.lower().endswith(_ABBREV_END):
            return None
        if not _name_ok(name, cfg, allow_single=False):
            return None
        return name, desc, "", "strong"
    if s.endswith((".", "?", "!", ",")) and _role_name(name, cfg) is None:
        return None
    if not _name_ok(name, cfg, allow_single=False):
        return None
    strength = "strong" if (_role_name(name, cfg) or s.endswith(":")) else "weak"
    return name, "", "", strength


# ---------------- parsing ----------------
def parse_transcript(text: str, cfg: ConfidenceConfig | None = None) -> ParsedTranscript:
    cfg = cfg or load_config()
    text = clean_text(text)
    lines = text.split("\n")

    # pass 1: classify every line
    items = []   # ("heading", kind) | ("speaker", name, desc, inline, strength) | ("text", line) | ("blank",)
    for ln in lines:
        if not ln.strip():
            items.append(("blank",))
            continue
        h = _heading(ln, cfg)
        if h:
            items.append(("heading", h))
            continue
        sp = _speaker_line(ln, cfg)
        items.append(("speaker", *sp) if sp else ("text", ln.strip()))

    # weak speaker lines (a bare name such as "Jane Doe") count only if the name is confirmed elsewhere
    strong = {it[1] for it in items if it[0] == "speaker" and it[4] == "strong"}
    weak_counts: dict = {}
    for it in items:
        if it[0] == "speaker" and it[4] == "weak":
            weak_counts[it[1]] = weak_counts.get(it[1], 0) + 1
    confirmed = strong | {n for n, k in weak_counts.items() if k >= 2}
    items = [it if not (it[0] == "speaker" and it[1] not in confirmed) else ("text", it[1]) for it in items]

    # pass 2: build turns; a speaker line with no text before the next speaker/heading is a listing entry
    turns, speakers, warnings = [], {}, []
    section, group = None, None
    current = None

    def close():
        nonlocal current
        if current is None:
            return
        name, desc, sect, grp, buf = current
        sp = speakers.setdefault(name, Speaker(name))
        if desc and not sp.descriptor:
            sp.descriptor = desc
        if grp and not sp.group:
            sp.group = grp
        body = re.sub(r"\n{3,}", "\n\n", "\n".join(buf)).strip()
        if grp and body and len(body.split()) <= 10 and not body.endswith((".", "?", "!")):
            # in a participants list, a short line under a name is that person's title, not something they said
            if not sp.descriptor:
                sp.descriptor = " ".join(body.split())
            body = ""
        if body:
            turns.append(Turn(len(turns), name, desc or sp.descriptor, body, sect))
            sp.turns += 1
            sp.words += len(body.split())
        current = None

    for it in items:
        kind = it[0]
        if kind == "heading":
            close()
            h = it[1]
            if h.startswith("participants"):
                group = {"participants_management": "management", "participants_analyst": "analyst"}.get(h, "any")
            else:
                section, group = h, None
        elif kind == "speaker":
            close()
            _, name, desc, inline, _strength = it
            current = (name, desc, section, group if group in ("management", "analyst") else None,
                       [inline] if inline else [])
        elif kind == "text":
            if current is None:
                continue                         # preamble text (title, date) is ignored
            current[4].append(it[1])
            if len(it[1].split()) > 12:
                group = None                     # real prose ends any participants list
        else:  # blank
            if current is not None and current[4] and current[4][-1] != "":
                current[4].append("")
    close()

    if not turns:
        warnings.append("No speakers were recognised. Each turn should start on its own line with the speaker's "
                        "name, for example 'Jane Doe -- Chief Financial Officer' or 'Operator:'.")
    _assign_roles(turns, speakers, cfg)
    # keep only speakers who actually spoke, in order of first appearance
    order = []
    for t in turns:
        if t.speaker not in order:
            order.append(t.speaker)
    listed_only = [n for n in speakers if n not in order]
    spoke = {n: speakers[n] for n in order}
    if listed_only and not order:
        warnings.append("Names were found in a participants list, but no spoken turns.")
    return ParsedTranscript(turns, spoke, warnings)


# ---------------- roles ----------------
def _match_keywords(desc: str, words) -> str | None:
    d = f" {desc.lower()} "
    for w in words:
        w = str(w).lower()
        if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", d):
            return w
    return None


def _descriptor_role(desc: str, cfg: ConfidenceConfig):
    r = cfg.raw["roles"]
    if not desc:
        return None, ""
    k = _match_keywords(desc, r["management_strong"])
    if k:
        return "management", f"title '{desc}' contains '{k}'"
    k = _match_keywords(desc, r["analyst_keywords"])
    if k:
        return "analyst", f"description '{desc}' contains '{k}'"
    k = _match_keywords(desc, r["management_weak"])
    if k:
        return "management", f"title '{desc}' contains '{k}'"
    return None, ""


def _assign_roles(turns: list[Turn], speakers: dict, cfg: ConfidenceConfig):
    # 1. names, participants lists and titles
    for sp in speakers.values():
        role = _role_name(sp.name, cfg)
        if role:
            sp.role, sp.reason = role, f"named '{sp.name}'"
        elif sp.group in ("management", "analyst"):
            sp.role, sp.reason = sp.group, f"listed under {sp.group} in the participants list"
        else:
            role, why = _descriptor_role(sp.descriptor, cfg)
            if role:
                sp.role, sp.reason = role, why
    # 2. the operator's introductions ("next question comes from Ann Lee with ..."; "over to our CFO, Ben Ito")
    for t in turns:
        if speakers[t.speaker].role != "operator":
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", t.text):
            low = sentence.lower()
            kind = "analyst" if ("question" in low or "line of" in low) else (
                "management" if any(k in low for k in ("turn the call", "turn it over", "hand the call", "over to",
                                                         "introduce", "hand over")) else None)
            if not kind:
                continue
            for name, sp in speakers.items():
                if sp.role == "unknown" and name in sentence:
                    sp.role, sp.reason = kind, f"introduced by the operator: \"{sentence.strip()[:90]}\""
    # 3. position: unknown speakers who first talk right after the operator in the Q&A are analysts;
    #    unknown speakers who only talk before the Q&A are management
    qa_start = _qa_start(turns, speakers, cfg)
    first_seen = {}
    for t in turns:
        first_seen.setdefault(t.speaker, t.index)
    for name, sp in speakers.items():
        if sp.role != "unknown":
            continue
        i = first_seen.get(name)
        if i is None:
            continue
        if qa_start is not None and i >= qa_start and i > 0 and speakers[turns[i - 1].speaker].role == "operator":
            sp.role, sp.reason = "analyst", "first spoke straight after the operator, during the Q&A"
        elif qa_start is None or all(t.index < qa_start for t in turns if t.speaker == name):
            sp.role, sp.reason = "management", "spoke only in the presentation part of the call"
    for sp in speakers.values():
        if sp.role == "unknown":
            sp.reason = "could not tell from the transcript: please choose"


def _qa_start(turns: list[Turn], speakers: dict, cfg: ConfidenceConfig, roles: dict | None = None) -> int | None:
    phrases = [str(p).lower() for p in cfg.raw["qa_start_phrases"]]
    role = (lambda n: roles.get(n, "unknown")) if roles else (lambda n: speakers[n].role)
    for t in turns:
        if t.section == "qa":
            return t.index
        if role(t.speaker) == "operator" and any(p in t.text.lower() for p in phrases):
            return t.index
        if role(t.speaker) == "analyst":
            return t.index
    return None


# ---------------- building remarks and Q&A pairs ----------------
def _is_boilerplate(paragraph: str, cfg: ConfidenceConfig) -> bool:
    b = cfg.raw["boilerplate"]
    low = paragraph.lower()
    return sum(1 for m in b["markers"] if str(m).lower() in low) >= int(b["min_hits"])


def _split_boilerplate(text: str, cfg: ConfidenceConfig):
    keep, drop = [], []
    for para in [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]:
        (drop if _is_boilerplate(para, cfg) else keep).append(para)
    return "\n\n".join(keep), drop


def build_call(parsed: ParsedTranscript, roles: dict | None = None, cfg: ConfidenceConfig | None = None) -> Call:
    """Scripted remarks and Q&A pairs, using `roles` (the user's corrections) where given."""
    cfg = cfg or load_config()
    roles = {**parsed.detected_roles(), **(roles or {})}
    turns = parsed.turns
    qa_start = _qa_start(turns, parsed.speakers, cfg, roles)
    remarks, pairs, boiler, unscored = [], [], [], []
    current: QAPair | None = None
    for t in turns:
        role = roles.get(t.speaker, "unknown")
        in_qa = qa_start is not None and t.index >= qa_start
        if role == "unknown":
            unscored.append((t.speaker, role, len(t.text.split()), "role not set"))
            continue
        if role == "operator":
            current = None
            continue
        if not in_qa:
            if role == "management":
                body, dropped = _split_boilerplate(t.text, cfg)
                boiler += [(t.speaker, d) for d in dropped]
                if body:
                    remarks.append((t.speaker, "prepared remarks", body))
            else:
                unscored.append((t.speaker, role, len(t.text.split()), "analyst speaking before the Q&A"))
            continue
        if role == "analyst":
            if current is not None and not current.answer:
                current.question += "\n\n" + t.text           # the same analyst continues the question
            else:
                current = QAPair(len(pairs) + 1, t.speaker, t.text)
                pairs.append(current)
            continue
        # management in the Q&A
        body, dropped = _split_boilerplate(t.text, cfg)
        boiler += [(t.speaker, d) for d in dropped]
        if not body:
            continue
        if current is None:
            remarks.append((t.speaker, "closing remarks" if pairs else "remarks at the start of the Q&A", body))
        else:
            current.answer = (current.answer + "\n\n" + body).strip()
            if t.speaker not in current.answerers:
                current.answerers.append(t.speaker)
    warnings = list(parsed.warnings)
    if qa_start is None:
        warnings.append("No question-and-answer part was found: only the remarks can be scored.")
    if not remarks:
        warnings.append("No management remarks were found before the Q&A.")
    return Call(remarks, pairs, boiler, unscored, warnings)
