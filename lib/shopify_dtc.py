"""Shopify DTC adult-collectible storefront drop-scarcity & ASP tracker.

Polls public ``/products.json`` catalogs across 6 collector-focused Shopify
DTC brands (Sonny Angel USA, Good Smile US, Kidrobot, Youtooz, Super7, Mondo)
and appends weekly snapshots of:
  - Sold-out SKU share (%) — direct real-time drop-scarcity / restock gauge
  - 30-day new SKU drop count — catalog release velocity
  - Mean list price (USD) — ASP inflation across collector formats

Plain HTTP JSON — no headless browser required. Soft-fails per storefront.
"""

from __future__ import annotations

import json
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

UA = "mosaicbot_themedata/0.1 (+shopify_dtc; research read-only)"

DEFAULT_STORES: list[dict[str, str]] = [
    {"id": "sonny_angel", "label": "Sonny Angel USA", "base_url": "https://sonnyangelusa.com"},
    {"id": "good_smile", "label": "Good Smile US", "base_url": "https://www.goodsmileus.com"},
    {"id": "kidrobot", "label": "Kidrobot", "base_url": "https://www.kidrobot.com"},
    {"id": "youtooz", "label": "Youtooz", "base_url": "https://youtooz.com"},
    {"id": "super7", "label": "Super7", "base_url": "https://super7.com"},
    {"id": "mondo", "label": "Mondo", "base_url": "https://mondoshop.com"},
]


def _week_ending_sunday(d: date | None = None) -> str:
    d = d or datetime.now(timezone.utc).date()
    return (d + timedelta(days=(6 - d.weekday()))).isoformat()


def _fetch_store_products(base_url: str, *, limit: int = 250) -> list[dict[str, Any]]:
    url = f"{base_url.rstrip('/')}/products.json?limit={int(limit)}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return list(data.get("products") or [])


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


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


def scrape_dtc_basket(
    history_path: Path,
    *,
    stores: list[dict[str, str]] | None = None,
    pause_s: float = 0.5,
) -> tuple[dict[str, Any], list[str]]:
    """Scrape all DTC storefronts, append weekly snapshot, return (row, notes)."""
    stores = stores or DEFAULT_STORES
    we = _week_ending_sunday()
    fetched_at = datetime.now(timezone.utc).isoformat()
    cutoff_30d = datetime.now(timezone.utc) - timedelta(days=30)

    per_store: dict[str, dict[str, Any]] = {}
    sellout_pcts: list[float] = []
    asps: list[float] = []
    total_new_30d = 0
    total_skus = 0
    notes: list[str] = []

    for spec in stores:
        sid = spec["id"]
        try:
            prods = _fetch_store_products(spec["base_url"])
            if not prods:
                notes.append(f"shopify_dtc:{sid}: empty")
                continue
            avail = sum(
                1 for p in prods if any(bool(v.get("available")) for v in (p.get("variants") or []))
            )
            sold_out = len(prods) - avail
            sellout_pct = round(100.0 * sold_out / len(prods), 2)
            prices: list[float] = []
            new_30d = 0
            for p in prods:
                vars_ = p.get("variants") or []
                if vars_ and vars_[0].get("price") not in (None, ""):
                    try:
                        pr = float(vars_[0]["price"])
                        if 1.0 <= pr <= 2500.0:
                            prices.append(pr)
                    except (TypeError, ValueError):
                        pass
                raw_ts = p.get("created_at") or p.get("published_at") or ""
                if raw_ts:
                    try:
                        dt = datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00"))
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        if dt >= cutoff_30d:
                            new_30d += 1
                    except ValueError:
                        pass
            avg_asp = round(sum(prices) / len(prices), 2) if prices else None
            per_store[sid] = {
                "n": len(prods),
                "sold_out": sold_out,
                "sellout_pct": sellout_pct,
                "avg_asp": avg_asp,
                "new_30d": new_30d,
            }
            sellout_pcts.append(sellout_pct)
            if avg_asp is not None:
                asps.append(avg_asp)
            total_new_30d += new_30d
            total_skus += len(prods)
            notes.append(f"shopify_dtc:{sid}: n={len(prods)} sold_out={sellout_pct}% new30d={new_30d}")
        except Exception as e:
            notes.append(f"shopify_dtc:{sid}: ERR {e}")
        time.sleep(pause_s)

    if not per_store:
        return {"date": we, "error": "all storefronts failed"}, notes

    row: dict[str, Any] = {
        "date": we,
        "fetched_at": fetched_at,
        "n_stores": len(per_store),
        "total_skus": total_skus,
        "basket_sellout_pct": round(sum(sellout_pcts) / len(sellout_pcts), 2),
        "basket_avg_asp": round(sum(asps) / len(asps), 2) if asps else None,
        "total_new_skus_30d": total_new_30d,
        "sonny_angel_sellout_pct": (per_store.get("sonny_angel") or {}).get("sellout_pct"),
        "good_smile_sellout_pct": (per_store.get("good_smile") or {}).get("sellout_pct"),
        "stores": per_store,
    }
    _upsert_jsonl_by_date(history_path, row)
    return row, notes


def points_from_history(history_path: Path, *, field: str) -> list[dict[str, float]]:
    pts = [
        {"date": str(r["date"]), "value": float(r[field])}
        for r in _load_jsonl(history_path)
        if r.get("date") and r.get(field) is not None
    ]
    pts.sort(key=lambda p: p["date"])
    return pts
