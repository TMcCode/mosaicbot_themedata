"""Video Games '25: Premium PC & Console Publishers pack runner.

Pack: premium_games.
Theme: Video Games '25: Premium PC & Console Publishers.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib import census_trade  # noqa: E402
from lib import eurostat  # noqa: E402
from lib import fmp  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import fred  # noqa: E402
from lib import fx_usd  # noqa: E402
from lib import kalshi_pack  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import steam_games  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib.env import load_env, require_env  # noqa: E402
from lib.pack_derived import apply_derived_sums  # noqa: E402

SCHEMA_VERSION = 0
PACK = "premium_games"
R2_PREFIX = f"themedata/{PACK}"
_CATALOG = _ROOT / "config" / "premium_games_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_WIKI_UA = "mosaicbot_themedata/0.1 (+premium_games; research@mosaicbot.ai)"

_WIKI_ARTICLES: dict[str, list[str]] = {
    "gta6": ["Grand_Theft_Auto_VI"],
    "switch2": ["Nintendo_Switch_2"],
    "witcher4": ["The_Witcher_IV", "The_Witcher_4"],
    "cyberpunk2077": ["Cyberpunk_2077"],
    "mhwilds": ["Monster_Hunter_Wilds"],
    "ac_shadows": ["Assassin's_Creed_Shadows"],
    "ps5": ["PlayStation_5"],
}


def _load_catalog() -> dict[str, Any]:
    return json.loads(_CATALOG.read_text(encoding="utf-8"))


def _load_attachments() -> dict[str, Any]:
    if not _ATTACHMENTS.exists():
        return {"schema_version": SCHEMA_VERSION, "attachments": []}
    return json.loads(_ATTACHMENTS.read_text(encoding="utf-8"))


def _hydrate_jsonl_from_r2(local_path: Path, r2_name: str, *, skip_r2: bool) -> None:
    if local_path.exists() or skip_r2:
        return
    try:
        data = r2lib.get_json(f"{R2_PREFIX}/history/{r2_name}.json")
        rows = data.get("rows") if isinstance(data, dict) else data
        if isinstance(rows, list) and rows:
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_text(
                "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows),
                encoding="utf-8",
            )
    except Exception:
        pass


def _mirror_jsonl_to_r2(local_path: Path, r2_name: str) -> str | None:
    if not local_path.exists():
        return None
    rows = [
        json.loads(line)
        for line in local_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        return None
    return r2lib.put_json(
        f"{R2_PREFIX}/history/{r2_name}.json",
        {"schema_version": SCHEMA_VERSION, "name": r2_name, "rows": rows},
    )


def _fetch_wiki_article(article: str, start_ym: str = "20180101") -> dict[str, float]:
    today = date.today()
    cur_ym = f"{today.year:04d}{today.month:02d}01"
    y, m = today.year, today.month - 1
    if m <= 0:
        m = 12
        y -= 1
    end_ym = f"{y:04d}{m:02d}28"
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{urllib.parse.quote(article, safe='')}/"
        f"monthly/{start_ym}/{end_ym}"
    )
    req = urllib.request.Request(
        url, headers={"User-Agent": _WIKI_UA, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            items = json.loads(resp.read().decode("utf-8")).get("items") or []
    except Exception:
        return {}
    out: dict[str, float] = {}
    for it in items:
        ts = str(it.get("timestamp") or "")
        if len(ts) >= 6 and ts[:6] < cur_ym[:6]:
            d = f"{ts[:4]}-{ts[4:6]}-01"
            out[d] = float(it.get("views") or 0.0)
    return out


def _fetch_wiki_bundle() -> dict[str, list[dict[str, float]]]:
    per_field: dict[str, dict[str, float]] = {}
    basket: dict[str, float] = {}
    for field, arts in _WIKI_ARTICLES.items():
        agg: dict[str, float] = {}
        for art in arts:
            pts = _fetch_wiki_article(art)
            for d, v in pts.items():
                agg[d] = agg.get(d, 0.0) + v
                basket[d] = basket.get(d, 0.0) + v
            time.sleep(0.08)
        per_field[field] = agg
    out = {
        field: [{"date": d, "value": v} for d, v in sorted(m.items())]
        for field, m in per_field.items()
    }
    out["basket"] = [{"date": d, "value": v} for d, v in sorted(basket.items())]
    return out


def _fetch_fmp_income_ratio(
    symbol: str,
    num_field: str,
    *,
    limit: int = 40,
    calendar_bucket: str = "quarter",
    start: str = "2017-01-01",
    lo: float = -150.0,
    hi: float = 100.0,
    positive_only: bool = False,
) -> list[dict[str, float]]:
    rows = fmp._get(
        "income-statement",
        {"symbol": symbol.upper(), "period": "quarter", "limit": limit},
    )
    if not isinstance(rows, list):
        return []
    bucket_fn = (
        fmp.calendar_half_end
        if calendar_bucket == "half"
        else fmp.calendar_quarter_end
    )
    by_date: dict[str, tuple[str, float]] = {}
    for row in rows:
        raw_d = str(row.get("date") or "")[:10]
        rev = row.get("revenue")
        num = row.get(num_field)
        if not raw_d or rev in (None, "", 0) or num in (None, ""):
            continue
        try:
            rev_f = float(rev)
            num_f = float(num)
        except (TypeError, ValueError):
            continue
        if rev_f <= 0:
            continue
        if positive_only and num_f <= 0:
            continue
        pct = num_f / rev_f * 100.0
        if not (lo <= pct <= hi):
            continue
        bd = bucket_fn(raw_d)
        if bd < start:
            continue
        prev = by_date.get(bd)
        if prev is None or raw_d > prev[0]:
            by_date[bd] = (raw_d, round(pct, 4))
    return [{"date": d, "value": v} for d, (_, v) in sorted(by_date.items())]


def _fetch_fmp_deferred_revenue(
    symbol: str,
    *,
    fx_rates: dict[str, Any],
    limit: int = 40,
    calendar_bucket: str = "quarter",
    start: str = "2017-01-01",
) -> list[dict[str, float]]:
    rows = fmp._get(
        "balance-sheet-statement",
        {"symbol": symbol.upper(), "period": "quarter", "limit": limit},
    )
    if not isinstance(rows, list):
        return []
    bucket_fn = (
        fmp.calendar_half_end
        if calendar_bucket == "half"
        else fmp.calendar_quarter_end
    )
    by_date: dict[str, tuple[str, float]] = {}
    for row in rows:
        raw_d = str(row.get("date") or "")[:10]
        val = row.get("deferredRevenue")
        ccy = str(row.get("reportedCurrency") or "USD").upper()
        if not raw_d or val in (None, "", 0):
            continue
        try:
            v_f = float(val)
        except (TypeError, ValueError):
            continue
        if v_f <= 0:
            continue
        usd_b = fx_usd.to_usd(v_f, ccy, rates=fx_rates) / 1e9
        bd = bucket_fn(raw_d)
        if bd < start:
            continue
        prev = by_date.get(bd)
        if prev is None or raw_d > prev[0]:
            by_date[bd] = (raw_d, round(usd_b, 6))
    return [{"date": d, "value": v} for d, (_, v) in sorted(by_date.items())]


def build_payload(
    *,
    start_year: int = 2017,
    out_dir: Path = _DEFAULT_OUT,
    skip_r2: bool = False,
) -> dict[str, Any]:
    env_keys = require_env("FRED_API_KEY", "FMP_API_KEY", "CENSUS_API_KEY")
    _ = env_keys["FRED_API_KEY"].strip()
    census_key = env_keys["CENSUS_API_KEY"].strip()

    catalog = _load_catalog()
    attachments = _load_attachments()
    start = f"{start_year:04d}-01-01"
    end_year = date.today().year
    fetched_at = datetime.now(timezone.utc).isoformat()

    steam_hist = out_dir / "steam_top100_history.jsonl"
    _hydrate_jsonl_from_r2(steam_hist, "steam_top100_history", skip_r2=skip_r2)

    fx_rates = fx_usd.latest_rates(["JPY", "EUR", "PLN", "SEK", "GBP", "KRW"])
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    errors: list[str] = []
    notes: list[str] = []

    # Warm the shared revenue cache before the series loop. A single 403 on the
    # first ticker otherwise drops that series even though later tickers succeed.
    if fmp_caches.rev_symbols:
        last_rev_err: Exception | None = None
        for attempt in range(4):
            try:
                fmp_caches.rev_by_symbol = fmp.fetch_revenue_by_symbol(
                    fmp_caches.rev_symbols,
                    limit=40,
                    to_usd=True,
                )
                last_rev_err = None
                break
            except Exception as e:
                last_rev_err = e
                time.sleep(2.0 * (attempt + 1))
        if last_rev_err is not None or not fmp_caches.rev_by_symbol:
            errors.append(f"fmp_revenue_cache: {last_rev_err}")
        else:
            missing = [
                s
                for s in fmp_caches.rev_symbols
                if not fmp_caches.rev_by_symbol.get(s)
            ]
            for sym in missing:
                for attempt in range(3):
                    try:
                        one = fmp.fetch_revenue_by_symbol(
                            [sym], limit=40, to_usd=True
                        )
                        if one.get(sym):
                            fmp_caches.rev_by_symbol[sym] = one[sym]
                            break
                    except Exception:
                        time.sleep(1.5 * (attempt + 1))
            notes.append(
                "fmp: warmed revenue cache for "
                + ",".join(fmp_caches.rev_symbols)
            )

    # 1. SteamCharts 14-game monthly peak CCU + baskets
    sc_bundle, sc_notes = steam_games.fetch_steamcharts_bundle()
    notes.extend(sc_notes)

    # 2. Valve Steam Top-100 weekly Premium vs. F2P snapshot (append-forward)
    _, t100_notes = steam_games.scrape_steam_top100_snapshot(steam_hist)
    notes.extend(t100_notes)

    # 3. Wikimedia tentpole buzz
    wiki_bundle = _fetch_wiki_bundle()

    # 4. Eurostat Poland + EU27 retail sales volume index (sts_trtu_m)
    euro_retail: dict[str, list[dict[str, float]]] = {}
    try:
        euro_retail = eurostat.fetch_geo_series(
            "sts_trtu_m",
            {
                "freq": "M",
                "indic_bt": "VOL_SLS",
                "nace_r2": "G47",
                "s_adj": "SCA",
                "unit": "I21",
            },
            geos=["PL", "EU27_2020"],
            start=start,
        )
        notes.append(
            f"eurostat:sts_trtu_m PL={len(euro_retail.get('PL', []))} "
            f"EU27={len(euro_retail.get('EU27_2020', []))}"
        )
    except Exception as e:
        errors.append(f"eurostat_sts_trtu_m: {e}")

    # 5. Primary series pass (FMP revenues/segments/transcripts resolved via fmp_pack)
    series_out: dict[str, Any] = {}
    latest_date = ""

    # Pass 1: primary series
    for meta in catalog["series"]:
        key = meta["key"]
        src = meta["source"]
        if src in ("derived_sum", "derived_ratio"):
            continue
        try:
            if src == "steamcharts":
                pts = sc_bundle.get(str(meta["steam_key"]), [])
            elif src == "steam_top100":
                pts = steam_games.top100_points_from_history(
                    steam_hist, field=str(meta["steam_field"])
                )
            elif fmp_packlib.is_fmp_source(src):
                last_err: Exception | None = None
                pts, note = [], None
                for attempt in range(3):
                    try:
                        pts, note = fmp_caches.resolve(meta, start=start)
                        last_err = None
                        break
                    except Exception as e:
                        last_err = e
                        if "403" not in str(e) or attempt == 2:
                            raise
                        time.sleep(1.5 * (attempt + 1))
                if last_err is not None:
                    raise last_err
                for n in fmp_caches.notes:
                    if n not in notes:
                        notes.append(n)
                fmp_caches.notes.clear()
                if note:
                    notes.append(note)
                months = meta.get("half_year_months")
                if months:
                    keep = {int(m) for m in months}
                    pts = [p for p in pts if int(str(p["date"])[5:7]) in keep]
            elif src == "fmp_operating_margin":
                pts = _fetch_fmp_income_ratio(
                    str(meta["fmp_symbol"]),
                    "operatingIncome",
                    limit=int(meta.get("fmp_limit") or 40),
                    calendar_bucket=str(meta.get("calendar_bucket") or "quarter"),
                    start=start,
                    lo=-150.0,
                    hi=100.0,
                )
            elif src == "fmp_rd_pct_rev":
                pts = _fetch_fmp_income_ratio(
                    str(meta["fmp_symbol"]),
                    "researchAndDevelopmentExpenses",
                    limit=int(meta.get("fmp_limit") or 40),
                    calendar_bucket=str(meta.get("calendar_bucket") or "quarter"),
                    start=start,
                    lo=0.0,
                    hi=120.0,
                    positive_only=True,
                )
            elif src == "fmp_deferred_revenue":
                pts = _fetch_fmp_deferred_revenue(
                    str(meta["fmp_symbol"]),
                    fx_rates=fx_rates,
                    limit=int(meta.get("fmp_limit") or 40),
                    calendar_bucket=str(meta.get("calendar_bucket") or "quarter"),
                    start=start,
                )
            elif src == "census_trade":
                hs6 = str(meta["hs6"])
                cty = str(meta.get("cty_code") or "-")
                raw_pts, _, _ = census_trade.fetch_hs6_world_monthly(
                    hs6,
                    start_year=max(2018, start_year),
                    end_year=end_year,
                    api_key=census_key,
                    cty_code=cty,
                )
                # Census GEN_VAL_MO is raw USD; catalog unit is usd_millions.
                pts = [
                    {"date": p["date"], "value": round(float(p["value"]) / 1e6, 4)}
                    for p in raw_pts
                ]
                notes.append(f"{key}: Census HS {hs6} cty={cty} n={len(pts)}")
            elif src == "fred":
                raw_fred = fred.fetch_series(
                    str(meta["fred_id"]), observation_start="2015-01-01"
                )
                pts = [{"date": d, "value": float(v)} for d, v in raw_fred]
                notes.append(f"{key}: FRED {meta['fred_id']} n={len(pts)}")
            elif src == "eurostat":
                pts = euro_retail.get(str(meta["eurostat_geo"]), [])
            elif src == "kalshi":
                pts, note = kalshi_pack.fetch_from_meta(
                    meta,
                    out_dir=out_dir,
                    r2_prefix=R2_PREFIX,
                    catalog_path=_CATALOG,
                    fetched_at=fetched_at,
                    start="2024-01-01",
                )
                notes.append(note)
            elif src == "wikimedia":
                pts = wiki_bundle.get(str(meta["wiki_field"]), [])
            else:
                raise RuntimeError(f"Unsupported source {src!r}")

            if not pts:
                raise RuntimeError("no points")
            series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
            lat = series_out[key]["raw"]["latest"]
            if lat and lat.get("date"):
                latest_date = max(latest_date, str(lat["date"]))
        except Exception as e:
            errors.append(f"{key}: {e}")

    # Pass 2: derived_sum stacks
    derived_latest = apply_derived_sums(
        catalog, series_out, notes=notes, errors=errors, fetched_at=fetched_at
    )
    if derived_latest:
        latest_date = max(latest_date, derived_latest)

    # Pass 3: derived_ratio (share %)
    for meta in catalog["series"]:
        if meta["source"] != "derived_ratio":
            continue
        key = meta["key"]
        try:
            num_keys = list(meta.get("numerator_keys") or [])
            den_key = str(meta.get("denominator_key") or "")
            if not num_keys or den_key not in series_out:
                raise RuntimeError("missing numerator/denominator")
            den_map = {
                p["date"]: float(p["value"])
                for p in (series_out[den_key]["raw"]["points"] or [])
            }
            num_maps = [
                {
                    p["date"]: float(p["value"])
                    for p in (series_out[nk]["raw"]["points"] or [])
                }
                for nk in num_keys
                if nk in series_out
            ]
            if len(num_maps) != len(num_keys):
                raise RuntimeError(f"missing one of {num_keys}")
            common_dates = sorted(
                set(den_map).intersection(*(set(m) for m in num_maps))
            )
            pts: list[dict[str, float]] = []
            for d in common_dates:
                den = den_map[d]
                if den <= 0:
                    continue
                num = sum(m[d] for m in num_maps)
                pct = num / den * 100.0
                if 0.0 <= pct <= 105.0:
                    pts.append({"date": d, "value": round(min(pct, 100.0), 4)})
            if not pts:
                raise RuntimeError("no points")
            series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
            lat = series_out[key]["raw"]["latest"]
            if lat and lat.get("date"):
                latest_date = max(latest_date, str(lat["date"]))
            notes.append(f"{key}: derived_ratio n={len(pts)}")
        except Exception as e:
            errors.append(f"{key}: {e}")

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


def _metrics_latest(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "fetched_at": payload["fetched_at"],
        "as_of": payload["as_of"],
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


def _write_local(out_dir: Path, payload: dict[str, Any]) -> None:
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
    (out_dir / "metrics_latest.json").write_text(
        json.dumps(_metrics_latest(payload), indent=2) + "\n", encoding="utf-8"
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


def _publish_r2(payload: dict[str, Any], *, out_dir: Path) -> list[str]:
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", payload["attachments"]),
        r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", _metrics_latest(payload)),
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
    u = _mirror_jsonl_to_r2(out_dir / "steam_top100_history.jsonl", "steam_top100_history")
    if u:
        uris.append(u)
    return uris


def main(argv: list[str] | None = None) -> int:
    load_env()
    ap = argparse.ArgumentParser(description="Run premium_games pack.")
    ap.add_argument("--start-year", type=int, default=2017)
    ap.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--skip-r2", "--no-r2", dest="skip_r2", action="store_true")
    args = ap.parse_args(argv)

    payload = build_payload(
        start_year=args.start_year,
        out_dir=args.out_dir,
        skip_r2=args.skip_r2,
    )
    _write_local(args.out_dir, payload)
    print(
        f"wrote {len(payload['series'])} series (as_of={payload['as_of']}) to {args.out_dir}"
    )
    for n in payload["notes"]:
        print("  note:", n)
    if payload["errors"]:
        for e in payload["errors"]:
            print("  WARN:", e, file=sys.stderr)

    if not args.skip_r2:
        uris = _publish_r2(payload, out_dir=args.out_dir)
        print(f"published {len(uris)} objects to R2 ({R2_PREFIX}/)")

    score_res = scores.recompute_and_publish(
        payload,
        scores_dir=_SCORES_OUT,
        skip_r2=args.skip_r2,
        sync_recipe=True,
        prefer_remote_recipe=False,
    )
    for sc in score_res.get("theme_scores") or []:
        print(
            f"  score {sc.get('theme')}: {sc.get('score')} "
            f"(as_of={sc.get('as_of')})"
        )
    return 0 if payload["series"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
