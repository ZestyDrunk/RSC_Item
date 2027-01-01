"""Generate the split static site: index.html + assets/ + data/."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

from .constants import JOBS, LIMIT_LABELS, QUICK_FILTERS, TARGET_CHECKED_DATE, TARGET_RSC_VERSION, TYPE_GROUPS, TYPE_MAP
from .badges import build_badge_assets
from .icons import ICON_SIZE, build_icon_tiles
from .itemdb import parse_item_dat
from .lua_text import load_lua_table, load_prefix_names

BUILDER_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BUILDER_DIR / "web"


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read_game_version(game_dir: Path) -> str | None:
    config = game_dir / "rs_config.ini"
    if not config.is_file():
        return None
    for line in config.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip().lower().startswith("version="):
            return line.split("=", 1)[1].strip()
    return None


def _write_js(path: Path, variable: str, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    path.write_text(f"window.{variable} = {text};\n", encoding="utf-8")


def build_site(game_dir: Path, out_dir: Path, debug_json: bool = False) -> dict:
    game_dir = Path(game_dir)
    out_dir = Path(out_dir)
    item_dat = game_dir / "Data" / "Scenario" / "Red Stone" / "item.dat"
    icon_smi = game_dir / "Data" / "Misc" / "iconItem.smi"
    item_type_sad = game_dir / "Data" / "Interface" / "game" / "itemType.sad"
    lang_dir = game_dir / "lang" / "jp"
    inputs = {
        "itemDat": item_dat,
        "iconItemSmi": icon_smi,
        "itemTypeSad": item_type_sad,
        "itemNames": lang_dir / "special_itemNames.lua",
        "itemExplain": lang_dir / "special_itemExplain.lua",
        "prefixExplain": lang_dir / "special_prefixExplain.lua",
        "prefixNames": lang_dir / "special_prefixNames.lua",
    }
    missing = [str(path) for path in inputs.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing RSC input files:\n" + "\n".join(missing))

    jp_names = load_lua_table(inputs["itemNames"])
    item_templates = load_lua_table(inputs["itemExplain"])
    prefix_templates = load_lua_table(inputs["prefixExplain"])
    prefix_names = load_prefix_names(inputs["prefixNames"])
    parsed = parse_item_dat(item_dat, jp_names, item_templates, prefix_templates, prefix_names)
    items = parsed["items"]
    prefixes = parsed["prefixes"]

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "assets" / "item-icons").mkdir(parents=True, exist_ok=True)
    (out_dir / "data").mkdir(parents=True, exist_ok=True)

    icon_map = build_icon_tiles(
        icon_smi,
        {int(item["icon"]) for item in items},
        out_dir / "assets" / "item-icons",
    )
    for item in items:
        item["iconTile"] = icon_map.get(int(item["icon"]))
    badges = build_badge_assets(item_type_sad, out_dir / "assets" / "badges")

    # Copy the web template. Generated root files mirror builder/web.
    shutil.copyfile(WEB_DIR / "index.html", out_dir / "index.html")
    shutil.copyfile(WEB_DIR / "assets" / "style.css", out_dir / "assets" / "style.css")

    version = _read_game_version(game_dir)
    meta = {
        "title": "RSC アイテムデータ",
        "gameVersion": version,
        "targetVersion": TARGET_RSC_VERSION,
        "targetCheckedDate": TARGET_CHECKED_DATE,
        "generatedDate": date.today().isoformat(),
        "itemCount": len(items),
        "prefixCount": len(prefixes),
        "jobs": [name for name, _ in JOBS],
        "jobGenders": [gender for _, gender in JOBS],
        "types": {str(k): v for k, v in TYPE_MAP.items()},
        "typeGroups": [
            {"label": label, "types": types} for label, types in TYPE_GROUPS
        ],
        "limitLabels": LIMIT_LABELS,
        "quickFilters": QUICK_FILTERS,
        "iconSize": ICON_SIZE,
        "badges": {str(k): v for k, v in badges.items()},
        "inputs": {
            key: {"bytes": path.stat().st_size, "sha256": _sha256(path)}
            for key, path in inputs.items()
        },
        "itemDat": parsed["meta"],
    }
    # Public data stays lean: full raw records are only in debug JSON.
    # A small raw subset remains for the DEV view.
    public_items = []
    for item in items:
        public = {key: value for key, value in item.items() if key != "raw"}
        raw = item.get("raw") or {}
        public["raw"] = {
            key: raw.get(key)
            for key in (
                "attr", "flags", "jobMask", "genderWord", "questRaw",
                "extraGrade", "exceptionItem", "baseItem", "itemEffect",
                "coolTimeSecond", "requireMaxLevel",
                "equipUseLimitContents", "equipUseLimitValue", "equipUseLimitMethod",
            )
        }
        public_items.append(public)
    public_prefixes = [
        {key: value for key, value in prefix.items() if key != "raw"}
        for prefix in prefixes
    ]
    _write_js(out_dir / "data" / "meta.js", "RSC_META", meta)
    _write_js(out_dir / "data" / "items.js", "RSC_ITEMS", public_items)
    _write_js(out_dir / "data" / "prefixes.js", "RSC_PREFIXES", public_prefixes)

    if debug_json:
        debug_dir = out_dir / "debug"
        debug_dir.mkdir(parents=True, exist_ok=True)
        (debug_dir / "items.json").write_text(
            json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (debug_dir / "prefixes.json").write_text(
            json.dumps(prefixes, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (debug_dir / "meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return meta
