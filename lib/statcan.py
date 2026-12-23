"""Statistics Canada Web Data Service (WDS) JSON API client.

Public endpoint (no API key):
    POST https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods

Vector ``1446859483`` = Monthly Canada Total Retail Trade Sales (SA, CAD thousands;
``scale=1e-3`` returns CAD millions, ``scale=1e-6`` returns CAD billions).
"""

from __future__ import annotations

import json
import urllib.request
from datetime import date

UA = "mosaicbot_themedata/0.1 (+lib.statcan; research read-only)"
API = "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods"


def fetch_vector_monthly(
    vector_id: int,
    *,
    latest_n: int = 120,
    start: str = "2017-01-01",
    scale: float = 1e-6,
    drop_incomplete_month: bool = True,
    timeout: int = 30,
) -> list[dict[str, float]]:
    """Fetch monthly observations for a Statistics Canada WDS vector ID."""
    body = json.dumps(
        [{"vectorId": int(vector_id), "latestN": int(latest_n)}]
    ).encode("utf-8")
    req = urllib.request.Request(
        API,
        data=body,
        headers={
            "User-Agent": UA,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    if not isinstance(payload, list) or not payload:
        raise RuntimeError(f"StatCan empty response for vector {vector_id}")
    obj = payload[0].get("object") or {}
    raw_pts = obj.get("vectorDataPoint") or []

    today = date.today()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"
    start_s = str(start)[:10]
    by_date: dict[str, float] = {}

    for row in raw_pts:
        ref = str(row.get("refPer") or "").strip()[:10]
        val = row.get("value")
        if len(ref) < 10 or val is None or val == "":
            continue
        if ref < start_s:
            continue
        if drop_incomplete_month and ref >= cur_month:
            continue
        try:
            by_date[ref] = float(val) * scale
        except (TypeError, ValueError):
            continue

    return [{"date": d, "value": by_date[d]} for d in sorted(by_date)]
