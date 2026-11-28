#!/usr/bin/env python3
"""Beauty '26: Beauty Suppliers & Testers pack.

Theme slug: beauty-26-beauty-suppliers-testers.

Upstream B2B: ATR Beauty + ASH PC&H + SXT Personal Care stack, fragrance
majors (GIVN/SY1/CRDA), Eurofins + Intercos totals, Census HS 330290,
openFDA cosmetic AEs, transcripts, wiki. Reuses prestige toilet-prep PPI /
China beauty exports / soft retail·CPI via attachments/source_pack.
Forums separate. Kalshi PFAS/animal-testing markets not listed on Kalshi yet.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.env import load_env, require_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import census_trade as census  # noqa: E402
from lib import openfda_cosmetics as coslib  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "beauty_suppliers_testers"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "beauty_suppliers_testers_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
UA_WIKI = "mosaicbot_themedata/0.1 (+beauty_suppliers_testers; wiki pageviews)"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_attachments() -> dict:
    attachments = (
        _load_json(_ATTACHMENTS) if _ATTACHMENTS.exists() else {"attachments": []}
    )
    try:
        remote = r2lib.get_json("themedata/series_attachments.json")
        if isinstance(remote, dict) and isinstance(remote.get("attachments"), list):
            attachments = remote
    except Exception:
        pass
    return attachments


def _wiki_monthly(article: str, *, start: str) -> list[dict[str, Any]]:
    title = urllib.parse.quote(article.replace(" ", "_"), safe="")
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{title}/monthly/2018010100/2030010100"
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA_WIKI})
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pts: list[dict[str, Any]] = []
    for row in data.get("items") or []:
        ts = str(row.get("timestamp") or "")
        if len(ts) < 8:
            continue
        d = f"{ts[:4]}-{ts[4:6]}-01"
        if d < start:
            continue
        pts.append({"date": d, "value": float(row.get("views") or 0)})
    pts.sort(key=lambda p: p["date"])
    return pts


def build_pack(
    *,
    catalog: dict,
    attachments: dict,
    start_year: int,
    end_year: int,
    out_dir: Path,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    start = f"{start_year:04d}-01-01"
    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = [
        "reuse via attachments/source_pack: toilet_preparations_ppi, "
        "china_beauty_export_value, health_personal_care_retail_sales, "
        "cosmetics_cpi (beauty_prestige).",
        "Kalshi PFAS cosmetics / animal-testing markets not on Kalshi series "
        "list as of pack build — openFDA AEs + wiki Cosmetics stand in.",
    ]
    latest_date = ""

    census_key = ""
    if any((m.get("source") == "census_trade") for m in (catalog.get("series") or [])):
        census_key = require_env("CENSUS_API_KEY")["CENSUS_API_KEY"]
    census_cache: dict[str, tuple[list, list, str | None]] = {}
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key:
            continue
        src = meta.get("source")
        if src in ("derived_sum", "derived_ratio"):
            continue
        try:
            if src == "census_trade":
                hs = str(meta.get("hs6") or "")
                if not hs:
                    raise RuntimeError("hs6 required")
                field = str(meta.get("field") or "value")
                cache_key = f"{hs}:{field}"
                if field == "qty":
                    # HS6 quantity is usually blank; kilograms live on HS10 children.
                    if cache_key not in census_cache:
                        census_cache[cache_key] = (
                            [],
                            census.fetch_hs10_world_kg_monthly(
                                hs,
                                start_year=start_year,
                                end_year=end_year,
                                api_key=census_key,
                                min_year=start_year,
                            ),
                            "KG",
                        )
                    _val, qty_pts, unit = census_cache[cache_key]
                    pts = [p for p in qty_pts if p["date"] >= start]
                    notes.append(
                        f"{key}: Census HS{hs} HS10 kg n={len(pts)} unit={unit}"
                    )
                else:
                    if cache_key not in census_cache:
                        census_cache[cache_key] = census.fetch_hs6_world_monthly(
                            hs,
                            start_year=start_year,
                            end_year=end_year,
                            api_key=census_key,
                        )
                    val_pts, _qty, _unit = census_cache[cache_key]
                    pts = [p for p in val_pts if p["date"] >= start]
                    notes.append(f"{key}: Census HS{hs} value n={len(pts)}")
            elif src == "openfda_cosmetics":
                fda_start = str(meta.get("openfda_start") or start)
                pts, mm = coslib.monthly_ae_counts(start=max(start, fda_start))
                notes.append(
                    f"{key}: openFDA cosmetic AE monthly n={len(pts)} "
                    f"months={mm.get('months')}"
                )
            elif src == "wikipedia_pageviews":
                art = str(meta.get("wiki_article") or "")
                pts = _wiki_monthly(art, start=start)
                time.sleep(0.2)
                notes.append(f"{key}: wiki {art} n={len(pts)}")
            elif fmp_packlib.is_fmp_source(src):
                pts, note = fmp_caches.resolve(meta, start=start)
                for n in fmp_caches.notes:
                    if n not in notes:
                        notes.append(n)
                fmp_caches.notes.clear()
                notes.append(note)
            else:
                raise RuntimeError(f"unknown source {src}")
            if not pts:
                raise RuntimeError("no points")
            series_out[key] = ps.series_shell(
                meta, points=pts, fetched_at=fetched_at
            )
            latest = series_out[key]["raw"]["latest"]
            if latest and latest.get("date"):
                latest_date = max(latest_date, str(latest["date"]))
        except Exception as e:
            errors.append(f"{key}: {e}")

    derived_latest = apply_derived_sums(
        catalog,
        series_out,
        notes=notes,
        errors=errors,
        fetched_at=fetched_at,
    )
    if derived_latest:
        latest_date = max(latest_date, derived_latest)
    ratio_latest = apply_derived_ratios(
        catalog,
        series_out,
        notes=notes,
        errors=errors,
        fetched_at=fetched_at,
    )
    if ratio_latest:
        latest_date = max(latest_date, ratio_latest)

    if not series_out:
        raise RuntimeError("no series built: " + "; ".join(errors))

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "source": (
            "FMP Beauty/PC segments + fragrance majors (incl. IFF) + "
            "Eurofins/Intercos + Cosmax/Kolmar + Census HS 330290/3301 + "
            "openFDA cosmetic AEs + transcripts + wiki"
        ),
        "fetched_at": fetched_at,
        "as_of": latest_date,
        "catalog": catalog,
        "attachments": attachments,
        "series": series_out,
        "errors": errors,
        "notes": notes,
    }


def _write_local(out_dir: Path, payload: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "latest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "catalog.json").write_text(
        json.dumps(payload["catalog"], indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "attachments.json").write_text(
        json.dumps(payload["attachments"], indent=2) + "\n", encoding="utf-8"
    )
    raw_dir = out_dir / "raw"
    der_dir = out_dir / "derived"
    raw_dir.mkdir(exist_ok=True)
    der_dir.mkdir(exist_ok=True)
    for key, ser in (payload.get("series") or {}).items():
        (raw_dir / f"{key}.json").write_text(
            json.dumps(
                {
                    "key": key,
                    "label": ser.get("label"),
                    "display_name": ser.get("display_name"),
                    "frequency": ser.get("frequency"),
                    "unit": ser.get("unit"),
                    "points": ser["raw"]["points"],
                    "latest": ser["raw"]["latest"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (der_dir / f"{key}.json").write_text(
            json.dumps({"key": key, "derived": ser.get("derived")}, indent=2) + "\n",
            encoding="utf-8",
        )


def _publish_r2(payload: dict) -> list[str]:
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", payload["attachments"]),
    ]
    for key, ser in (payload.get("series") or {}).items():
        uris.append(
            r2lib.put_json(
                f"{R2_PREFIX}/raw/{key}.json",
                {
                    "key": key,
                    "label": ser.get("label"),
                    "display_name": ser.get("display_name"),
                    "frequency": ser.get("frequency"),
                    "unit": ser.get("unit"),
                    "points": ser["raw"]["points"],
                    "latest": ser["raw"]["latest"],
                },
            )
        )
        uris.append(
            r2lib.put_json(
                f"{R2_PREFIX}/derived/{key}.json",
                {"key": key, "derived": ser.get("derived")},
            )
        )
    slim = {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "fetched_at": payload.get("fetched_at"),
        "as_of": payload.get("as_of"),
        "metrics": {
            key: {
                "raw_latest": ser["raw"]["latest"],
                "derived_latest": {
                    name: meta.get("latest")
                    for name, meta in (ser.get("derived") or {}).items()
                },
            }
            for key, ser in (payload.get("series") or {}).items()
        },
    }
    uris.append(r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", slim))
    return uris


def run(
    *,
    out_dir: Path,
    start_year: int,
    end_year: int,
    dry_run: bool = False,
    skip_r2: bool = False,
) -> dict:
    load_env()
    catalog = _load_json(_CATALOG)
    attachments = _load_attachments()
    payload = build_pack(
        catalog=catalog,
        attachments=attachments,
        start_year=start_year,
        end_year=end_year,
        out_dir=out_dir,
    )

    if dry_run:
        scores.recompute_and_publish(
            payload, scores_dir=_SCORES_OUT, skip_r2=True, prefer_remote_recipe=False
        )
        return payload

    _write_local(out_dir, payload)
    score_result = scores.recompute_and_publish(
        payload,
        scores_dir=_SCORES_OUT,
        skip_r2=skip_r2,
        sync_recipe=True,
        prefer_remote_recipe=False,
    )
    payload["_theme_scores_detail"] = score_result.get("theme_scores") or []

    r2_uris: list[str] = []
    if not skip_r2:
        r2_uris.extend(_publish_r2(payload))
        r2_uris.extend(score_result.get("r2_uris") or [])
        try:
            r2_uris.append(
                r2lib.put_json(
                    "themedata/series_attachments.json", payload["attachments"]
                )
            )
        except Exception:
            pass
    payload["_r2_uris"] = r2_uris
    return payload


def main(argv: list[str] | None = None) -> int:
    now_y = datetime.now(timezone.utc).year
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    p.add_argument("--start-year", type=int, default=2018)
    p.add_argument("--end-year", type=int, default=now_y)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-r2", action="store_true")
    args = p.parse_args(argv)

    try:
        payload = run(
            out_dir=args.out_dir,
            start_year=args.start_year,
            end_year=args.end_year,
            dry_run=args.dry_run,
            skip_r2=args.skip_r2,
        )
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    n = len(payload.get("series") or {})
    print(
        f"OK pack={PACK} series={n} as_of={payload.get('as_of')} "
        f"errors={len(payload.get('errors') or [])}"
    )
    for err in payload.get("errors") or []:
        print(f"  warn: {err}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
