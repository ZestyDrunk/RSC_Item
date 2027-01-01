"""Parse RSC item.dat into structured item and prefix-OP records.

Keep every field we can identify, keep
raw values for verification, and derive limits/badges/jobs in the builder
instead of asking the browser to re-parse display strings. Container,
encoding, jobs, types and Japanese text handling are RSC-specific.
"""
from __future__ import annotations

import hashlib
import struct
from pathlib import Path

from .constants import (
    BFU_ITEM_IDS,
    CONSUMABLE_TYPES,
    EQUIP_TYPES,
    ITEM_NAME_ENCODING,
    ITEM_RECORD_SIZE,
    JOBS,
    LANGUAGES,
    OP_RECORD_SIZE,
)
from .crypto import decode_scenario_buffer, generate_scenario_decode_key
from .effects import format_generate_effect, format_prefix_effect, format_unique_op, strip_color_tags


def _u16(record: bytes, offset: int) -> int:
    return struct.unpack_from("<H", record, offset)[0]


def _s16(record: bytes, offset: int) -> int:
    return struct.unpack_from("<h", record, offset)[0]


def _u32(record: bytes, offset: int) -> int:
    return struct.unpack_from("<I", record, offset)[0]


def _text(raw: bytes, encoding: str = ITEM_NAME_ENCODING) -> str:
    return strip_color_tags(raw.split(b"\x00")[0].decode(encoding, errors="ignore")).strip()


def resolve_jobs(job_mask: int, male_ok: bool, female_ok: bool, lang: str = "ja") -> tuple[list[int], list[str]]:
    """Return usable job indexes and requirement display lines."""
    all_jobs = list(range(len(JOBS)))
    enabled_bits = [i for i in all_jobs if (job_mask >> i) & 1]
    male_jobs = [i for i, (_, gender) in enumerate(JOBS) if gender == 0]
    female_jobs = [i for i, (_, gender) in enumerate(JOBS) if gender == 1]

    if len(enabled_bits) == len(JOBS) or not enabled_bits:
        if male_ok and not female_ok:
            return male_jobs, [LANGUAGES[lang]["maleOnly"]]
        if female_ok and not male_ok:
            return female_jobs, [LANGUAGES[lang]["femaleOnly"]]
        if male_ok and female_ok:
            return all_jobs, []
        return [], []

    usable = [
        i for i in enabled_bits
        if (JOBS[i][1] == 0 and male_ok) or (JOBS[i][1] == 1 and female_ok)
    ]
    return usable, [LANGUAGES[lang]["jobs"][i] for i in usable]


def compute_limits(record: bytes) -> list[str]:
    attr = _u32(record, 308)
    limits = []
    if (attr >> 14) & 1:
        limits.append("trade")
    if (attr >> 12) & 1:
        limits.append("bank")
    if _u16(record, 312) > 1999:
        limits.append("expiry")
    if (_u16(record, 144) >> 2) != 9999:
        limits.append("quest")
    if _u16(record, 76) in CONSUMABLE_TYPES and _u16(record, 146) == 1:
        limits.append("nostack")
    return limits


BADGE_LABELS = {1: "UNIQUE", 3: "QUEST", 4: "DX", 19: "ULTIMATE"}


def compute_badges(record: bytes) -> dict:
    """Icon badge animation indexes from itemType.sad.

    1=UNIQUE, 3=QUEST, 4=DX, 5..17=EXTRA grade, 19=ULTIMATE.
    RSC has extra equip types, so EQUIP_TYPES includes them. The exception
    flag suppresses all badges.
    """
    if _u16(record, 344):
        return {"tl": None, "br": None, "tlLabel": None, "brLabel": None}
    type_id = _u16(record, 76)
    attr = _u32(record, 308)
    flags = _u32(record, 340)
    tl = None
    if type_id != 50:
        if (_u16(record, 144) >> 2) != 9999:
            tl = 3
        elif (attr >> 26) & 1:
            grade = _u16(record, 334)
            if grade <= 12:
                tl = 5 + grade
        elif type_id in EQUIP_TYPES and _u16(record, 198) != 0xFFFF:
            tl = 1
    br = 19 if (flags >> 7) & 1 else (4 if (attr >> 24) & 1 else None)
    return {
        "tl": tl,
        "br": br,
        "tlLabel": BADGE_LABELS.get(tl, f"EXTRA-{tl - 5}" if tl is not None and 5 <= tl <= 17 else None),
        "brLabel": BADGE_LABELS.get(br),
    }


def quick_tags(item: dict) -> list[str]:
    req = item["reqLv"]
    drop = item["dropLv"]
    name = item["name"] or ""
    tags = []
    if item["id"] in BFU_ITEM_IDS:
        tags.append("BFU")
    if req == 775 and drop == 775 and item["id"] not in BFU_ITEM_IDS:
        tags.append("775")
    if req == 800 and "★" not in name:
        tags.append("800")
    if req == 900 and "IF" not in name.upper():
        tags.append("900")
    if req == 1000 and item["type"] != 44:
        tags.append("1000")
    if req == 1100 and drop == 1000:
        tags.append("1100")
    if req == 1250 and drop == 1250:
        tags.append("1250")
    badges = item.get("badges") or {}
    if badges.get("tl") == 1:
        tags.append("unique")
        if badges.get("br") == 4:
            tags.append("dxu")
    return tags


