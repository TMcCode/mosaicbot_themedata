"""Hong Kong Census & Statistics Department (C&SD) Open Data JSON API client.

Public endpoint (no API key):
    https://www.censtatd.gov.hk/api/get.php?id=<table_id>&lang=en&full_series=1

Table ``620-67001`` provides monthly Hong Kong total retail sales value
(``sv="VAL_RS"``, HK$ millions) and volume/value indexes.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import date

UA = "mosaicbot_themedata/0.1 (+lib.hk_csd; research read-only)"
API = "https://www.censtatd.gov.hk/api/get.php"


def fetch_monthly_series(
    table_id: str = "620-67001",
    *,
    sv: str = "VAL_RS",
    start: str = "2015-01-01",
    scale: float = 1.0,
    drop_incomplete_month: bool = True,
    timeout: int = 30,
) -> list[dict[str, float]]:
    """Fetch a monthly series from HK C&SD Open Data API."""
    url = f"{API}?id={table_id}&lang=en&full_series=1"
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    today = date.today()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"
    start_s = str(start)[:10]
    by_date: dict[str, float] = {}

    for row in payload.get("dataSet") or []:
        if row.get("freq") != "M" or row.get("sv") != sv:
            continue
        per = str(row.get("period") or "").strip()
        if len(per) != 6 or not per.isdigit():
            continue
        fig = row.get("figure")
        if fig in ("", None, "N.A.", "-"):
            continue
        try:
            val = float(fig) * scale
        except (TypeError, ValueError):
            continue
        d = f"{per[:4]}-{per[4:6]}-01"
        if d < start_s:
            continue
        if drop_incomplete_month and d >= cur_month:
            continue
        by_date[d] = val

    return [{"date": d, "value": by_date[d]} for d in sorted(by_date)]
