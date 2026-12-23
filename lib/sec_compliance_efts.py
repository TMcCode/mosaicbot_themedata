"""SEC EDGAR EFTS — monthly compliance / specialized-disclosure filing counts.

Public full-text index (efts.sec.gov). Uses per-month hit totals (no full
pagination) — cadence intensity, FOIA-style transparency pulse for legal/reg/IP.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from calendar import monthrange
from datetime import date, datetime, timezone
from typing import Any

UA = "mosaicbot_themedata/0.1 (research; sec-edgar read-only)"
EFTS = "https://efts.sec.gov/LATEST/search-index"

# Mandate / specialized-disclosure language — avoid bare XBRL (hits everything).
DEFAULT_COMPLIANCE_Q = (
    'CSRD OR "beneficial ownership" OR "Corporate Transparency Act" OR '
    '"e-invoicing" OR einvoicing OR "conflict minerals" OR '
    '"climate-related disclosure" OR "climate disclosure rule"'
)
DEFAULT_FORMS = "8-K,10-K,10-Q,SD"


def _get(url: str, *, retries: int = 4) -> dict[str, Any]:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
        ) as e:
            last = e
            time.sleep(1.2 * (i + 1))
    assert last is not None
    raise RuntimeError(f"SEC EFTS failed: {last}") from last


def _month_total(
    *,
    q: str | None,
    forms: str,
    start_d: date,
    end_d: date,
) -> int:
    params: dict[str, str] = {
        "forms": forms,
        "dateRange": "custom",
        "startdt": start_d.isoformat(),
        "enddt": end_d.isoformat(),
        "from": "0",
    }
    if q is not None:
        params["q"] = q
    payload = _get(f"{EFTS}?{urllib.parse.urlencode(params)}")
    total_obj = (payload.get("hits") or {}).get("total") or {}
    if isinstance(total_obj, dict):
        return int(total_obj.get("value") or 0)
    return int(total_obj or 0)


def monthly_filing_counts(
    *,
    q: str | None = DEFAULT_COMPLIANCE_Q,
    forms: str = DEFAULT_FORMS,
    start: str = "2018-01-01",
    end: str | None = None,
    sleep_s: float = 0.25,
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """One EFTS total request per calendar month."""
    start_d = date.fromisoformat(str(start)[:10]).replace(day=1)
    end_d = (
        date.fromisoformat(str(end)[:10])
        if end
        else datetime.now(timezone.utc).date()
    )
    if end_d < start_d:
        return [], {"months": 0}

    pts: list[dict[str, float]] = []
    cur = start_d
    while cur <= end_d:
        last = date(cur.year, cur.month, monthrange(cur.year, cur.month)[1])
        if last > end_d:
            last = end_d
        n = _month_total(q=q, forms=forms, start_d=cur, end_d=last)
        pts.append({"date": cur.isoformat(), "value": float(n)})
        if cur.month == 12:
            cur = date(cur.year + 1, 1, 1)
        else:
            cur = date(cur.year, cur.month + 1, 1)
        time.sleep(sleep_s)

    meta = {
        "source": "sec_efts_compliance",
        "q": q,
        "forms": forms,
        "months": len(pts),
        "start": start_d.isoformat(),
        "end": end_d.isoformat(),
    }
    return pts, meta


def monthly_form_sd_counts(
    *,
    start: str = "2018-01-01",
    end: str | None = None,
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """Monthly Form SD (Specialized Disclosure) filings — conflict minerals etc."""
    pts, meta = monthly_filing_counts(
        q=None, forms="SD", start=start, end=end
    )
    meta["source"] = "sec_efts_form_sd"
    return pts, meta
