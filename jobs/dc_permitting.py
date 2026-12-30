#!/usr/bin/env python3
"""Data Centers '26: Permitting & Environmental Compliance pack.

Theme slug: data-centers-26-permitting-environmental-compliance.

TTEK Comm/Intl + STN + WSP + MEG + BWMN pure-play stack, Census Private Data
Center construction SAAR, EIA-860M planned regulatory-pending & gas peaker GW,
BLS NAICS 54162 environmental consulting payrolls, FRED Engineering PPI / QSS /
water supply VIP, Indeed Civil/Electrical Engineering postings, Federal Register
NEPA/EIS/CWA404/Title V, Kalshi state DC moratorium & water laws, USASpending,
and earnings-call keywords. Soft-attaches Jacobs, AECOM, hyperscaler CapEx,
PJM BRA, transformer PPI, and Virginia clean-energy / ratepayer Kalshi markets.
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
from lib import r2 as r2lib  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import fred as fredlib  # noqa: E402
from lib import bls as blslib  # noqa: E402
from lib import usaspending as usa  # noqa: E402
from lib import federal_register_terms as frlib  # noqa: E402
from lib import kalshi_pack  # noqa: E402
from lib import indeed_hiring_lab as indeed  # noqa: E402
from lib import census_c30_dc as c30lib  # noqa: E402
from lib import eia_860m_planned as eia_planned  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "dc_permitting"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "dc_permitting_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_SOFT_FAIL = frozenset(
    {
        "arcadis_revenue",
        "intertek_revenue",
        "kalshi_state_dc_moratorium",
        "kalshi_tn_dc_water_law",
        "kalshi_me_dc_restriction_law",
        "meg_assessment_permitting_annual",
        "stn_environmental_annual",
        "stn_water_annual",
    }
)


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
    notes: list[str] = [
        "Data Centers Permitting & Environmental Compliance — pure-play consultancies "
        "+ Census DC construction + EIA-860M planned reg-pending/gas GW + BLS 54162 "
        "+ FRED Eng PPI/QSS/Water + Indeed + FR NEPA/EIS + Kalshi DC laws.",
    ]
    latest_date = ""
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    # Batch-fetch BLS series once.
    bls_ids = [
        str(m["bls_id"])
        for m in (catalog.get("series") or [])
        if m.get("source") == "bls" and m.get("bls_id")
    ]
    bls_raw: dict[str, list[dict[str, Any]]] = {}
    if bls_ids:
        bls_key = os.environ.get("BLS_API_KEY", "").strip()
        end_year = datetime.now(timezone.utc).year
        span = 20 if bls_key else 10
        y0 = start_year
        while y0 <= end_year:
            y1 = min(end_year, y0 + span - 1)
            try:
                chunk = blslib.fetch_series(
                    bls_ids,
                    start_year=y0,
                    end_year=y1,
                    api_key=bls_key,
                )
                for sid, rows in chunk.items():
                    bls_raw.setdefault(sid, []).extend(rows)
            except Exception as e:
                errors.append(f"bls({y0}-{y1}): {e}")
            y0 = y1 + 1
        notes.append(f"bls: fetched {sorted(bls_raw.keys())}")

    # Lazy caches for multi-series sources.
    c30_cache: dict[str, list[dict[str, float]]] | None = None
    eia_cache: dict[str, list[dict[str, Any]]] | None = None
    indeed_cache: dict[str, list[dict[str, float]]] = {}

    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key:
            continue
        src = meta.get("source")
        if src in ("derived_sum", "derived_ratio"):
            continue
        try:
            if src == "fred":
                sid = str(meta["fred_id"])
                pts = [
                    {"date": d if len(d) == 10 else d[:10], "value": v}
                    for d, v in fredlib.fetch_series(sid)
                    if d >= start
                ]
                notes.append(f"{key}: FRED {sid} n={len(pts)}")
            elif src == "bls":
                sid = str(meta["bls_id"])
                by_d: dict[str, float] = {}
                for row in bls_raw.get(sid) or []:
                    period = str(row.get("period") or "")
                    if not period.startswith("M") or period == "M13":
                        continue
                    try:
                        month = int(period[1:])
                        year = int(row["year"])
                        val = float(row["value"])
                    except (TypeError, ValueError, KeyError):
                        continue
                    d = f"{year:04d}-{month:02d}-01"
                    if d >= start:
                        by_d[d] = val
                pts = [{"date": d, "value": by_d[d]} for d in sorted(by_d)]
                notes.append(f"{key}: BLS {sid} n={len(pts)}")
            elif src == "census_c30_dc":
                if c30_cache is None:
                    c30_cache, cmeta = c30lib.fetch_private_dc_and_office(start=start)
                    notes.append(
                        f"census_c30_dc: dc={cmeta.get('dc_points')} "
                        f"office={cmeta.get('office_points')}"
                    )
                field = str(meta.get("c30_field") or "private_dc")
                pts = list(c30_cache.get(field) or [])
                notes.append(f"{key}: Census C30 {field} n={len(pts)}")
            elif src == "eia_860m_planned":
                if eia_cache is None:
                    hist_path = out_dir / eia_planned.HISTORY_NAME
                    if not hist_path.exists():
                        try:
                            remote_hist = r2lib.get_json(
                                f"{R2_PREFIX}/{eia_planned.HISTORY_NAME}"
                            )
                            if isinstance(remote_hist, dict) and remote_hist.get("months"):
                                hist_path.parent.mkdir(parents=True, exist_ok=True)
                                hist_path.write_text(
                                    json.dumps(remote_hist, indent=2) + "\n",
                                    encoding="utf-8",
                                )
                        except Exception:
                            pass
                    eia_cache, emeta = eia_planned.refresh_planned_metrics(
                        history_path=hist_path,
                        start="2022-01",
                        refresh_months=3,
                        backfill_if_empty=60,
                    )
                    notes.append(
                        f"eia_860m_planned: fetched={emeta.get('fetched_months')} "
                        f"history={emeta.get('n_history')} skipped={emeta.get('skipped_missing')}"
                    )
                field = str(meta.get("eia_field") or "")
                pts = list(eia_cache.get(field) or [])
                notes.append(f"{key}: EIA-860M Planned {field} n={len(pts)}")
            elif src == "indeed_hiring_lab":
                sector = str(meta.get("indeed_sector") or "")
                if sector not in indeed_cache:
                    daily = indeed.points_for_sector(sector=sector)
                    indeed_cache[sector] = indeed.weekly_last(daily)
                pts = [p for p in indeed_cache[sector] if p["date"] >= start]
                notes.append(f"{key}: Indeed {sector!r} n={len(pts)}")
            elif src == "federal_register":
                terms = [str(t) for t in (meta.get("fr_terms") or []) if t]
                if not terms:
                    raise RuntimeError("fr_terms required")
                pts = frlib.fetch_terms_monthly_facet(terms, start=start)
                notes.append(f"{key}: Federal Register facet terms={terms} n={len(pts)}")
            elif src == "kalshi":
                pts, note = kalshi_pack.fetch_from_meta(
                    meta,
                    out_dir=out_dir,
                    r2_prefix=R2_PREFIX,
                    catalog_path=_CATALOG,
                    fetched_at=fetched_at,
                    start=start,
                )
                notes.append(note)
            elif src == "usaspending":
                keywords = list(meta.get("keywords") or [])
                recipients = list(meta.get("recipient_search_text") or [])
                award_types = meta.get("award_type_codes")
                pts = usa.fetch_monthly_obligations(
                    keywords=keywords or None,
                    recipient_search_text=recipients or None,
                    award_type_codes=award_types or usa.CONTRACT_AWARD_TYPES,
                    start_date=start,
                )
                notes.append(
                    f"{key}: USASpending recipients={recipients} keywords={keywords} n={len(pts)}"
                )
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
            msg = f"{key}: {e}"
            if key in _SOFT_FAIL:
                notes.append(f"soft-fail {msg}")
            else:
                errors.append(msg)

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
            "FMP TTEK/STN/WSP/MEG/BWMN/ARCAD/ITRK + Census C30 DC + EIA-860M Planned "
            "+ BLS NAICS 54162 + FRED Eng PPI/QSS/Water + Indeed + Federal Register "
            "+ Kalshi DC laws + USASpending + transcripts"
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


def _publish_r2(payload: dict, out_dir: Path | None = None) -> list[str]:
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", payload["attachments"]),
    ]
    if out_dir is not None:
        hp = out_dir / eia_planned.HISTORY_NAME
        if hp.exists():
            try:
                uris.append(
                    r2lib.put_json(
                        f"{R2_PREFIX}/{eia_planned.HISTORY_NAME}",
                        json.loads(hp.read_text(encoding="utf-8")),
                    )
                )
            except Exception:
                pass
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
                    dk: dv.get("latest")
                    for dk, dv in (ser.get("derived") or {}).items()
                },
            }
            for key, ser in (payload.get("series") or {}).items()
        },
    }
    uris.append(r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", slim))
    return uris


def run(
    *,
    start_year: int = 2016,
    out_dir: Path = _DEFAULT_OUT,
    dry_run: bool = False,
    skip_r2: bool = False,
) -> dict[str, Any]:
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
        return payload

    _write_local(out_dir, payload)
    r2_uris: list[str] = []
    if not skip_r2:
        r2_uris.extend(_publish_r2(payload, out_dir=out_dir))
        try:
            r2_uris.append(
                r2lib.put_json(
                    "themedata/series_attachments.json", payload["attachments"]
                )
            )
        except Exception:
            pass
    try:
        detail = scores.recompute_and_publish(
            payload,
            scores_dir=_SCORES_OUT,
            skip_r2=skip_r2,
            sync_recipe=True,
            prefer_remote_recipe=False,
        )
        payload["_theme_scores_detail"] = detail
        r2_uris.extend(detail.get("r2_uris") or [])
    except Exception as e:
        payload.setdefault("errors", []).append(f"theme_score: {e}")

    payload["_r2_uris"] = r2_uris
    return payload


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start-year", type=int, default=2016)
    p.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-r2", action="store_true")
    args = p.parse_args(argv)
    try:
        payload = run(
            start_year=args.start_year,
            out_dir=args.out_dir,
            dry_run=args.dry_run,
            skip_r2=args.skip_r2,
        )
    except Exception as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1
    out = {
        "pack": PACK,
        "as_of": payload.get("as_of"),
        "series": len(payload.get("series") or {}),
        "errors": payload.get("errors") or [],
        "r2": payload.get("_r2_uris") or [],
        "notes": payload.get("notes") or [],
    }
    print(json.dumps(out, indent=2))
    return 1 if out["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
