"""Tiny condition language shared by the interview (show_if) and the engine (rule 'when').

    {fact: value}          fact equals value
    {fact: [a, b]}         fact is one of the values
    {fact: {not: [a, b]}}  fact is answered and is none of the values
    {fact: {none_of: [a]}} fact is none of the values; an unanswered fact also counts (used for exclusions)
    {any: [cond, cond]}    at least one sub-condition holds
All keys must hold (AND). Unanswered facts (None / "") never match, except under none_of.
"""
from __future__ import annotations

from typing import Any

UNRESOLVED_VALUES = {"unknown", "uncertain", "undetermined"}


def norm(value: Any) -> Any:
    """Normalise YAML 1.1 booleans (yes/no) and numbers to the string codes used in facts."""
    if value is True:
        return "yes"
    if value is False:
        return "no"
    if isinstance(value, (int, float)):
        return str(value)
    return value


def _as_list(value: Any) -> list:
    if isinstance(value, (list, tuple, set)):
        return [norm(v) for v in value]
    return [norm(value)]


def is_answered(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str) and value.strip() == "":
        return False
    if isinstance(value, (list, tuple)) and len(value) == 0:
        return False
    return True


def is_unresolved(value: Any) -> bool:
    return (not is_answered(value)) or (isinstance(value, str) and value in UNRESOLVED_VALUES)


def matches(condition: dict | None, facts: dict) -> bool:
    if not condition:
        return True
    for key, expected in condition.items():
        if key == "any":
            if not any(matches(sub, facts) for sub in expected):
                return False
            continue
        value = facts.get(key)
        if isinstance(expected, dict) and "none_of" in expected:
            if is_answered(value) and norm(value) in _as_list(expected["none_of"]):
                return False
            continue
        if not is_answered(value):
            return False
        value = norm(value)
        if isinstance(expected, dict):
            if "not" in expected and value in _as_list(expected["not"]):
                return False
            continue
        if value not in _as_list(expected):
            return False
    return True
