#!/usr/bin/env python3
"""MegaTech '25: Nvidia GPU Complex pack runner."""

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
from lib import nvidia_gpu_complex_alt as altlib
from lib import pack_series as ps
from lib import r2 as r2lib
from lib import theme_score as scores
from lib.pack_derived import apply_derived_sums

PACK = "nvidia_gpu_complex"
CATALOG_PATH = ROOT / "config" / f"{PACK}_catalog.json"
OUT_DIR = ROOT / "data" / PACK
START_DATE = "2018-01-01"


def build_pack() -> dict[str, Any]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    fetched_at = datetime.now(timezone.utc).isoformat()
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    series_out: dict[str, Any] = {}
    notes: list[str] = []
    errors: list[str] = []

    wiki_basket_cache: list[dict[str, Any]] | None = None

    for meta in catalog.get("series") or []:
        key = meta["series_key"]
        src = meta.get("source") or ""
        if src == "derived_sum":
            continue
        try:
            pts: list[dict[str, Any]] = []
            if fmp_packlib.is_fmp_source(src):
                pts, note = fmp_caches.resolve(meta, start=START_DATE)
                if note:
                    notes.append(f"{key}: {note}")
            elif src == "fmp_gross_margin":
                pts = altlib.fmp_gross_margin_pct(meta["fmp_symbol"], start_year=2019)
            elif src == "fred":
                raw = fredlib.fetch_series(meta["fred_id"], observation_start=START_DATE)
                pts = [{"date": d, "value": v} for d, v in raw]
            elif src == "sec_edgar":
                pts = altlib.edgar_8k_item_101_filings(start_year=2021)
            elif src == "twse_monthly_revenue":
                pts = altlib.twse_monthly_revenue(meta["twse_id"], start_date="2020-01-01")
            elif src == "github_cuda_stars":
                pts = altlib.github_cuda_stars_history(OUT_DIR / "github_cuda_history.json", fetched_at=fetched_at)
            elif src == "wikipedia_pageviews":
                if wiki_basket_cache is None:
                    _, wiki_basket_cache, wmeta = altlib.wikipedia_brand_and_basket(start_year=2020)
                    if wmeta.get("errors"):
                        notes.append(f"wiki partial errors: {wmeta['errors']}")
                pts = wiki_basket_cache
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

    latest_dates = [
        s["points"][-1]["date"]
        for s in series_out.values()
        if s.get("points")
    ]
    as_of = max(latest_dates) if latest_dates else fetched_at[:10]

    return {
        "pack": PACK,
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
        pts = s.get("points") or []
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
    r2lib.put_json(f"themedata/{PACK}/latest.json", payload)
    r2lib.put_json(f"themedata/{PACK}/catalog.json", json.loads(CATALOG_PATH.read_text(encoding="utf-8")))
    ml = json.loads((OUT_DIR / "metrics_latest.json").read_text(encoding="utf-8"))
    r2lib.put_json(f"themedata/{PACK}/metrics_latest.json", ml)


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
