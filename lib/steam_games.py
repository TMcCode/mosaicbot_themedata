"""Steam PC engagement & pricing alt-data client (SteamCharts + Valve official APIs).

Two clean, plain-HTTP (no API key, no browser) feeds:
  1. **SteamCharts historical monthly peak CCU** (``steamcharts.com/app/{id}/chart-data.json``):
     Full multi-year monthly history (up to 11 years) for AAA tentpole/back-catalog
     titles and lean mid-tier PC strategy/sim/survival franchises. Drops the current
     incomplete calendar month so YoY % and latest prints are never mid-month clipped.
  2. **Valve Steam Top-100 Most-Played snapshot** (``ISteamChartsService/GetMostPlayedGames/v1/``
     + Steam Store ``appdetails`` metadata cached locally/R2):
     Weekly append-forward tracking of:
       - Premium (paid) share of Steam Top-100 peak concurrent players (%)
       - Count of premium (paid) titles in Steam Top-100
       - Mean standard US base price (USD) of premium titles in Steam Top-100
       - Total Steam Top-100 peak concurrent players
"""

from __future__ import annotations

import json
import time
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

UA = "mosaicbot_themedata/0.1 (+steam_games; research read-only)"

AAA_GAMES: list[dict[str, Any]] = [
    {"key": "steam_gtav_ccu", "appid": 271590, "label": "Grand Theft Auto V", "publisher": "TTWO"},
    {"key": "steam_cyberpunk_ccu", "appid": 1091500, "label": "Cyberpunk 2077", "publisher": "CDR.WA"},
    {"key": "steam_witcher3_ccu", "appid": 292030, "label": "The Witcher 3", "publisher": "CDR.WA"},
    {"key": "steam_rdr2_ccu", "appid": 1174180, "label": "Red Dead Redemption 2", "publisher": "TTWO"},
    {"key": "steam_r6siege_ccu", "appid": 359550, "label": "Rainbow Six Siege", "publisher": "UBI.PA"},
    {"key": "steam_mhwilds_ccu", "appid": 2246340, "label": "Monster Hunter Wilds", "publisher": "9697.T"},
    {"key": "steam_civ7_ccu", "appid": 1295660, "label": "Civilization VII", "publisher": "TTWO"},
]

MIDTIER_PC_GAMES: list[dict[str, Any]] = [
    {"key": "steam_hoi4_ccu", "appid": 394360, "label": "Hearts of Iron IV", "publisher": "PDX.ST"},
    {"key": "steam_stellaris_ccu", "appid": 281990, "label": "Stellaris", "publisher": "PDX.ST"},
    {"key": "steam_cities2_ccu", "appid": 949230, "label": "Cities: Skylines II", "publisher": "PDX.ST"},
    {"key": "steam_planetzoo_ccu", "appid": 703080, "label": "Planet Zoo", "publisher": "FDEV.L"},
    {"key": "steam_greenhell_ccu", "appid": 815370, "label": "Green Hell", "publisher": "CRJ.WA"},
    {"key": "steam_frostpunk2_ccu", "appid": 1601580, "label": "Frostpunk 2", "publisher": "11B.WA"},
    {"key": "steam_liesofp_ccu", "appid": 1627720, "label": "Lies of P", "publisher": "095660.KQ"},
]


def _week_ending_sunday(d: date | None = None) -> str:
    d = d or datetime.now(timezone.utc).date()
    return (d + timedelta(days=(6 - d.weekday()))).isoformat()


def _http_json(url: str, *, timeout: int = 20) -> Any:
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_steamcharts_monthly_peak(
    appid: int, *, min_date: str = "2017-01-01"
) -> list[dict[str, float]]:
    """Fetch SteamCharts chart-data.json and aggregate to monthly peak CCU."""
    url = f"https://steamcharts.com/app/{int(appid)}/chart-data.json"
    raw = _http_json(url, timeout=20)
    if not isinstance(raw, list):
        return []
    today = datetime.now(timezone.utc).date()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"

    by_month: dict[str, float] = {}
    for row in raw:
        if not isinstance(row, list) or len(row) < 2:
            continue
        ts_ms, val = row[0], row[1]
        if val is None:
            continue
        v = float(val)
        if v < 0:
            continue
        dt = datetime.fromtimestamp(float(ts_ms) / 1000.0, tz=timezone.utc)
        m = f"{dt.year:04d}-{dt.month:02d}-01"
        if m < min_date or m >= cur_month:
            continue
        prev = by_month.get(m)
        if prev is None or v > prev:
            by_month[m] = round(v, 0)
    return [{"date": d, "value": v} for d, v in sorted(by_month.items())]


def fetch_steamcharts_bundle(
    *, min_date: str = "2017-01-01", pause_s: float = 0.25
) -> tuple[dict[str, list[dict[str, float]]], list[str]]:
    """Fetch monthly peak CCU for AAA and Mid-Tier PC baskets + aggregate sums."""
    out: dict[str, list[dict[str, float]]] = {}
    notes: list[str] = []

    for group_name, specs, sum_key in (
        ("aaa", AAA_GAMES, "steam_aaa_ccu_basket"),
        ("midtier_pc", MIDTIER_PC_GAMES, "steam_midtier_pc_ccu_basket"),
    ):
        agg: dict[str, float] = defaultdict(float)
        ok = 0
        for spec in specs:
            key = spec["key"]
            try:
                pts = fetch_steamcharts_monthly_peak(spec["appid"], min_date=min_date)
                if pts:
                    out[key] = pts
                    ok += 1
                    for p in pts:
                        agg[p["date"]] += float(p["value"])
            except Exception as e:
                notes.append(f"steamcharts:{key}: ERR {e}")
            time.sleep(pause_s)
        out[sum_key] = [{"date": d, "value": round(v, 0)} for d, v in sorted(agg.items())]
        notes.append(f"steamcharts:{group_name} ok={ok}/{len(specs)} basket_n={len(out[sum_key])}")

    return out, notes


