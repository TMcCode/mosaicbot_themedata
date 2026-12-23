"""U.S. Census Bureau C30 Construction Spending — Private Data Center & Office SAAR.

Downloads ``privsatime.xlsx`` (Private Seasonally Adjusted Annual Rate, USD
millions) and extracts the official ``Data center`` and ``Office`` columns
(history from Jan 2014).
"""

from __future__ import annotations

import io
import re
import urllib.request
from typing import Any

UA = "mosaicbot_themedata/0.1 (+lib.census_c30_dc; Census C30 VIP)"
PRIV_SA_URL = "https://www.census.gov/construction/c30/xlsx/privsatime.xlsx"

_MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def _parse_c30_month(raw: Any) -> str | None:
    """Parse ``Oct-26p``, ``Sep-26r``, ``Jan-14`` → ``YYYY-MM-01``."""
    s = str(raw or "").strip()
    m = re.match(r"^([A-Za-z]{3})-(\d{2})[a-zA-Z]*$", s)
    if not m:
        return None
    mon = _MONTHS.get(m.group(1).lower())
    if not mon:
        return None
    yy = int(m.group(2))
    year = 2000 + yy if yy < 80 else 1900 + yy
    return f"{year:04d}-{mon:02d}-01"


def fetch_private_dc_and_office(
    *, start: str = "2016-01-01", timeout: float = 60.0
) -> tuple[dict[str, list[dict[str, float]]], dict[str, Any]]:
    """Return ``{'private_dc': [...], 'private_office': [...]}`` in USD millions SAAR."""
    import openpyxl

    req = urllib.request.Request(PRIV_SA_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()

    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    ws = wb["Private SA"] if "Private SA" in wb.sheetnames else wb.active

    hdr_row_idx = None
    col_date = 0
    col_dc = None
    col_office = None
    for idx, row in enumerate(ws.iter_rows(min_row=1, max_row=10, values_only=True), start=1):
        norm = [str(c or "").strip().lower() for c in row]
        if "data center" in norm and "office" in norm:
            hdr_row_idx = idx
            col_dc = norm.index("data center")
            col_office = norm.index("office")
            if "date" in norm:
                col_date = norm.index("date")
            break

    if hdr_row_idx is None or col_dc is None or col_office is None:
        raise RuntimeError("Census C30 privsatime.xlsx missing Data center / Office columns")

    dc_by: dict[str, float] = {}
    off_by: dict[str, float] = {}
    for row in ws.iter_rows(min_row=hdr_row_idx + 1, values_only=True):
        if not row or len(row) <= max(col_date, col_dc, col_office):
            continue
        d = _parse_c30_month(row[col_date])
        if not d or d < start[:10]:
            continue
        v_dc = row[col_dc]
        v_off = row[col_office]
        if isinstance(v_dc, (int, float)):
            dc_by[d] = float(v_dc)
        if isinstance(v_off, (int, float)):
            off_by[d] = float(v_off)

    wb.close()
    dc_pts = [{"date": d, "value": dc_by[d]} for d in sorted(dc_by)]
    off_pts = [{"date": d, "value": off_by[d]} for d in sorted(off_by)]
    meta = {
        "source": PRIV_SA_URL,
        "unit": "usd_millions_saar",
        "dc_points": len(dc_pts),
        "office_points": len(off_pts),
    }
    return {"private_dc": dc_pts, "private_office": off_pts}, meta
