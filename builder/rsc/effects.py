"""Format Effect / Unique OP / prefix templates.

The placeholder rules and EffectID 336-350 corrections come from the legacy
RSC pipeline, which documented them as client-derived. They are kept here as
explicit formatting rules instead of being mixed into extraction.
"""
from __future__ import annotations

import math
import re

_PLACEHOLDER_RE = re.compile(r"\[([+-]?)(\d+)\]")
_COLOR_TAG_RE = re.compile(r"<c:\w+>|<n>")


def strip_color_tags(text: str) -> str:
    # "##" is the client's percent marker in effect templates.
    return _COLOR_TAG_RE.sub("", text or "").replace("##", "%")


def _round_half_away(value: float) -> int:
    return int(math.floor(value + 0.5)) if value >= 0 else int(math.ceil(value - 0.5))


def adjust_effect_value(effect_id: int, occurrence: int, value: int) -> int:
    v = int(value)
    if effect_id == 336:
        if occurrence == 0:
            return _round_half_away(v * 0.5 + 1.0)
        if occurrence == 1:
            return v + 20
    elif effect_id == 337:
        if occurrence == 0:
            return _round_half_away(8.0 - v * 0.1)
        if occurrence == 1:
            return v * 3
    elif effect_id == 338:
        if occurrence == 0:
            return v + 5
    elif effect_id == 339:
        if occurrence == 1:
            return v * 200 + 100
    elif effect_id == 340:
        if occurrence == 0:
            return v * 2 + 10
    elif effect_id == 341:
        if occurrence == 0:
            return _round_half_away(v * 0.3 + 3.0)
    elif effect_id == 342:
        if occurrence == 0:
            return v * 10
        if occurrence == 1:
            return v + 1
    elif effect_id == 343:
        if occurrence == 0:
            return v * 50 + 100
    elif effect_id == 344:
        if occurrence == 0:
            return v + 5
        if occurrence == 1:
            return v * 2 + 10
    elif effect_id in (349, 350):
        if occurrence in (0, 1):
            return v * 100
    return v


def _format_range(lo: int, hi: int, sign: str) -> str:
    if sign == "-":
        lo, hi = -lo, -hi
    if lo == hi:
        return f"+{lo}" if sign == "+" and lo > 0 else str(lo)
    return f"{min(lo, hi)}~{max(lo, hi)}"


def format_generate_effect(template: str, params: list[dict], effect_id: int) -> str:
    """GenerateData: [k] refers to the k-th selector-resolved value pair."""
    occurrence = 0

    def repl(match: re.Match) -> str:
        nonlocal occurrence
        sign, index = match.group(1), int(match.group(2))
        current = occurrence
        occurrence += 1
        if index >= len(params):
            return ""
        pair = params[index]
        lo = adjust_effect_value(effect_id, current, int(pair["low"]))
        hi = adjust_effect_value(effect_id, current, int(pair["high"]))
        return _format_range(lo, hi, sign)

    return strip_color_tags(_PLACEHOLDER_RE.sub(repl, template or "")).strip()


def format_unique_op(template: str, values: list[int], effect_id: int = -1,
                     job_names: list[str] | None = None) -> str:
    """Unique OP: [k] refers directly to the k-th signed value.

    Effect 103 is special: [1] is a job index, shown as the job name.
    """

    def repl(match: re.Match) -> str:
        sign, index = match.group(1), int(match.group(2))
        if index >= len(values):
            return ""
        value = int(values[index])
        if effect_id == 103 and index == 1 and job_names and 0 <= value < len(job_names):
            return job_names[value]
        if value == 0xFFFF:
            return ""
        if sign == "+" and value > 0:
            return f"+{value}"
        if sign == "-":
            return str(-value)
        return str(value)

    return strip_color_tags(_PLACEHOLDER_RE.sub(repl, template or "")).strip()


def format_prefix_effect(template: str, values: list[int], effect_id: int = -1,
                         job_names: list[str] | None = None) -> str:
    """Prefix OP record: [0]=v0~v1, [1]=v2~v3, [2]=v4.

    Effect 103 is special: [1] is a job index, shown as the job name.
    """

    def repl(match: re.Match) -> str:
        sign, index = match.group(1), int(match.group(2))
        if effect_id == 103 and index == 1 and job_names and len(values) >= 3:
            job = int(values[2])
            if 0 <= job < len(job_names):
                return job_names[job]
        if index == 0 and len(values) >= 2:
            return _format_range(int(values[0]), int(values[1]), sign)
        if index == 1 and len(values) >= 4:
            return _format_range(int(values[2]), int(values[3]), sign)
        if index == 2 and len(values) >= 5:
            value = int(values[4])
            return f"+{value}" if sign == "+" and value > 0 else str(-value if sign == "-" else value)
        if index < len(values):
            return str(values[index])
        return ""

    return strip_color_tags(_PLACEHOLDER_RE.sub(repl, template or "")).strip()
