"""Stage A2c-3: read the official figures from an annual report's financial-statements PDF, as a DRAFT the analyst
confirms line by line (approved 16 December 2026, amending decision P2 of doc 17). No Streamlit here.

The reader looks only at the statement pages (balance sheet, statement of profit and loss, statement of cash flows),
finds each of the ten lines by its usual wording, and returns the two printed years with the page of the file and the
printed label. It never fills a figure it cannot find, and nothing it returns is used until the analyst ticks each line
after comparing it with the page. A misread figure is still caught by the comparison with Yahoo's figures.
"""
from __future__ import annotations

import io
import ipaddress
import re
import socket
from dataclasses import dataclass, field
from urllib.parse import urlparse

import pypdf

MAX_BYTES = 30 * 1024 * 1024
HEADINGS = {
    "balance_sheet": re.compile(r"balance\s+sheet\s+as\s+at", re.I),
    "profit_loss": re.compile(r"statement\s+of\s+profit\s+(and|&)\s+loss\s+for\s+the", re.I),
    "cash_flow": re.compile(r"(statement\s+of\s+cash\s+flows?|cash\s+flow\s+statement)\s+for\s+the", re.I),
}
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
_DATE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(MONTHS) + r"),?\s+(\d{4})", re.I)
_DATE_US = re.compile(r"(" + "|".join(MONTHS) + r")\s+(\d{1,2}),?\s+(\d{4})", re.I)
UNITS = [(re.compile(r"in\s+crores?\b|crores?\)", re.I), "crore"), (re.compile(r"in\s+lakhs?\b|lakhs?\)", re.I), "lakh"),
         (re.compile(r"in\s+millions?\b", re.I), "millions"), (re.compile(r"in\s+thousands?\b|'000", re.I), "thousands")]
DASHES = {"-", "–", "—", "�", "−"}
_AMOUNT = re.compile(r"^\(?-?\d[\d,]*(\.\d+)?\)?$")

# Each line: the statement it is on, the wording to look for (in order), and how the values are combined.
#   "first": the first matching line;  "sum": every matching line added up;  "after": the first match below the anchor
RULES = {
    "Revenue": ("profit_loss", "first", [r"^(?:[ivx]+\.?\s+)?revenue\s+from\s+operations\b"]),
    "Pre-tax income": ("profit_loss", "first",
                       [r"^(?:[ivx]+\.?\s+)?profit\s*(?:/\s*\(loss\))?\s+before\s+tax(?!.*exceptional\s+items\s+and)"]),
    "Income tax expense": ("profit_loss", "tax", [r"^(?:[ivx]+\.?\s+)?total\s+tax\s+expenses?\b"]),
    "Net income": ("profit_loss", "after", [r"^(?:[a-z]\)\s*|\(?[a-z]\)\s*)?(owners|equity\s+holders|shareholders)\s+of"
                                            r"\s+the\s+(parent|company)\b"]),
    "Total assets": ("balance_sheet", "first", [r"^total\s+assets\b"]),
    "Book value of equity": ("balance_sheet", "first",
                             [r"^(?:equity\s+)?attributable\s+to\s+(the\s+)?(owners|equity\s+holders|shareholders)",
                              r"^total\s+equity\b"]),
    "Total debt": ("balance_sheet", "sum", [r"^(?:\(?[ivx]+\)\s*)?borrowings\b"]),
    "Operating cash flow": ("cash_flow", "first",
                            [r"^net\s+cash\s+(?:flow\s+)?(?:from|generated\s+(?:from|by))(?:\s*/\s*\(used\s+in\))?"
                             r"\s+operating\s+activities"]),
    "Capital expenditure": ("cash_flow", "sum", [r"^(?:purchase|acquisition)s?\s+of\s+property,?\s+plant\s+and\s+"
                                                 r"equipment", r"^(?:purchase|acquisition)s?\s+of\s+(?:other\s+)?"
                                                 r"intangible\s+assets"]),
    "Dividends paid": ("cash_flow", "first", [r"^dividends?\s+paid\b(?!.*tax)"]),
}
OUTFLOWS = ("Capital expenditure", "Dividends paid")


