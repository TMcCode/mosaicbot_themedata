"""Consumer Behavior '25: Adult Collectibles & Kidulting pack runner.

Pack: adult_collectibles.
Theme: Consumer Behavior '25: Adult Collectibles & Kidulting.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib import census_trade  # noqa: E402
from lib import fmp  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import fred  # noqa: E402
from lib import fx_usd  # noqa: E402
from lib import gemrate  # noqa: E402
from lib import hk_csd  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import pricecharting  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import scryfall  # noqa: E402
from lib import shopify_dtc  # noqa: E402
from lib import statcan  # noqa: E402
from lib import stockx  # noqa: E402
from lib import tcgdex  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib.env import load_env, require_env  # noqa: E402
from lib.federal_register_terms import fetch_terms_monthly_facet  # noqa: E402
from lib.pack_derived import apply_derived_sums  # noqa: E402

SCHEMA_VERSION = 0
PACK = "adult_collectibles"
R2_PREFIX = f"themedata/{PACK}"
_CATALOG = _ROOT / "config" / "adult_collectibles_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_WIKI_UA = "mosaicbot_themedata/0.1 (+adult_collectibles; research@mosaicbot.ai)"

_WIKI_ARTICLES: dict[str, list[str]] = {
    "pop_mart": ["Pop_Mart"],
    "sonny_angel": ["Sonny_Angel"],
    "gunpla": ["Gunpla"],
    "sanrio_hk": ["Hello_Kitty", "Sanrio"],
    "funko": ["Funko"],
    "build_a_bear": ["Build-A-Bear_Workshop"],
    "tamagotchi": ["Tamagotchi"],
    "tcg_asian": ["Pokémon_Trading_Card_Game", "One_Piece_Card_Game"],
}

# Verified Pop Mart Labubu hero SKUs for weekly StockX resale-premium tracking.
LABUBU_HERO_SKUS: list[dict[str, str]] = [
    {
        "id": "labubu_macaron_set",
        "url_key": "pop-mart-labubu-the-monsters-tasty-macarons-vinyl-face-blind-box-whole-set",
        "label": "Labubu Exciting Macaron Whole Set (6)",
        "brand": "Pop Mart",
    },
    {
        "id": "labubu_have_a_seat_set",
        "url_key": "pop-mart-labubu-the-monsters-have-a-seat-vinyl-plush-blind-box-set-of-6",
        "label": "Labubu Have a Seat Set of 6",
        "brand": "Pop Mart",
    },
    {
        "id": "labubu_big_into_energy_case",
        "url_key": "pop-mart-labubu-the-monsters-big-into-energy-series-vinyl-plush-pendant-sealed-case-6-blind-box",
        "label": "Labubu Big into Energy Case of 6",
        "brand": "Pop Mart",
    },
    {
        "id": "labubu_one_piece_case",
        "url_key": "pop-mart-labubu-the-monsters-x-one-piece-series-sealed-case-12-blind-box",
        "label": "Labubu x One Piece Case of 12",
        "brand": "Pop Mart",
    },
    {
        "id": "labubu_wacky_mart_case",
        "url_key": "pop-mart-labubu-the-monsters-wacky-mart-series-figure-sealed-case-12-blind-box",
        "label": "Labubu Wacky Mart Case of 12",
        "brand": "Pop Mart",
    },
    {
        "id": "labubu_coca_cola_single",
        "url_key": "pop-mart-labubu-the-monsters-coca-cola-series-vinyl-face-single-blind-box",
        "label": "Labubu Coca-Cola Single Blind Box",
        "brand": "Pop Mart",
    },
]


def _load_catalog() -> dict[str, Any]:
    return json.loads(_CATALOG.read_text(encoding="utf-8"))


def _load_attachments() -> dict[str, Any]:
    if not _ATTACHMENTS.exists():
        return {"schema_version": SCHEMA_VERSION, "attachments": []}
    return json.loads(_ATTACHMENTS.read_text(encoding="utf-8"))


def _hydrate_jsonl_from_r2(local_path: Path, r2_name: str, *, skip_r2: bool) -> None:
    """Pull append-forward weekly JSONL history from R2 when local file is absent."""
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


# Scrape sources that can come back empty on hosts without Chrome / behind
# Cloudflare; their last published points are carried forward instead of dropped.
CARRY_FORWARD_SOURCES = frozenset({"gemrate", "pricecharting", "stockx_blindbox", "shopify_dtc"})


def _load_prior_series(out_dir: Path, *, skip_r2: bool) -> dict[str, dict[str, Any]]:
    """Last published series (R2, else local latest.json) for carry-forward."""
    prior: Any = None
    if not skip_r2:
        try:
            prior = r2lib.get_json(f"{R2_PREFIX}/latest.json")
        except Exception:
            prior = None
    if not prior and (out_dir / "latest.json").exists():
        try:
            prior = json.loads((out_dir / "latest.json").read_text(encoding="utf-8"))
        except Exception:
            prior = None
    series = (prior or {}).get("series") if isinstance(prior, dict) else None
    return series if isinstance(series, dict) else {}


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


def _fetch_fmp_gross_margin(
    symbol: str,
    *,
    limit: int = 36,
    calendar_bucket: str = "quarter",
    start: str = "2017-01-01",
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
        gp = row.get("grossProfit")
        if not raw_d or rev in (None, "", 0) or gp in (None, ""):
            continue
        try:
            rev_f = float(rev)
            gp_f = float(gp)
        except (TypeError, ValueError):
            continue
        if rev_f <= 0:
            continue
        gm = gp_f / rev_f * 100.0
        if not (-50.0 <= gm <= 100.0):
            continue
        bd = bucket_fn(raw_d)
        if bd < start:
            continue
        prev = by_date.get(bd)
        if prev is None or raw_d > prev[0]:
            by_date[bd] = (raw_d, round(gm, 4))
    return [{"date": d, "value": v} for d, (_, v) in sorted(by_date.items())]


def _fetch_fmp_inv_to_sales(
    symbol: str,
    *,
    limit: int = 36,
    start: str = "2017-01-01",
) -> list[dict[str, float]]:
    inc_rows = fmp._get(
        "income-statement",
        {"symbol": symbol.upper(), "period": "quarter", "limit": limit},
    )
    bs_rows = fmp._get(
        "balance-sheet-statement",
        {"symbol": symbol.upper(), "period": "quarter", "limit": limit},
    )
    rev_by_q: dict[str, float] = {}
    for r in inc_rows if isinstance(inc_rows, list) else []:
        d = str(r.get("date") or "")[:10]
        v = r.get("revenue")
        if d and v not in (None, "", 0):
            try:
                rev_by_q[fmp.calendar_quarter_end(d)] = float(v)
            except (TypeError, ValueError):
                pass
    inv_by_q: dict[str, float] = {}
    for r in bs_rows if isinstance(bs_rows, list) else []:
        d = str(r.get("date") or "")[:10]
        v = r.get("inventory")
        if d and v not in (None, ""):
            try:
                inv_by_q[fmp.calendar_quarter_end(d)] = float(v)
            except (TypeError, ValueError):
                pass
    pts: list[dict[str, float]] = []
    for d in sorted(set(rev_by_q) & set(inv_by_q)):
        if d < start:
            continue
        rev = rev_by_q[d]
        inv = inv_by_q[d]
        if rev > 0 and inv > 0:
            pts.append({"date": d, "value": round(inv / rev, 4)})
    return pts


def _fetch_fmp_segment_share(
    symbol: str,
    segment_aliases: list[str],
    *,
    limit: int = 40,
    start: str = "2017-01-01",
    segment_overrides: list[dict[str, Any]] | None = None,
) -> list[dict[str, float]]:
    seg_pts, _ = fmp.fetch_quarterly_segment_revenue(
        symbol,
        segment_aliases,
        limit=limit,
        scale=1e9,
        to_usd=False,
    )
    seg_map = {p["date"]: float(p["value"]) for p in seg_pts}
    for ov in segment_overrides or []:
        d = str(ov.get("date") or "")[:10]
        if d and ov.get("value") is not None:
            seg_map[d] = float(ov["value"])
    rev_by_sym = fmp.fetch_revenue_by_symbol(
        [symbol],
        limit=limit,
        scale=1e9,
        to_usd=False,
    )
    tot_map = {p["date"]: p["value"] for p in rev_by_sym.get(symbol.upper(), [])}
    pts: list[dict[str, float]] = []
    for d in sorted(seg_map):
        if d < start:
            continue
        tot = tot_map.get(d)
        if tot and tot > 0:
            pct = seg_map[d] / tot * 100.0
            if 0.0 <= pct <= 105.0:
                pts.append({"date": d, "value": round(min(pct, 100.0), 4)})
    return pts


def _fetch_mnso_overseas_annual(fx_rates: dict[str, Any]) -> list[dict[str, float]]:
    rows = fmp._get(
        "revenue-geographic-segmentation",
        {"symbol": "MNSO", "structure": "flat", "period": "annual"},
    )
    if not isinstance(rows, list):
        return []
    inc_rows = fmp._get(
        "income-statement", {"symbol": "MNSO", "period": "annual", "limit": 12}
    )
    ccy = "CNY"
    if isinstance(inc_rows, list) and inc_rows:
        ccy = str(inc_rows[0].get("reportedCurrency") or "CNY").upper()
    prc_keys = {"the prc", "country of domicile", "prc", "china"}
    by_date: dict[str, float] = {}
    for row in rows:
        d = str(row.get("date") or "")[:10]
        data = row.get("data") or {}
        if not d or not isinstance(data, dict):
            continue
        overseas = 0.0
        for k, v in data.items():
            if str(k).strip().lower() in prc_keys:
                continue
            try:
                val = float(v)
                if val > 0:
                    overseas += val
            except (TypeError, ValueError):
                continue
        if overseas > 0:
            usd_val = fx_usd.to_usd(overseas, ccy, rates=fx_rates)
            by_date[d] = round(usd_val / 1e9, 6)
    return [{"date": d, "value": v} for d, v in sorted(by_date.items())]


def build_payload(
    *,
    start_year: int = 2017,
    out_dir: Path = _DEFAULT_OUT,
    skip_r2: bool = False,
    skip_stockx: bool = False,
    skip_gemrate: bool = False,
) -> dict[str, Any]:
    env_keys = require_env("FRED_API_KEY", "FMP_API_KEY", "CENSUS_API_KEY")
    _ = env_keys["FRED_API_KEY"].strip()
    census_key = env_keys["CENSUS_API_KEY"].strip()

    catalog = _load_catalog()
    attachments = _load_attachments()
    start = f"{start_year:04d}-01-01"
    end_year = date.today().year
    fetched_at = datetime.now(timezone.utc).isoformat()

    # Hydrate append-forward weekly JSONL histories from R2 if missing locally
    shopify_hist = out_dir / "shopify_dtc_history.jsonl"
    gemrate_hist = out_dir / "gemrate_tcg_history.jsonl"
    gemrate_recap_hist = out_dir / "gemrate_recap_history.jsonl"
    stockx_hist = out_dir / "stockx_blindbox_history.jsonl"
    _hydrate_jsonl_from_r2(shopify_hist, "shopify_dtc_history", skip_r2=skip_r2)
    _hydrate_jsonl_from_r2(gemrate_hist, "gemrate_tcg_history", skip_r2=skip_r2)
    _hydrate_jsonl_from_r2(gemrate_recap_hist, "gemrate_recap_history", skip_r2=skip_r2)
    _hydrate_jsonl_from_r2(stockx_hist, "stockx_blindbox_history", skip_r2=skip_r2)

    fx_rates = fx_usd.latest_rates(["JPY", "CNY", "HKD", "GBP"])
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    errors: list[str] = []
    notes: list[str] = []

    wiki_bundle = _fetch_wiki_bundle()
    scryfall_bundle = scryfall.fetch_quarterly_release_counts(start_year=start_year)
    tcgdex_bundle = tcgdex.fetch_quarterly_release_cadence(start_year=start_year)
    pc_bundle, pc_notes = pricecharting.fetch_collector_market_bundle()
    notes.extend(pc_notes)

    _, shopify_notes = shopify_dtc.scrape_dtc_basket(shopify_hist)
    notes.extend(shopify_notes)

    gemrate_bundle: dict[str, list[dict[str, float]]] = {}
    if not skip_gemrate:
        gemrate_bundle, gem_notes = gemrate.scrape_gemrate_bundle(gemrate_hist)
        notes.extend(gem_notes)
        recap_bundle, recap_notes = gemrate.scrape_recap_bundle(gemrate_recap_hist)
        gemrate_bundle.update(recap_bundle)
        notes.extend(recap_notes)
    else:
        notes.append("gemrate: skipped via --skip-gemrate")

    if not skip_stockx:
        _, sx_meta = stockx.scrape_hero_basket(
            LABUBU_HERO_SKUS, history_path=stockx_hist, sleep_s=2.0
        )
        notes.append(
            f"stockx_labubu: week={sx_meta.get('week_ending')} ok={sx_meta.get('n_ok')}/{len(LABUBU_HERO_SKUS)}"
        )
        if sx_meta.get("errors"):
            notes.append(f"stockx_labubu errs: {sx_meta['errors'][:3]}")
    else:
        notes.append("stockx_labubu: skipped via --skip-stockx")
    sx_rows = stockx.load_history(stockx_hist)
    stockx_bundle = {
        "premium_pct": stockx.basket_premium_points(sx_rows),
        "last_sale_usd": stockx.basket_last_sale_index_points(sx_rows),
    }

    # Fetch world totals for any HS6 used by census_share
    world_hs6_codes = sorted(
        {
            str(m["world_hs6"])
            for m in catalog["series"]
            if m.get("source") == "census_share" and m.get("world_hs6")
        }
    )
    census_world_maps: dict[str, dict[str, float]] = {}
    for hs6 in world_hs6_codes:
        w_pts, _, _ = census_trade.fetch_hs6_world_monthly(
            hs6, start_year=2018, end_year=end_year, api_key=census_key
        )
        census_world_maps[hs6] = {p["date"]: p["value"] for p in w_pts}

    series_out: dict[str, dict[str, Any]] = {}
    latest_date = ""
    prior_series = _load_prior_series(out_dir, skip_r2=skip_r2)

    for meta in catalog["series"]:
        src = meta["source"]
        if src in ("derived_sum", "census_share"):
            continue
        key = meta["key"]
        try:
            pts: list[dict[str, Any]] = []
            if src == "mnso_overseas_geo":
                pts = _fetch_mnso_overseas_annual(fx_rates)
                notes.append(f"{key}: FMP MNSO overseas annual geo n={len(pts)}")
            elif src == "fmp_segment_share":
                pts = _fetch_fmp_segment_share(
                    meta["fmp_symbol"],
                    list(meta["segment_aliases"]),
                    limit=int(meta.get("fmp_limit") or 40),
                    start=start,
                    segment_overrides=meta.get("segment_override_points"),
                )
                notes.append(f"{key}: FMP segment share {meta['fmp_symbol']} n={len(pts)}")
            elif src == "fmp_gross_margin":
                pts = _fetch_fmp_gross_margin(
                    meta["fmp_symbol"],
                    limit=int(meta.get("fmp_limit") or 36),
                    calendar_bucket=str(meta.get("calendar_bucket") or "quarter"),
                    start=fmp.revenue_history_start(start, meta),
                )
                notes.append(f"{key}: FMP gross margin {meta['fmp_symbol']} n={len(pts)}")
            elif src == "fmp_inv_to_sales":
                pts = _fetch_fmp_inv_to_sales(
                    meta["fmp_symbol"],
                    limit=int(meta.get("fmp_limit") or 36),
                    start=fmp.revenue_history_start(start, meta),
                )
                notes.append(f"{key}: FMP inv/sales {meta['fmp_symbol']} n={len(pts)}")
            elif fmp_packlib.is_fmp_source(src):
                pts, note = fmp_caches.resolve(meta, start=start)
                for n in fmp_caches.notes:
                    if n not in notes:
                        notes.append(n)
                fmp_caches.notes.clear()
                notes.append(note)
            elif src == "census_trade":
                hs6 = str(meta["hs6"])
                cty = str(meta.get("cty_code") or "-")
                if cty == "-" and hs6 in census_world_maps:
                    pts = [
                        {"date": d, "value": v}
                        for d, v in sorted(census_world_maps[hs6].items())
                    ]
                else:
                    vals, _, _ = census_trade.fetch_hs6_world_monthly(
                        hs6,
                        start_year=2018,
                        end_year=end_year,
                        api_key=census_key,
                        cty_code=cty,
                    )
                    pts = vals
                notes.append(f"{key}: Census HS {hs6} cty={cty} n={len(pts)}")
            elif src == "fred":
                fid = meta["fred_id"]
                raw_fred = fred.fetch_series(fid, observation_start="2015-01-01")
                pts = [{"date": d, "value": float(v)} for d, v in raw_fred]
                notes.append(f"{key}: FRED {fid} n={len(pts)}")
            elif src == "hk_csd":
                pts = hk_csd.fetch_monthly_series(
                    table_id=str(meta.get("table_id") or "620-67001"),
                    sv=str(meta.get("sv") or "VAL_RS"),
                    start="2015-01-01",
                )
                notes.append(f"{key}: HK C&SD {meta.get('table_id')} n={len(pts)}")
            elif src == "statcan":
                pts = statcan.fetch_vector_monthly(
                    int(meta["vector_id"]),
                    latest_n=120,
                    start="2017-01-01",
                    scale=float(meta.get("scale") or 1e-6),
                )
                notes.append(f"{key}: StatCan v{meta['vector_id']} n={len(pts)}")
            elif src == "scryfall":
                pts = scryfall_bundle.get(meta["metric_field"], [])
                notes.append(f"{key}: Scryfall {meta['metric_field']} n={len(pts)}")
            elif src == "tcgdex":
                pts = tcgdex_bundle.get(meta["metric_field"], [])
                notes.append(f"{key}: TCGdex {meta['metric_field']} n={len(pts)}")
            elif src == "pricecharting":
                pts = pc_bundle.get(meta.get("metric_field") or key, [])
                notes.append(f"{key}: PriceCharting n={len(pts)}")
            elif src == "gemrate":
                pts = gemrate_bundle.get(meta.get("metric_field") or key, [])
                notes.append(f"{key}: GemRate n={len(pts)}")
            elif src == "shopify_dtc":
                pts = shopify_dtc.points_from_history(
                    shopify_hist, field=str(meta["metric_field"])
                )
                notes.append(f"{key}: Shopify DTC {meta['metric_field']} n={len(pts)}")
            elif src == "stockx_blindbox":
                pts = stockx_bundle.get(str(meta["metric_field"]), [])
                notes.append(f"{key}: StockX Labubu {meta['metric_field']} n={len(pts)}")
            elif src == "wikipedia_pageviews":
                pts = wiki_bundle.get(meta["metric_field"], [])
                notes.append(f"{key}: Wikimedia {meta['metric_field']} n={len(pts)}")
            elif src == "federal_register":
                pts = fetch_terms_monthly_facet(
                    list(meta.get("terms") or []),
                    start=str(meta.get("fr_start") or "2018-01-01"),
                )
                notes.append(f"{key}: Federal Register facet n={len(pts)}")
            else:
                raise RuntimeError(f"Unsupported source {src!r}")

            ser_fetched_at = fetched_at
            if not pts and src in CARRY_FORWARD_SOURCES:
                prev = prior_series.get(key) or {}
                pts = list((prev.get("raw") or {}).get("points") or [])
                if pts:
                    ser_fetched_at = (prev.get("provenance") or {}).get("fetched_at") or fetched_at
                    notes.append(f"{key}: carried forward {len(pts)} prior points (fetched_at={ser_fetched_at})")
            if not pts:
                raise RuntimeError("no points")
            series_out[key] = ps.series_shell(meta, points=pts, fetched_at=ser_fetched_at)
            lat = series_out[key]["raw"]["latest"]
            if lat and lat.get("date"):
                latest_date = max(latest_date, str(lat["date"]))
        except Exception as e:
            errors.append(f"{key}: {e}")

    # Pass 2: census_share
    for meta in catalog["series"]:
        if meta["source"] != "census_share":
            continue
        key = meta["key"]
        try:
            world_map = census_world_maps.get(str(meta["world_hs6"]), {})
            num_ser = series_out.get(meta["numerator_key"])
            num_pts = (num_ser or {}).get("raw", {}).get("points") or []
            pts = []
            for p in num_pts:
                tot = world_map.get(p["date"])
                if tot and tot > 0:
                    pts.append(
                        {"date": p["date"], "value": round(p["value"] / tot * 100.0, 4)}
                    )
            if not pts:
                raise RuntimeError("no points")
            series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
            lat = series_out[key]["raw"]["latest"]
            if lat and lat.get("date"):
                latest_date = max(latest_date, str(lat["date"]))
            notes.append(f"{key}: census_share {meta['numerator_key']}/world n={len(pts)}")
        except Exception as e:
            errors.append(f"{key}: {e}")

    # Pass 3: derived_sum
    derived_latest = apply_derived_sums(
        catalog, series_out, notes=notes, errors=errors, fetched_at=fetched_at
    )
    if derived_latest:
        latest_date = max(latest_date, derived_latest)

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

    # Mirror append-forward weekly histories to R2
    for fname in (
        "shopify_dtc_history",
        "gemrate_tcg_history",
        "gemrate_recap_history",
        "stockx_blindbox_history",
    ):
        u = _mirror_jsonl_to_r2(out_dir / f"{fname}.jsonl", fname)
        if u:
            uris.append(u)

    return uris


def run(
    *,
    start_year: int = 2017,
    out_dir: Path = _DEFAULT_OUT,
    dry_run: bool = False,
    skip_r2: bool = False,
    skip_stockx: bool = False,
    skip_gemrate: bool = False,
) -> dict[str, Any]:
    load_env()
    payload = build_payload(
        start_year=start_year,
        out_dir=out_dir,
        skip_r2=skip_r2,
        skip_stockx=skip_stockx,
        skip_gemrate=skip_gemrate,
    )
    if dry_run:
        return payload

    _write_local(out_dir, payload)
    r2_uris: list[str] = []
    if not skip_r2:
        r2_uris.extend(_publish_r2(payload, out_dir=out_dir))
        try:
            r2_uris.append(
                r2lib.put_json("themedata/series_attachments.json", payload["attachments"])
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
    ap = argparse.ArgumentParser(description="Run adult_collectibles themedata pack")
    ap.add_argument("--start-year", type=int, default=2017)
    ap.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-r2", "--no-r2", dest="skip_r2", action="store_true")
    ap.add_argument("--skip-stockx", action="store_true")
    ap.add_argument("--skip-gemrate", action="store_true")
    ap.add_argument("--skip-chrome", action="store_true")
    args = ap.parse_args()
    res = run(
        start_year=args.start_year,
        out_dir=args.out_dir,
        dry_run=args.dry_run,
        skip_r2=args.skip_r2,
        skip_stockx=args.skip_stockx or args.skip_chrome,
        skip_gemrate=args.skip_gemrate or args.skip_chrome,
    )
    print(
        json.dumps(
            {
                "pack": res["pack"],
                "as_of": res["as_of"],
                "series": len(res["series"]),
                "errors": res["errors"],
                "r2": len(res.get("r2", [])),
                "notes": res["notes"],
            },
            indent=2,
        )
    )
    return 1 if res["errors"] and not res["series"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
