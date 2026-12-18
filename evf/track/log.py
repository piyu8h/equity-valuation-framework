"""The decision log (A7a, docs/20 F6): every judgement, override, assumption and choice in one dated table.

Built from what the case already records; nothing is stored twice. Entries recorded before dates were kept say
"date not recorded": a date is never invented.
"""
from __future__ import annotations

from dataclasses import dataclass

from evf.calcs import registry as R
from evf.track.call import MILESTONES, item_text

NO_DATE = "date not recorded"
FLAG = "FLAG (computed now, flag only):"
JUDGEMENT_KEYS = ("g", "g1", "g2", "n", "roe", "wacc", "r")
ADJ_LABELS = {"control_premium": "Control premium", "dlom": "Discount for lack of marketability",
              "illiquidity": "Illiquidity discount"}


@dataclass
class Entry:
    area: str
    item: str
    decision: str
    reason: str
    at: str          # ISO time, or "" when not recorded

    @property
    def when(self) -> str:
        return self.at[:16].replace("T", " ") + " UTC" if self.at else NO_DATE

    def row(self) -> list:
        return [self.area, self.item, self.decision, self.when, self.reason or "-"]


COLUMNS = ["Area", "Item", "Decision", "When", "Reason"]


def stamped(prev: dict | None, new: dict, keys, at_key: str = "at") -> str:
    """The time to record with an entry: kept when the decision did not change, now when it did. An entry with no
    recorded time stays undated until it changes (never back-dated)."""
    from evf.data.importer import now_iso
    prev = prev or {}
    if all(prev.get(k) == new.get(k) for k in keys):
        return prev.get(at_key, "")
    return now_iso()


def _num(v, unit):
    if v is None:
        return "empty"
    return f"{v:,.2f}%" if unit == "pct" else f"{v:,.4g}"


