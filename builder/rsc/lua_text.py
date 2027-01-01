"""Read the Japanese Lua text tables shipped with the RSC client."""
from __future__ import annotations

import re
from pathlib import Path

from .constants import LUA_ENCODING

_ENTRY_RE = re.compile(r'\[(\d+)\]\s*=\s*"((?:[^"\\]|\\.)*)"', re.DOTALL)
_PREFIX_NAME_RE = re.compile(
    r'\[(\d+)\]\s*=\s*\{\s*first\s*=\s*"((?:[^"\\]|\\.)*)"\s*,\s*second\s*=\s*"((?:[^"\\]|\\.)*)"',
    re.DOTALL,
)


def _unescape(text: str) -> str:
    return text.replace('\\"', '"').replace("\\n", "\n")


def load_lua_table(path: Path) -> dict[int, str]:
    text = Path(path).read_text(encoding=LUA_ENCODING, errors="ignore")
    return {int(k): _unescape(v) for k, v in _ENTRY_RE.findall(text)}


def load_prefix_names(path: Path) -> dict[int, dict[str, str]]:
    text = Path(path).read_text(encoding=LUA_ENCODING, errors="ignore")
    return {
        int(k): {"first": _unescape(first), "second": _unescape(second)}
        for k, first, second in _PREFIX_NAME_RE.findall(text)
    }
