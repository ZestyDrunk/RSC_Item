"""RSC-specific tables and site configuration."""

TARGET_RSC_VERSION = "612"
TARGET_CHECKED_DATE = "2027-01-01"
ITEM_RECORD_SIZE = 426
OP_RECORD_SIZE = 160
ITEM_NAME_ENCODING = "cp949"
LUA_ENCODING = "cp932"

# (name, gender) 0=male job, 1=female job
JOBS = [
    ("剣士", 0), ("戦士", 0), ("ウィザード", 0), ("ウルフマン", 0),
    ("ビショップ", 0), ("天使", 0), ("シーフ", 0), ("武道家", 0),
    ("ランサー", 1), ("アーチャー", 1), ("ビーストテイマー", 1), ("サマナー", 1),
    ("プリンセス", 1), ("リトルウィッチ", 1), ("ネクロマンサー", 1),
    ("悪魔", 1), ("霊術師", 1), ("闘士", 1), ("光奏師", 0), ("獣人", 0),
    ("メイド", 1), ("黒魔術師", 0),
]

TYPE_MAP = {
    0: "帽子", 1: "冠", 2: "グローブ", 3: "槍投", 4: "クロー", 5: "手首",
    6: "ベルト", 7: "足", 8: "首", 9: "指", 10: "耳", 11: "背中",
    12: "ブロ", 13: "腕刺青", 14: "肩刺青", 15: "十字架", 16: "鎧",
    17: "職鎧", 18: "片手剣", 19: "盾", 20: "両手剣", 21: "杖", 22: "牙",
    23: "棍棒", 24: "翼", 25: "短剣", 26: "弓", 27: "矢", 28: "槍",
    29: "笛", 30: "スリング", 31: "ボトル", 32: "棒", 33: "鞭",
    34: "原石", 35: "赤POT", 36: "青POT", 37: "水薬", 38: "能力アップ",
    39: "異常回復", 40: "復活系", 41: "鍵", 42: "帰還", 43: "必殺技の巻物",
    44: "お菓子", 45: "霊薬", 46: "魔法液", 47: "セッティング原石",
    48: "その他特殊アイテム", 49: "クエストアイテム", 50: "課金アイテム",
    51: "エンチャント系", 52: "ロト系", 54: "鎌", 55: "闘士武器",
    56: "本", 58: "双剣", 59: "ほうき", 60: "ダークコア",
    61: "コスチューム", 62: "魔法石",
}

TYPE_GROUPS = [
    ("武器", [18, 20, 28, 26, 21, 22, 23, 32, 24, 25, 29, 4, 30, 33, 54, 55, 56, 58, 59, 60]),
    ("防具", [8, 0, 1, 10, 6, 2, 5, 3, 16, 17, 7, 9, 11]),
    ("補助装備", [12, 15, 13, 14, 31, 19, 27, 61, 62]),
    ("その他", [44, 48, 51, 49, 47, 52, 34, 42, 40, 37, 39, 38, 50, 35, 41, 36, 45, 46, 43]),
]

REQ_LABELS = ["力", "敏捷", "健康", "知恵", "知識", "カリスマ", "幸運"]
EQUIP_TYPES = set(range(0, 34)) | {54, 55, 56, 58, 59, 60, 61, 62}
CONSUMABLE_TYPES = set(range(34, 48)) | {51}

LIMIT_LABELS = {
    "trade": "取引不可",
    "bank": "銀行不可",
    "expiry": "有効期限有",
    "quest": "クエスト",
    "nostack": "スタック不可",
}

# RSC quick filters. BFU is a named series, so its IDs are explicit config
# rather than a hidden special case in the UI code.
BFU_ITEM_IDS = frozenset(range(4912, 4929))
QUICK_FILTERS = [
    {"id": "775", "label": "775"},
    {"id": "BFU", "label": "BFU"},
    {"id": "800", "label": "800"},
    {"id": "900", "label": "900"},
    {"id": "1000", "label": "1000"},
    {"id": "1100", "label": "1100"},
    {"id": "1250", "label": "1250"},
    {"id": "unique", "label": "ユニーク"},
    {"id": "dxu", "label": "DXU"},
]

