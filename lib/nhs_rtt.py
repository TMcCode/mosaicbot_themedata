"""NHS England consultant-led RTT incomplete pathways (England total).

The statistics HTML is bot-walled. The WordPress pages API exposes the
current overview timeseries workbook, and that file downloads directly.
Point date is the month start.
"""

from __future__ import annotations

import io
import json
import re
from datetime import datetime
from typing import Any

import urllib.request

from openpyxl import load_workbook

UA = "mosaicbot_themedata/0.1 (+lib.nhs_rtt; NHS England statistics)"
# The public statistics HTML is behind a bot challenge (HTTP 202, empty body).
# The WordPress JSON API and the spreadsheet files themselves are open.
PAGES = "https://www.england.nhs.uk/statistics/wp-json/wp/v2/pages"


def _get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _fy_slugs(today: datetime | None = None) -> list[str]:
    today = today or datetime.utcnow()
    start = today.year if today.month >= 4 else today.year - 1
    return [
        f"rtt-data-{start}-{str(start + 1)[-2:]}",
        f"rtt-data-{start - 1}-{str(start)[-2:]}",
    ]


def _latest_workbook_url() -> str:
    """Newest RTT overview timeseries, via the WordPress pages API."""
    for slug in _fy_slugs():
        raw = _get(f"{PAGES}?slug={slug}")
        pages = json.loads(raw.decode("utf-8"))
        if not pages:
            continue
        html = ((pages[0].get("content") or {}).get("rendered")) or ""
        links = re.findall(
            r'href="(https://[^"]*RTT-Overview-Timeseries[^"]+\.xlsx)"',
            html,
            flags=re.I,
        )
        if links:
            return links[0]
    raise RuntimeError("NHS RTT: no overview timeseries on the data pages")


def _as_date(value: Any) -> str | None:
    if isinstance(value, datetime):
        return f"{value.year:04d}-{value.month:02d}-01"
    if not isinstance(value, str):
        return None
    text = value.strip()
    for fmt in ("%b-%y", "%b-%Y", "%B %Y", "%Y-%m-%d", "%d/%m/%Y", "%m/%Y"):
        try:
            dt = datetime.strptime(text, fmt)
            return f"{dt.year:04d}-{dt.month:02d}-01"
        except ValueError:
            continue
    return None


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.replace(",", "").strip()
        if not text or text in {"-", "*", "n/a", "N/A"}:
            return None
        try:
            return float(text)
        except ValueError:
            return None
    return None


def _header_col(row: list[Any], needle: str) -> int | None:
    needle = needle.lower()
    for j, cell in enumerate(row):
        if needle in str(cell or "").lower():
            return j
    return None


def _parse_workbook(raw: bytes) -> list[dict[str, float]]:
    """England total incomplete pathways from the overview timeseries.

    The current workbook is one sheet, months down the page. The waiting-list
    total sits under "Total waiting (mil) with estimates for missing data".
    The header says mil; the cells are the pathway count (about 7.4 million).
    """
    wb = load_workbook(io.BytesIO(raw), data_only=True, read_only=True)
    best: list[dict[str, float]] = []
    for ws in wb.worksheets:
        rows = [list(row) for row in ws.iter_rows(values_only=True)]
        header_idx = None
        value_col = None
        month_col = None
        for i, row in enumerate(rows[:30]):
            value_col = _header_col(
                row, "total waiting (mil) with estimates for missing data"
            )
            if value_col is None:
                value_col = _header_col(row, "total waiting (mil)")
            if value_col is None:
                continue
            header_idx = i
            for earlier in rows[max(0, i - 3) : i + 1]:
                month_col = _header_col(earlier, "month")
                if month_col is not None:
                    break
            break
        if header_idx is None or value_col is None:
            continue
        if month_col is None:
            month_col = 2
        pts: list[dict[str, float]] = []
        for row in rows[header_idx + 1 :]:
            if month_col >= len(row) or value_col >= len(row):
                continue
            date = _as_date(row[month_col])
            count = _as_float(row[value_col])
            if not date or count is None or count <= 0:
                continue
            pts.append({"date": date, "value": count})
        if len(pts) > len(best):
            best = pts
    wb.close()
    by_date: dict[str, float] = {}
    for p in best:
        by_date[p["date"]] = p["value"]
    return [{"date": d, "value": by_date[d]} for d in sorted(by_date)]


def monthly_incomplete_pathways() -> tuple[list[dict[str, float]], dict[str, Any]]:
    url = _latest_workbook_url()
    raw = _get(url, timeout=120)
    pts = _parse_workbook(raw)
    if len(pts) < 12:
        raise RuntimeError(
            f"NHS RTT: parsed {len(pts)} months from {url}"
        )
    return pts, {"url": url, "months": len(pts)}
