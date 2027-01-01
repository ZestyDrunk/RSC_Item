#!/usr/bin/env python3
"""Build the RSC item site from a local RSC client folder.

Examples:
    python builder/build_item_site.py
    python builder/build_item_site.py --game-dir "<RSCクライアントフォルダ>" --out . --debug-json

Without --game-dir, the RSC_GAME_DIR environment variable is used if set,
otherwise the default install folder is assumed.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

BUILDER_DIR = Path(__file__).resolve().parent
ROOT_DIR = BUILDER_DIR.parent
if str(BUILDER_DIR) not in sys.path:
    sys.path.insert(0, str(BUILDER_DIR))

from rsc.constants import TARGET_RSC_VERSION  # noqa: E402
from rsc.site import build_site  # noqa: E402

DEFAULT_GAME_DIR = Path(r"C:\Program Files (x86)\Community\Red Stone")



def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="RSC アイテムサイト生成")
    parser.add_argument("--game-dir", type=Path,
                        default=Path(os.environ["RSC_GAME_DIR"]) if os.environ.get("RSC_GAME_DIR") else DEFAULT_GAME_DIR,
                        help="RSCクライアントフォルダ（既定: 標準インストール先、環境変数 RSC_GAME_DIR でも可）")
    parser.add_argument("--out", type=Path, default=ROOT_DIR,
                        help="出力フォルダ（既定: リポジトリ直下）")
    parser.add_argument("--debug-json", action="store_true",
                        help="debug/ に構造化JSONも出力する")
    args = parser.parse_args(argv)
    try:
        meta = build_site(args.game_dir, args.out, debug_json=args.debug_json)
    except Exception as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1
    version = meta.get("gameVersion")
    if version and version != TARGET_RSC_VERSION:
        print(f"[警告] 対象Version {TARGET_RSC_VERSION} に対して、クライアントは Version {version} です。")
    print(f"生成完了: アイテム {meta['itemCount']} 件 / オプション {meta['prefixCount']} 件")
    print(f"出力先: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
