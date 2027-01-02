#!/usr/bin/env python3
"""Data Centers '26: Data Center Workforce Training pack.

Theme slug: data-centers-26-data-center-workforce-training.

UTI + Lincoln trade-school revenue, deferred tuition, campus CapEx,
student starts, and average students; China vocational operator revenue
(USD); BLS electrical/HVAC contractor payrolls and wages; OEWS electrician
and HVAC occupation stock; IPEDS electrician and HVAC completions; BLS
technical and trade school employment; Indeed installation, construction,
and instructor postings; FRED nonresidential and educational construction
plus electrical-equipment PPI; College Scorecard campus enrollment;
Perkins and Registered Apprenticeship grants; Wikipedia career and
operator interest; earnings-call keywords.

Demand-side DC construction, JOLTS, MEP contractor segments, hyperscaler
CapEx, and Kalshi DC spend stay on existing packs and are attached.
"""

from __future__ import annotations

import argparse
import json
import os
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

from lib.env import load_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import fred as fredlib  # noqa: E402
from lib import bls as blslib  # noqa: E402
from lib import indeed_hiring_lab as indeed  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402
from lib import dc_workforce_alt as alt  # noqa: E402
from lib import usaspending as usa  # noqa: E402

SCHEMA_VERSION = 0
PACK = "dc_workforce"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "dc_workforce_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
UA_WIKI = "mosaicbot_themedata/0.1 (https://stockcontext.info; dc_workforce pageviews)"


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
    end = datetime.now(timezone.utc).strftime("%Y%m%d")
    start_d = start.replace("-", "")[:8]
    if len(start_d) < 8:
        start_d = "20150101"
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{urllib.parse.quote(article, safe='')}/"
        f"monthly/{start_d}/{end}"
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
    out_dir: Path,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    start = f"{start_year:04d}-01-01"
    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = [
        "Data center workforce training — UTI/LINC operator economics, starts, "
        "and enrollment + China vocational revenue + BLS MEP/trade-school "
        "payrolls + OEWS/IPEDS graduate supply + Indeed + FRED construction/PPI "
        "+ Scorecard + Perkins/apprenticeship grants + Wikipedia + transcripts.",
    ]
    latest_date = ""
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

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

    indeed_cache: dict[str, list[dict[str, float]]] = {}
    transcript_cache: dict[str, dict[str, list[dict[str, Any]]]] = {}
    oews_cache: dict[str, list[dict[str, Any]]] | None = None
    scorecard_cache: dict[str, list[dict[str, Any]]] | None = None
    ipeds_cache: dict[str, list[dict[str, Any]]] = {}

    transcript_parsers = {
        "UTI": {
            "uti_starts": alt.parse_uti_quarter_starts,
            "uti_avg_students": alt.parse_uti_avg_students,
        },
        "LINC": {
            "linc_starts": alt.parse_linc_quarter_starts,
            "linc_start_growth": alt.parse_linc_start_growth,
            "linc_pop_growth": alt.parse_linc_avg_population_growth,
        },
    }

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
            elif src == "indeed_hiring_lab":
                sector = str(meta.get("indeed_sector") or "")
                if sector not in indeed_cache:
                    daily = indeed.points_for_sector(sector=sector)
                    indeed_cache[sector] = indeed.weekly_last(daily)
                pts = [p for p in indeed_cache[sector] if p["date"] >= start]
                notes.append(f"{key}: Indeed {sector!r} n={len(pts)}")
            elif src == "wikipedia_pageviews":
                art = str(meta.get("wiki_article") or "")
                if not art:
                    raise RuntimeError("wiki_article required")
                pts = _wiki_monthly(art, start=start)
                time.sleep(0.2)
                notes.append(f"{key}: wiki {art} n={len(pts)}")
            elif src == "fmp_hk_semiannual_revenue":
                sym = str(meta.get("fmp_symbol") or "").upper()
                if not sym:
                    raise RuntimeError("fmp_symbol required")
                pts = [
                    p
                    for p in alt.fetch_hk_aug_semiannual_revenue(
                        sym,
                        limit=int(meta.get("fmp_limit") or 40),
                        to_usd=bool(meta.get("fmp_to_usd", True)),
                    )
                    if p["date"] >= start
                ]
                notes.append(f"{key}: HK semiannual {sym} n={len(pts)}")
            elif fmp_packlib.is_fmp_source(src):
                pts, note = fmp_caches.resolve(meta, start=start)
                for n in fmp_caches.notes:
                    if n not in notes:
                        notes.append(n)
                fmp_caches.notes.clear()
                notes.append(note)
            elif src == "fmp_transcript_metric":
                sym = str(meta.get("fmp_symbol") or "").upper()
                metric = str(meta.get("transcript_metric") or "")
                if not sym or not metric:
                    raise RuntimeError("fmp_symbol and transcript_metric required")
                if sym not in transcript_cache:
                    parsers = transcript_parsers.get(sym)
                    if not parsers:
                        raise RuntimeError(f"no transcript parsers for {sym}")
                    transcript_cache[sym] = alt.fetch_transcript_metrics(
                        sym, parsers, limit=int(meta.get("fmp_limit") or 40)
                    )
                    notes.append(
                        f"transcripts {sym}: "
                        + ", ".join(
                            f"{k} n={len(v)}"
                            for k, v in transcript_cache[sym].items()
                        )
                    )
                pts = [
                    p
                    for p in (transcript_cache[sym].get(metric) or [])
                    if p["date"] >= start
                ]
                notes.append(f"{key}: transcript {sym} {metric} n={len(pts)}")
            elif src == "ipeds_completions":
                cip = str(meta.get("cip") or "")
                if not cip:
                    raise RuntimeError("cip required")
                if cip not in ipeds_cache:
                    ipeds_cache[cip] = alt.fetch_ipeds_completions(
                        cip, start_year=max(2015, start_year - 1)
                    )
                pts = list(ipeds_cache[cip])
                notes.append(f"{key}: IPEDS {cip} n={len(pts)}")
            elif src == "oews":
                metric = str(meta.get("oews_metric") or "")
                if oews_cache is None:
                    oews_cache = alt.fetch_oews_national(start_year=2019)
                    notes.append(
                        "oews: "
                        + ", ".join(f"{k} n={len(v)}" for k, v in oews_cache.items())
                    )
                pts = [p for p in (oews_cache.get(metric) or []) if p["date"] >= start]
                notes.append(f"{key}: OEWS {metric} n={len(pts)}")
            elif src == "scorecard_enrollment":
                group = str(meta.get("campus_group") or "")
                if scorecard_cache is None:
                    scorecard_cache = alt.fetch_scorecard_enrollment(start_year=2016)
                    notes.append(
                        "scorecard: "
                        + ", ".join(
                            f"{k} n={len(v)}" for k, v in scorecard_cache.items()
                        )
                    )
                pts = [
                    p
                    for p in (scorecard_cache.get(group) or [])
                    if p["date"] >= start
                ]
                notes.append(f"{key}: Scorecard {group} n={len(pts)}")
            elif src == "usaspending":
                pts = usa.fetch_monthly_obligations(
                    program_numbers=meta.get("program_numbers"),
                    award_type_codes=meta.get("award_type_codes")
                    or usa.GRANT_AWARD_TYPES,
                    start_date=start,
                )
                notes.append(
                    f"{key}: USASpending programs={meta.get('program_numbers')} "
                    f"n={len(pts)}"
                )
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
            "FMP UTI/LINC/China vocational + transcript starts + IPEDS completions "
            "+ BLS CES/OEWS electrical/HVAC + Indeed + FRED construction/PPI "
            "+ Scorecard + USASpending Perkins/apprenticeship + Wikipedia"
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
        r2_uris.extend(_publish_r2(payload))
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
