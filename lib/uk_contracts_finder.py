"""UK Contracts Finder REST v2 API — monthly UK Ministry of Defence notice counts.

Public endpoint (no API key):
    POST https://www.contractsfinder.service.gov.uk/api/rest/2/search_notices/json

Uses ``size=1`` per calendar month to read exact ``hitCount`` with zero pagination
(e.g. exact phrase ``"Ministry of Defence"`` or CPV ``35000000`` defence subtree).
Caches completed historical months locally + R2 so weekly runs only refresh the
most recent 3 months.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from calendar import monthrange
from datetime import date
from pathlib import Path
from typing import Any

UA = "mosaicbot_themedata/0.1 (+lib.uk_contracts_finder; research read-only)"
API = "https://www.contractsfinder.service.gov.uk/api/rest/2/search_notices/json"


def _post_count(
    search_criteria: dict[str, Any],
    *,
    retries: int = 4,
    timeout: int = 30,
) -> int:
    body = json.dumps({"searchCriteria": search_criteria, "size": 1}).encode("utf-8")
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(
            API,
            data=body,
            headers={
                "User-Agent": UA,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return int(data.get("hitCount") or 0)
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
        ) as e:
            last = e
            time.sleep(1.0 * (i + 1))
    assert last is not None
    raise RuntimeError(f"UK Contracts Finder failed: {last}") from last


def fetch_monthly_counts(
    cache_key: str,
    *,
    keyword: str | None = '"Ministry of Defence"',
    cpv_codes: list[str] | None = None,
    start: str = "2020-01-01",
    cache_path: Path | None = None,
    r2_key: str | None = None,
    r2_mod: Any = None,
    drop_incomplete_month: bool = True,
    sleep_s: float = 0.12,
) -> list[dict[str, float]]:
    """Return monthly UK Contracts Finder notice counts ``[{date, value}]``."""
    cache: dict[str, dict[str, float]] = {}
    if cache_path and cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                cache = raw
        except Exception:
            pass
    if not cache and r2_mod and r2_key:
        try:
            remote = r2_mod.get_json(r2_key)
            if isinstance(remote, dict):
                cache = remote
        except Exception:
            pass

    series_cache = dict(cache.get(cache_key) or {})
    today = date.today()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"

    ry, rm = today.year, today.month - 2
    while rm <= 0:
        rm += 12
        ry -= 1
    refresh_from = f"{ry:04d}-{rm:02d}-01"

    y, m = int(start[:4]), int(start[5:7])
    dirty = False
    while f"{y:04d}-{m:02d}-01" < cur_month:
        d = f"{y:04d}-{m:02d}-01"
        if d >= refresh_from or d not in series_cache:
            last_day = monthrange(y, m)[1]
            sc: dict[str, Any] = {
                "publishedFrom": f"{y:04d}-{m:02d}-01T00:00:00Z",
                "publishedTo": f"{y:04d}-{m:02d}-{last_day:02d}T23:59:59Z",
            }
            if keyword:
                sc["keyword"] = keyword
            if cpv_codes:
                sc["cpvCodes"] = list(cpv_codes)
            series_cache[d] = float(_post_count(sc))
            dirty = True
            if sleep_s:
                time.sleep(sleep_s)
        m += 1
        if m > 12:
            m = 1
            y += 1

    if dirty and cache_path:
        cache[cache_key] = dict(sorted(series_cache.items()))
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
        if r2_mod and r2_key:
            try:
                r2_mod.put_json(r2_key, cache)
            except Exception:
                pass

    return [
        {"date": d, "value": float(v)}
        for d, v in sorted(series_cache.items())
        if d >= start[:10] and (not drop_incomplete_month or d < cur_month)
    ]
