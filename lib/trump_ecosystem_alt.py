"""Alt-data helpers for Trump Grift Era '25: Family Business & Self-Dealing.

- Wikimedia REST pageviews (completed months only)
- DefiLlama World Liberty Financial USD1 stablecoin circulating market cap (id=262)
- SEC EDGAR EFTS monthly dilution / insider filings (S-1/S-3/424B/Form 4)
- USASpending.gov quarterly DoD unmanned / drone contract obligations
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from typing import Any

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info; contact@stockcontext.info)"

WIKI_ARTICLES: dict[str, str] = {
    "truth_social": "Truth_Social",
    "tmtg": "Trump_Media_%26_Technology_Group",
    "world_liberty": "World_Liberty_Financial",
    "don_jr": "Donald_Trump_Jr.",
    "unusual_machines": "Unusual_Machines",
}


def _fetch_monthly_wiki(article: str, start_year: int) -> list[dict[str, Any]]:
    today = date.today()
    end = today.replace(day=1) - timedelta(days=1)
    start_s = f"{start_year:04d}0101"
    end_s = end.strftime("%Y%m%d")
    enc = urllib.parse.quote(article, safe="%")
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
    *, start_year: int = 2021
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


def defillama_usd1_mcap() -> list[dict[str, Any]]:
    """Daily World Liberty Financial USD1 circulating supply (USD billions)."""
    url = "https://stablecoins.llama.fi/stablecoincharts/all?stablecoin=262"
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=25) as resp:
        rows = json.loads(resp.read().decode("utf-8"))
    pts: list[dict[str, Any]] = []
    for r in rows or []:
        ts = r.get("date")
        circ = (r.get("totalCirculatingUSD") or r.get("totalCirculating") or {}).get("peggedUSD")
        if ts is None or circ is None:
            continue
        dt = datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")
        val = round(float(circ) / 1e9, 4)
        if val > 0:
            pts.append({"date": dt, "value": val})
    pts.sort(key=lambda x: x["date"])
    return pts


def edgar_dilution_filings(*, start_year: int = 2022) -> list[dict[str, Any]]:
    """Monthly SEC EDGAR S-1/S-3/424B/Form 4 filings for Trump-ecosystem tickers."""
    entities = [
        "Trump Media & Technology Group",
        "Unusual Machines",
        "PSQ Holdings",
        "Dominari Holdings",
        "Hut 8 Corp",
    ]
    forms = "S-1,S-3,424B3,424B4,424B5,4"
    today = date.today()
    end_dt = today.replace(day=1) - timedelta(days=1)
    by_month: dict[str, int] = {}

    for ent in entities:
        params = urllib.parse.urlencode(
            {
                "q": f'"{ent}"',
                "forms": forms,
                "dateRange": "custom",
                "startdt": f"{start_year:04d}-01-01",
                "enddt": end_dt.isoformat(),
            }
        )
        url = f"https://efts.sec.gov/LATEST/search-index?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                d = json.loads(resp.read().decode("utf-8"))
            for h in (d.get("hits") or {}).get("hits") or []:
                fdt = str((h.get("_source") or {}).get("file_date") or "")
                if len(fdt) >= 7:
                    ym = f"{fdt[:7]}-01"
                    by_month[ym] = by_month.get(ym, 0) + 1
        except Exception:
            continue

    return [{"date": m, "value": by_month[m]} for m in sorted(by_month)]


def usaspending_dod_uas_awards(*, start_year: int = 2019) -> list[dict[str, Any]]:
    """Quarterly DoD unmanned aerial systems / drone contract obligations ($M)."""
    url = "https://api.usaspending.gov/api/v2/search/spending_over_time/"
    today = date.today()
    payload = {
        "group": "quarter",
        "filters": {
            "time_period": [
                {"start_date": f"{start_year:04d}-01-01", "end_date": today.isoformat()}
            ],
            "award_type_codes": ["A", "B", "C", "D"],
            "keywords": ["unmanned aerial", "drone", "UAS", "FPV"],
            "agencies": [
                {
                    "type": "awarding",
                    "tier": "toptier",
                    "name": "Department of Defense",
                }
            ],
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"User-Agent": _UA, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        d = json.loads(resp.read().decode("utf-8"))

    # Federal fiscal quarter -> approximate calendar quarter end
    fq_map = {1: ("12-31", -1), 2: ("03-31", 0), 3: ("06-30", 0), 4: ("09-30", 0)}
    pts: list[dict[str, Any]] = []
    for r in d.get("results") or []:
        tp = r.get("time_period") or {}
        fy = tp.get("fiscal_year")
        fq = tp.get("quarter")
        amt = r.get("aggregated_amount")
        if not fy or not fq or amt is None:
            continue
        md, yoff = fq_map.get(int(fq), ("12-31", 0))
        dt = f"{int(fy) + yoff:04d}-{md}"
        # Drop current/future incomplete quarter (DoD USASpending lags ~90d).
        if dt >= today.isoformat():
            continue
        pts.append({"date": dt, "value": round(float(amt) / 1e6, 2)})
    pts.sort(key=lambda x: x["date"])
    return pts
