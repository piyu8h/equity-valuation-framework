"""Settings for live company data (config/data/live_data.yaml), checked when loaded so a typo fails loudly."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from evf.fundamentals.ratios import load_settings as load_fa_settings

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "data" / "live_data.yaml"
CHECK_KEYS = ("beta_standard_errors", "beta_floor", "dividend_gap", "book_value_gap", "one_off_gap", "break_change",
              "base_year_multiple", "working_capital_points", "min_years", "date_spread_days", "ebit_gap",
              "beta_min_r2")


@dataclass(frozen=True)
class DataSettings:
    raw: dict
    user_agent: str
    timeout: float
    pause: float
    keep_minutes: float
    beta: dict
    bond_yields: dict
    risk_premiums: dict
    lines: dict            # page 11 line -> [(yahoo row, sign), ...]
    buybacks_row: tuple
    yahoo_ebit_row: str
    checks: dict


def build_settings(raw: dict) -> DataSettings:
    errors = []
    ua = str(raw.get("user_agent") or "")
    if not ua or "mozilla" in ua.lower() or "chrome" in ua.lower():
        errors.append("user_agent must name this app honestly (no browser disguise)")
    fa_lines = list(load_fa_settings().lines)
    lines = {}
    for name, opts in (raw.get("lines") or {}).items():
        if name not in fa_lines:
            errors.append(f"lines: '{name}' is not a line of the page 11 history table")
            continue
        lines[name] = tuple((o["row"], int(o.get("sign", 1))) for o in opts)
    missing = [n for n in fa_lines if n not in lines]
    if missing:
        errors.append(f"lines: no Yahoo row given for {missing}")
    checks = raw.get("checks") or {}
    for k in CHECK_KEYS:
        if not isinstance(checks.get(k), (int, float)) or checks[k] < 0:
            errors.append(f"checks: '{k}' must be a number of 0 or more")
    for cur, y in (raw.get("bond_yields") or {}).items():
        if not y.get("series") or not y.get("label"):
            errors.append(f"bond_yields: {cur} needs a series and a label")
    rp = raw.get("risk_premiums") or {}
    if not rp.get("as_of") or not rp.get("source"):
        errors.append("risk_premiums: source and as_of are required")
    for country, v in (rp.get("countries") or {}).items():
        if not all(isinstance(v.get(k), (int, float)) for k in ("erp", "default_spread")):
            errors.append(f"risk_premiums: {country} needs erp and default_spread as numbers")
    if errors:
        raise ValueError("config/data/live_data.yaml: " + "; ".join(errors))
    bb = raw["buybacks_row"]
    return DataSettings(raw=raw, user_agent=ua, timeout=float(raw.get("timeout_seconds", 30)),
                        pause=float(raw.get("pause_seconds", 0.5)), keep_minutes=float(raw.get("keep_minutes", 60)),
                        beta=raw["beta"], bond_yields=raw.get("bond_yields") or {}, risk_premiums=rp, lines=lines,
                        buybacks_row=(bb["row"], int(bb.get("sign", 1))), yahoo_ebit_row=raw.get("yahoo_ebit_row", "EBIT"),
                        checks=checks)


@lru_cache(maxsize=2)
def load_settings(path: str | None = None) -> DataSettings:
    p = Path(path) if path else CONFIG_PATH
    return build_settings(yaml.safe_load(p.read_text(encoding="utf-8")))
