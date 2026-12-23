"""Geopolitical Realignment '24: EU Defense Autonomy pack.

Pack: eu_defense_autonomy.
Theme: Geopolitical Realignment '24: EU Defense Autonomy.

Sources:
- FMP income statements, CapEx, balance-sheet customer advances & inventory, and
  transcript keywords across European defense primes & specialists
- Eurostat Dissemination API v1 (batch-fetched):
  * Monthly Weapons & Ammunition IP (NACE C254: EU27, DE, FR)
  * Monthly Military Fighting Vehicles IP (NACE C304: EU27)
  * Annual COFOG GF02 Defence Spend (% GDP) & Equipment Procurement Capex (P51G)
  * Monthly Manufacturing IP (NACE C: DE, NO, PL, SE)
  * Quarterly General Government Debt-to-GDP (EU27, DE, FR, IT, PL)
- EU TED Search API v3 (Directive 2009/81/EC + CPV 353/354/356/357 monthly counts)
- UK Contracts Finder REST v2 (Ministry of Defence monthly notice counts)
- FRED 10-year sovereign yields (Germany Bund, France OAT, Italy BTP, UK Gilt)
- US Census HS6 trade (HS 391220 nitrocellulose; HS 930690 artillery/munitions)
- USASpending.gov federal contract obligations to European defense primes
- Kalshi KXDEFAPPROP FY2027 defense appropriations

Reuses saab_revenue, thales_revenue, gpr_index, and us_defense_spending via
attachments. Forums live in eu_defense_autonomy_forums.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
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
from lib import eurostat as eurostatlib  # noqa: E402
from lib import eu_ted as tedlib  # noqa: E402
from lib import uk_contracts_finder as ukcf  # noqa: E402
from lib import census_trade as censuslib  # noqa: E402
from lib import usaspending as usa  # noqa: E402
from lib import kalshi_pack  # noqa: E402
from lib import federal_register_terms as frlib  # noqa: E402
from lib import indeed_hiring_lab as indeed  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "eu_defense_autonomy"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "eu_defense_autonomy_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_SOFT_FAIL = frozenset(
    {
        "kalshi_us_defense_approp_fy27",
        "eu_defense_transcript_keywords",
        "asels_revenue",
        "lbw_revenue",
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


def _filter_semiannual_h1_h2(pts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only H1 (June) and H2 (Dec) dates for European semiannual reporters."""
    return [
        p
        for p in pts
        if str(p.get("date") or "")[5:7] in ("06", "12")
    ]