def _parse_item_record(record: bytes, names: dict[int, str],
                       item_templates: dict[int, str],
                       prefix_templates: dict[int, str],
                       lang: str = "ja") -> dict:
    item_id = _u32(record, 0)
    original_name = _text(record[4:68])
    local_name = strip_color_tags(names.get(item_id) or "").strip()
    type_id = _u16(record, 76)
    gender_word = _u16(record, 356)
    male_ok = bool(gender_word & 0x10)
    female_ok = bool(gender_word & 0x20)
    job_mask = _u32(record, 358)
    usable_jobs, requirement_lines = resolve_jobs(job_mask, male_ok, female_ok, lang)

    if type_id == 0:
        low_ap, high_ap = _u16(record, 110), _u16(record, 108)
    else:
        low_ap, high_ap = _u16(record, 108), _u16(record, 110)

    pairs = [
        {"low": _u16(record, 150), "high": _u16(record, 152)},
        {"low": _u16(record, 154), "high": _u16(record, 156)},
    ]
    for pair in pairs:
        if pair["high"] < pair["low"]:
            pair["high"] = pair["low"]

    generate_effects = []
    effect_texts = []
    for slot in range(4):
        base = 158 + slot * 10
        effect_id = _u16(record, base)
        if effect_id == 0xFFFF:
            continue
        selectors = [_u16(record, base + 2 + k * 2) for k in range(4)]
        params = [pairs[s] if 0 <= s < len(pairs) else {"low": 0, "high": 0} for s in selectors]
        generate_effects.append({
            "slot": slot + 1,
            "effectId": effect_id,
            "selectors": selectors,
            "params": params,
        })
        template = item_templates.get(effect_id) or prefix_templates.get(effect_id)
        if template:
            text = format_generate_effect(template, params, effect_id)
            if text:
                effect_texts.append(text)

    unique_ops = []
    unique_op_texts = []
    for slot in range(6):
        base = 198 + slot * 18
        effect_id = _u16(record, base)
        values = [_s16(record, base + 2 + k * 2) for k in range(8)]
        unique_ops.append({"slot": slot + 1, "effectId": effect_id, "values": values})
        if effect_id == 0xFFFF:
            continue
        template = prefix_templates.get(effect_id)
        if template:
            text = format_unique_op(template, values, effect_id, LANGUAGES[lang]["jobs"])
            if text:
                unique_op_texts.append(text)

    item = {
        "id": item_id,
        "name": local_name or original_name,
        "nameLocal": local_name,
        "nameOriginal": original_name,
        "type": type_id,
        "typeName": LANGUAGES[lang]["types"].get(type_id, str(type_id)),
        "icon": _u16(record, 138),
        "reqLv": _u16(record, 120),
        "dropLv": _u16(record, 148),
        "dropCoefficient": _u16(record, 330) or 1000,
        "stack": _u16(record, 146),
        "price": _u32(record, 96),
        "attack": {
            "low": low_ap,
            "high": high_ap,
            "speedRaw": _u16(record, 106),
            "range": _u16(record, 102),
            "damageRange": _u16(record, 104),
        },
        "reqStatus": list(struct.unpack_from("<7H", record, 122)),
        "jobs": usable_jobs,
        "jobNames": [LANGUAGES[lang]["jobs"][i] for i in usable_jobs],
        "requirementLines": requirement_lines,
        "gender": "male" if male_ok and not female_ok else ("female" if female_ok and not male_ok else ""),
        "limits": compute_limits(record),
        "badges": compute_badges(record),
        "effects": effect_texts,
        "uniqueOps": unique_op_texts,
        "raw": {
            "enableJob": record[78:96].hex(),
            "sellingType": _u16(record, 100),
            "durable": _u16(record, 112),
            "equipUseLimitValue": _u16(record, 114),
            "equipUseLimitContents": _u16(record, 116),
            "equipUseLimitMethod": _u16(record, 118),
            "shape": _u16(record, 136),
            "fieldShape": _u16(record, 140),
            "equippedShape": _u16(record, 142),
            "questRaw": _u16(record, 144),
            "generatePairs": pairs,
            "generateEffects": generate_effects,
            "uniqueOpSlots": unique_ops,
            "priceValue": _u16(record, 306),
            "attr": _u32(record, 308),
            "expire": [_u16(record, o) for o in (312, 314, 316, 318)],
            "enchant": [_u16(record, o) for o in (320, 322, 324, 326, 328)],
            "baseItem": _u16(record, 332),
            "extraGrade": _u16(record, 334),
            "premiumLevel": _u16(record, 336),
            "isIdPublicItem": _u16(record, 338),
            "flags": _u32(record, 340),
            "exceptionItem": bool(_u16(record, 344)),
            "premiumItemLevelForWithdraw": _u16(record, 348),
            "colorizeCoolTime": _u16(record, 350),
            "coolTimeSecond": _u16(record, 352),
            "nextEternalItemSerial": _u16(record, 354),
            "genderWord": gender_word,
            "jobMask": job_mask,
            "upgradePenaltyItemSerial": _u16(record, 362),
            "upgradeWordA": _u16(record, 364),
            "upgradeWordB": _u16(record, 366),
            "moveFieldSerial": _u16(record, 368),
            "requireMaxLevel": _u16(record, 370),
            "itemEffect": _u16(record, 372),
            "gvgWord": _u16(record, 374),
            "tail376": record[376:426].hex(),
        },
    }
    item["quick"] = quick_tags(item)
    return item


