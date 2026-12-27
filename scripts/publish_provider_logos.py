#!/usr/bin/env python3
"""Publish alt-data provider logos to the public bucket + index to private R2.

Reads ``config/provider_logos.json`` and ``assets/provider_logos/*.png``:

  r2://stockthemes-public/logos/providers/v0/<slug>.png   (served at storage.stockthemes.ai)
  r2://mosaic-themes/themedata/provider_logos.json         (admin Datasets tab reads this)
  ../MosaicBotMain_Local_Dev/config/themedata_provider_logos.json  (vendored, when present)

Usage:
  python scripts/publish_provider_logos.py
  python scripts/publish_provider_logos.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import r2  # noqa: E402
from lib.env import load_env  # noqa: E402

INDEX_PATH = ROOT / "config" / "provider_logos.json"
PUBLIC_PREFIX = "logos/providers/v0"
INDEX_R2_KEY = "themedata/provider_logos.json"
# MosaicBotMain's watchlist matcher reads this copy on hosts without this repo.
VENDORED_PATH = ROOT.parent / "MosaicBotMain_Local_Dev" / "config" / "themedata_provider_logos.json"
CACHE_CONTROL = "public, max-age=604800, stale-while-revalidate=86400"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="Validate files and print plan; upload nothing")
    args = ap.parse_args()

    load_env()
    doc = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    providers = doc.get("providers") or {}
    public_bucket = os.getenv("STOCKTHEMES_PUBLIC_BUCKET", "stockthemes-public").strip()

    missing = [p for p, m in providers.items() if not (ROOT / m["file"]).is_file()]
    if missing:
        print(f"missing logo files for: {', '.join(missing)}", file=sys.stderr)
        return 1

    for prov, meta in sorted(providers.items(), key=lambda kv: kv[0].lower()):
        key = f"{PUBLIC_PREFIX}/{meta['slug']}.png"
        if args.dry_run:
            print(f"would upload {meta['file']} -> r2://{public_bucket}/{key}")
            continue
        uri = r2.put_bytes(
            key,
            (ROOT / meta["file"]).read_bytes(),
            content_type="image/png",
            bucket=public_bucket,
            cache_control=CACHE_CONTROL,
        )
        print(f"{prov:28s} {uri}")

    if args.dry_run:
        print(f"would write index ({len(providers)} providers) -> {INDEX_R2_KEY}")
        return 0
    print(f"index -> {r2.put_json(INDEX_R2_KEY, doc)}")
    if VENDORED_PATH.parent.is_dir():
        VENDORED_PATH.write_text(INDEX_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"vendored -> {VENDORED_PATH} (commit in MosaicBotMain)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
