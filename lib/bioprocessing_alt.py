"""Wikipedia pageviews for Life Sciences bioprocessing."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

WIKI_UA = "mosaicbot_themedata/0.1 (bioprocessing; research)"

# (metric_field key, Wikipedia article title)
WIKI_ARTICLES: list[tuple[str, str]] = [
    ("single_use_bioreactor", "Single-use bioreactor"),
    ("chromatography", "Chromatography"),
    ("repligen", "Repligen"),
    ("sartorius", "Sartorius"),
    ("tff", "Tangential flow filtration"),
]


def _http_json(url: str, *, headers: dict[str, str] | None = None) -> Any:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": WIKI_UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _month_start(ts: str) -> str:
    y, m = int(ts[:4]), int(ts[4:6])
    return f"{y:04d}-{m:02d}-01"


def fetch_wiki_monthly(
    article: str,
    *,
    start: date,
    end: date,
) -> list[dict[str, float]]:
    art = urllib.parse.quote(article, safe="")
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{art}/monthly/"
        f"{start.strftime('%Y%m%d')}/{end.strftime('%Y%m%d')}"
    )
    data = _http_json(url, headers={"User-Agent": WIKI_UA})
    pts: list[dict[str, float]] = []
    for item in data.get("items") or []:
        ts = item.get("timestamp")
        views = item.get("views")
        if not ts or views is None:
            continue
        pts.append({"date": _month_start(str(ts)), "value": float(views)})
    pts.sort(key=lambda p: p["date"])
    return pts


def wikipedia_brand_and_basket(
    *,
    start_year: int = 2018,
) -> tuple[dict[str, list[dict[str, float]]], list[dict[str, float]], list[str]]:
    # Wikimedia "monthly" for the current month is month-to-date — comparing
    # it to a full prior-year month fake-crashes YoY. Use last completed month.
    end = datetime.now(timezone.utc).date() - timedelta(days=2)
    end = end.replace(day=1) - timedelta(days=1)
    start = date(start_year, 1, 1)
    by_brand: dict[str, list[dict[str, float]]] = {}
    notes: list[str] = []
    by_month: dict[str, float] = defaultdict(float)
    for key, article in WIKI_ARTICLES:
        try:
            pts = fetch_wiki_monthly(article, start=start, end=end)
            by_brand[key] = pts
            for p in pts:
                by_month[str(p["date"])] += float(p["value"])
            notes.append(f"wiki_{key}: {article} n={len(pts)}")
        except Exception as e:
            notes.append(f"wiki_{key}: ERR {e}")
        time.sleep(0.25)
    basket = [{"date": d, "value": v} for d, v in sorted(by_month.items())]
    return by_brand, basket, notes
