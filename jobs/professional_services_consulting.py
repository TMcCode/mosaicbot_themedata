#!/usr/bin/env python3
"""Professional services consulting backdrop pack; publish to R2.

Theme: Business Services '24: Professional Services Consulting
(stockthemes slug: business-services-24-professional-services-consulting).

Specialist practice mix + EDGAR utilization + NAICS 5416 + bankruptcies +
Indeed hiring + Kaufman Hall hospital margin. Pyramid series reused from
billable_hours via attachments / theme_scores source_pack.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.env import load_env, require_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import bls as blslib  # noqa: E402
from lib import usaspending as usa  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import consulting_edgar as edgar  # noqa: E402
from lib import us_courts_bankruptcy as bk  # noqa: E402
from lib import indeed_hiring_lab as indeed  # noqa: E402
from lib import kaufman_hall as kh  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "professional_services_consulting"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "professional_services_consulting_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_attachments() -> dict:
    attachments = (
        _load_json(_ATTACHMENTS) if _ATTACHMENTS.exists() else {"attachments": []}
    )
    try:
        remote = r2lib.get_json("themedata/series_attachments.json")
        if isinstance(remote, dict) and isinstance(remote.get("attachments"), list):
            # Union local rows missing from remote so a stale R2 file cannot
            # drop newly wired consulting attachments.
            remote_keys = {
                (
                    a.get("theme_slug"),
                    a.get("series_key"),
                    a.get("ticker"),
                    a.get("scope"),
                )
                for a in remote.get("attachments") or []
            }
            for a in attachments.get("attachments") or []:
                key = (
                    a.get("theme_slug"),
                    a.get("series_key"),
                    a.get("ticker"),
                    a.get("scope"),
                )
                if key not in remote_keys:
                    remote.setdefault("attachments", []).append(a)
                    remote_keys.add(key)
            attachments = remote
    except Exception:
        pass
    return attachments


def build_pack(
    *,
    catalog: dict,
    attachments: dict,
    start_year: int,
    out_dir: Path,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    start = f"{start_year:04d}-01-01"
    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = []
    latest_date = ""
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    bls_key = ""
    if any((m.get("source") == "bls") for m in (catalog.get("series") or [])):
        bls_key = require_env("BLS_API_KEY")["BLS_API_KEY"]
    bls_cache: dict[str, list[dict[str, Any]]] = {}
    edgar_cache: dict[str, dict[str, list[dict[str, float]]]] = {}
    bk_cache: dict[str, Any] | None = None
    indeed_cache: dict[str, list[dict[str, float]]] = {}
    kh_cache: tuple[list[dict[str, float]], dict[str, Any]] | None = None

    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key:
            continue
        src = meta.get("source")
        if src in ("derived_sum", "derived_ratio"):
            continue
        try:
            if src == "bls":
                sid = str(meta.get("bls_id") or "")
                if sid not in bls_cache:
                    raw = blslib.fetch_series(
                        [sid],
                        start_year=start_year,
                        end_year=datetime.now(timezone.utc).year,
                        api_key=bls_key,
                    )
                    pts_all: list[dict[str, Any]] = []
                    for row in raw.get(sid) or []:
                        period = str(row.get("period") or "")
                        if not period.startswith("M") or period == "M13":
                            continue
                        try:
                            month = int(period[1:])
                            value = float(row["value"])
                            year = int(row["year"])
                        except (TypeError, ValueError, KeyError):
                            continue
                        pts_all.append(
                            {
                                "date": f"{year:04d}-{month:02d}-01",
                                "value": value,
                            }
                        )
                    pts_all.sort(key=lambda p: p["date"])
                    bls_cache[sid] = pts_all
                pts = [p for p in bls_cache[sid] if p["date"] >= start]
                notes.append(f"{key}: BLS {sid} n={len(pts)}")
            elif src == "usaspending":
                recipient = meta.get("recipient")
                pts = usa.fetch_monthly_obligations(
                    recipient_search_text=[str(recipient)],
                    start_date=start,
                )
                notes.append(
                    f"{key}: USASpending recipient={recipient!r} n={len(pts)}"
                )
            elif src == "edgar_consulting":
                sym = str(
                    meta.get("edgar_symbol") or meta.get("fmp_symbol") or ""
                ).upper()
                metric = str(meta.get("edgar_metric") or "")
                if not sym or not metric:
                    raise RuntimeError("edgar_symbol + edgar_metric required")
                if sym not in edgar_cache:
                    by_m, mm = edgar.fetch_company_metrics(
                        sym, start=start, max_filings=36
                    )
                    edgar_cache[sym] = by_m
                    notes.append(
                        f"edgar: {sym} prints={mm.get('prints_used')} "
                        f"metrics={mm.get('metrics')}"
                    )
                pts = list(edgar_cache[sym].get(metric) or [])
                notes.append(f"{key}: EDGAR {sym}.{metric} n={len(pts)}")
            elif src == "us_courts_bankruptcy":
                if bk_cache is None:
                    biz, ch11, mm = bk.quarterly_business_filings(start=start)
                    bk_cache = {"business_all": biz, "business_chapter11": ch11, "meta": mm}
                    notes.append(
                        f"bankruptcy: F-2 prints={mm.get('prints_used')} "
                        f"latest={mm.get('latest')}"
                    )
                metric = str(meta.get("bankruptcy_metric") or "business_all")
                pts = list(bk_cache.get(metric) or [])
                notes.append(f"{key}: US Courts F-2 {metric} n={len(pts)}")
            elif src == "indeed_hiring_lab":
                sector = str(meta.get("indeed_sector") or "")
                if sector not in indeed_cache:
                    daily = indeed.points_for_sector(sector=sector)
                    indeed_cache[sector] = indeed.weekly_last(daily)
                pts = [p for p in indeed_cache[sector] if p["date"] >= start]
                notes.append(f"{key}: Indeed {sector!r} n={len(pts)}")
            elif src == "kaufman_hall":
                if kh_cache is None:
                    kh_cache = kh.monthly_operating_margin(start=start)
                    notes.append(
                        f"kaufman: prints={kh_cache[1].get('prints_used')} "
                        f"note={kh_cache[1].get('note')}"
                    )
                pts = list(kh_cache[0])
                if not pts:
                    notes.append(
                        f"{key}: Kaufman Hall soft-skip "
                        f"({kh_cache[1].get('note') or 'no points'})"
                    )
                    continue
                notes.append(f"{key}: Kaufman Hall margin n={len(pts)}")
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
        catalog, series_out, notes=notes, errors=errors, fetched_at=fetched_at
    )
    if derived_latest:
        latest_date = max(latest_date, derived_latest)
    ratio_latest = apply_derived_ratios(
        catalog, series_out, notes=notes, errors=errors, fetched_at=fetched_at
    )
    if ratio_latest:
        latest_date = max(latest_date, ratio_latest)

    if not series_out:
        raise RuntimeError("no series built: " + "; ".join(errors))

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "source": (
            "FMP specialist segments + BLS NAICS 5416 + SEC EDGAR utilization + "
            "US Courts F-2 bankruptcies + Indeed Hiring Lab + Kaufman Hall + "
            "USASpending Huron"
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
            json.dumps({"key": key, "derived": ser.get("derived")}, indent=2)
            + "\n",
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
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    p.add_argument("--start-year", type=int, default=2016)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-r2", action="store_true")
    args = p.parse_args(argv)

    try:
        payload = run(
            out_dir=args.out_dir,
            start_year=args.start_year,
            dry_run=args.dry_run,
            skip_r2=args.skip_r2,
        )
    except Exception as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1

    summary = {
        "pack": PACK,
        "as_of": payload.get("as_of"),
        "fetched_at": payload.get("fetched_at"),
        "series": list((payload.get("series") or {}).keys()),
        "errors": payload.get("errors") or [],
        "theme_scores": payload.get("_theme_scores_detail")
        or payload.get("theme_scores"),
        "r2": payload.get("_r2_uris") or [],
        "notes": payload.get("notes") or [],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