def _fetch_fmp_annual_revenue(
    symbol: str,
    *,
    limit: int = 12,
    start: str = "2016-01-01",
    to_usd: bool = True,
) -> list[dict[str, float]]:
    from lib import fmp as fmplib
    from lib import fx_usd as fxl

    rows = fmplib._get(
        "income-statement",
        {"symbol": symbol.upper(), "period": "annual", "limit": int(limit)},
    )
    if not isinstance(rows, list):
        raise RuntimeError(f"FMP annual income-statement unexpected for {symbol}")
    by_date: dict[str, float] = {}
    ccy = "USD"
    for row in rows:
        d = str(row.get("date") or "")[:10]
        rev = row.get("revenue")
        if row.get("reportedCurrency"):
            ccy = str(row["reportedCurrency"]).upper()
        if not d or rev is None or rev == "" or d < start[:10]:
            continue
        by_date[d] = float(rev)
    if to_usd and ccy != "USD":
        rates = fxl.latest_rates([ccy])
        by_date = {d: fxl.to_usd(v, ccy, rates=rates) for d, v in by_date.items()}
    return [
        {"date": d, "value": round(by_date[d] / 1e9, 4)}
        for d in sorted(by_date)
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
        "Geopolitical Realignment '24: EU Defense Autonomy — EU defense prime revenues, "
        "CapEx, customer advances & inventory + Eurostat C254/C304/COFOG/Debt/Mfg + "
        "EU TED Directive 2009/81/EC & CPV 353/354/356/357 + UK MOD Contracts Finder + "
        "FRED 10Y EU yields + Census nitrocellulose/munitions + USASpending + Kalshi.",
    ]
    latest_date = ""
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    # Batch Eurostat queries by (dataset, frozen params, divisor) so all 21 Eurostat
    # series execute in only ~5 HTTP calls total.
    eurostat_groups: dict[tuple[str, tuple[tuple[str, str], ...], float], list[str]] = defaultdict(list)
    for meta in catalog.get("series") or []:
        if meta.get("source") != "eurostat":
            continue
        ds = str(meta["eurostat_dataset"])
        p_items = tuple(sorted((str(k), str(v)) for k, v in (meta.get("eurostat_params") or {}).items()))
        div = float(meta.get("eurostat_divisor") or 1.0)
        geo = str(meta["eurostat_geo"])
        if geo not in eurostat_groups[(ds, p_items, div)]:
            eurostat_groups[(ds, p_items, div)].append(geo)

    eurostat_cache: dict[tuple[str, tuple[tuple[str, str], ...], float, str], list[dict[str, float]]] = {}
    for (ds, p_items, div), geos in eurostat_groups.items():
        params = dict(p_items)
        if ds == "gov_10a_exp":
            params.setdefault("sinceTimePeriod", str(min(2015, start_year)))
        elif ds in ("gov_10q_ggdebt", "ei_bsin_q_r2"):
            params.setdefault("sinceTimePeriod", f"{start_year}-Q1")
        else:
            params.setdefault("sinceTimePeriod", f"{start_year}-01")
        try:
            by_geo = eurostatlib.fetch_geo_series(
                ds, params, geos=geos, start=start, divisor=div
            )
            for g, pts in by_geo.items():
                eurostat_cache[(ds, p_items, div, g)] = pts
            notes.append(f"eurostat {ds} {dict(p_items)} geos={geos} ok")
        except Exception as e:
            errors.append(f"eurostat({ds},{dict(p_items)}): {e}")

    census_key = os.environ.get("CENSUS_API_KEY", "").strip()

    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key:
            continue
        src = meta.get("source")
        if src in ("derived_sum", "derived_ratio"):
            continue
        try:
            if src == "eurostat":
                ds = str(meta["eurostat_dataset"])
                p_items = tuple(sorted((str(k), str(v)) for k, v in (meta.get("eurostat_params") or {}).items()))
                div = float(meta.get("eurostat_divisor") or 1.0)
                geo = str(meta["eurostat_geo"])
                pts = eurostat_cache.get((ds, p_items, div, geo)) or []
                notes.append(f"{key}: Eurostat {ds} {geo} n={len(pts)}")
            elif src == "eu_ted":
                q = str(meta["ted_query"])
                tstart = str(meta.get("ted_start") or "2020-01-01")
                pts = tedlib.fetch_monthly_counts(
                    key,
                    q,
                    start=max(start, tstart),
                    cache_path=out_dir / "ted_cache.json",
                    r2_key=f"{R2_PREFIX}/ted_cache.json",
                    r2_mod=r2lib,
                )
                notes.append(f"{key}: EU TED ({q}) n={len(pts)}")
            elif src == "uk_contracts_finder":
                kw = meta.get("uk_keyword")
                cpv = meta.get("uk_cpv_codes")
                ustart = str(meta.get("uk_start") or "2020-01-01")
                pts = ukcf.fetch_monthly_counts(
                    key,
                    keyword=str(kw) if kw else None,
                    cpv_codes=list(cpv) if cpv else None,
                    start=max(start, ustart),
                    cache_path=out_dir / "uk_cf_cache.json",
                    r2_key=f"{R2_PREFIX}/uk_cf_cache.json",
                    r2_mod=r2lib,
                )
                notes.append(f"{key}: UK Contracts Finder n={len(pts)}")
            elif src == "fred":
                sid = str(meta["fred_id"])
                pts = [
                    {"date": d if len(d) == 10 else d[:10], "value": v}
                    for d, v in fredlib.fetch_series(sid)
                    if d >= start
                ]
                notes.append(f"{key}: FRED {sid} n={len(pts)}")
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
                notes.append(f"{key}: USASpending recipients={len(recipients)} n={len(pts)}")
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
                notes.append(f"{key}: Federal Register facet agencies={agencies} n={len(pts)}")
            elif src == "indeed_hiring_lab":
                sector = str(meta.get("indeed_sector") or "")
                country = str(meta.get("indeed_country") or "US").upper()
                daily = indeed.points_for_sector(sector=sector, country=country)
                pts = [p for p in indeed.weekly_last(daily) if p["date"] >= start]
                notes.append(f"{key}: Indeed {country}/{sector!r} n={len(pts)}")
            elif fmp_packlib.is_fmp_source(src):
                if (
                    src == "fmp_revenue_ticker"
                    and str(meta.get("fmp_period") or "quarter").lower() == "annual"
                ):
                    pts = _fetch_fmp_annual_revenue(
                        str(meta["fmp_symbol"]),
                        limit=int(meta.get("fmp_limit") or 12),
                        start=start,
                        to_usd=bool(meta.get("fmp_to_usd", True)),
                    )
                    note = f"{key}: FMP annual revenue {meta['fmp_symbol']} n={len(pts)}"
                else:
                    pts, note = fmp_caches.resolve(meta, start=start)
                    if meta.get("fmp_semiannual_only"):
                        pts = _filter_semiannual_h1_h2(pts)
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
        description="Run Geopolitical Realignment '24: EU Defense Autonomy pack"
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
        "r2": len(res.get("r2", [])),
        "notes": res["notes"],
    }
    print(json.dumps(summary, indent=2))
    return 1 if res["errors"] and not res["series"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
