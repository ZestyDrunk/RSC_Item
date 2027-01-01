#!/usr/bin/env python3
"""Small regression tests for the RSC builder.

Run from the repository root:
    python builder/tests/test_rsc.py
    python builder/tests/test_rsc.py "<RSCクライアントフォルダ>"
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

BUILDER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BUILDER_DIR))

from rsc.crypto import decode_scenario_buffer, generate_scenario_decode_key  # noqa: E402
from rsc.effects import format_generate_effect, format_prefix_effect, format_unique_op  # noqa: E402
from rsc.itemdb import compute_badges, compute_limits, parse_item_dat, resolve_jobs  # noqa: E402
from rsc.lua_text import load_lua_table, load_prefix_names  # noqa: E402


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def test_crypto_roundtrip():
    data = bytes(range(256)) * 3
    for seed in (-1, 0, 1, 2):
        key = generate_scenario_decode_key(seed)
        check(decode_scenario_buffer(decode_scenario_buffer(data, key), key) == data,
              f"crypto roundtrip failed for seed {seed}")


def test_effect_formatting():
    check(format_generate_effect("防御力 [+0]", [{"low": 3, "high": 5}], 0) == "防御力 3~5",
          "generate effect range")
    check(format_unique_op("力 [0] 増加", [-2]) == "力 -2 増加", "signed unique op")
    check(format_prefix_effect("力 [0] 増加", [1, 3, 0, 0, 0]) == "力 1~3 増加",
          "prefix effect range")
    check(format_unique_op("resistance [0]##", [5]) == "resistance 5%",
          "percent marker")
    check(format_prefix_effect("[1]職業スキルレベル [0] 増加", [1, 1, 16, 16, 0],
                               103, ["剣士"] * 16 + ["霊術師"]) == "霊術師職業スキルレベル 1 増加",
          "job index in effect 103")


def test_jobs_limits_badges():
    usable, lines = resolve_jobs(0x3FFFFF, True, True)
    check(len(usable) == 22 and lines == [], "all jobs")
    usable, lines = resolve_jobs(0, True, False)
    check(lines == ["男性キャラ専用アイテム"] and usable, "male only")
    usable, lines = resolve_jobs(0, False, True, lang="en")
    check(lines == ["Female characters only"] and usable, "female only en")

    record = bytearray(426)
    struct.pack_into("<H", record, 76, 18)      # type
    struct.pack_into("<H", record, 144, 9999 << 2)
    struct.pack_into("<H", record, 146, 1)
    struct.pack_into("<H", record, 198, 0)      # unique slot present
    struct.pack_into("<I", record, 308, (1 << 14) | (1 << 24))
    check(compute_limits(bytes(record)) == ["trade"], "trade limit")
    check(compute_badges(bytes(record)) == {"tl": 1, "br": 4, "tlLabel": "UNIQUE", "brLabel": "DX"}, "badges")


def test_game_dir(game_dir: Path):
    lang = game_dir / "lang" / "jp"
    parsed = parse_item_dat(
        game_dir / "Data" / "Scenario" / "Red Stone" / "item.dat",
        load_lua_table(lang / "special_itemNames.lua"),
        load_lua_table(lang / "special_itemExplain.lua"),
        load_lua_table(lang / "special_prefixExplain.lua"),
        load_prefix_names(lang / "special_prefixNames.lua"),
    )
    items, prefixes = parsed["items"], parsed["prefixes"]
    check(items and items[0]["id"] == 0, "first item")
    check(all(item["name"] for item in items), "every item has a display name")
    check(prefixes and prefixes[0]["id"] == 0, "first prefix")
    print(f"game-dir OK: items={len(items)} prefixes={len(prefixes)} "
          f"trailing={parsed['meta']['trailingBytesAfterOps']}")


def main():
    test_crypto_roundtrip()
    test_effect_formatting()
    test_jobs_limits_badges()
    if len(sys.argv) > 1:
        test_game_dir(Path(sys.argv[1]))
    print("OK")


if __name__ == "__main__":
    main()
