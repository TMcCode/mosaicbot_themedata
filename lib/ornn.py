"""Ornn Compute Price Index (OCPI) — public daily GPU rental spot.

Free tier (no key): trailing ~3 months for H100 SXM / H200 / B200 / B300 / …
Optional ``ORNN_API_KEY`` unlocks full history when set.

Pack jobs should densify via local jsonl (same pattern as AISI / Polymarket)
so weekly runs keep appending after the free window rolls off.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from lib.env import load_env

API = "https://api.ornnai.com"
UA = "mosaicbot_themedata/0.1 (+ornn)"

# Catalog chip → Ornn path segment (URL-encoded by quote).
GPU_NAMES = {
    "h100": "H100 SXM",
    "h200": "H200",
    "b200": "B200",
    "b300": "B300",
    "a100": "A100 SXM4",
}


def _get_json(url: str) -> Any:
    load_env()
    headers = {"User-Agent": UA, "Accept": "application/json"}
    key = (os.environ.get("ORNN_API_KEY") or "").strip()
    if key:
        headers["Authorization"] = f"Bearer {key}"
    last: Exception | None = None
    for i in range(5):
        req = Request(url, headers=headers)
        try:
            with urlopen(req, timeout=45) as resp:
                raw = resp.read()
                status = getattr(resp, "status", None) or resp.getcode()
            if status != 200:
                raise RuntimeError(f"Ornn HTTP {status} for {url}")
            return json.loads(raw.decode("utf-8"))
        except HTTPError as e:
            last = e
            if e.code in (429, 503):
                time.sleep(1.5 * (i + 1))
                continue
            raise
        except Exception as e:
            last = e
            time.sleep(0.8 * (i + 1))
    assert last is not None
    raise last


def resolve_gpu_name(chip: str) -> str:
    c = (chip or "").strip().lower()
    if c in GPU_NAMES:
        return GPU_NAMES[c]
    # Allow catalog to pass Ornn's exact name.
    if chip and " " in chip:
        return chip.strip()
    raise RuntimeError(f"unknown Ornn chip {chip!r}; known={sorted(GPU_NAMES)}")


def fetch_index_history(
    chip: str,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Daily OCPI points (USD per GPU-hour) oldest→newest."""
    gpu = resolve_gpu_name(chip)
    qs: list[str] = []
    if start_date:
        qs.append(f"startDate={quote(start_date)}")
    if end_date:
        qs.append(f"endDate={quote(end_date)}")
    url = f"{API}/api/gpu/{quote(gpu)}/index-history"
    if qs:
        url = f"{url}?{'&'.join(qs)}"
    body = _get_json(url)
    rows = body.get("data") or []
    pts: list[dict[str, Any]] = []
    for row in rows:
        ts = row.get("timestamp")
        val = row.get("index_value")
        if ts is None or val is None:
            continue
        day = str(ts)[:10]
        pts.append({"date": day, "value": round(float(val), 4)})
    by_day = {p["date"]: p["value"] for p in pts}
    pts = [{"date": d, "value": by_day[d]} for d in sorted(by_day)]
    meta = {
        "gpu_name": body.get("gpu_type") or gpu,
        "access": body.get("access"),
        "source": "ornn",
        "url": f"https://data.ornn.com/markets/{gpu.lower().replace(' ', '-')}",
        "n": len(pts),
    }
    return pts, meta


def points_from_history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    by_day: dict[str, float] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        d = row.get("date")
        v = row.get("value")
        if d is None or v is None:
            continue
        by_day[str(d)[:10]] = float(v)
    return [{"date": d, "value": by_day[d]} for d in sorted(by_day)]


def fetch_daily_spot(
    chip: str,
    *,
    history_path: Path | None = None,
    start_date: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Merge Ornn API window with optional local jsonl densification."""
    api_pts, meta = fetch_index_history(chip, start_date=start_date)
    by_day: dict[str, float] = {}
    if history_path is not None:
        for p in points_from_history(history_path):
            by_day[p["date"]] = float(p["value"])
    for p in api_pts:
        by_day[p["date"]] = float(p["value"])

    # Pin today's live print when available (hourly index).
    try:
        gpu = resolve_gpu_name(chip)
        live = _get_json(f"{API}/api/gpu/{quote(gpu)}")
        data = live.get("data") or {}
        val = data.get("index_value")
        if val is not None:
            today = datetime.now(timezone.utc).date().isoformat()
            by_day[today] = float(val)
            meta["live_index"] = float(val)
            meta["live_updated"] = data.get("last_updated")
    except Exception as e:
        meta["live_skip"] = str(e)

    if history_path is not None and by_day:
        history_path.parent.mkdir(parents=True, exist_ok=True)
        fetched_at = datetime.now(timezone.utc).isoformat()
        lines = []
        for d in sorted(by_day):
            row: dict[str, Any] = {
                "date": d,
                "value": round(float(by_day[d]), 4),
            }
            if d == max(by_day):
                row["fetched_at"] = fetched_at
                row["source"] = "ornn"
                row["gpu_name"] = meta.get("gpu_name")
            lines.append(json.dumps(row, separators=(",", ":")))
        history_path.write_text(
            "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
        )

    pts = [{"date": d, "value": round(by_day[d], 4)} for d in sorted(by_day)]
    meta["n"] = len(pts)
    return pts, meta
