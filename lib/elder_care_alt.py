"""Wikipedia pageviews helper for Elder Care '26: Senior Living & Nursing Operators."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info)"

WIKI_ARTICLES: dict[str, str] = {
    "assisted_living": "Assisted_living",
    "nursing_home": "Nursing_home",
    "memory_care": "Memory_care",
    "brookdale": "Brookdale_Senior_Living",
    "skilled_nursing": "Skilled_nursing_facility",
}


def _fetch_monthly(article: str, start_year: int) -> list[dict[str, Any]]:
    today = date.today()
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


_CMS_ENDPOINT = (
    "https://data.cms.gov/provider-data/api/1/datastore/query/4pq5-n9py/0"
)
_CMS_PROPS = [
    "processing_date",
    "number_of_certified_beds",
    "average_number_of_residents_per_day",
    "reported_total_nurse_staffing_hours_per_resident_per_day",
    "total_nursing_staff_turnover",
    "overall_rating",
]


def _fnum(v: Any) -> float | None:
    try:
        if v is None or v == "":
            return None
        return float(v)
    except Exception:
        return None


def fetch_cms_snf_snapshot() -> dict[str, Any]:
    """Fetch national US SNF snapshot from CMS Care Compare (4pq5-n9py)."""
    beds = 0.0
    residents = 0.0
    hprd_sum = 0.0
    hprd_n = 0
    turn_sum = 0.0
    turn_n = 0
    star_sum = 0.0
    star_n = 0
    proc_date = ""
    total_rows = 0

    limit = 1500
    offset = 0
    props_q = "&".join(f"properties[]={p}" for p in _CMS_PROPS)
    while True:
        url = f"{_CMS_ENDPOINT}?limit={limit}&offset={offset}&{props_q}"
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            d = json.loads(resp.read().decode("utf-8"))
        rows = d.get("results") or []
        if not rows:
            break
        total_rows += len(rows)
        for r in rows:
            if not proc_date and r.get("processing_date"):
                proc_date = str(r["processing_date"])[:10]
            b = _fnum(r.get("number_of_certified_beds"))
            res = _fnum(r.get("average_number_of_residents_per_day"))
            if b and b > 0 and res is not None and res >= 0:
                beds += b
                residents += res
            h = _fnum(r.get("reported_total_nurse_staffing_hours_per_resident_per_day"))
            if h is not None and h > 0:
                hprd_sum += h
                hprd_n += 1
            t = _fnum(r.get("total_nursing_staff_turnover"))
            if t is not None and t >= 0:
                turn_sum += t
                turn_n += 1
            s = _fnum(r.get("overall_rating"))
            if s is not None and 1 <= s <= 5:
                star_sum += s
                star_n += 1
        count = int(d.get("count") or 0)
        offset += len(rows)
        if offset >= count or len(rows) < limit:
            break

    if not proc_date:
        proc_date = date.today().isoformat()
    return {
        "date": proc_date,
        "facilities": total_rows,
        "cms_snf_occupancy_pct": round(100.0 * residents / beds, 2) if beds > 0 else None,
        "cms_snf_staffing_hprd": round(hprd_sum / hprd_n, 3) if hprd_n else None,
        "cms_snf_nurse_turnover_pct": round(turn_sum / turn_n, 2) if turn_n else None,
        "cms_snf_five_star_avg": round(star_sum / star_n, 3) if star_n else None,
    }


def cms_snf_history_and_append(
    history_path: Any, *, fetched_at: str
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Append latest CMS Care Compare snapshot to local history and return series."""
    from pathlib import Path

    hp = Path(history_path)
    hist: list[dict[str, Any]] = []
    if hp.exists():
        try:
            obj = json.loads(hp.read_text(encoding="utf-8"))
            if isinstance(obj, list):
                hist = obj
        except Exception:
            hist = []
    snap = fetch_cms_snf_snapshot()
    snap["fetched_at"] = fetched_at
    by_date = {str(r.get("date")): r for r in hist if r.get("date")}
    by_date[snap["date"]] = snap
    merged = [by_date[d] for d in sorted(by_date)]
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")

    keys = (
        "cms_snf_occupancy_pct",
        "cms_snf_staffing_hprd",
        "cms_snf_nurse_turnover_pct",
        "cms_snf_five_star_avg",
    )
    out: dict[str, list[dict[str, Any]]] = {k: [] for k in keys}
    for row in merged:
        d = row.get("date")
        for k in keys:
            v = row.get(k)
            if d and v is not None:
                out[k].append({"date": d, "value": v})
    return out, snap

