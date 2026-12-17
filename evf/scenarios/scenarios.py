"""Stage A3a: Bear / Base / Bull scenarios built on evidence (docs/21, decisions G2-G5). No Streamlit here.

- A scenario is one set of drivers shared by every selected method, so "Bear" means the same world in each model.
- Base is the Module 7 inputs, never changed here.
- Bear and Bull are typed by the analyst, each value with a reason. The evidence beside each driver comes from the page
  11 history and the frozen company data; it is shown, never filled in (G3). A value outside it is allowed and
  labelled "beyond the evidence" (G4).
- The checks flag and never change a number (G5).
Percentages are stored as typed (8 = 8%), like Module 7's inputs.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from evf.analysis import apply_adjustments, method_inputs, selected_methods
from evf.calcs import registry as R

SCENARIOS = ("bear", "bull")
NAMES = {"bear": "Bear", "base": "Base", "bull": "Bull"}
BEYOND = "beyond the evidence"
PCT_RANGE = (-50.0, 100.0)
MAX_YEARS = 50
GAPS = ["Peers: none yet. The peer range comes with stage A4 (comparable companies).",
        "Macro shock (for example, interest rates up 1 point): none yet. It comes with stage A8 (event-impact model)."]

_GROWTH_MODES = ("components", "direct")
_ALL_FCF = ("components", "direct", "explicit")


@dataclass(frozen=True)
class Driver:
    id: str
    label: str
    unit: str            # pct | count
    better: int          # +1: higher raises value; -1: lower raises value; 0: depends (no direction check)
    uses: dict           # method -> {mode: input key}

    def key(self, method: str, mode: str) -> str | None:
        return (self.uses.get(method) or {}).get(mode)


DRIVERS = [
    Driver("growth", "Near-term growth (% a year)", "pct", +1,
           {"ddm": {"two_stage": "g1"}, "fcfe": {m: "g1" for m in _GROWTH_MODES},
            "fcff": {m: "g1" for m in _GROWTH_MODES}}),
    Driver("years", "Years of high growth", "count", 0,
           {"ddm": {"two_stage": "n"}, "fcfe": {m: "n" for m in _GROWTH_MODES}, "fcff": {m: "n" for m in _GROWTH_MODES}}),
    # A single-stage growth rate applies forever, so it is a long-term rate and is held to the ceiling.
    Driver("long_growth", "Long-term growth (% a year, forever)", "pct", +1,
           {"ddm": {"gordon": "g", "two_stage": "g2"}, "fcfe": {m: "g2" for m in _ALL_FCF},
            "fcff": {m: "g2" for m in _ALL_FCF}, "ri": {"single": "g"}}),
    Driver("r", "Required return on equity (%)", "pct", -1,
           {"ddm": {"gordon": "r", "two_stage": "r"}, "fcfe": {m: "r" for m in _ALL_FCF}, "ri": {"single": "r"}}),
    Driver("wacc", "WACC (%)", "pct", -1, {"fcff": {m: "wacc" for m in _ALL_FCF}}),
    Driver("roe", "Return on equity, ROE (%)", "pct", +1, {"ri": {"single": "roe"}}),
]
BY_ID = {d.id: d for d in DRIVERS}


def fmt(v, unit: str) -> str:
    if v is None:
        return "-"
    return f"{v:,.0f}" if unit == "count" else f"{v:.2f}%"


# ---------------- which drivers the case uses ----------------
@dataclass
class Use:
    method: str
    title: str
    mode: str
    key: str
    base: float | None      # the Module 7 value, as typed


def drivers_in_use(case) -> dict[str, list[Use]]:
    """{driver id: [Use per selected method that has it]}, in DRIVERS order; drivers no method uses are left out."""
    out = {}
    for d in DRIVERS:
        uses = []
        for m in selected_methods(case):
            if m not in R.CALCULATORS:
                continue
            mode, raw, _ = method_inputs(case, m)
            k = d.key(m, mode)
            if k:
                v = (raw.get(k) or {}).get("value")
                ok = isinstance(v, (int, float)) and not isinstance(v, bool)
                uses.append(Use(m, R.CALCULATORS[m].title, mode, k, float(v) if ok else None))
        if uses:
            out[d.id] = uses
    return out


def base_text(d: Driver, uses: list[Use]) -> str:
    vals = {round(u.base, 9) for u in uses if u.base is not None}
    if len(vals) <= 1:
        return fmt(next(iter(vals)), d.unit) if vals else "not entered"
    return ", ".join(f"{fmt(u.base, d.unit)} ({u.title})" for u in uses)


# ---------------- evidence ----------------
@dataclass
class Evidence:
    driver: str
    low: float | None = None        # percent; None = no lower bound in the evidence
    high: float | None = None
    lines: list = field(default_factory=list)

    @property
    def range_text(self) -> str:
        if self.low is None and self.high is None:
            return "no evidence on file: a reason only"
        if self.low is None:
            return f"at most {self.high:.2f}%"
        return f"{self.low:.2f}% to {self.high:.2f}%"


def history(case):
    from evf.data.importer import history_exclusions
    from evf.fundamentals.ratios import analyse_history, is_financial_institution
    ex = history_exclusions(case)
    fa = analyse_history(case.historicals, financial_institution=is_financial_institution(case.facts), excluded=ex)
    return fa, ex


def series(fa, rid: str):
    """(values in percent, years) of a page 11 ratio, the years with a value only."""
    r = fa.ratios.get(rid)
    if r is None:
        return [], []
    pairs = [(c.value * 100, y) for c, y in zip(r.cells, fa.years) if c.has_value]
    return [v for v, _ in pairs], [y for _, y in pairs]


def _summary(fa, rid: str):
    vals, years = series(fa, rid)
    if not vals:
        return None
    label = fa.ratios[rid].label
    if len(vals) == 1:
        return min(vals), max(vals), f"{label}: {vals[0]:.2f}% ({years[0]}, one year only; page 11)"
    return min(vals), max(vals), (f"{label}: lowest {min(vals):.2f}%, median {statistics.median(vals):.2f}%, highest "
                                  f"{max(vals):.2f}% ({len(vals)} years, {years[0]} to {years[-1]}; page 11)")


def _from_history(fa, rids, ev: Evidence):
    found = [s for s in (_summary(fa, r) for r in rids) if s]
    if found:
        ev.low, ev.high = min(s[0] for s in found), max(s[1] for s in found)
        ev.lines += [s[2] for s in found]
    else:
        ev.lines.append("No page 11 history for this driver: enter the figures on page 11, or give a reason only.")


def _capm(case):
    """(low, high, lines) of the cost of equity from the frozen beta data, or None."""
    from evf.data import importer as I
    if not I.frozen(case):
        return None
    d = I.case_draft(case)
    k, b = d.cost_of_equity, d.beta
    if not k or not b:
        return None
    rf, erp = k["rf"], k["erp"]
    cands = [("5-year weekly beta", b["beta"]), ("5-year beta less 1 standard error", b["beta"] - b["se"]),
             ("5-year beta plus 1 standard error", b["beta"] + b["se"]), ("adjusted (Blume) beta", b["adjusted"])]
    if b.get("short"):
        cands.append(("2-year weekly beta", b["short"]["beta"]))
    rs = [(n, bv, rf + bv * erp) for n, bv in cands]
    lines = [f"CAPM from the frozen data: risk-free {rf:.2f}% ({k['bond']['label']} on {k['bond']['date']}, less "
             f"{k['spread']:.2f}% default spread) + beta x equity risk premium {erp:.2f}% ({k['erp_source']})"]
    lines += [f"{n} {bv:.2f}: {r:.2f}%" for n, bv, r in rs]
    return min(r for *_, r in rs), max(r for *_, r in rs), lines


def evidence(case) -> dict[str, Evidence]:
    """Evidence for every driver in use. Computed from the case, so the same case gives the same evidence."""
    used = drivers_in_use(case)
    fa, ex = history(case)
    out = {}
    for did in used:
        ev = Evidence(did)
        if did == "growth":
            _from_history(fa, ("revenue_growth", "eps_growth", "dps_growth", "sustainable_growth"), ev)
        elif did == "roe":
            _from_history(fa, ("roe",), ev)
        elif did == "long_growth":
            lim = R.growth_limit(case.facts.get("currency")) or R.growth_limits()["*"]
            ev.high = lim[0] * 100
            ev.lines.append(f"Long-run ceiling {ev.high:.2f}%: {lim[1]}. A ceiling only: no long-run inflation or GDP "
                            "figure is on file, and none is invented.")
        elif did == "r":
            cap = _capm(case)
            if cap:
                ev.low, ev.high, ev.lines = cap[0], cap[1], cap[2]
            else:
                ev.lines.append("No beta in this case (freeze the company's data in Company data for a CAPM range): "
                                "a reason only.")
        elif did == "wacc":
            _wacc_evidence(case, ev)
        elif did == "years":
            ev.lines.append("No company history measures how long high growth lasts: a reason only.")
        out[did] = ev
    if ex and any(did in out for did in ("growth", "roe")):
        note = "Left out of the history (Company data, C5 and C6): " + "; ".join(
            f"{fa.years[i]} ({why})" for i, why in sorted(ex.items()))
        for did in ("growth", "roe"):
            if did in out:
                out[did].lines.append(note)
    return out


def _wacc_evidence(case, ev: Evidence):
    from evf.data import importer as I
    if not I.frozen(case):
        ev.lines.append("No company data frozen in this case, so no WACC proposal: a reason only.")
        return
    d = I.case_draft(case)
    p = I.wacc_proposal(case, d)
    if not p.get("ok"):
        ev.lines.append(f"No WACC proposal: {p.get('why')}. A reason only.")
        return
    after_tax_debt = p["wd"] * p["rd"] * (1 - p["tax"] / 100)
    ev.lines.append(f"{p['note']}: {p['wacc']:.2f}%")
    cap = _capm(case)
    if cap:
        ev.low, ev.high = p["we"] * cap[0] + after_tax_debt, p["we"] * cap[1] + after_tax_debt
        ev.lines.append(f"With the cost of equity across the CAPM range ({cap[0]:.2f}% to {cap[1]:.2f}%), same weights "
                        f"and cost of debt: {ev.low:.2f}% to {ev.high:.2f}%")
    else:
        ev.low = ev.high = p["wacc"]
    ev.lines += [f"Flag: {f}" for f in p["flags"]]


def beyond(ev: Evidence | None, value: float) -> bool:
    if ev is None:
        return False
    return (ev.low is not None and value < ev.low - 1e-9) or (ev.high is not None and value > ev.high + 1e-9)


# ---------------- saving the analyst's values ----------------
def stored(case) -> dict:
    return getattr(case, "scenarios", None) or {}


def has_values(case) -> bool:
    s = stored(case)
    return any(s.get(k) for k in SCENARIOS)


def save(case, entries: dict) -> int:
    """entries: {"bear"|"bull": {driver id: {"value": number or None, "reason": str}}}. Replaces the stored Bear and
    Bull values (only on the user's click). Every value needs a reason; raises ValueError naming what is missing or
    invalid, and then nothing is saved. Returns the number of values saved."""
    from evf.track.log import stamped
    used = drivers_in_use(case)
    ev = evidence(case)
    prev = stored(case)
    new, missing, bad = {}, [], []
    for scn in SCENARIOS:
        new[scn] = {}
        for did, e in (entries.get(scn) or {}).items():
            v, reason = (e or {}).get("value"), str((e or {}).get("reason") or "").strip()
            if v is None or (isinstance(v, float) and v != v):
                continue
            d = BY_ID.get(did)
            name = f"{NAMES[scn]} {d.label if d else did}"
            if d is None or did not in used:
                bad.append(f"{name}: no selected method uses this driver")
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                bad.append(f"{name}: not a number")
                continue
            v = float(v)
            if d.unit == "count" and (v != int(v) or not 0 <= v <= MAX_YEARS):
                bad.append(f"{name}: a whole number of years from 0 to {MAX_YEARS}")
                continue
            if d.unit == "pct" and not PCT_RANGE[0] <= v <= PCT_RANGE[1]:
                bad.append(f"{name}: a percent between {PCT_RANGE[0]:g} and {PCT_RANGE[1]:g}")
                continue
            if not reason:
                missing.append(name)
                continue
            item = {"value": v, "reason": reason, "beyond": beyond(ev.get(did), v),
                    "evidence": ev[did].range_text if did in ev else ""}
            item["at"] = stamped((prev.get(scn) or {}).get(did), item, ("value", "reason"))
            new[scn][did] = item
    if bad or missing:
        msg = []
        if missing:
            msg.append("Write a reason for each value: " + ", ".join(missing) + ".")
        if bad:
            msg.append("Not valid: " + "; ".join(bad) + ".")
        raise ValueError(" ".join(msg))
    case.scenarios = {**prev, **new}
    return sum(len(v) for v in new.values())


# ---------------- values per method ----------------
def _value(case, m, mode, raw, rows):
    res = R.run(m, mode, raw, rows, case.facts.get("currency"))
    if not res.ok:
        return None, ("; ".join(res.errors) or ("missing: " + ", ".join(res.missing) if res.missing else "no value"))
    return apply_adjustments(case, m, res.value_per_share)[0], ""


def scenario_raw(case, scn: str, m: str) -> tuple[str, dict, list]:
    """Module 7's inputs for method m with the scenario's drivers put in (Base: unchanged)."""
    mode, raw, rows = method_inputs(case, m)
    if scn == "base":
        return mode, raw, rows
    raw = dict(raw)
    for did, e in (stored(case).get(scn) or {}).items():
        k = BY_ID[did].key(m, mode) if did in BY_ID else None
        if k:
            raw[k] = {**(raw.get(k) or {}), "value": e["value"], "provenance": "Scenario"}
    return mode, raw, rows


@dataclass
class MethodValues:
    method: str
    title: str
    role: str
    has_drivers: bool
    values: dict        # scenario -> value per share or None
    errors: dict        # scenario -> text
    note: str = ""


def values(case) -> list[MethodValues]:
    """Value per share for Bear, Base and Bull for every selected method, after Module 7's adjustments where they
    apply. Methods without scenario drivers show Base only. Never averaged across methods."""
    out = []
    for m in selected_methods(case):
        if m not in R.CALCULATORS:
            continue
        mode, _, _ = method_inputs(case, m)
        has = any(d.key(m, mode) for d in DRIVERS)
        vals, errs = {}, {}
        for scn in ("bear", "base", "bull"):
            if scn != "base" and not has:
                vals[scn], errs[scn] = None, ""
                continue
            vals[scn], errs[scn] = _value(case, m, *scenario_raw(case, scn, m))
        note = "" if has else ("no scenario drivers: set the premium or discount in Comparable companies" if m == "multiples"
                               else "no scenario drivers in this method: Base only")
        out.append(MethodValues(m, R.CALCULATORS[m].title, case.selection[m].get("role", "supporting"), has, vals,
                                errs, note))
    return out


# ---------------- consistency checks (flag only) ----------------
@dataclass
class Flag:
    kind: str       # funded | ceiling | defined | direction | net | same_base | base_beyond
    scenario: str
    text: str
    subject: str = ""   # what the flag is about (method or driver id), stable when the numbers change


KIND_LABELS = {"funded": "Funded growth", "ceiling": "Long-term ceiling", "defined": "Defined value",
               "direction": "Direction", "net": "Scenario order", "same_base": "Same driver, same value",
               "base_beyond": "Base beyond the evidence"}


def _effective(case, scn: str, did: str) -> list[tuple[Use, float]]:
    """(use, value) for each method using the driver in this scenario: the scenario's value, else the Base."""
    e = (stored(case).get(scn) or {}).get(did) if scn != "base" else None
    return [(u, e["value"] if e else u.base) for u in drivers_in_use(case).get(did, [])
            if (e or u.base is not None)]


def _sustainable(case, scn: str):
    """(sustainable growth %, text) = median retention x ROE (the scenario's ROE when set, else the median history),
    or None when the history cannot give it."""
    fa, _ = history(case)
    ret, _ = series(fa, "retention_ratio")
    if not ret:
        return None
    b = statistics.median(ret) / 100
    roe_e = (stored(case).get(scn) or {}).get("roe") if scn != "base" else None
    if roe_e:
        roe, src = roe_e["value"], f"{NAMES[scn]} ROE"
    else:
        hist, _ = series(fa, "roe")
        if not hist:
            return None
        roe, src = statistics.median(hist), "median ROE on page 11"
    return b * roe, f"median retention {b:.0%} x {src} {roe:.2f}%"


def checks(case) -> list[Flag]:
    flags = []
    used = drivers_in_use(case)
    vals = {v.method: v for v in values(case)}
    lim = R.growth_limit(case.facts.get("currency")) or R.growth_limits()["*"]
    for scn in ("base", "bear", "bull"):
        if scn != "base" and not stored(case).get(scn):
            continue
        name = NAMES[scn]

        def own(*dids):       # a Bear or Bull is flagged only for what it sets itself; the rest repeats the Base
            return scn == "base" or any(x in (stored(case).get(scn) or {}) for x in dids)
        if "growth" in used and own("growth", "roe"):
            sg = _sustainable(case, scn)
            for g in sorted({round(v, 9) for _, v in _effective(case, scn, "growth")}):
                if sg and g > sg[0] + 1e-9:
                    flags.append(Flag("funded", scn, f"{name}: near-term growth {g:.2f}% is above sustainable growth "
                                      f"{sg[0]:.2f}% ({sg[1]}). Growth has to be paid for: say how (more debt, new "
                                      "shares, higher returns or a lower payout)."))
        for u, g in _effective(case, scn, "long_growth") if own("long_growth") else []:
            if g > lim[0] * 100 + 1e-9:
                flags.append(Flag("ceiling", scn, subject=u.method, text=f"{name}, {u.title}: long-term growth {g:.2f}% is above the long-run "
                                  f"ceiling {lim[0] * 100:.2f}% ({lim[1]}). No company outgrows the economy forever."))
        for u, g in _effective(case, scn, "long_growth") if own("long_growth", "r", "wacc") else []:
            rate_id = "wacc" if u.method == "fcff" else "r"
            rate = next((v for w, v in _effective(case, scn, rate_id) if w.method == u.method), None)
            if rate is not None and g >= rate - 1e-9:
                flags.append(Flag("defined", scn, subject=u.method, text=f"{name}, {u.title}: long-term growth {g:.2f}% is not below the "
                                  f"{'WACC' if rate_id == 'wacc' else 'required return'} {rate:.2f}%, so the "
                                  "constant-growth value does not exist."))
        if scn != "base":
            sign = -1 if scn == "bear" else +1
            for did, e in stored(case).get(scn, {}).items():
                d = BY_ID.get(did)
                if not d or not d.better:
                    continue
                for u in used.get(did, []):
                    if u.base is not None and d.better * (e["value"] - u.base) * sign < -1e-9:
                        flags.append(Flag("direction", scn, f"{name}: {d.label} {fmt(e['value'], d.unit)} is "
                                          f"{'better' if scn == 'bear' else 'worse'} than the Base "
                                          f"{fmt(u.base, d.unit)} ({u.title}). This can be right (for example, a "
                                          f"recession with falling rates); your reason: \"{e['reason']}\"."))
            for mv in vals.values():
                v, b = mv.values.get(scn), mv.values.get("base")
                if v is not None and b is not None and sign * (v - b) < -1e-9:
                    flags.append(Flag("net", scn, f"{name}: {mv.title} gives {v:,.2f}, "
                                      f"{'above' if scn == 'bear' else 'below'} the Base {b:,.2f}. The scenario's "
                                      "drivers pull in opposite directions: check that this is intended."))
    ev = evidence(case)
    for did, uses in used.items():
        d = BY_ID[did]
        for b in sorted({round(u.base, 9) for u in uses if u.base is not None}):
            if beyond(ev.get(did), b):
                flags.append(Flag("base_beyond", "base", subject=did, text=f"Base: {d.label} {fmt(b, d.unit)} is {BEYOND} "
                                  f"({ev[did].range_text}). Say why in the input's note in Module 7."))
    for did, uses in used.items():
        bases = {round(u.base, 9) for u in uses if u.base is not None}
        if len(bases) > 1:
            d = BY_ID[did]
            flags.append(Flag("same_base", "base", f"Base: {d.label} differs between methods ({base_text(d, uses)}). "
                              "One scenario should mean one world: align them in Module 7 or explain why in the "
                              "inputs' notes."))
    seen, out = set(), []
    for f in flags:
        if f.text not in seen:
            seen.add(f.text)
            out.append(f)
    return out


# ---------------- for the recorded call and the report ----------------
def snapshot(case) -> dict | None:
    """What a recorded call keeps: the analyst's Bear and Bull values with reasons and labels, the resulting values
    per method, and the flags at that moment. None when no Bear or Bull value was saved."""
    if not has_values(case):
        return None
    return {"drivers": {scn: {did: {k: e.get(k) for k in ("value", "reason", "beyond", "evidence")}
                              for did, e in (stored(case).get(scn) or {}).items()} for scn in SCENARIOS},
            "values": {mv.method: mv.values for mv in values(case)},
            "flags": [f.text for f in checks(case)]}
