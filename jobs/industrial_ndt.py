"""Regulatory Testing '26: Industrial Asset Integrity & Nondestructive Testing pack.

Pack: industrial_ndt.
Theme: Regulatory Testing '26: Industrial Asset Integrity & Nondestructive Testing.

Sources:
- FMP income statements & product segments (TIC, MG end-markets, TISI, TRNS
  calibration mix, OII Subsea/IMDS/ADTech, FTV IOS, BVI.PA, SGSN.SW, HEXA-B.ST)
- FMP member earnings transcript keywords
- BLS NAICS 541380 Testing Laboratories (employment, hourly wage, weekly hours)
- Indeed Hiring Lab (Installation & Maintenance, Industrial Engineering)
- FRED (MCUMFN, CAPUTLG324S, CAPUTLG325S, PCU334515334515, PCU334513334513)
- Census International Trade HS6 (902219+902229 non-medical X-ray/CT/gamma NDT;
  903180 non-optical measuring/ultrasonic/metrology)
- EIA monthly US LNG exports (N9133US2)
- USASpending NAICS 541380 monthly federal contract obligations
- Federal Register monthly facet (PHMSA / pipeline integrity / OSHA PSM / ASME / API)
- Kalshi KXUSDCCAPACITY (>60.0 GW & >57.5 GW Americas 2026 DC capacity)

Reuses INDPRO, Canada IP, EIA refinery utilization, Henry Hub, ITRK.L, and
Census private DC construction via attachments. Forums live in industrial_ndt_forums.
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
from lib import census_trade as censuslib  # noqa: E402
from lib import eia_pet as eialib  # noqa: E402
from lib import nrc_reactor_status as nrclib  # noqa: E402
from lib import sec_compliance_efts as secefts  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "industrial_ndt"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "industrial_ndt_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_SOFT_FAIL = frozenset(
    {
        "bvi_revenue",
        "sgsn_revenue",
        "hexa_revenue",
        "kalshi_americas_dc_60gw",
        "kalshi_americas_dc_57_5gw",
        "ndt_transcript_keywords",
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


def _fetch_census_hs_sum(
    hs_codes: list[str],
    *,
    start_year: int,
    end_year: int,
    api_key: str,
) -> list[dict[str, float]]:
    per_code: list[dict[str, float]] = []
    for code in hs_codes:
        val_pts, _, _ = censuslib.fetch_hs6_world_monthly(
            code,
            start_year=start_year,
            end_year=end_year,
            api_key=api_key,
        )
        per_code.append({p["date"]: float(p["value"]) for p in val_pts})
    if not per_code:
        return []
    common_dates = sorted(set.intersection(*(set(m.keys()) for m in per_code)))
    return [
        {
            "date": d,
            "value": round(sum(m[d] for m in per_code) / 1e6, 3),
        }
        for d in common_dates
    ]


def _fetch_sec_efts_cached(
    key: str,
    *,
    q: str,
    forms: str,
    start: str,
    out_dir: Path,
    drop_incomplete_month: bool = True,
) -> list[dict[str, float]]:
    """Fetch monthly SEC EDGAR EFTS counts with local+R2 cache for completed months."""
    from datetime import date

    cache_path = out_dir / "sec_efts_cache.json"
    r2_key = f"{R2_PREFIX}/sec_efts_cache.json"
    cache: dict[str, dict[str, float]] = {}
    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                cache = raw
        except Exception:
            pass
    if not cache:
        try:
            remote = r2lib.get_json(r2_key)
            if isinstance(remote, dict):
                cache = remote
        except Exception:
            pass

    series_cache = dict(cache.get(key) or {})
    today = date.today()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"

    # Re-fetch last 3 months unconditionally; backfill any missing historical months.
    ref_year, ref_month = today.year, today.month - 2
    while ref_month <= 0:
        ref_month += 12
        ref_year -= 1
    refresh_from = f"{ref_year:04d}-{ref_month:02d}-01"

    # Find earliest missing month from start.
    y0, m0 = int(start[:4]), int(start[5:7])
    missing_earliest: str | None = None
    y, m = y0, m0
    while f"{y:04d}-{m:02d}-01" < cur_month:
        d = f"{y:04d}-{m:02d}-01"
        if d not in series_cache:
            missing_earliest = d
            break
        m += 1
        if m > 12:
            m = 1
            y += 1

    fetch_start = min(refresh_from, missing_earliest) if missing_earliest else refresh_from
    new_pts, _ = secefts.monthly_filing_counts(
        q=q,
        forms=forms,
        start=fetch_start,
        sleep_s=0.2,
    )
    for p in new_pts:
        series_cache[p["date"]] = float(p["value"])

    cache[key] = dict(sorted(series_cache.items()))
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
    try:
        r2lib.put_json(r2_key, cache)
    except Exception:
        pass

    return [
        {"date": d, "value": float(v)}
        for d, v in sorted(series_cache.items())
        if d >= start[:10] and (not drop_incomplete_month or d < cur_month)
    ]


def build_payload(
    *,
    start_year: int = 2016,
    out_dir: Path = _DEFAULT_OUT,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    catalog = _load_json(_CATALOG)
    attachments = _load_attachments()
    start = f"{start_year:04d}-01-01"
    end_year = datetime.now(timezone.utc).year

    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = [
        "Regulatory Testing '26: Industrial Asset Integrity & NDT — US/EU NDT operator "
        "revenue & segments + BLS 541380 Testing Labs + Indeed + FRED CapUtil/PPI "
        "+ Census non-medical X-ray/CT & metrology imports + EIA LNG + USASpending 541380 "
        "+ FR PHMSA/API/ASME + Kalshi Americas DC capacity.",
    ]
    latest_date = ""
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    # Batch-fetch BLS NAICS 541380 series once.
    bls_ids = [
        str(m["bls_id"])
        for m in (catalog.get("series") or [])
        if m.get("source") == "bls" and m.get("bls_id")
    ]
    bls_raw: dict[str, list[dict[str, Any]]] = {}
    if bls_ids:
        bls_key = os.environ.get("BLS_API_KEY", "").strip()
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

    census_key = os.environ.get("CENSUS_API_KEY", "").strip()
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
            elif src == "census_hs_sum":
                codes = [str(c) for c in (meta.get("hs_codes") or []) if c]
                if not codes:
                    raise RuntimeError("hs_codes required")
                pts = _fetch_census_hs_sum(
                    codes,
                    start_year=start_year,
                    end_year=end_year,
                    api_key=census_key,
                )
                notes.append(f"{key}: Census HS {codes} n={len(pts)}")
            elif src == "eia_ng_monthly":
                sid = str(meta["eia_id"])
                div = float(meta.get("eia_divisor") or 1.0)
                pts = eialib.fetch_ng_monthly_series(sid, start=start, divisor=div)
                notes.append(f"{key}: EIA NG {sid} n={len(pts)}")
            elif src == "eia_pet_weekly":
                sid = str(meta["eia_id"])
                pts = eialib.fetch_weekly_series(sid, start=start)
                notes.append(f"{key}: EIA PET weekly {sid} n={len(pts)}")
            elif src == "nrc_nuclear_outages":
                pct_pts, _, nrc_meta = nrclib.fetch_monthly_outages(
                    start_year=max(2018, start_year),
                    cache_path=out_dir / "nrc_outages_cache.json",
                    r2_key=f"{R2_PREFIX}/nrc_outages_cache.json",
                    r2_mod=r2lib,
                )
                pts = pct_pts
                notes.append(f"{key}: NRC nuclear outages n={len(pts)} meta={nrc_meta}")
            elif src == "sec_efts_monthly":
                q = str(meta.get("efts_q") or "").strip()
                forms = str(meta.get("efts_forms") or "10-K,10-Q").strip()
                efts_start = str(meta.get("efts_start") or "2018-01-01")
                if not q:
                    raise RuntimeError("efts_q required")
                pts = _fetch_sec_efts_cached(
                    key,
                    q=q,
                    forms=forms,
                    start=max(start, efts_start),
                    out_dir=out_dir,
                )
                notes.append(f"{key}: SEC EFTS forms={forms} n={len(pts)}")
            elif src == "indeed_hiring_lab":
                sector = str(meta.get("indeed_sector") or "")
                if sector not in indeed_cache:
                    daily = indeed.points_for_sector(sector=sector)
                    indeed_cache[sector] = indeed.weekly_last(daily)
                pts = [p for p in indeed_cache[sector] if p["date"] >= start]
                notes.append(f"{key}: Indeed {sector!r} n={len(pts)}")
            elif src == "federal_register":
                terms = [str(t) for t in (meta.get("fr_terms") or []) if t]
                raw_term = meta.get("fr_raw_term")
                agencies = [str(a) for a in (meta.get("fr_agencies") or []) if a] or None
                if not terms and not raw_term:
                    raise RuntimeError("fr_terms or fr_raw_term required")
                pts = frlib.fetch_terms_monthly_facet(
                    terms,
                    start=start,
                    agencies=agencies,
                    raw_term=str(raw_term) if raw_term else None,
                )
                notes.append(
                    f"{key}: Federal Register facet agencies={agencies} n={len(pts)}"
                )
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
                naics = list(meta.get("naics_codes") or [])
                award_types = meta.get("award_type_codes")
                pts = usa.fetch_monthly_obligations(
                    keywords=keywords or None,
                    recipient_search_text=recipients or None,
                    naics_codes=naics or None,
                    award_type_codes=award_types or usa.CONTRACT_AWARD_TYPES,
                    start_date=start,
                )
                notes.append(
                    f"{key}: USASpending naics={naics} keywords={keywords} n={len(pts)}"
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

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "fetched_at": fetched_at,
        "as_of": latest_date or fetched_at[:10],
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
            k: {
                "raw": ser["raw"]["latest"],
                "derived": {
                    dk: dv.get("latest")
                    for dk, dv in (ser.get("derived") or {}).items()
                },
            }
            for k, ser in (payload.get("series") or {}).items()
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
) -> dict:
    load_env()
    payload = build_payload(start_year=start_year, out_dir=out_dir)

    if dry_run:
        return payload

    _write_local(out_dir, payload)
    r2_uris: list[str] = []
    if not skip_r2:
        r2_uris.extend(_publish_r2(payload))
        try:
            r2_uris.append(
                r2lib.put_json(
                    "themedata/series_attachments.json", payload["attachments"]
                )
            )
        except Exception as e:
            payload["errors"].append(f"attachments mirror: {e}")

    try:
        sres = scores.recompute_and_publish(
            payload,
            scores_dir=_SCORES_OUT,
            skip_r2=skip_r2,
            sync_recipe=True,
            prefer_remote_recipe=False,
        )
        r2_uris.extend(sres.get("r2") or [])
    except Exception as e:
        payload["errors"].append(f"theme_score: {e}")

    payload["r2"] = r2_uris
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Run Regulatory Testing '26: Industrial Asset Integrity & NDT pack"
    )
    ap.add_argument("--start-year", type=int, default=2016)
    ap.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-r2", action="store_true")
    args = ap.parse_args()

    res = run(
        start_year=args.start_year,
        out_dir=args.out_dir,
        dry_run=args.dry_run,
        skip_r2=args.skip_r2,
    )
    summary = {
        "pack": res["pack"],
        "as_of": res["as_of"],
        "series": len(res["series"]),
        "errors": res["errors"],
        "r2": res.get("r2", []),
        "notes": res["notes"],
    }
    print(json.dumps(summary, indent=2))
    return 1 if res["errors"] and not res["series"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