# English display tables. Job names match the client's English text;
# type names have no client source, so they are maintained here.
JOBS_EN = [
    "Knight", "Warrior", "Wizard", "Werewolf", "Priest", "Fallen Angel",
    "Rogue", "Fighter", "Magic Lancer", "Magic Archer", "Beast Tamer",
    "Summoner", "Princess", "Magical Girl", "Necromancer", "Devil",
    "Soul Bringer", "Champion", "Opticalist", "Beastman", "Maid",
    "Demon Sorceress",
]

TYPE_MAP_EN = {
    0: "Hat", 1: "Crown", 2: "Gloves", 3: "Throwing Spear", 4: "Claw",
    5: "Wrist", 6: "Belt", 7: "Shoes", 8: "Necklace", 9: "Ring",
    10: "Earring", 11: "Back", 12: "Brooch", 13: "Arm Tattoo",
    14: "Shoulder Tattoo", 15: "Cross", 16: "Armor", 17: "Job Armor",
    18: "One-Handed Sword", 19: "Shield", 20: "Two-Handed Sword",
    21: "Staff", 22: "Fang", 23: "Club", 24: "Wing", 25: "Dagger",
    26: "Bow", 27: "Arrow", 28: "Spear", 29: "Flute", 30: "Sling",
    31: "Bottle", 32: "Rod", 33: "Whip", 34: "Gemstone", 35: "Red Potion",
    36: "Blue Potion", 37: "Potion", 38: "Stat Boost", 39: "Cure",
    40: "Resurrection", 41: "Key", 42: "Return", 43: "Skill Scroll",
    44: "Snack", 45: "Elixir", 46: "Magic Liquid", 47: "Setting Gemstone",
    48: "Special Item", 49: "Quest Item", 50: "Cash Item", 51: "Enchant",
    52: "Lottery", 54: "Scythe", 55: "Champion Weapon", 56: "Book",
    58: "Dual Swords", 59: "Broom", 60: "Dark Core", 61: "Costume",
    62: "Magic Stone",
}

TYPE_GROUP_LABELS_EN = ["Weapons", "Armor", "Accessories", "Other"]
REQ_LABELS_EN = ["Strength", "Agility", "Health", "Wisdom", "Knowledge",
                 "Charisma", "Luck"]
LIMIT_LABELS_EN = {
    "trade": "Untradable",
    "bank": "Cannot Bank",
    "expiry": "Expires",
    "quest": "Quest",
    "nostack": "No Stack",
}
QUICK_FILTER_LABELS_EN = {"unique": "Unique"}

# Per-language display tables consumed by the builder and the web UI.
# Adding a language means adding an entry here plus its client Lua files.
LANGUAGES = {
    "ja": {
        "jobs": [name for name, _ in JOBS],
        "types": TYPE_MAP,
        "typeGroupLabels": [label for label, _ in TYPE_GROUPS],
        "reqLabels": REQ_LABELS,
        "limitLabels": LIMIT_LABELS,
        "quickLabels": {f["id"]: f["label"] for f in QUICK_FILTERS},
        "maleOnly": "男性キャラ専用アイテム",
        "femaleOnly": "女性キャラ専用アイテム",
    },
    "en": {
        "jobs": JOBS_EN,
        "types": TYPE_MAP_EN,
        "typeGroupLabels": TYPE_GROUP_LABELS_EN,
        "reqLabels": REQ_LABELS_EN,
        "limitLabels": LIMIT_LABELS_EN,
        "quickLabels": {
            f["id"]: QUICK_FILTER_LABELS_EN.get(f["id"], f["label"])
            for f in QUICK_FILTERS
        },
        "maleOnly": "Male characters only",
        "femaleOnly": "Female characters only",
    },
}
