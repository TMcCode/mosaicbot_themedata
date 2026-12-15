"""Alt-data helpers for Music '26: Record Labels, Management & Rights.

- Wikimedia REST pageviews (completed months only) for rights / streaming / AI brands
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info; contact@stockcontext.info)"

# Rights / DSP / AI / superfan — not live-venue brands (Experience Economy owns those).
WIKI_ARTICLES: dict[str, str] = {
    "umg": "Universal_Music_Group",
    "wmg": "Warner_Music_Group",
    "sony_music": "Sony_Music",
    "spotify": "Spotify",
    "suno": "Suno",
    "weverse": "Weverse",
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


def wikipedia_music_rights_basket(
    *, start_year: int = 2020
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Summed monthly pageviews across the music-rights / DSP / AI basket."""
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
    return basket, meta