# --- Valve Official Steam Top-100 Premium vs. F2P & Pricing Snapshot ---------


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def _upsert_jsonl_by_date(path: Path, row: dict[str, Any]) -> None:
    rows = _load_jsonl(path)
    d = str(row.get("date") or "")
    out = [r for r in rows if str(r.get("date") or "") != d]
    out.append(row)
    out.sort(key=lambda r: str(r.get("date") or ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in out),
        encoding="utf-8",
    )


def _fetch_store_meta(appid: int) -> dict[str, Any] | None:
    url = (
        f"https://store.steampowered.com/api/appdetails"
        f"?appids={int(appid)}&cc=us&filters=price_overview,basic"
    )
    try:
        data = _http_json(url, timeout=12)
        entry = data.get(str(appid)) or {}
        if not entry.get("success"):
            return None
        info = entry.get("data") or {}
        is_free = bool(info.get("is_free"))
        po = info.get("price_overview") or {}
        init_cents = po.get("initial")
        price_usd = round(float(init_cents) / 100.0, 2) if init_cents else None
        return {
            "name": str(info.get("name") or ""),
            "type": str(info.get("type") or ""),
            "is_free": is_free,
            "price_usd": price_usd,
        }
    except Exception:
        return None


def scrape_steam_top100_snapshot(
    history_path: Path,
    *,
    meta_cache_path: Path | None = None,
    max_lookups: int = 100,
) -> tuple[dict[str, Any], list[str]]:
    """Fetch Valve official Steam Top-100 most-played games and classify Premium vs. F2P."""
    notes: list[str] = []
    we = _week_ending_sunday()
    cache_path = meta_cache_path or (history_path.parent / "steam_app_meta_cache.json")
    cache: dict[str, dict[str, Any]] = {}
    if cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    try:
        data = _http_json(
            "https://api.steampowered.com/ISteamChartsService/GetMostPlayedGames/v1/",
            timeout=20,
        )
        ranks = (data.get("response") or {}).get("ranks") or []
    except Exception as e:
        notes.append(f"steam_top100: ERR {e}")
        return {"date": we, "error": str(e)}, notes

    if not ranks:
        notes.append("steam_top100: empty ranks")
        return {"date": we, "error": "empty"}, notes

    lookups = 0
    for r in ranks:
        aid = str(r.get("appid") or "")
        if not aid or aid in cache:
            continue
        if lookups >= max_lookups:
            break
        m = _fetch_store_meta(int(aid))
        if m is not None:
            cache[aid] = m
        lookups += 1
        time.sleep(0.28)

    if lookups > 0:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")

    total_ccu = 0.0
    prem_ccu = 0.0
    f2p_ccu = 0.0
    prem_count = 0
    classified = 0
    prices: list[float] = []
    high_tier_count = 0  # >= $60 base price

    for r in ranks:
        aid = str(r.get("appid") or "")
        peak = float(r.get("peak_in_game") or 0.0)
        total_ccu += peak
        m = cache.get(aid)
        if not m:
            continue
        # Only count games (exclude Wallpaper Engine / non-game utilities if flagged)
        if m.get("type") and m["type"] != "game":
            continue
        classified += 1
        if m.get("is_free"):
            f2p_ccu += peak
        else:
            prem_ccu += peak
            prem_count += 1
            pr = m.get("price_usd")
            if pr and 1.0 <= float(pr) <= 150.0:
                prices.append(float(pr))
                if float(pr) >= 59.99:
                    high_tier_count += 1

    denom = prem_ccu + f2p_ccu
    prem_share = round(100.0 * prem_ccu / denom, 2) if denom > 0 else None
    avg_price = round(sum(prices) / len(prices), 2) if prices else None
    row: dict[str, Any] = {
        "date": we,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "classified": classified,
        "total_peak_ccu": round(total_ccu, 0),
        "premium_peak_ccu": round(prem_ccu, 0),
        "f2p_peak_ccu": round(f2p_ccu, 0),
        "premium_ccu_share_pct": prem_share,
        "premium_title_count": prem_count,
        "premium_avg_price_usd": avg_price,
        "premium_60plus_count": high_tier_count,
    }
    _upsert_jsonl_by_date(history_path, row)
    notes.append(
        f"steam_top100: week={we} classified={classified} prem_ccu_share={prem_share}% "
        f"prem_titles={prem_count} avg_price=${avg_price}"
    )
    return row, notes


def top100_points_from_history(history_path: Path, *, field: str) -> list[dict[str, float]]:
    pts = [
        {"date": str(r["date"]), "value": float(r[field])}
        for r in _load_jsonl(history_path)
        if r.get("date") and r.get(field) is not None
    ]
    pts.sort(key=lambda p: p["date"])
    return pts
