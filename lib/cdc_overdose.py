"""CDC NVSS VSRR — provisional US drug overdose death counts (12-month ending).

Public Socrata API on data.cdc.gov (dataset xkb8-kh2a). Prefer predicted_value
when present; otherwise data_value. Point date is month-start of the ending month.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

UA = "mosaicbot_themedata/0.1 (research; cdc vsrr overdose)"
BASE = "https://data.cdc.gov/resource/xkb8-kh2a.json"
_MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}


def _get(url: str) -> list[dict[str, Any]]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, list):
        raise RuntimeError(f"CDC VSRR unexpected payload: {type(data)}")
    return data


def monthly_us_overdose_deaths(
    *,
    start: str = "2015-01-01",
    indicator: str = "Number of Drug Overdose Deaths",
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """National 12-month-ending provisional overdose death counts."""
    qs = urllib.parse.urlencode(
        {
            "$where": f"state='US' AND indicator='{indicator}'",
            "$order": "year,month",
            "$limit": "50000",
        }
    )
    rows = _get(f"{BASE}?{qs}")
    by_date: dict[str, float] = {}
    for row in rows:
        y_raw = row.get("year")
        m_raw = row.get("month")
        try:
            y = int(y_raw)
        except (TypeError, ValueError):
            continue
        m = _MONTHS.get(str(m_raw or "").strip())
        if not m:
            continue
        d = f"{y:04d}-{m:02d}-01"
        if d < str(start)[:10]:
            continue
        raw = row.get("predicted_value")
        if raw is None or raw == "":
            raw = row.get("data_value")
        try:
            val = float(raw)
        except (TypeError, ValueError):
            continue
        by_date[d] = val
    pts = [{"date": d, "value": by_date[d]} for d in sorted(by_date)]
    meta = {
        "source": "cdc_vsrr_xkb8-kh2a",
        "indicator": indicator,
        "state": "US",
        "points": len(pts),
        "url": BASE,
    }
    return pts, meta
