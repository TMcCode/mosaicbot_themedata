"""FedRAMP Marketplace authorized / ready stock from GSA public JSON.

Source: https://github.com/FedRAMP/marketplace-fedramp-gov-data (data.json).
Point dates are month-start calendar buckets of cumulative authorized (or Ready)
offerings — ``as_of_semantics: scrape_as_of`` at pack level.
"""

from __future__ import annotations

import json
import urllib.request
from calendar import monthrange
from datetime import date
from typing import Any

UA = "mosaicbot_themedata/0.1 (+fedramp_marketplace; GSA public JSON)"
DATA_URL = (
    "https://raw.githubusercontent.com/FedRAMP/marketplace-fedramp-gov-data/"
    "main/data.json"
)

_AUTHORIZED = {"FedRAMP Authorized"}
_READY = {"FedRAMP Ready"}


def _month_start(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}-01"


def _parse_day(raw: Any) -> date | None:
    s = str(raw or "").strip()
    if not s or s.lower().startswith("not ") or s == "Not Active":
        return None
    day = s[:10]
    if len(day) != 10 or day[4] != "-" or day[7] != "-":
        return None
    try:
        y, m, dd = int(day[:4]), int(day[5:7]), int(day[8:10])
        return date(y, m, dd)
    except ValueError:
        return None


def fetch_products(*, timeout: int = 90) -> list[dict[str, Any]]:
    req = urllib.request.Request(DATA_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    products = (payload.get("data") or {}).get("Products") or []
    if not isinstance(products, list):
        raise RuntimeError("FedRAMP data.json Products missing")
    return products


def _cumulative_monthly(
    events: list[date],
    *,
    start: str,
    end: date | None = None,
) -> list[dict[str, Any]]:
    """events = authorization (or ready) dates; return month-start stock."""
    if not events:
        return []
    end = end or date.today()
    start_d = _parse_day(start) or date(2015, 1, 1)
    events_sorted = sorted(events)
    # Walk month by month from first event month (clipped to start) through end.
    y, m = events_sorted[0].year, events_sorted[0].month
    if date(y, m, 1) < date(start_d.year, start_d.month, 1):
        y, m = start_d.year, start_d.month
    pts: list[dict[str, Any]] = []
    i = 0
    n = 0
    while True:
        month_end = date(y, m, monthrange(y, m)[1])
        while i < len(events_sorted) and events_sorted[i] <= month_end:
            n += 1
            i += 1
        ms = f"{y:04d}-{m:02d}-01"
        if ms >= start[:7] + "-01" if len(start) >= 7 else start:
            if date(y, m, 1) >= date(start_d.year, start_d.month, 1):
                pts.append({"date": ms, "value": float(n)})
        if date(y, m, 1) >= date(end.year, end.month, 1):
            break
        if m == 12:
            y, m = y + 1, 1
        else:
            m += 1
    return pts


def monthly_authorized_count(*, start: str = "2015-01-01") -> list[dict[str, Any]]:
    """Cumulative FedRAMP Authorized offerings by first auth_date month."""
    products = fetch_products()
    events: list[date] = []
    for p in products:
        status = str(p.get("status") or "")
        if status not in _AUTHORIZED:
            continue
        d = _parse_day(p.get("auth_date") or p.get("fedramp_auth"))
        if d:
            events.append(d)
    return _cumulative_monthly(events, start=start)


def monthly_ready_count(*, start: str = "2015-01-01") -> list[dict[str, Any]]:
    """Cumulative offerings that have ever reached FedRAMP Ready (by ready_date).

    Note: Ready is a pipeline stage — stock includes offerings that later
    authorized. Use as a leading compliance-pipeline pulse, not live Ready tally.
    """
    products = fetch_products()
    events: list[date] = []
    for p in products:
        d = _parse_day(p.get("ready_date") or p.get("fedramp_ready"))
        if d:
            events.append(d)
    return _cumulative_monthly(events, start=start)