@dataclass
class Found:
    values: list                 # [latest year, previous year], as printed (report's unit); None where not printed
    page: int                    # page of the file, counted from 1
    label: str                   # the printed wording, shortened
    note: str = ""


@dataclass
class Reading:
    unit: str | None
    basis: str | None
    year_ends: list              # ISO dates, latest first, as printed in the statement headings
    pages: dict                  # statement -> [pages of the file]
    found: dict = field(default_factory=dict)       # line -> Found
    missing: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    @property
    def page_text(self) -> str:
        ps = sorted({p for v in self.pages.values() for p in v})
        return ", ".join(str(p) for p in ps)


# ---------------- reading ----------------
def _amount(tok: str):
    if tok in DASHES:
        return 0.0
    neg = tok.startswith("(") and tok.endswith(")") or tok.startswith("-")
    x = float(tok.strip("()").lstrip("-").replace(",", ""))
    return -x if neg else x


def _is_amount(tok: str, decimals: bool) -> bool:
    if tok in DASHES:
        return True
    if not _AMOUNT.match(tok):
        return False
    return ("." in tok) if decimals else ("." in tok or "," in tok or len(tok.strip("()-")) >= 3)


def split_line(line: str, decimals: bool = True) -> tuple[str, list]:
    """('label', [amounts]) where the amounts are the trailing run of numbers (or dashes for nil)."""
    toks = line.split()
    n = len(toks)
    while n and _is_amount(toks[n - 1], decimals):
        n -= 1
    nums = [_amount(t) for t in toks[n:]]
    label = " ".join(toks[:n])
    label = re.sub(r"\s+(\d+[a-z]?(\s*\([ivx]+\))?(\s*,\s*\d+[a-z]?)*|\d+\s*\([ivx]+\))$", "", label, flags=re.I)  # note
    return label.strip(), nums


def columns(nums: list) -> tuple[list, str]:
    """The two years' figures from a line's numbers: 2 -> both; 4 -> items 1 and 3 (the others are subtotals)."""
    if len(nums) == 2:
        return [nums[0], nums[1]], ""
    if len(nums) == 4:
        return [nums[0], nums[2]], "the line also prints subtotals; the item's own figures were taken"
    if len(nums) == 1:
        return [nums[0], None], "only one figure printed on the line: check it"
    if len(nums) == 3:
        return [nums[0], None], "three figures on the line: only the first was taken; check it"
    return [None, None], ""


_CONTEXT = re.compile(r"(?:as\s+at|as\s+of|ended|ending)\s*(?:on\s+)?$", re.I)


def _dates(text: str) -> list:
    """The two year ends of the statement: dates written after 'as at' or 'year ended' (not, say, the signing date);
    any date only when none is written that way."""
    out, ctx = [], []
    for rx in (_DATE, _DATE_US):
        for m in rx.finditer(text):
            g = m.groups()
            d = (f"{g[2]}-{MONTHS[g[1].lower()]:02d}-{int(g[0]):02d}" if rx is _DATE
                 else f"{g[2]}-{MONTHS[g[0].lower()]:02d}-{int(g[1]):02d}")
            (ctx if _CONTEXT.search(text[max(0, m.start() - 40):m.start()]) else out).append(d)
    out = ctx or out
    seen = []
    for d in out:
        if d not in seen:
            seen.append(d)
    return sorted(seen, reverse=True)[:2]



def page_texts(data: bytes) -> list[str]:
    if len(data) > MAX_BYTES:
        raise ValueError(f"The file is larger than {MAX_BYTES // 2**20} MB: upload only the financial statements.")
    try:
        r = pypdf.PdfReader(io.BytesIO(data))
        return [(p.extract_text() or "") for p in r.pages]
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"Could not read the file as a PDF ({type(e).__name__}).") from None