def _parse_op_record(record: bytes, prefix_names: dict[int, dict[str, str]],
                     prefix_templates: dict[int, str], lang: str = "ja") -> dict:
    op_id = _u16(record, 0)
    type_id = _u16(record, 4)
    values = [_u16(record, 6 + k * 2) for k in range(5)]
    original_first = _text(record[16:36])
    original_second = _text(record[36:56])
    local = prefix_names.get(op_id) or {}
    template = prefix_templates.get(type_id, "")
    return {
        "id": op_id,
        "code": _u16(record, 2),
        "type": type_id,
        "values": values,
        "name": strip_color_tags(local.get("first") or "").strip() or original_first,
        "nameSecond": strip_color_tags(local.get("second") or "").strip() or original_second,
        "nameOriginal": original_first,
        "nameOriginalSecond": original_second,
        "reqLv": _u16(record, 56),
        "price": _u16(record, 60),
        "effect": format_prefix_effect(template, values, type_id, LANGUAGES[lang]["jobs"]) if template else "",
        "template": template,
        "raw": {
            "word58": _u16(record, 58),
            "word62": _u16(record, 62),
            "word64": _u16(record, 64),
            "word66": _u16(record, 66),
            "tail68": record[68:160].hex(),
        },
    }


def parse_item_dat(path: Path, names: dict[int, str],
                   item_templates: dict[int, str],
                   prefix_templates: dict[int, str],
                   prefix_names: dict[int, dict[str, str]],
                   lang: str = "ja") -> dict:
    raw = Path(path).read_bytes()
    if len(raw) < 12:
        raise ValueError(f"item.dat is too small: {path}")
    raw_key = struct.unpack_from("<i", raw, 0)[0]
    decode_key = generate_scenario_decode_key(raw_key)
    item_count = struct.unpack("<i", decode_scenario_buffer(raw[4:8], decode_key))[0]
    header_unknown = struct.unpack_from("<I", raw, 8)[0]
    if item_count <= 0:
        raise ValueError(f"invalid item count: {item_count}")
    items_end = 12 + item_count * ITEM_RECORD_SIZE
    if len(raw) < items_end + 4:
        raise ValueError("item.dat does not contain the full item/OP blocks")

    decrypted_items = decode_scenario_buffer(raw[12:items_end], decode_key)
    items = []
    for i in range(item_count):
        record = decrypted_items[i * ITEM_RECORD_SIZE:(i + 1) * ITEM_RECORD_SIZE]
        if _u32(record, 0) != i:
            raise ValueError(f"item index is not sequential at {i}: {_u32(record, 0)}")
        items.append(_parse_item_record(record, names, item_templates, prefix_templates, lang))

    op_count = struct.unpack("<i", decode_scenario_buffer(raw[items_end:items_end + 4], decode_key))[0]
    ops = []
    if op_count > 0:
        ops_start = items_end + 4
        ops_end = ops_start + op_count * OP_RECORD_SIZE
        if len(raw) < ops_end:
            raise ValueError("item.dat does not contain the full OP block")
        for i in range(op_count):
            enc = raw[ops_start + i * OP_RECORD_SIZE:ops_start + (i + 1) * OP_RECORD_SIZE]
            record = decode_scenario_buffer(enc, decode_key)
            if _u16(record, 0) != i:
                raise ValueError(f"OP index is not sequential at {i}: {_u16(record, 0)}")
            ops.append(_parse_op_record(record, prefix_names, prefix_templates, lang))
    else:
        ops_end = items_end + 4

    return {
        "items": items,
        "prefixes": ops,
        "meta": {
            "itemDatSha256": hashlib.sha256(raw).hexdigest(),
            "itemDatBytes": len(raw),
            "rawKey": raw_key,
            "decodeKey": decode_key,
            "headerUnknown": header_unknown,
            "itemCount": item_count,
            "prefixCount": len(ops),
            "trailingBytesAfterOps": len(raw) - ops_end,
        },
    }
