"""NHS England — inappropriate out-of-area mental-health placement bed days.

Discover the latest MHSDS OAP timeseries ZIP via the openprescribing NHS Digital
proxy (digital.nhs.uk HTML is often bot-walled), then parse England OAP02.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from datetime import datetime
from typing import Any
from urllib.request import Request, urlopen

UA = "mosaicbot_themedata/0.1 (+lib.nhs_oap; NHS England MHSDS)"
PROXY = "https://nhsd-proxy.openprescribing.net"
INDEX = (
    f"{PROXY}/data-and-information/publications/statistical/"
    "mental-health-services-monthly-statistics"
)
MEASURE_ID = "OAP02"  # Inappropriate OAP bed days in the period


def _get(url: str, *, timeout: int = 90) -> bytes:
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _latest_oap_zip_url() -> str:
    html = _get(INDEX, timeout=60).decode("utf-8", errors="replace")
    pubs = re.findall(
        r'href="(/data-and-information/publications/statistical/'
        r'mental-health-services-monthly-statistics/performance-[^"]+)"',
        html,
    )
    seen: list[str] = []
    for p in pubs:
        if p not in seen:
            seen.append(p)
    for path in seen[:12]:
        page = _get(PROXY + path, timeout=60).decode("utf-8", errors="replace")
        zips = re.findall(
            r'href="(https://files\.digital\.nhs\.uk/[^"]+\.zip)"', page, flags=re.I
        )
        for z in zips:
            zl = z.lower()
            if "oap" in zl and "time" in zl:
                return z
    raise RuntimeError("NHS OAP: no timeseries ZIP on recent MHSDS publications")


def _parse_end_date(raw: str) -> datetime | None:
    """REPORTING_PERIOD_END is month-end (28..31), so DD/MM/YYYY is unambiguous."""
    text = str(raw or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _is_same_month_start(raw: str, end_dt: datetime) -> bool:
    """True iff REPORTING_PERIOD_START is the 1st of end_dt's (year, month).

    NHS sometimes exports REPORTING_PERIOD_START in US MM/DD/YYYY (e.g.
    05/01/2025 -> 31/05/2025) alongside UK DD/MM/YYYY end dates. Testing
    both orders against the exact 1st of end_dt's month cleanly selects
    the 1-month row and rejects 3-month and 12-month rolling totals.
    """
    text = str(raw or "").strip()
    target = (end_dt.year, end_dt.month, 1)
    for fmt in ("%d/%m/%Y", "%m/%d/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            dt = datetime.strptime(text, fmt)
            if (dt.year, dt.month, dt.day) == target:
                return True
        except ValueError:
            continue
    return False


def _parse_zip(raw: bytes, *, start: str) -> list[dict[str, float]]:
    by_date: dict[str, tuple[str, float]] = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        for name in zf.namelist():
            if not name.lower().endswith(".csv"):
                continue
            text = zf.read(name).decode("utf-8-sig", errors="replace")
            reader = csv.DictReader(io.StringIO(text))
            for row in reader:
                if str(row.get("BREAKDOWN") or "").strip() != "England":
                    continue
                if str(row.get("MEASURE_ID") or "").strip() != MEASURE_ID:
                    continue
                end_dt = _parse_end_date(row.get("REPORTING_PERIOD_END") or "")
                if not end_dt:
                    continue
                if not _is_same_month_start(
                    row.get("REPORTING_PERIOD_START") or "", end_dt
                ):
                    continue
                d = f"{end_dt.year:04d}-{end_dt.month:02d}-01"
                if d < start[:10]:
                    continue
                # Prefer Final / Performance over Provisional when both exist.
                status = str(row.get("STATUS") or "").strip().lower()
                try:
                    val = float(str(row.get("MEASURE_VALUE") or "").replace(",", ""))
                except ValueError:
                    continue
                prev = by_date.get(d)
                if prev is None or status in ("final", "performance"):
                    by_date[d] = (status, val)
    pts = [{"date": d, "value": by_date[d][1]} for d in sorted(by_date)]
    return pts


def monthly_oap_bed_days(
    *, start: str = "2023-04-01"
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """England monthly inappropriate OAP bed days (OAP02)."""
    zip_url = _latest_oap_zip_url()
    raw = _get(zip_url, timeout=120)
    pts = _parse_zip(raw, start=start)
    meta = {
        "source": "nhs_england_mhsds_oap",
        "measure_id": MEASURE_ID,
        "url": zip_url,
        "points": len(pts),
    }
    return pts, meta