def decision_log(pack, case, with_audit: bool = True) -> list[Entry]:
    """with_audit=False leaves out the Thesis audit entries (the auditor reads the log for its T7 rule)."""
    from evf.interview import flow
    out: list[Entry] = []
    for u in flow.unresolved_items(pack, case.facts):
        mod = pack.module(u["module"]) if u["module"] != "?" else None
        out.append(Entry(f"Unresolved assumption{' (Module ' + str(mod['number']) + ')' if mod else ''}",
                         u["label"] + (" (critical)" if u["critical"] else ""), f"OPEN: {u['status']}", "", ""))

    for m, sel in (case.selection or {}).items():
        if sel.get("override_reason") is not None and m in R.CALCULATORS:
            verdict = (case.selection_basis or {}).get(m, "?")
            out.append(Entry("Module 6 method choice", R.CALCULATORS[m].title,
                             f"used as {sel.get('role', 'supporting')} against the engine's verdict '{verdict}'",
                             sel.get("override_reason") or "OPEN: no rationale written", sel.get("override_at", "")))

    for m, entry in (case.inputs or {}).items():
        if m not in R.CALCULATORS or m not in (case.selection or {}):
            continue
        mode = entry.get("mode") or R.default_mode(m)
        params = (entry.get("params") or {}).get(mode) or {}
        for s in R.CALCULATORS[m].specs(mode):
            p = params.get(s.key) or {}
            illus = p.get("provenance") == "Illustrative assumption"
            if not (s.key in JUDGEMENT_KEYS or illus) or (p.get("value") is None and not illus):
                continue
            area = "Module 7 assumption" if illus else "Module 7 judgement"
            out.append(Entry(area, f"{R.CALCULATORS[m].title}: {s.label}",
                             _num(p.get("value"), s.unit) + f" ({p.get('provenance') or 'User-provided'})",
                             p.get("note") or "no note: add one in Module 7's Note / source column", p.get("at", "")))

    ld = case.live_data or {}
    if ld.get("snapshot"):
        from evf.data import importer as I
        from evf.data import official as O
        d = I.case_draft(case)
        titles = {k.id: k.title for k in d.checks}
        for cid, dec in (ld.get("decisions") or {}).items():
            out.append(Entry(f"Company data check {cid}", titles.get(cid, cid), I.choice_label(cid, dec["choice"]),
                             dec.get("reason", ""), dec.get("at", "")))
        for k in I.open_flags(case, d):
            out.append(Entry(f"Company data check {k.id}", k.title, "OPEN: flagged, no decision yet", "", ""))
        names = {"beta": "Beta", "d0": "Current dividend D0", "wacc": "WACC"}
        for pid, dec in (ld.get("proposals") or {}).items():
            out.append(Entry("Company data proposal", names.get(pid, pid), I.choice_label(pid, dec["choice"]),
                             dec.get("reason", ""), dec.get("at", "")))
        for key, ch in (O.official(case).get("choices") or {}).items():
            line, year = key.split("|")
            out.append(Entry("Official check", f"{line}, year to {year}",
                             "official figure" if ch["choice"] == O.OFFICIAL else "kept Yahoo's figure",
                             ch.get("reason", ""), ch.get("at", "")))
        for g, v in (ld.get("imported") or {}).items():
            out.append(Entry("Company data import", {"facts": "Module 1 facts", "history": "page 11 history",
                                                     "inputs": "Module 7 starting values"}.get(g, g),
                             "brought into the case", "", v.get("at", "")))

    for key, label in ADJ_LABELS.items():
        a = (case.adjustments or {}).get(key)
        if a and a.get("pct"):
            out.append(Entry("Module 7 adjustment", label, f"{a['pct']:g}%",
                             a.get("rationale") or "OPEN: no rationale written", a.get("at", "")))

    for k in getattr(case, "calls", None) or []:
        out.append(Entry("Recorded call", f"Call {k['number']}: value {k['conclusion']['value']:,.2f} against price "
                         f"{k['price']['value']:,.2f}", f"recorded, fingerprint {k['fingerprint'][:12]}",
                         "; ".join(item_text(x) for x in k.get("claims") or []) or "no claims written",
                         k["recorded_at"]))
        for r in k.get("reviews") or []:
            out.append(Entry("Call review", f"Call {k['number']}, {MILESTONES[r['milestone']][0].lower()} review",
                             f"price {r['price']:,.2f} on {r['price_date']}", r.get("note", ""), r["at"]))

    from evf.scenarios import scenarios as S
    for scn in S.SCENARIOS:
        for did, e in (S.stored(case).get(scn) or {}).items():
            d = S.BY_ID.get(did)
            out.append(Entry("Scenario (A3)", f"{S.NAMES[scn]}: {d.label if d else did}",
                             S.fmt(e["value"], d.unit if d else "pct") + (f" ({S.BEYOND})" if e.get("beyond") else ""),
                             e.get("reason", ""), e.get("at", "")))
    if S.drivers_in_use(case):
        for f in S.checks(case):
            out.append(Entry("Scenario check", S.KIND_LABELS[f.kind], f"{FLAG} {f.text}", "", ""))

    out += comparables_entries(case)
    out += memo_entries(case)

    if with_audit:
        out += audit_entries(pack, case)

    it = case.interpretation or {}
    if it.get("approach"):
        pt = it.get("point_estimate")
        out.append(Entry("Module 8 conclusion", it.get("approach_label") or it["approach"],
                         "point estimate " + ("-" if pt is None else f"{pt:,.2f}"),
                         it.get("approach_rationale") or "OPEN: no rationale written", it.get("approach_at", "")))
    if it.get("conglomerate_reason"):
        out.append(Entry("Module 8 interpretation", "Conglomerate discount explanation", it["conglomerate_reason"],
                         it.get("conglomerate_evidence", ""), ""))
    return out


def comparables_entries(case) -> list[Entry]:
    """Comparable companies in the log (A4a): each peer with its reason, each exclusion, the basis, the benchmark and
    the premium, all dated; the peers' flags as flags."""
    from evf.comparables import model as CM
    if not CM.in_use(case) or not CM.stored_peers(case):
        return []
    mode = CM.mode_of(case)
    rows = {r.id: r for r in CM.table(case, mode)}
    out = []
    for p in CM.stored_peers(case):
        name = p.get("name") + (f" ({p['ticker']})" if p.get("ticker") else "")
        r = rows.get(p["id"])
        out.append(Entry("Comparable companies", f"Peer: {name}",
                         f"{p.get('kind', 'typed')} peer; {mode} " + (CM.fmt_multiple(r.multiple) if r else "-")
                         + (f", {r.status}" + (f" ({r.why})" if r.why and r.status != CM.EXCLUDED else "") if r else ""),
                         (p.get("reason") or "OPEN: no reason written") + f" | source: {p.get('source') or 'none'}",
                         p.get("at", "")))
        if p.get("excluded"):
            out.append(Entry("Comparable companies", f"Exclusion: {name}", "excluded by you",
                             p["excluded"].get("reason", ""), p["excluded"].get("at", "")))
        for f in (r.flags if r else []):
            out.append(Entry("Comparable companies", f"Peer: {name}", f"{FLAG} {f}", "", ""))
    cp = CM.part(case)
    for key, label in (("basis", "Basis"), ("standard", "Company's accounting standard")):
        if cp.get(key):
            out.append(Entry("Comparable companies", label, str(cp[key].get("value") or "not stated"), "",
                             cp[key].get("at", "")))
    name, why, at = CM.benchmark(case)
    if at:
        out.append(Entry("Comparable companies", "Benchmark", CM.BENCHMARKS[name],
                         why or ("" if name == "median" else "OPEN: no reason written"), at))
    pct, why, at = CM.premium(case)
    if at:
        out.append(Entry("Comparable companies", "Premium (+) or discount (-) to the benchmark", f"{pct:+g}%",
                         why or ("" if not pct else "OPEN: no reason written"), at))
    return out


