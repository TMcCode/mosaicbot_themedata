"""Microsoft Azure product-offering revenue (FY27 reporting).

MSFT retired ``Server products and cloud services`` in FY27. Azure is the
comparable cloud-infra leg for stacks vs GOOG Cloud / AWS.

History through FY26 uses Microsoft's Sep 2026 segment-restatement 8-K
(\"As Restated\" Azure). Later quarters: IR press-release scrape, with a
seeded FY27 Q1 fallback while FMP product segmentation catches up.
"""

from __future__ import annotations

import html
import re
import urllib.request
from typing import Any

USER_AGENT = "mosaicbot-themedata/msft-azure"

# Fiscal quarter-end → Azure revenue ($ millions), MS restated (FY27 defs).
# Source: Microsoft FY27 segment change materials / 8-K (As Restated Azure).
_RESTATED_AZURE_USD_M: dict[str, float] = {
    # FY2025
    "2024-09-30": 16021.0,
    "2024-12-31": 17337.0,
    "2025-03-31": 18540.0,
    "2025-06-30": 20712.0,
    # FY2026
    "2025-09-30": 22384.0,
    "2025-12-31": 24129.0,
    "2026-03-31": 26008.0,
    "2026-06-30": 29417.0,
}

# Seeded prints after restatement window (IR earnings release).
_SEEDED_AZURE_USD_M: dict[str, float] = {
    # FY2027 Q1 — https://www.microsoft.com/en-us/investor/earnings/fy-2027-q1/
    "2026-09-30": 33165.0,
}

_PRESS_URLS = (
    "https://www.microsoft.com/en-us/investor/earnings/fy-2027-q1/press-release-webcast",
    "https://www.microsoft.com/en-us/investor/earnings/fy-2027-q2/press-release-webcast",
    "https://www.microsoft.com/en-us/investor/earnings/fy-2027-q3/press-release-webcast",
    "https://www.microsoft.com/en-us/investor/earnings/fy-2027-q4/press-release-webcast",
    "https://www.microsoft.com/en-us/investor/earnings/fy-2028-q1/press-release-webcast",
)

# "Azure … $33,165 … $22,384" — IR HTML often inserts | / &nbsp; between cells.
_AZURE_ROW_RE = re.compile(
    r"Azure(?:\s|\||\&nbsp;)*\$?\s*([\d,]+)\s*(?:\s|\||\&nbsp;)*\$?\s*([\d,]+)",
    re.I,
)
_QUARTER_ENDED_RE = re.compile(
    r"quarter ended\s+(September|December|March|June)\s+30,\s+(\d{4})",
    re.I,
)

_MONTH = {
    "september": "09",
    "december": "12",
    "march": "03",
    "june": "06",
}


def _m_to_billions(v: float) -> float:
    return round(float(v) / 1000.0, 6)


def _fetch(url: str, *, timeout: int = 45) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if getattr(resp, "status", 200) >= 400:
                return None
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return None


def parse_press_release_azure(page_html: str) -> tuple[str, float] | None:
    """Return (period_end ISO, Azure $ millions) from an MS earnings release page."""
    if not page_html:
        return None
    # Normalize table pipes / whitespace for regex.
    text = html.unescape(page_html)
    text = re.sub(r"<[^>]+>", " | ", text)
    text = re.sub(r"\s+", " ", text)
    m_q = _QUARTER_ENDED_RE.search(text)
    m_az = _AZURE_ROW_RE.search(text)
    if not m_q or not m_az:
        return None
    mon = _MONTH.get(m_q.group(1).lower())
    year = int(m_q.group(2))
    if not mon:
        return None
    # Sep/Dec keep year; Mar/Jun are calendar year of the quarter end already
    # in Microsoft's "quarter ended MONTH 30, YEAR" phrasing.
    date = f"{year:04d}-{mon}-30"
    if mon == "12":
        date = f"{year:04d}-12-31"
    try:
        azure_m = float(m_az.group(1).replace(",", ""))
    except ValueError:
        return None
    if azure_m < 1_000 or azure_m > 200_000:
        return None
    return date, azure_m


def scrape_latest_azure_usd_m() -> dict[str, float]:
    """Best-effort scrape of recent IR press releases for Azure $M by date."""
    out: dict[str, float] = {}
    for url in _PRESS_URLS:
        html = _fetch(url)
        if not html:
            continue
        parsed = parse_press_release_azure(html)
        if not parsed:
            continue
        d, v = parsed
        out[d] = v
    return out


def points_usd_billions(
    *,
    start: str = "2018-01-01",
    scrape: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Azure revenue points in ``usd_billions`` (same unit as FMP segment packs)."""
    by_m = dict(_RESTATED_AZURE_USD_M)
    by_m.update(_SEEDED_AZURE_USD_M)
    scraped: dict[str, float] = {}
    if scrape:
        try:
            scraped = scrape_latest_azure_usd_m()
            by_m.update(scraped)
        except Exception:
            scraped = {}

    pts = [
        {"date": d, "value": _m_to_billions(v), "symbol": "MSFT"}
        for d, v in sorted(by_m.items())
        if d >= start[:10]
    ]
    meta = {
        "source": "msft_ir_azure",
        "unit": "usd_billions",
        "restated_n": len(_RESTATED_AZURE_USD_M),
        "seeded_n": len(_SEEDED_AZURE_USD_M),
        "scraped": scraped,
        "n": len(pts),
        "notes": (
            "FY27 Azure product offering; history restated per MS segment change. "
            "Not comparable 1:1 to legacy Server products and cloud services."
        ),
    }
    return pts, meta
