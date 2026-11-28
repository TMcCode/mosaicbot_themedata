"""Kaufman Hall National Hospital Flash Report — monthly operating margin.

Listing page URLs and PDF paths change often; this adapter is best-effort.
Returns an empty series (with a note) when discovery fails so the pack can
still publish without the hospital-margin demand proxy.
"""

from __future__ import annotations

import re
import time
import urllib.error
import urllib.request
from io import BytesIO
from typing import Any

from pypdf import PdfReader

UA = "mosaicbot_themedata/0.1 (+kaufman_hall)"
SEARCH = (
    "https://www.kaufmanhall.com/insights"
    "?keys=National+Hospital+Flash+Report"
)
BASE = "https://www.kaufmanhall.com"


def _get(url: str, *, retries: int = 3) -> bytes:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.0 * (i + 1))
    assert last is not None
    raise RuntimeError(f"Kaufman Hall GET failed: {last}") from last


_MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}


def _month_end(year: int, month: int) -> str:
    if month == 12:
        return f"{year:04d}-12-31"
    from datetime import date, timedelta

    return (date(year, month + 1, 1) - timedelta(days=1)).isoformat()


def monthly_operating_margin(
    *,
    start: str = "2024-01-01",
    max_reports: int = 18,
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """Best-effort scrape of median operating margin including allocations."""
    meta: dict[str, Any] = {"source": SEARCH, "note": ""}
    try:
        html = _get(SEARCH).decode("utf-8", errors="replace")
    except Exception as e:
        meta["note"] = f"search failed: {e}"
        return [], meta

    hrefs = re.findall(
        r'href="(/insights/reports/national-hospital-flash-report/[^"]+)"',
        html,
        re.I,
    )
    # Newest first; unique.
    seen: set[str] = set()
    paths: list[str] = []
    for h in hrefs:
        if h in seen:
            continue
        seen.add(h)
        paths.append(h)
    points: dict[str, float] = {}
    for path in paths[: max(4, int(max_reports))]:
        m = re.search(
            r"/(january|february|march|april|may|june|july|august|"
            r"september|october|november|december)-?(20\d{2})",
            path,
            re.I,
        )
        if not m:
            continue
        mon = _MONTHS[m.group(1).lower()]
        year = int(m.group(2))
        pe = _month_end(year, mon)
        if pe < start[:10]:
            continue
        time.sleep(0.25)
        try:
            page = _get(BASE + path).decode("utf-8", errors="replace")
        except Exception:
            continue
        pdfs = [
            h
            for h in re.findall(r'href="([^"]+\.pdf)"', page, re.I)
            if re.search(r"NHFR|Flash|Metrics", h, re.I)
        ]
        text = re.sub(r"<[^>]+>", " ", page)
        text = re.sub(r"\s+", " ", text)
        if pdfs:
            pu = pdfs[0]
            if pu.startswith("/"):
                pu = BASE + pu
            try:
                raw = _get(pu)
                text = "\n".join(
                    (p.extract_text() or "")
                    for p in PdfReader(BytesIO(raw)).pages
                )
            except Exception:
                pass
        # Prefer "Monthly Operating Margin Index" / including allocations.
        mm = re.search(
            r"(?:Monthly\s+Operating\s+Margin(?:\s+Index)?|"
            r"operating\s+margin(?:\s+including\s+allocations)?)"
            r"[^\n%]{0,80}?(\d+\.\d)\s*%",
            text,
            re.I,
        )
        if not mm:
            # Fall back: first x.x% near "including allocations".
            mm = re.search(
                r"including\s+allocations[^\n%]{0,40}?(\d+\.\d)\s*%",
                text,
                re.I,
            )
        if not mm:
            continue
        try:
            points[pe] = float(mm.group(1))
        except ValueError:
            continue
    pts = [{"date": d, "value": points[d]} for d in sorted(points)]
    meta["reports_listed"] = len(paths)
    meta["prints_used"] = len(pts)
    meta["latest"] = pts[-1] if pts else None
    if not pts:
        meta["note"] = "no margin prints parsed (page/PDF layout may have changed)"
    return pts, meta