def statement_pages(texts: list[str]) -> dict:
    """statement -> pages (0-based) whose top part carries the statement's heading and which print figures. A cash
    flow statement continues onto the next page when that page prints figures and starts no other statement."""
    out = {k: [] for k in HEADINGS}
    for i, t in enumerate(texts):
        amounts = len(re.findall(r"\d[\d,]*\.\d{2}\b", t))
        if amounts < 10:
            continue
        for k, rx in HEADINGS.items():
            if rx.search(t) and not (k != "balance_sheet" and re.search(r"notes?\s+to\s+the", t[:200], re.I)):
                out[k].append(i)
    for k, ps in out.items():                 # keep the first run of consecutive pages (the statement itself)
        if ps:
            run = [ps[0]]
            for p in ps[1:]:
                if p == run[-1] + 1:
                    run.append(p)
            out[k] = run
    cf = out["cash_flow"]
    if cf and cf[-1] + 1 < len(texts):
        nxt = texts[cf[-1] + 1]
        if len(re.findall(r"\d[\d,]*\.\d{2}\b", nxt)) >= 10 and not any(
                rx.search(nxt) for k, rx in HEADINGS.items() if k != "cash_flow") and not re.search(
                r"notes\s+to\s+the", nxt[:300], re.I):
            cf.append(cf[-1] + 1)
    return out


def _lines(texts, pages):
    for p in pages:
        for ln in texts[p].splitlines():
            yield p, ln.strip()


def read_statements(data: bytes) -> Reading:
    return read_texts(page_texts(data))


def read_texts(texts: list[str]) -> Reading:
    pages = statement_pages(texts)
    if not any(pages.values()):
        raise ValueError("No balance sheet, statement of profit and loss or statement of cash flows was found in this "
                         "file. Upload the financial-statements part of the annual report (a text PDF, not a scan).")
    every = [p for ps in pages.values() for p in ps]
    head = " ".join(texts[p] for p in every)
    unit = next((u for rx, u in UNITS if rx.search(head)), None)
    basis = "consolidated" if re.search(r"consolidated", head, re.I) else (
        "standalone" if re.search(r"standalone", head, re.I) else None)
    years = _dates(" ".join(texts[ps[0]] for ps in pages.values() if ps))
    decimals = len(re.findall(r"\d\.\d{2}\b", head)) >= 20
    rd = Reading(unit, basis, years, {k: [p + 1 for p in v] for k, v in pages.items()})
    for line, (stmt, how, pats) in RULES.items():
        rxs = [re.compile(x, re.I) for x in pats]
        hits = []
        anchor_seen = how != "after"
        for p, ln in _lines(texts, pages[stmt]):
            label, nums = split_line(ln, decimals)
            if how == "after" and re.search(r"profit\s+for\s+the\s+(year|period)\s+attributable|attributable\s+to\s*:?$"
                                            r"|profit\s+(for\s+the\s+year\s+)?attributable\s+to", label, re.I):
                anchor_seen = True
            if not nums or not anchor_seen:
                continue
            if any(rx.search(label) for rx in rxs):
                hits.append((p, label, nums))
                if how in ("first", "after"):
                    break
        if how == "tax":
            if hits:
                pass
            else:                              # no total line: current tax plus deferred tax
                parts = []
                for p, ln in _lines(texts, pages[stmt]):
                    label, nums = split_line(ln, decimals)
                    if nums and re.search(r"^(?:[ivx]+\.?\s+|\(?[a-z]\)\s*)?(current|deferred)\s+tax\b", label, re.I) \
                            and not any(x[1].lower().startswith(label.lower()[:8]) for x in parts):
                        parts.append((p, label, nums))
                    if len(parts) == 2:
                        break
                if parts:
                    hits = parts
                    how = "sum"
        if how == "after" and not hits:      # no attribution lines: the company has no minority interests
            for p, ln in _lines(texts, pages[stmt]):
                label, nums = split_line(ln, decimals)
                if nums and re.search(r"^(?:[ivx]+\.?\s+)?(net\s+)?profit\s+for\s+the\s+(year|period)\b(?!.*from\s+"
                                      r"(continuing|discontinued))", label, re.I):
                    hits = [(p, label, nums)]
                    break
        if not hits:
            rd.missing.append(line)
            continue
        cols = [columns(n) for _, _, n in hits]
        vals = [sum(c[0][i] for c in cols) if all(c[0][i] is not None for c in cols) else None for i in (0, 1)]
        notes = [n for _, n in cols if n]
        if len(hits) > 1:
            notes.insert(0, "added up: " + " + ".join(h[1][:40] for h in hits))
        if line in OUTFLOWS:
            vals = [None if v is None else abs(v) for v in vals]
        vals = [None if v is None else round(v, 2) for v in vals]
        rd.found[line] = Found(vals, hits[0][0] + 1, hits[0][1][:70], "; ".join(notes))
    pl = " ".join(texts[p] for p in pages["profit_loss"])
    if re.search(r"discontinued\s+operations", pl, re.I):
        rd.notes.append("The statement of profit and loss shows discontinued operations: profit before tax and tax "
                        "were read for continuing operations; Yahoo may include the discontinued part.")
    if not unit:
        rd.notes.append("The unit was not found on the statement pages: choose it yourself.")
    if len(years) < 2:
        rd.notes.append("The two year-end dates were not found in the statement headings: check the years.")
    return rd


