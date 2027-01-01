"""Generate the split static site: index.html + assets/ + data/."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

from .constants import JOBS, LANGUAGES, QUICK_FILTERS, TARGET_CHECKED_DATE, TARGET_RSC_VERSION, TYPE_GROUPS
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
    lang_dirs = {"ja": game_dir / "lang" / "jp", "en": game_dir / "lang" / "en"}
    inputs = {
        "itemDat": item_dat,
        "iconItemSmi": icon_smi,
        "itemTypeSad": item_type_sad,
    }
    for lang, lang_dir in lang_dirs.items():
        for key, filename in (
            ("itemNames", "special_itemNames.lua"),
            ("itemExplain", "special_itemExplain.lua"),
            ("prefixExplain", "special_prefixExplain.lua"),
            ("prefixNames", "special_prefixNames.lua"),
        ):
            inputs[f"{key}_{lang}"] = lang_dir / filename
    # Japanese is required; English is optional so clients without the
    # English text still generate a Japanese-only site.
    required = [path for key, path in inputs.items() if not key.endswith("_en")]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing RSC input files:\n" + "\n".join(missing))
    languages = ["ja"]
    if all(inputs[f"{key}_en"].is_file() for key in
           ("itemNames", "itemExplain", "prefixExplain", "prefixNames")):
        languages.append("en")

    parsed_by_lang = {}
    for lang in languages:
        parsed_by_lang[lang] = parse_item_dat(
            item_dat,
            load_lua_table(inputs[f"itemNames_{lang}"]),
            load_lua_table(inputs[f"itemExplain_{lang}"]),
            load_lua_table(inputs[f"prefixExplain_{lang}"]),
            load_prefix_names(inputs[f"prefixNames_{lang}"]),
            lang=lang,
        )
    # Cross-language names power the sub-display and bilingual search.
    if len(languages) > 1:
        for lang in languages:
            other = next(code for code in languages if code != lang)
            other_items = {item["id"]: item for item in parsed_by_lang[other]["items"]}
            for item in parsed_by_lang[lang]["items"]:
                item["nameAlt"] = other_items[item["id"]]["name"]
                if not item["name"]:
                    item["name"] = item["nameAlt"]
            other_prefixes = {pfx["id"]: pfx for pfx in parsed_by_lang[other]["prefixes"]}
            for pfx in parsed_by_lang[lang]["prefixes"]:
                pfx["nameAlt"] = other_prefixes[pfx["id"]]["name"]
    parsed = parsed_by_lang["ja"]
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
    for lang in languages:
        for item in parsed_by_lang[lang]["items"]:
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
        "jobGenders": [gender for _, gender in JOBS],
        "typeGroups": [types for _, types in TYPE_GROUPS],
        "quickFilters": [f["id"] for f in QUICK_FILTERS],
        "languages": languages,
        "i18n": {
            lang: {
                "jobs": LANGUAGES[lang]["jobs"],
                "types": {str(k): v for k, v in LANGUAGES[lang]["types"].items()},
                "typeGroupLabels": LANGUAGES[lang]["typeGroupLabels"],
                "reqLabels": LANGUAGES[lang]["reqLabels"],
                "limitLabels": LANGUAGES[lang]["limitLabels"],
                "quickLabels": LANGUAGES[lang]["quickLabels"],
            }
            for lang in languages
        },
        "iconSize": ICON_SIZE,
        "badges": {str(k): v for k, v in badges.items()},
        "inputs": {
            key: {"bytes": path.stat().st_size, "sha256": _sha256(path)}
            for key, path in inputs.items() if path.is_file()
        },
        "itemDat": parsed["meta"],
    }
    # Public data stays lean: full raw records are only in debug JSON.
    # A small raw subset remains for the DEV view. Data files are split
    # by language so the browser only loads the language it shows.
    def public_items(lang_items):
        result = []
        for item in lang_items:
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
            result.append(public)
        return result

    _write_js(out_dir / "data" / "meta.js", "RSC_META", meta)
    for lang in languages:
        suffix = "" if lang == "ja" else f".{lang}"
        _write_js(out_dir / "data" / f"items{suffix}.js", "RSC_ITEMS",
                  public_items(parsed_by_lang[lang]["items"]))
        _write_js(out_dir / "data" / f"prefixes{suffix}.js", "RSC_PREFIXES",
                  [{key: value for key, value in pfx.items() if key != "raw"}
                   for pfx in parsed_by_lang[lang]["prefixes"]])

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
