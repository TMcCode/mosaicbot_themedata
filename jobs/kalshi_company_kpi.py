#!/usr/bin/env python3
"""Kalshi company KPI pack — Carbon Arc card/foot/POS/app odds + sector arrays.

Refreshes catalog from Kalshi /series when KALSHI_REFRESH_CATALOG=1 or catalog missing.
Weekly job publishes company_dashboard on latest.json for themedata_web.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.env import load_env  # noqa: E402
from lib import kalshi as kalshilib  # noqa: E402
from lib import kalshi_pack  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib.kalshi_carbon_index import (  # noqa: E402
    atm_monthly_key,
    metric_supports_monthly_index,
)
from lib.kalshi_carbon_monthly import (  # noqa: E402
    build_carbon_monthly_points,
    monthly_catalog_meta,
)
from lib.kalshi_carbon_prisms import PrismsIndex  # noqa: E402
from lib.kalshi_pack import resolve_match  # noqa: E402
from lib.kalshi_carbon_kpi import (  # noqa: E402
    build_company_dashboard,
    discover_from_api_series,
)
from lib.kalshi_company_equity import apply_equity_map_to_dashboard  # noqa: E402
from lib.kalshi_carbon_view import build_metric_kpi_view  # noqa: E402

SCHEMA_VERSION = 0
PACK = "kalshi_company_kpi"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_CATALOG = _ROOT / "config" / "kalshi_company_kpi_catalog.json"
_INDEX = _ROOT / "config" / "kalshi_company_index.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _maybe_refresh_catalog() -> dict:
    refresh = os.environ.get("KALSHI_REFRESH_CATALOG", "").strip() in ("1", "true", "yes")
    if refresh or not _CATALOG.exists():
        body = kalshilib._get_json("/series", {"limit": 20000})
        rows = list(body.get("series") or [])
        series_entries, companies, arrays = discover_from_api_series(rows)
        fetched_at = datetime.now(timezone.utc).isoformat()
        catalog = {
            "schema_version": SCHEMA_VERSION,
            "pack": PACK,
            "description": _CATALOG.read_text(encoding="utf-8")[:120]
            if _CATALOG.exists()
            else "Kalshi Carbon Arc company KPI odds",
            "updated_at": fetched_at,
            "series": series_entries,
        }
        if not refresh and _CATALOG.exists():
            catalog["description"] = _load_json(_CATALOG).get("description", catalog["description"])
        else:
            catalog["description"] = (
                "Kalshi ATM odds on Carbon Arc company KPIs "
                "(card spend, foot traffic, POS, app downloads) + sector arrays."
            )
        _CATALOG.parent.mkdir(parents=True, exist_ok=True)
        _CATALOG.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
        _INDEX.write_text(
            json.dumps(
                build_company_dashboard(companies, arrays, fetched_at=fetched_at),
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    return _load_json(_CATALOG)


def _load_attachments() -> dict:
    return _load_json(_ATTACHMENTS) if _ATTACHMENTS.exists() else {"attachments": []}


def _company_dashboard_from_catalog(catalog: dict, fetched_at: str) -> dict[str, Any]:
    if _INDEX.exists():
        idx = _load_json(_INDEX)
        idx["fetched_at"] = fetched_at
        return apply_equity_map_to_dashboard(idx)
    return build_company_dashboard([], [], fetched_at=fetched_at)


def build_pack(
    *,
    catalog: dict,
    attachments: dict,
    out_dir: Path,
    max_series: int | None = None,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = [
        "Kalshi company KPI dashboard — Carbon Arc settlement; ATM ladder odds.",
    ]
    latest_date = ""
    out_dir.mkdir(parents=True, exist_ok=True)
    catalog_out = dict(catalog)
    catalog_series = list(catalog.get("series") or [])
    catalog_keys = {str(s.get("key") or "") for s in catalog_series}

    metas = [m for m in catalog_series if m.get("key")]
    if max_series is not None:
        metas = metas[: max(0, max_series)]

    prisms: PrismsIndex | None = None
    if os.environ.get("KALSHI_SKIP_CARBON_PRISMS", "").strip() not in (
        "1",
        "true",
        "yes",
    ):
        try:
            prisms = PrismsIndex.from_api()
            notes.append(
                f"carbon_arc prisms: {prisms.prism_count} prisms, "
                f"{prisms.entity_count()} entities indexed"
            )
        except Exception as e:
            notes.append(f"carbon_arc prisms skipped: {e}")

    for meta in metas:
        key = meta.get("key")
        if not key:
            continue
        try:
            pts, note = kalshi_pack.fetch_from_meta(
                meta,
                out_dir=out_dir,
                r2_prefix=R2_PREFIX,
                catalog_path=_CATALOG,
                fetched_at=fetched_at,
                start="2024-01-01",
            )
            notes.append(note)
            if not pts:
                raise RuntimeError("no points")
            series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
            lat = series_out[key]["raw"]["latest"]
            if lat and lat.get("date"):
                latest_date = max(latest_date, str(lat["date"]))
        except Exception as e:
            errors.append(f"{key}: {e}")

        # Keep monthly history even when the open ATM ladder has rolled off.
        if metric_supports_monthly_index(meta.get("kalshi_carbon_metric")):
            try:
                mon_meta = monthly_catalog_meta(meta)
                mon_key = mon_meta["key"]
                if mon_key not in catalog_keys:
                    catalog_series.append(mon_meta)
                    catalog_keys.add(mon_key)
                mon_pts = build_carbon_monthly_points(
                    str(meta.get("kalshi_series") or ""),
                    atm_match=resolve_match(meta),
                    company_name=str(meta.get("kalshi_company_name") or ""),
                    metric=str(meta.get("kalshi_carbon_metric") or ""),
                    prisms=prisms,
                )
                if mon_pts:
                    series_out[mon_key] = ps.series_shell(
                        mon_meta, points=mon_pts, fetched_at=fetched_at
                    )
                    notes.append(
                        f"{mon_key}: monthly {len(mon_pts)} "
                        f"last={mon_pts[-1]['date']} "
                        f"incomplete_tail={mon_pts[-1].get('incomplete')}"
                    )
                    latest_date = max(latest_date, str(mon_pts[-1]["date"]))
            except Exception as e:
                errors.append(f"{key} monthly: {e}")

    catalog_out["series"] = catalog_series
    dashboard = _company_dashboard_from_catalog(catalog_out, fetched_at)
    # Only surface companies/arrays that fetched successfully.
    ok = set(series_out.keys())
    dashboard["companies"] = [
        {
            **c,
            "metrics": [m for m in c.get("metrics") or [] if m.get("series_key") in ok],
        }
        for c in dashboard.get("companies") or []
        if any(m.get("series_key") in ok for m in c.get("metrics") or [])
    ]
    dashboard["sector_arrays"] = [
        a for a in dashboard.get("sector_arrays") or [] if a.get("series_key") in ok
    ]
    for company in dashboard.get("companies") or []:
        for m in company.get("metrics") or []:
            atm_key = str(m.get("series_key") or "")
            mon_key = atm_monthly_key(atm_key) or ""
            if mon_key and mon_key in ok:
                m["history_series_key"] = mon_key
                atm_shell = series_out.get(atm_key)
                mon_shell = series_out.get(mon_key)
                atm_meta = next(
                    (
                        s
                        for s in catalog_series
                        if str(s.get("key") or "") == atm_key
                    ),
                    {},
                )
                view = build_metric_kpi_view(
                    atm_meta, atm_series=atm_shell, monthly_series=mon_shell
                )
                if view:
                    m["kpi_view"] = view

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "source": "Kalshi (Carbon Arc KPI odds)",
        "fetched_at": fetched_at,
        "as_of": latest_date,
        "catalog": catalog_out,
        "attachments": attachments,
        "series": series_out,
        "company_dashboard": dashboard,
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
    (out_dir / "company_index.json").write_text(
        json.dumps(payload["company_dashboard"], indent=2) + "\n", encoding="utf-8"
    )


def _publish_r2(payload: dict) -> list[str]:
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(
            f"{R2_PREFIX}/company_index.json", payload["company_dashboard"]
        ),
    ]
    slim = {
        "pack": PACK,
        "as_of": payload.get("as_of"),
        "fetched_at": payload.get("fetched_at"),
        "series": sorted((payload.get("series") or {}).keys()),
        "companies": len((payload.get("company_dashboard") or {}).get("companies") or []),
    }
    uris.append(r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", slim))
    return uris


def run(
    *,
    out_dir: Path,
    dry_run: bool = False,
    skip_r2: bool = False,
    max_series: int | None = None,
) -> dict[str, Any]:
    load_env()
    catalog = _maybe_refresh_catalog()
    attachments = _load_attachments()
    payload = build_pack(
        catalog=catalog,
        attachments=attachments,
        out_dir=out_dir,
        max_series=max_series,
    )
    if dry_run:
        return payload
    _write_local(out_dir, payload)
    if not skip_r2:
        payload["r2_uris"] = _publish_r2(payload)
    if not dry_run and payload.get("series"):
        payload["score_publish"] = scores.recompute_and_publish(
            payload,
            skip_r2=skip_r2,
        )
    return payload


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-r2", action="store_true")
    ap.add_argument(
        "--max-series",
        type=int,
        default=None,
        help="Cap fetches (dev); default all catalog series.",
    )
    args = ap.parse_args(argv)
    payload = run(
        out_dir=args.out,
        dry_run=args.dry_run,
        skip_r2=args.skip_r2,
        max_series=args.max_series,
    )
    n = len(payload.get("series") or {})
    err = len(payload.get("errors") or [])
    cos = len((payload.get("company_dashboard") or {}).get("companies") or [])
    print(f"{PACK}: series={n} companies={cos} errors={err}")
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())