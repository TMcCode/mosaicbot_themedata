"""Public Artemis data-svc helpers (no API key).

``GET https://data-svc.artemisxyz.com/data/{METRICS}?symbols=...&startDate=&endDate=``
returns daily points without auth. For x402/MPP, each point is the same
trailing window Artemis shows on classic asset pages (≈ last 30 days), not
true single-day flow — label series accordingly.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

UA = "mosaicbot_themedata/0.1 (+artemis_public)"
BASE = "https://data-svc.artemisxyz.com/data"


def _get_json(url: str, *, timeout: int = 60) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metric_history(
    *,
    symbol: str,
    metric: str,
    start: str,
    end: str | None = None,
) -> list[dict[str, Any]]:
    """Return ``[{date, value}, ...]`` for one symbol/metric (nulls dropped)."""
    end = end or date.today().isoformat()
    metrics = str(metric).strip().upper()
    sym = str(symbol).strip().lower()
    qs = urllib.parse.urlencode(
        {
            "symbols": sym,
            "startDate": start[:10],
            "endDate": end[:10],
        }
    )
    url = f"{BASE}/{urllib.parse.quote(metrics, safe=',')}?{qs}"
    try:
        payload = _get_json(url)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Artemis public {sym}/{metrics} HTTP {e.code}") from e

    block = ((payload.get("data") or {}).get("symbols") or {}).get(sym) or {}
    raw = block.get(metrics)
    if raw is None:
        # metric key sometimes lower/mixed
        for k, v in block.items():
            if str(k).upper() == metrics:
                raw = v
                break
    if isinstance(raw, (int, float)):
        return [{"date": end[:10], "value": float(raw)}]
    if not isinstance(raw, list):
        return []

    pts: list[dict[str, Any]] = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        d = str(row.get("date") or "")[:10]
        val = row.get("val")
        if not d or val is None:
            continue
        try:
            pts.append({"date": d, "value": float(val)})
        except (TypeError, ValueError):
            continue
    pts.sort(key=lambda p: p["date"])
    return pts


def fetch_symbol_metrics(
    *,
    symbol: str,
    metrics: list[str],
    start: str,
    end: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Batch-fetch several metrics for one symbol (one HTTP call)."""
    end = end or date.today().isoformat()
    sym = str(symbol).strip().lower()
    mets = [str(m).strip().upper() for m in metrics if m]
    if not mets:
        return {}
    qs = urllib.parse.urlencode(
        {
            "symbols": sym,
            "startDate": start[:10],
            "endDate": end[:10],
        }
    )
    path = ",".join(mets)
    url = f"{BASE}/{urllib.parse.quote(path, safe=',')}?{qs}"
    try:
        payload = _get_json(url)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Artemis public {sym}/{path} HTTP {e.code}") from e

    block = ((payload.get("data") or {}).get("symbols") or {}).get(sym) or {}
    out: dict[str, list[dict[str, Any]]] = {}
    for m in mets:
        raw = block.get(m)
        if raw is None:
            for k, v in block.items():
                if str(k).upper() == m:
                    raw = v
                    break
        pts: list[dict[str, Any]] = []
        if isinstance(raw, list):
            for row in raw:
                if not isinstance(row, dict):
                    continue
                d = str(row.get("date") or "")[:10]
                val = row.get("val")
                if not d or val is None:
                    continue
                try:
                    pts.append({"date": d, "value": float(val)})
                except (TypeError, ValueError):
                    continue
            pts.sort(key=lambda p: p["date"])
        elif isinstance(raw, (int, float)):
            pts = [{"date": end[:10], "value": float(raw)}]
        out[m] = pts
    return out


def default_history_start(days: int = 400) -> str:
    return (date.today() - timedelta(days=max(30, int(days)))).isoformat()
