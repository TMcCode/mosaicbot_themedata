#!/usr/bin/env python3
"""Buying a House '26: Home Mortgages pack runner.

Theme slug: buying-a-house-26-home-mortgages.
NY Fed purchase/cash-out/refi originations, listings + delinquency + debt service,
FMP production/servicing + PMI totals, Kalshi year-end 30y ATM ladder, wiki + transcripts.
Reuses mortgage_30y / existing_home_sales / case_shiller from home_improvement via scores.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from lib import fmp_pack as fmp_packlib
from lib import fred as fredlib
from lib import home_mortgages_alt as altlib
from lib import kalshi_pack
from lib import pack_series as ps
from lib import r2 as r2lib
from lib import theme_score as scores
from lib.pack_derived import apply_derived_sums

PACK = "home_mortgages"
R2_PREFIX = f"themedata/{PACK}"
CATALOG_PATH = ROOT / "config" / f"{PACK}_catalog.json"
OUT_DIR = ROOT / "data" / PACK
START_DATE = "2012-01-01"
FRED_START = "2012-01-01"


def build_pack() -> dict[str, Any]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    fetched_at = datetime.now(timezone.utc).isoformat()
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    series_out: dict[str, Any] = {}
    notes: list[str] = []
    errors: list[str] = []
    wiki_cache: list[dict[str, Any]] | None = None

    for meta in catalog.get("series") or []:
        key = meta["key"]
        src = meta.get("source") or ""
        if src == "derived_sum":
            continue
        try:
            pts: list[dict[str, Any]] = []
            if src == "kalshi":
                pts, note = kalshi_pack.fetch_from_meta(
                    meta,
                    out_dir=OUT_DIR,
                    r2_prefix=R2_PREFIX,
                    catalog_path=CATALOG_PATH,
                    fetched_at=fetched_at,
                    start=START_DATE,
                )
                notes.append(note)
            elif fmp_packlib.is_fmp_source(src):
                pts, note = fmp_caches.resolve(meta, start=START_DATE)
                notes.append(note)
            elif src == "fred":
                raw = fredlib.fetch_series(meta["fred_id"], observation_start=FRED_START)
                pts = [{"date": d, "value": v} for d, v in raw]
            elif src == "wikipedia_pageviews":
                if wiki_cache is None:
                    wiki_cache, wmeta = altlib.wikipedia_mortgage_basket(start_year=2018)
                    if wmeta.get("errors"):
                        notes.append(f"wiki partial errors: {wmeta['errors']}")
                pts = wiki_cache
            else:
                errors.append(f"{key}: unknown source {src}")
                continue

            if not pts:
                notes.append(f"{key}: 0 points returned")
                continue
            series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
        except Exception as exc:
            errors.append(f"{key}: {exc}")

    apply_derived_sums(
        catalog=catalog,
        series_out=series_out,
        fetched_at=fetched_at,
        notes=notes,
        errors=errors,
    )

    as_of = ""
    for s in series_out.values():
        pts = (s.get("raw") or {}).get("points") or []
        if pts:
            d = str(pts[-1].get("date") or "")[:10]
            if d > as_of:
                as_of = d

    return {
        "pack": PACK,
        "theme_slug": catalog.get("theme_slug"),
        "generated_at": fetched_at,
        "as_of": as_of,
        "series": series_out,
        "notes": notes,
        "errors": errors,
    }


def write_local(payload: dict[str, Any]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "latest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "catalog.json").write_text(
        CATALOG_PATH.read_text(encoding="utf-8"), encoding="utf-8"
    )
    metrics: dict[str, Any] = {}
    for key, s in (payload.get("series") or {}).items():
        pts = (s.get("raw") or {}).get("points") or s.get("points") or []
        latest = pts[-1] if pts else None
        metrics[key] = {
            "n": len(pts),
            "latest": latest,
            "yoy": ((s.get("derived") or {}).get("yoy_pct") or {}).get("latest"),
        }
    (OUT_DIR / "metrics_latest.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )


def publish_r2(payload: dict[str, Any]) -> None:
    r2lib.put_json(f"{R2_PREFIX}/latest.json", payload)
    r2lib.put_json(
        f"{R2_PREFIX}/catalog.json",
        json.loads(CATALOG_PATH.read_text(encoding="utf-8")),
    )
    ml = json.loads((OUT_DIR / "metrics_latest.json").read_text(encoding="utf-8"))
    r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", ml)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-r2", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    payload = build_pack()
    write_local(payload)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "series": list(payload["series"].keys()),
                    "errors": payload["errors"],
                    "notes": payload["notes"][:20],
                    "as_of": payload["as_of"],
                },
                indent=2,
            )
        )
        return
    if not args.no_r2:
        publish_r2(payload)
    scores.recompute_and_publish(
        payload,
        scores_dir=ROOT / "data" / "scores",
        skip_r2=args.no_r2,
        prefer_remote_recipe=False,
        sync_recipe=True,
    )
    print(
        f"[{PACK}] series={len(payload['series'])} errors={len(payload['errors'])} "
        f"as_of={payload['as_of']} r2={'off' if args.no_r2 else 'ok'}"
    )
    if payload["errors"]:
        print("ERRORS:", json.dumps(payload["errors"], indent=2))


if __name__ == "__main__":
    main()
