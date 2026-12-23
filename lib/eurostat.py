"""Eurostat Dissemination Statistics API v1 (JSON-stat 2.0) — public, no API key.

Endpoint:
    https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}?...

Normalizes Eurostat time keys to ISO period dates:
- Monthly ``YYYY-MM`` → ``YYYY-MM-01``
- Quarterly ``YYYY-Q1..Q4`` → ``YYYY-03-31`` / ``06-30`` / ``09-30`` / ``12-31``
- Annual ``YYYY`` → ``YYYY-12-31``
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

UA = "mosaicbot_themedata/0.1 (+lib.eurostat; research read-only)"
BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"

_Q_END = {"Q1": "03-31", "Q2": "06-30", "Q3": "09-30", "Q4": "12-31"}


def _normalize_time(code: str) -> str | None:
    s = str(code or "").strip()
    if len(s) == 7 and s[4:6] == "-Q" and s[5:] in _Q_END:
        return f"{s[:4]}-{_Q_END[s[5:]]}"
    if len(s) == 6 and s[4] == "Q" and s[4:] in _Q_END:
        return f"{s[:4]}-{_Q_END[s[4:]]}"
    if len(s) == 7 and s[4] == "-":
        return f"{s}-01"
    if len(s) == 4 and s.isdigit():
        return f"{s}-12-31"
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        return s
    return None


def _get_json(url: str, *, retries: int = 4, timeout: int = 45) -> dict[str, Any]:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
        ) as e:
            last = e
            time.sleep(1.0 * (i + 1))
    assert last is not None
    raise RuntimeError(f"Eurostat API failed for {url}: {last}") from last


def fetch_geo_series(
    dataset: str,
    params: dict[str, str | list[str]],
    *,
    geos: list[str],
    start: str | None = None,
    divisor: float = 1.0,
) -> dict[str, list[dict[str, float]]]:
    """Fetch one or more ``geo`` series from a Eurostat dataset in one request.

    All non-``geo`` / non-``time`` dimensions must be pinned to a single value in
    ``params`` so every ``(geo, time)`` maps to at most one observation.
    """
    q_pairs: list[tuple[str, str]] = []
    for k, v in params.items():
        if isinstance(v, list):
            for item in v:
                q_pairs.append((k, str(item)))
        else:
            q_pairs.append((k, str(v)))
    for g in geos:
        q_pairs.append(("geo", str(g)))
    url = f"{BASE}/{dataset}?{urllib.parse.urlencode(q_pairs)}"
    data = _get_json(url)

    ids: list[str] = list(data.get("id") or [])
    sizes: list[int] = [int(x) for x in (data.get("size") or [])]
    dims = data.get("dimension") or {}
    values = data.get("value") or {}
    if "time" not in ids or "geo" not in ids:
        raise RuntimeError(f"Eurostat {dataset}: missing geo/time dims ({ids})")

    geo_pos = ids.index("geo")
    time_pos = ids.index("time")
    # Compute row-major strides for JSON-stat flat index.
    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]

    geo_idx_map: dict[str, int] = (
        (dims.get("geo") or {}).get("category", {}).get("index") or {}
    )
    time_idx_map: dict[str, int] = (
        (dims.get("time") or {}).get("category", {}).get("index") or {}
    )

    # All other dimensions should have size 1 (index 0).
    out: dict[str, list[dict[str, float]]] = {}
    div = float(divisor or 1.0)
    for g, gi in geo_idx_map.items():
        pts: list[dict[str, float]] = []
        base_idx = gi * strides[geo_pos]
        for tcode, ti in time_idx_map.items():
            flat = base_idx + ti * strides[time_pos]
            val = values.get(str(flat)) if isinstance(values, dict) else (
                values[flat] if flat < len(values) else None
            )
            if val is None:
                continue
            iso = _normalize_time(tcode)
            if not iso:
                continue
            if start and iso < start[:10]:
                continue
            pts.append({"date": iso, "value": round(float(val) / div, 4)})
        pts.sort(key=lambda p: p["date"])
        out[g] = pts
    return out
