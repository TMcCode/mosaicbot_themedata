#!/usr/bin/env python3
"""Consumer Trends '25: Experience Economy pack runner.

Theme slug: consumer-trends-25-experience-economy.
Live-venue FMP segments + total revenue for European/foreign names, FRED admissions CPI /
real DPI / services PCE / arts-rec employment, derived admissions-vs-income spread,
Wikipedia live-event brand basket, Kalshi Orlando hotel demand, transcript keywords.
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

from lib import experience_economy_alt as altlib
from lib import fmp_pack as fmp_packlib
from lib import fred as fredlib
from lib import kalshi_pack
from lib import pack_series as ps
from lib import r2 as r2lib
from lib import theme_score as scores
from lib.pack_derived import apply_derived_sums

PACK = "experience_economy"
R2_PREFIX = f"themedata/{PACK}"
CATALOG_PATH = ROOT / "config" / f"{PACK}_catalog.json"
OUT_DIR = ROOT / "data" / PACK
START_DATE = "2011-01-01"
FRED_START = "2018-01-01"


def build_pack() -> dict[str, Any]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    fetched_at = datetime.now(timezone.utc).isoformat()
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    series_out: dict[str, Any] = {}
    notes: list[str] = []
    errors: list[str] = []
    raw_fred: dict[str, list[dict[str, Any]]] = {}
    wiki_cache: list[dict[str, Any]] | None = None

    for meta in catalog.get("series") or []:
        key = meta["key"]
        src = meta.get("source") or ""
        if src in ("derived_sum", "derived_spread"):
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
                raw_fred[key] = pts
            elif src == "wikipedia_pageviews":
                if wiki_cache is None:
                    wiki_cache, wmeta = altlib.wikipedia_experience_basket(start_year=2020)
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

    # Derived: admissions CPI YoY minus real DPI YoY (percentage points), monthly.
    spread_meta = next((s for s in catalog["series"] if s.get("source") == "derived_spread"), None)
    if spread_meta and spread_meta["left_series_key"] in raw_fred and spread_meta["right_series_key"] in raw_fred:
        yl = altlib.yoy_by_month(raw_fred[spread_meta["left_series_key"]])
        yr = altlib.yoy_by_month(raw_fred[spread_meta["right_series_key"]])
        spread_pts = [
            {"date": f"{ym}-01", "value": round(yl[ym] - yr[ym], 3)}
            for ym in sorted(set(yl) & set(yr))
        ]
        if spread_pts:
            series_out[spread_meta["key"]] = ps.series_shell(
                spread_meta, points=spread_pts, fetched_at=fetched_at
            )
        else:
            notes.append("admissions_income_spread: no overlapping YoY months")
    else:
        errors.append("admissions_income_spread: missing left/right series")

    apply_derived_sums(
        catalog=catalog,
        series_out=series_out,
        fetched_at=fetched_at,
        notes=notes,
        errors=errors,
    )

    latest_dates = [s["points"][-1]["date"] for s in series_out.values() if s.get("points")]
    as_of = max(latest_dates) if latest_dates else fetched_at[:10]

    return {
        "pack": PACK,
        "theme_slug": "consumer-trends-25-experience-economy",
        "generated_at": fetched_at,
        "as_of": as_of,
        "series": series_out,
        "notes": notes,
        "errors": errors,
    }


def write_local(payload: dict[str, Any]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "latest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (OUT_DIR / "catalog.json").write_text(CATALOG_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    metrics_latest: dict[str, Any] = {}
    for k, s in (payload.get("series") or {}).items():
        pts = (s.get("raw") or {}).get("points") or s.get("points") or []
        latest_pt = pts[-1] if pts else None
        d_latest: dict[str, Any] = {}
        for dk, dv in (s.get("derived") or {}).items():
            if isinstance(dv, dict):
                d_latest[dk] = dv.get("latest")
            elif isinstance(dv, list) and dv:
                d_latest[dk] = dv[-1]
        metrics_latest[k] = {
            "latest": latest_pt,
            "derived": d_latest,
            "unit": s.get("unit"),
            "display_name": s.get("display_name"),
        }
    (OUT_DIR / "metrics_latest.json").write_text(
        json.dumps({"pack": PACK, "as_of": payload.get("as_of"), "metrics": metrics_latest}, indent=2),
        encoding="utf-8",
    )


def publish_r2(payload: dict[str, Any]) -> None:
    r2lib.put_json(f"{R2_PREFIX}/latest.json", payload)
    r2lib.put_json(f"{R2_PREFIX}/catalog.json", json.loads(CATALOG_PATH.read_text(encoding="utf-8")))
    ml = json.loads((OUT_DIR / "metrics_latest.json").read_text(encoding="utf-8"))
    r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", ml)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-r2", action="store_true")
    args = ap.parse_args()

    payload = build_pack()
    write_local(payload)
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