# ---------------- into the official-figures table ----------------
def match_years(reading: Reading, case_years: list) -> dict:
    """{printed year end: case year end} for the years the frozen data has (same date, or same year and month)."""
    out = {}
    for y in reading.year_ends:
        hit = next((c for c in case_years if c == y), None) or next((c for c in case_years if c[:7] == y[:7]), None)
        if hit:
            out[y] = hit
    return out


def to_rows(reading: Reading, case_years: list, lines: list) -> list[dict]:
    """Rows for the entry table: the proposed figures in the report's unit, with where each was read, unticked."""
    from evf.data.official import col
    ym = match_years(reading, case_years)
    rows = []
    for ln, where in lines:
        f = reading.found.get(ln)
        r = {"Line item": ln, "Where to find it": where}
        for c in sorted(case_years, reverse=True):
            r[col(c)] = None
        if f:
            for i, y in enumerate(reading.year_ends[:2]):
                if y in ym and f.values[i] is not None:
                    r[col(ym[y])] = f.values[i]
            r["Read from"] = f"file page {f.page}: {f.label}" + (f" ({f.note})" if f.note else "")
        else:
            r["Read from"] = "not found: type it, or leave it empty"
        r["Checked"] = False
        rows.append(r)
    return rows


# ---------------- fetching a PDF the analyst names ----------------
def fetch_pdf(url: str, session=None) -> tuple[bytes, str]:
    """Download a PDF from a link the analyst typed (the company's own site). Honest name, one request, https only,
    public addresses only. Returns (bytes, file name)."""
    from evf.data.settings import load_settings as data_settings
    u = urlparse((url or "").strip())
    if u.scheme != "https" or not u.hostname:
        raise ValueError("Give the full https link of the PDF (for example from the company's investor page).")
    try:
        addrs = {a[4][0] for a in socket.getaddrinfo(u.hostname, 443)}
    except OSError:
        raise ValueError(f"The address {u.hostname} could not be found.") from None
    if any(not ipaddress.ip_address(a).is_global for a in addrs):
        raise ValueError("That address is not a public website.")
    import requests
    s = session or requests.Session()
    r = s.get(url, headers={"User-Agent": data_settings().user_agent}, timeout=30,
              stream=True)
    if r.status_code != 200:
        raise ValueError(f"The website answered {r.status_code}: it did not give the file. Download it in your "
                         "browser and upload it instead.")
    data = b""
    for chunk in r.iter_content(65536):
        data += chunk
        if len(data) > MAX_BYTES:
            raise ValueError(f"The file is larger than {MAX_BYTES // 2**20} MB: link only the financial statements.")
    if not data.startswith(b"%PDF"):
        raise ValueError("The link did not return a PDF. Download it in your browser and upload it instead.")
    return data, u.path.rsplit("/", 1)[-1] or "report.pdf"
