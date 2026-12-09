"""Loads a reading's configuration pack (interview, rules, content) from config/<reading>/."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from evf.conditions import norm

CONFIG_ROOT = Path(__file__).resolve().parent.parent / "config"


@dataclass
class ReadingPack:
    reading_id: str
    interview: dict
    rules: dict
    content: dict
    fact_options: dict = field(default_factory=dict)   # fact -> [option values]
    fact_labels: dict = field(default_factory=dict)    # fact -> field label
    option_labels: dict = field(default_factory=dict)  # (fact, value) -> label
    fact_module: dict = field(default_factory=dict)    # fact -> module id

    # convenience accessors
    @property
    def modules(self) -> list[dict]:
        return self.interview["modules"]

    @property
    def steps(self) -> list[dict]:
        return self.interview["steps"]

    def module(self, module_id: str) -> dict:
        return next(m for m in self.modules if m["id"] == module_id)

    def method(self, method_id: str) -> dict:
        return next(m for m in self.rules["methods"] if m["id"] == method_id)

    def option_label(self, fact: str, value) -> str:
        if value is None:
            return "-"
        if isinstance(value, list):
            return ", ".join(self.option_label(fact, v) for v in value)
        return self.option_labels.get((fact, norm(value)), str(value))


def _normalise_options(fields: list[dict]) -> None:
    for f in fields:
        for opt in f.get("options", []) or []:
            opt["value"] = norm(opt["value"])


def load_pack(reading_id: str = "reading17", root: Path | None = None) -> ReadingPack:
    base = (root or CONFIG_ROOT) / reading_id
    with open(base / "interview.yaml", encoding="utf-8") as fh:
        interview = yaml.safe_load(fh)
    with open(base / "rules.yaml", encoding="utf-8") as fh:
        rules = yaml.safe_load(fh)
    with open(base / "content.yaml", encoding="utf-8") as fh:
        content = yaml.safe_load(fh)

    pack = ReadingPack(reading_id, interview, rules, content)
    for step in interview["steps"]:
        fields = step.get("fields", []) or []
        _normalise_options(fields)
        for f in fields:
            fact = f["fact"]
            pack.fact_module[fact] = step["module"]
            # 'short' is the name used in summaries (sidebar, report, Excel); 'label' sits under the question.
            pack.fact_labels[fact] = f.get("short") or f.get("label", fact)
            values = [o["value"] for o in f.get("options", []) or []]
            if f.get("dk"):
                values.append("unknown")
            if values:
                pack.fact_options[fact] = values
            for o in f.get("options", []) or []:
                pack.option_labels[(fact, o["value"])] = o["label"]
            if f.get("dk"):
                pack.option_labels[(fact, "unknown")] = "I don't know"
    # going_concern 'uncertain' etc. are ordinary options, already indexed.
    return pack
