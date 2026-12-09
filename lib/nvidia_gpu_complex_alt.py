"""Alt-data helpers for MegaTech '25: Nvidia GPU Complex.

- Wikimedia REST pageviews (completed months only)
- SEC EDGAR EFTS monthly 8-K Item 1.01 material agreement filings for US complex names
- FMP quarterly gross margin % (NVDA vs SMCI) to track the rack-scale margin-squeeze bear case
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info; contact@stockcontext.info)"

WIKI_ARTICLES: dict[str, str] = {
    "nvidia": "Nvidia",
    "blackwell": "Blackwell_(microarchitecture)",
    "cuda": "CUDA",
    "hbm": "High_Bandwidth_Memory",
    "liquid_cooling": "Liquid_cooling",
}


def _fetch_monthly_wiki(article: str, start_year: int) -> list[dict[str, Any]]:
    today = date.today()
    end = today.replace(day=1) - timedelta(days=1)
    start_s = f"{start_year:04d}0101"
    end_s = end.strftime("%Y%m%d")
    enc = urllib.parse.quote(article, safe="%()")
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{enc}/monthly/{start_s}/{end_s}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pts: list[dict[str, Any]] = []
    for item in data.get("items") or []:
        ts = str(item.get("timestamp") or "")
        if len(ts) < 8:
            continue
        dt = f"{ts[0:4]}-{ts[4:6]}-01"
        val = item.get("views")
        if val is not None:
            pts.append({"date": dt, "value": int(val)})
    pts.sort(key=lambda x: x["date"])
    return pts


def wikipedia_brand_and_basket(
    *, start_year: int = 2020
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]], dict[str, Any]]:
    by_slug: dict[str, list[dict[str, Any]]] = {}
    errors: dict[str, str] = {}
    for slug, article in WIKI_ARTICLES.items():
        try:
            by_slug[slug] = _fetch_monthly_wiki(article, start_year)
        except Exception as exc:
            by_slug[slug] = []
            errors[slug] = str(exc)
    by_date: dict[str, int] = {}
    for pts in by_slug.values():
        for p in pts:
            by_date[p["date"]] = by_date.get(p["date"], 0) + int(p["value"])
    basket = [{"date": d, "value": by_date[d]} for d in sorted(by_date)]
    meta = {
        "articles": list(WIKI_ARTICLES.values()),
        "errors": errors,
        "basket_points": len(basket),
    }
    return by_slug, basket, meta


def edgar_8k_item_101_filings(*, start_year: int = 2021) -> list[dict[str, Any]]:
    """Monthly SEC EDGAR 8-K Item 1.01 (material agreement) filings across US GPU complex."""
    entities = [
        "NVIDIA",
        "Super Micro Computer",
        "Vertiv Holdings",
        "Astera Labs",
        "Coherent Corp",
        "Lumentum Holdings",
        "Fabrinet",
        "Marvell Technology",
    ]
    today = date.today()
    end_dt = today.replace(day=1) - timedelta(days=1)
    by_month: dict[str, int] = {}

    for ent in entities:
        params = urllib.parse.urlencode(
            {
                "q": f'"{ent}" "Item 1.01"',
                "forms": "8-K",
                "dateRange": "custom",
                "startdt": f"{start_year:04d}-01-01",
                "enddt": end_dt.isoformat(),
            }
        )
        url = f"https://efts.sec.gov/LATEST/search-index?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            continue
        for hit in (data.get("hits") or {}).get("hits") or []:
            src = hit.get("_source") or {}
            fdt = str(src.get("file_date") or "")
            if len(fdt) >= 7:
                ym = f"{fdt[:7]}-01"
                by_month[ym] = by_month.get(ym, 0) + 1

    # Fill continuous completed months
    pts: list[dict[str, Any]] = []
    cur = date(start_year, 1, 1)
    while cur <= end_dt:
        ym = cur.strftime("%Y-%m-01")
        pts.append({"date": ym, "value": int(by_month.get(ym, 0))})
        cur = date(cur.year + (1 if cur.month == 12 else 0), 1 if cur.month == 12 else cur.month + 1, 1)
    return pts


def fmp_gross_margin_pct(symbol: str, *, start_year: int = 2019) -> list[dict[str, Any]]:
    """Quarterly gross margin % from FMP income-statement endpoint."""
    key = os.environ.get("FMP_API_KEY", "").strip()
    if not key:
        raise RuntimeError("FMP_API_KEY not set")
    url = (
        f"https://financialmodelingprep.com/stable/income-statement"
        f"?symbol={urllib.parse.quote(symbol)}&period=quarter&limit=40&apikey={key}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        rows = json.loads(resp.read().decode("utf-8"))
    pts: list[dict[str, Any]] = []
    min_dt = f"{start_year:04d}-01-01"
    for r in rows or []:
        dt = str(r.get("date") or "")
        rev = r.get("revenue")
        gp = r.get("grossProfit")
        if not dt or dt < min_dt or not rev or gp is None:
            continue
        try:
            rev_f = float(rev)
            gp_f = float(gp)
            if rev_f <= 0:
                continue
            pts.append({"date": dt, "value": round((gp_f / rev_f) * 100.0, 2)})
        except Exception:
            continue
    pts.sort(key=lambda x: x["date"])
    return pts


def twse_monthly_revenue(stock_id: str, *, start_date: str = "2020-01-01") -> list[dict[str, Any]]:
    """TWSE/MOPS monthly revenue (TWD billions) via FinMind free endpoint."""
    url = (
        "https://api.finmindtrade.com/api/v4/data"
        f"?dataset=TaiwanStockMonthRevenue&data_id={urllib.parse.quote(stock_id)}&start_date={start_date}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    by_dt: dict[str, float] = {}
    for row in data.get("data") or []:
        yr = row.get("revenue_year")
        mo = row.get("revenue_month")
        rev = row.get("revenue")
        if not yr or not mo or rev is None:
            continue
        dt = f"{int(yr):04d}-{int(mo):02d}-01"
        by_dt[dt] = round(float(rev) / 1e9, 3)
    return [{"date": d, "value": by_dt[d]} for d in sorted(by_dt)]


GITHUB_CUDA_REPOS = [
    "NVIDIA/cutlass",
    "NVIDIA/TensorRT-LLM",
    "NVIDIA/Megatron-LM",
    "NVIDIA/nccl",
    "NVIDIA/cuda-samples",
]


def github_cuda_stars_history(history_path: Any, *, fetched_at: str) -> list[dict[str, Any]]:
    """Fetch total stars across flagship NVIDIA CUDA/AI repos and append to local history."""
    from pathlib import Path

    hp = Path(history_path)
    hist: list[dict[str, Any]] = []
    if hp.exists():
        try:
            hist = json.loads(hp.read_text(encoding="utf-8"))
        except Exception:
            hist = []

    total = 0
    for repo in GITHUB_CUDA_REPOS:
        url = f"https://api.github.com/repos/{repo}"
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        with urllib.request.urlopen(req, timeout=15) as resp:
            info = json.loads(resp.read().decode("utf-8"))
        total += int(info.get("stargazers_count") or 0)

    today_s = date.today().isoformat()
    by_dt = {row["date"]: row for row in hist if isinstance(row, dict) and row.get("date")}
    by_dt[today_s] = {"date": today_s, "value": total, "fetched_at": fetched_at}
    merged = [by_dt[d] for d in sorted(by_dt)]
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    return [{"date": r["date"], "value": r["value"]} for r in merged]
