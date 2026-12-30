#!/usr/bin/env python3
"""Build config/providers.json from datasets.json. Does not rewrite the registry.

Usage:
  python scripts/build_provider_index.py
  python scripts/build_provider_index.py --dry-run
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.provider_index import INDEX_PATH, build_provider_index, write_provider_index  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="Print counts; write nothing")
    ap.add_argument("--publish", action="store_true", help="Upload config/providers.json to R2 themedata/providers.json")
    args = ap.parse_args()
    doc = build_provider_index()
    counts = doc["counts"]
    print(
        f"providers={counts['providers']} paid={counts['paid']} mixed={counts['mixed']} "
        f"free={counts['free']} logos={counts['with_logo']} themedata={counts['in_themedata']} "
        f"skipped_internal_rows={counts['skipped_internal_rows']}"
    )
    if args.dry_run:
        return 0
    write_provider_index()
    print(f"wrote {INDEX_PATH}")
    if args.publish:
        from lib.env import load_env
        from lib import r2

        load_env()
        print(f"published {r2.put_json('themedata/providers.json', doc)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