def memo_entries(case) -> list[Entry]:
    """The investment memo in the log (A5b): each claim, the market difference, each catalyst, risk and trigger, dated;
    a claim that differs from your model with no explanation is OPEN; the checker's other flags are flags."""
    from evf.memo import memo as MEMO
    if not MEMO.has_content(case):
        return []
    A = "Investment memo"
    opts, bear = MEMO.driver_options(case), MEMO.bear_options(case)
    out = []
    for i, c in enumerate(MEMO.items(case, "claims"), 1):
        mv = MEMO.model_view(case, c)
        why = (c.get("why") or "").strip()
        reason = c.get("text") or ""
        if mv.differs:
            reason = (reason + " | " if reason else "") + (f"differs from your model, explained: {why}" if why else
                                                          "OPEN: differs from your model, no explanation")
        out.append(Entry(A, f"Claim {i}", MEMO.claim_line(case, c, opts), reason, c.get("at", "")))
    d = MEMO.memo(case).get("difference") or {}
    if d.get("text"):
        out.append(Entry(A, "Where you differ from the market",
                         MEMO.difference_options(case).get(d.get("driver"), "driver not chosen"), d["text"],
                         d.get("at", "")))
    for i, k in enumerate(MEMO.items(case, "catalysts"), 1):
        out.append(Entry(A, f"Catalyst {i}", f"{k.get('event') or 'event not named'}, expected {k.get('date') or 'no date'}"
                         + (f" (claim {k['claim']})" if k.get("claim") else ""),
                         f"date from: {k.get('date_source') or 'not stated'}", k.get("at", "")))
    for i, r in enumerate(MEMO.items(case, "risks"), 1):
        out.append(Entry(A, f"Risk {i}", bear.get(r.get("driver"), "no Bear driver chosen"), r.get("text") or "",
                         r.get("at", "")))
    for i, t in enumerate(MEMO.items(case, "triggers"), 1):
        out.append(Entry(A, f"Trigger {i}", MEMO.trigger_line(t), "", t.get("at", "")))
    for f in MEMO.check(case):
        if f.kind != MEMO.DIFFERS:                 # already OPEN on its claim
            out.append(Entry(A, f.part, f"{FLAG} {f.kind}: {f.text}", "", ""))
    return out


def audit_entries(pack, case) -> list[Entry]:
    """The Thesis audit in the log (A9b): every answer ever given, with its state, and each challenge still open
    (material: OPEN; minor: a flag). Older answers stay, marked superseded; nothing is edited."""
    from evf.audit import auditor as A
    rules = A.load_rules()
    items = A.review(case, pack=pack)
    live = {i.challenge.key: i for i in items}
    out = []
    all_answers = A.answers(case)
    for n, a in enumerate(all_answers):
        later = any(b["key"] == a["key"] for b in all_answers[n + 1:])
        i = live.get(a["key"])
        if later:
            state = "superseded by a later answer"
        elif i is None:
            state = "resolved by the change" if a["kind"] == A.CONCEDE else "no longer raised"
        elif i.state == A.EARLIER:
            state = "answered for earlier numbers"
        else:
            state = "current"
        title = rules.rules.get(a["rule"], {}).get("title", a["rule"])
        reason = (a["evidence"] + (f" (source: {a['source']})" if a["source"] else "")) if a["kind"] != A.CONCEDE \
            else f"changed: {a['change']}"
        out.append(Entry("Thesis audit", f"{a['rule']} {title}: {a['challenge']}",
                         f"{A.KINDS[a['kind']].lower()} ({state})", reason, a["at"]))
    for i in items:
        if i.open:
            ch = i.challenge
            dec = ("OPEN: material challenge unanswered" if ch.level == A.MATERIAL
                   else f"{FLAG} minor challenge unanswered")
            out.append(Entry("Thesis audit", f"{ch.rule} {ch.title}: {ch.text}",
                             dec + (" (numbers moved since the last answer)" if i.state == A.EARLIER else ""),
                             "", ""))
    return out


def open_count(entries: list[Entry]) -> int:
    return sum(1 for e in entries if e.decision.startswith("OPEN") or e.reason.startswith("OPEN"))


def undated_count(entries: list[Entry]) -> int:
    return sum(1 for e in entries if not e.at and not e.decision.startswith(("OPEN", FLAG)))
