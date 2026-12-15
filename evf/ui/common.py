"""Shared UI helpers. Every widget key contains the case ID, so a new case can never inherit widget state."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from evf.config_loader import ReadingPack, load_pack
from evf.session.state import CaseState, get_case

STATUS_ICON = {"not_started": "○", "in_progress": "◐", "complete": "●", "open_items": "◑", "stale": "⚠"}
SOURCE_BADGE = {"R17": ("Reading 17", "blue"), "CFA": ("Wider CFA", "violet"), "S": ("Supplementary", "orange"),
                "D": ("Design choice", "gray")}
VERDICT_COLOUR = {"primary": "green", "supporting": "blue", "caution": "orange", "need_info": "gray",
                  "not_appropriate": "red"}
PROV_COLOUR = {"User-provided": "blue", "External source": "violet", "External source (live)": "violet",
               "Calculated": "green",
               "Illustrative assumption": "orange", "Unresolved": "red"}


@st.cache_resource
def pack() -> ReadingPack:
    """Configuration only (no case data), so caching it across sessions is safe."""
    return load_pack("reading17")


def case() -> CaseState:
    return get_case(st.session_state)


def wkey(c: CaseState, *parts) -> str:
    return "w:" + c.case_id + ":" + ":".join(str(p) for p in parts)


def go(module_id: str, step: int | None = None):
    c = case()
    c.nav["module"] = module_id
    if step is not None:
        c.nav.setdefault("step", {})[module_id] = step


def source_badge(tag: str) -> str:
    key = (tag or "").split()[0].strip(",;") if tag else "D"
    label, colour = SOURCE_BADGE.get(key, (tag, "gray"))
    return f":{colour}-badge[{label}]"


def prov_badge(prov: str) -> str:
    return f":{PROV_COLOUR.get(prov, 'gray')}-badge[{prov}]"


def verdict_badge(verdict: str, label: str) -> str:
    return f":{VERDICT_COLOUR.get(verdict, 'gray')}-badge[{label}]"


def learn_panel(p: ReadingPack, keys: list[str], expanded: bool = False, title: str = "Learn: the concepts behind this question"):
    concepts = [p.content["concepts"][k] for k in keys or [] if k in p.content["concepts"]]
    if not concepts:
        return
    with st.expander(title, expanded=expanded, icon=":material/school:"):
        for c in concepts:
            st.markdown(f"**{c['title']}** · _{c['source']}_")
            st.write(c["text"])


def table_editor(c: CaseState, name: str, columns: list[tuple[str, str]], rows: list[dict],
                 with_provenance: bool = True, height: int | None = None) -> list[dict]:
    """Editable table whose edits survive navigation. Returns the current rows."""
    ek = wkey(c, "tbl", name)
    bk = ek + ":base"
    cols = [col for col, _ in columns] + (["Provenance", "Note"] if with_provenance else [])
    if ek not in st.session_state or bk not in st.session_state:
        df = pd.DataFrame(rows or [], columns=cols)
        for col in cols:
            if col not in df.columns:
                df[col] = None
        text_cols = {col for col, unit in columns if unit == "text"} | ({"Provenance", "Note"} if with_provenance else set())
        st.session_state[bk] = typed_frame(df[cols], text_cols)
    cfg = {}
    for col, unit in columns:
        if unit == "text":
            cfg[col] = st.column_config.TextColumn(col)
        else:
            cfg[col] = st.column_config.NumberColumn(col, format="%.4g" if unit in ("multiple", "count") else "%.2f")
    if with_provenance:
        from evf.calcs.registry import PROVENANCE
        cfg["Provenance"] = st.column_config.SelectboxColumn("Provenance", options=PROVENANCE, default="User-provided")
        cfg["Note"] = st.column_config.TextColumn("Note / source")
    edited = st.data_editor(st.session_state[bk], key=ek, num_rows="dynamic", column_config=cfg,
                            hide_index=True, height=height or "auto")
    out = []
    for rec in edited.to_dict("records"):
        clean = {k: clean_value(v) for k, v in rec.items()}
        if any(clean.get(col) not in (None, "") for col, _ in columns):
            out.append(clean)
    return out


def typed_frame(df: pd.DataFrame, text_cols: set) -> pd.DataFrame:
    """Give every column an editable dtype: text columns as strings, the rest as floats."""
    df = df.copy()
    for col in df.columns:
        if col in text_cols:
            df[col] = df[col].astype("string")
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
    return df


def clean_value(v):
    """Convert pandas missing markers (NaN, <NA>) to None and numpy scalars to plain Python."""
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        return v
    if hasattr(v, "item"):
        return v.item()
    return v


def as_float(v):
    """A stored number as a float for st.number_input, which crashes when a whole number (e.g. 25 from a
    saved case) meets float limits such as min_value=0.0 (audit finding F5). Non-numbers become None."""
    if isinstance(v, bool) or v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def replace_table(c: CaseState, name: str):
    """Force a table editor to rebuild from the case (e.g., after an upload)."""
    ek = wkey(c, "tbl", name)
    for k in (ek, ek + ":base"):
        st.session_state.pop(k, None)


def money(v, cur: str = "") -> str:
    if v is None:
        return "-"
    return f"{cur + ' ' if cur else ''}{v:,.2f}"
