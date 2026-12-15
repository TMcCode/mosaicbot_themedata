"""Alt-data helpers for Buying a House '26: Home Mortgages.

- Wikimedia REST pageviews (completed months) for mortgage brands / products
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info; contact@stockcontext.info)"

WIKI_ARTICLES: dict[str, str] = {
    "rocket_mortgage": "Rocket_Mortgage",
    "heloc": "Home_equity_loan",
    "pmi": "Private_mortgage_insurance",
    "mr_cooper": "Mr._Cooper",
    "mortgage": "Mortgage",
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


def wikipedia_mortgage_basket(
    *, start_year: int = 2018
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Summed monthly pageviews across the mortgage brand / product basket."""
    by_slug: dict[str, list[dict[str, Any]]] = {}
    errors: dict[str, str] = {}
    for slug, article in WIKI_ARTICLES.items():
        try:
            by_slug[slug] = _fetch_monthly_wiki(article, start_year)
        except Exception as exc:
            errors[slug] = str(exc)
            by_slug[slug] = []

    dates = sorted({p["date"] for pts in by_slug.values() for p in pts})
    out: list[dict[str, Any]] = []
    for d in dates:
        total = 0
        for pts in by_slug.values():
            for p in pts:
                if p["date"] == d:
                    total += int(p["value"])
                    break
        out.append({"date": d, "value": total})
    return out, {"articles": WIKI_ARTICLES, "errors": errors, "n": len(out)}
