"""Wikipedia pageviews helper for Biotech '26: AI Drug Discovery."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info)"

WIKI_ARTICLES: dict[str, str] = {
    "alphafold": "AlphaFold",
    "schrodinger": "Schrödinger,_Inc.",
    "recursion": "Recursion_Pharmaceuticals",
    "protein_design": "Protein_design",
    "de_novo_protein_design": "De_novo_protein_design",
}


def _fetch_monthly(article: str, start_year: int) -> list[dict[str, Any]]:
    today = date.today()
    # End at last completed month to avoid partial-month MTD dips.
    end = today.replace(day=1) - timedelta(days=1)
    start_s = f"{start_year:04d}0101"
    end_s = end.strftime("%Y%m%d")
    enc = urllib.parse.quote(article, safe="")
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
    *, start_year: int = 2019
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]], dict[str, Any]]:
    by_slug: dict[str, list[dict[str, Any]]] = {}
    errors: dict[str, str] = {}
    for slug, article in WIKI_ARTICLES.items():
        try:
            by_slug[slug] = _fetch_monthly(article, start_year)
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
