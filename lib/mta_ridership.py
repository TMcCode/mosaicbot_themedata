"""MTA daily ridership / traffic — NYC commute & CBD activity proxies.

Source: NY Open Data ``sayj-mze2`` (MTA Daily Ridership and Traffic Beginning 2020).
CSV columns: Date, Mode, Count.

Modes used:
- Subway — systemwide weekday ridership (includes SIR in Subway total)
- LIRR + MNR — rail commute into Manhattan
- CBD Entries / CRZ Entries — congestion-zone vehicle entries (when present)

Weekly points use week-ending Sunday. Incomplete current week is dropped.
"""

from __future__ import annotations

import csv
import io
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

CSV_URL = (
    "https://data.ny.gov/api/views/sayj-mze2/rows.csv?accessType=DOWNLOAD"
)
UA = "mosaicbot_themedata/0.1 (+downtown_lunch_coffee; MTA open data)"

_SUBWAY = "Subway"
_LIRR = "LIRR"
_MNR = "MNR"
_CBD = "CBD Entries"
_CRZ = "CRZ Entries"


def _parse_date(raw: str) -> date | None:
    s = str(raw or "").strip()
    if not s:
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s[:19] if "T" in s else s, fmt).date()
        except ValueError:
            continue
    return None


def _parse_count(raw: str) -> float | None:
    s = str(raw or "").strip().replace(",", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _week_ending_sunday(d: date) -> date:
    # Monday=0 … Sunday=6 → advance to Sunday
    return d + timedelta(days=(6 - d.weekday()))


def fetch_daily_rows(*, timeout: int = 120) -> list[dict[str, Any]]:
    req = urllib.request.Request(CSV_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        text = resp.read().decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    out: list[dict[str, Any]] = []
    for row in reader:
        d = _parse_date(row.get("Date") or row.get("date") or "")
        mode = str(row.get("Mode") or row.get("mode") or "").strip()
        count = _parse_count(row.get("Count") or row.get("count") or "")
        if d is None or not mode or count is None:
            continue
        out.append({"date": d, "mode": mode, "count": count})
    return out


def _weekday_daily(
    rows: list[dict[str, Any]], modes: set[str]
) -> dict[date, float]:
    by: dict[date, float] = defaultdict(float)
    for r in rows:
        if r["mode"] not in modes:
            continue
        if r["date"].weekday() >= 5:  # Sat/Sun
            continue
        by[r["date"]] += float(r["count"])
    return dict(by)


def _weekly_mean(
    daily: dict[date, float], *, drop_incomplete_week: bool = True
) -> list[dict[str, float]]:
    buckets: dict[date, list[float]] = defaultdict(list)
    for d, v in daily.items():
        buckets[_week_ending_sunday(d)].append(v)
    today = datetime.now(timezone.utc).date()
    this_week = _week_ending_sunday(today)
    pts: list[dict[str, float]] = []
    for week, vals in sorted(buckets.items()):
        if drop_incomplete_week and week >= this_week:
            continue
        if not vals:
            continue
        pts.append(
            {
                "date": week.isoformat(),
                "value": round(sum(vals) / len(vals), 2),
            }
        )
    return pts


def _twat_ratio_weekly(
    daily: dict[date, float], *, drop_incomplete_week: bool = True
) -> list[dict[str, float]]:
    """Tue–Thu mean / Mon+Fri mean within each week (hybrid compression)."""
    by_week: dict[date, dict[str, list[float]]] = defaultdict(
        lambda: {"mid": [], "edge": []}
    )
    for d, v in daily.items():
        week = _week_ending_sunday(d)
        wd = d.weekday()
        if wd in (1, 2, 3):  # Tue Wed Thu
            by_week[week]["mid"].append(v)
        elif wd in (0, 4):  # Mon Fri
            by_week[week]["edge"].append(v)
    today = datetime.now(timezone.utc).date()
    this_week = _week_ending_sunday(today)
    pts: list[dict[str, float]] = []
    for week, parts in sorted(by_week.items()):
        if drop_incomplete_week and week >= this_week:
            continue
        mid = parts["mid"]
        edge = parts["edge"]
        if len(mid) < 2 or len(edge) < 1:
            continue
        mid_m = sum(mid) / len(mid)
        edge_m = sum(edge) / len(edge)
        if edge_m <= 0:
            continue
        pts.append(
            {
                "date": week.isoformat(),
                "value": round(100.0 * mid_m / edge_m, 2),
            }
        )
    return pts


def build_series(
    rows: list[dict[str, Any]] | None = None,
) -> dict[str, list[dict[str, float]]]:
    """Return weekly series keyed by catalog source_id / logical name."""
    rows = rows if rows is not None else fetch_daily_rows()
    subway = _weekday_daily(rows, {_SUBWAY})
    rail = _weekday_daily(rows, {_LIRR, _MNR})
    cbd = _weekday_daily(rows, {_CBD, _CRZ})
    # Prefer CRZ when both exist on a day (already summed if both modes).
    return {
        "subway_weekday": _weekly_mean(subway),
        "rail_commute_weekday": _weekly_mean(rail),
        "cbd_vehicle_entries": _weekly_mean(cbd),
        "subway_twat_ratio": _twat_ratio_weekly(subway),
    }
