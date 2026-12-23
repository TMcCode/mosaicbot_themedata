"""USPTO Patents Dashboard — monthly UPR allowance / filing cadence.

Public CSV behind https://www.uspto.gov/dashboards/patents/ (no ODP key).
Fiscal-year-to-date columns are differenced into monthly prints (FY starts Oct).
"""

from __future__ import annotations

import csv
import io
import re
import urllib.request
from datetime import datetime, timezone
from typing import Any

UA = "mosaicbot_themedata/0.1 (research; uspto patents dashboard)"
MAIN_CSV = "https://www.uspto.gov/dashboard/data/patents/patents-main.csv"
_MONTH_RE = re.compile(r"^([A-Za-z]{3})-(\d{2})$")
_MONTHS = {
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}


def _get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
    return raw.decode("utf-8-sig", errors="replace")


def _parse_num(raw: str) -> float | None:
    s = str(raw or "").strip().replace(",", "").replace("%", "")
    if not s or s in {"-", "n/a", "N/A"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _col_to_date(col: str) -> str | None:
    m = _MONTH_RE.match(str(col).strip())
    if not m:
        return None
    mon = _MONTHS.get(m.group(1))
    if not mon:
        return None
    yy = int(m.group(2))
    year = 2000 + yy if yy < 70 else 1900 + yy
    return f"{year:04d}-{mon:02d}-01"


def _fytd_to_monthly(points: list[dict[str, float]]) -> list[dict[str, float]]:
    """Convert FYTD cumulative monthly prints into month increments (Oct FY start)."""
    pts = sorted(points, key=lambda p: p["date"])
    out: list[dict[str, float]] = []
    prev: float | None = None
    prev_fy: int | None = None
    for p in pts:
        d = str(p["date"])
        y, m = int(d[:4]), int(d[5:7])
        fy = y if m >= 10 else y - 1
        val = float(p["value"])
        if prev is None or prev_fy != fy:
            # Need an October baseline (or first month of a new FY) before differencing.
            if m != 10 and prev is None:
                prev = val
                prev_fy = fy
                continue
            monthly = val
        else:
            monthly = val - prev
        if monthly < 0:
            monthly = val
        out.append({"date": d, "value": float(monthly)})
        prev = val
        prev_fy = fy
    return out


def fetch_metric_monthly(
    metric: str,
    *,
    start: str = "2018-01-01",
    fytd: bool = True,
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """Return monthly points for a Patents Dashboard metric row."""
    text = _get_text(MAIN_CSV)
    reader = csv.DictReader(io.StringIO(text))
    row: dict[str, str] | None = None
    for r in reader:
        name = str(r.get("Metric") or "").strip()
        if name == metric or name.rstrip(" *") == metric.rstrip(" *"):
            row = r
            break
    if not row:
        raise RuntimeError(f"USPTO patents-main.csv missing metric {metric!r}")

    raw_pts: list[dict[str, float]] = []
    for col, raw in row.items():
        if col in ("Metric", ""):
            continue
        d = _col_to_date(col)
        if not d or d < start[:10]:
            continue
        num = _parse_num(str(raw))
        if num is None:
            continue
        raw_pts.append({"date": d, "value": num})
    raw_pts.sort(key=lambda p: p["date"])
    pts = _fytd_to_monthly(raw_pts) if fytd else raw_pts
    meta = {
        "source": "uspto_patents_dashboard",
        "metric": metric,
        "fytd_differenced": bool(fytd),
        "url": MAIN_CSV,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "raw_points": len(raw_pts),
        "points": len(pts),
    }
    return pts, meta


def _with_fy_pad(start: str) -> str:
    """Pad start back to prior October so FYTD differencing has a baseline."""
    y = int(str(start)[:4])
    return f"{y - 1:04d}-10-01"


def monthly_upr_allowances(
    *, start: str = "2018-01-01"
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """Monthly UPR allowances — closest free grant-cadence pulse on the dashboard."""
    pts, meta = fetch_metric_monthly(
        "Number of Allowances *", start=_with_fy_pad(start), fytd=True
    )
    start_d = str(start)[:10]
    pts = [p for p in pts if str(p["date"]) >= start_d]
    meta["points"] = len(pts)
    meta["requested_start"] = start_d
    return pts, meta


def monthly_serialized_filings(
    *, start: str = "2018-01-01"
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """Monthly serialized UPR filings (FYTD differenced)."""
    pts, meta = fetch_metric_monthly(
        "Serialized Filings", start=_with_fy_pad(start), fytd=True
    )
    start_d = str(start)[:10]
    pts = [p for p in pts if str(p["date"]) >= start_d]
    meta["points"] = len(pts)
    meta["requested_start"] = start_d
    return pts, meta
