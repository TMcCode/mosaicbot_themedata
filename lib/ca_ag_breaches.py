"""California DOJ / Office of the Attorney General — monthly data breach filings.

California Civil Code s. 1798.29 / 1798.82 requires any business or state agency
that notifies >500 California residents of a data security breach to submit a
sample breach notice to the California Attorney General. Because of California's
population, this public corpus captures national public and private corporate
breaches and serves as a high-N monthly proxy for US corporate cyber-incident
and cyber-insurance claim volume.

Source: https://oag.ca.gov/privacy/databreach/list-export (public CSV, no key).
"""

from __future__ import annotations

import csv
import io
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

UA = "Mozilla/5.0 (compatible; mosaicbot_themedata/0.1; research read-only)"
CA_AG_CSV = "https://oag.ca.gov/privacy/databreach/list-export"

_MDY_RE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_ISO_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def _month_end(d: date) -> str:
    if d.month == 12:
        return date(d.year, 12, 31).isoformat()
    return (date(d.year, d.month + 1, 1) - timedelta(days=1)).isoformat()


def _parse_reported_date(raw: str) -> date | None:
    s = (raw or "").strip()
    if not s:
        return None
    m = _MDY_RE.match(s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            return None
    m2 = _ISO_RE.match(s)
    if m2:
        try:
            return date(int(m2.group(1)), int(m2.group(2)), int(m2.group(3)))
        except ValueError:
            return None
    return None


def _download_csv(*, retries: int = 4) -> str:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(
            CA_AG_CSV,
            headers={
                "User-Agent": UA,
                "Accept": "text/csv,text/plain,*/*",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8-sig", errors="replace")
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.5 * (i + 1))
    assert last is not None
    raise RuntimeError(f"CA AG breach CSV failed: {last}") from last


def monthly_breach_filings(
    *,
    start: str = "2018-01-01",
    end: str | None = None,
    drop_incomplete_month: bool = True,
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    """Return monthly {date: month-end, value: count} of CA AG breach filings.

    Drops the current incomplete calendar month by default so level bars and
    YoY % derived metrics never show an artificial month-to-date cliff.
    """
    today = datetime.now(timezone.utc).date()
    start_d = date.fromisoformat(str(start)[:10])
    end_d = date.fromisoformat(str(end)[:10]) if end else today
    if drop_incomplete_month:
        first_of_cur_month = date(today.year, today.month, 1)
        last_complete = first_of_cur_month - timedelta(days=1)
        if end_d > last_complete:
            end_d = last_complete
    if end_d < start_d:
        return [], {"rows_total": 0, "start": start_d.isoformat(), "end": end_d.isoformat()}

    text = _download_csv()
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise RuntimeError("CA AG breach CSV returned no header")

    # Find date & organization columns resiliently in case spacing changes.
    date_col = next(
        (c for c in reader.fieldnames if "reported" in c.lower() and "date" in c.lower()),
        "Reported Date",
    )
    org_col = next(
        (c for c in reader.fieldnames if "organization" in c.lower()),
        "Organization Name",
    )

    by_month: dict[str, set[tuple[str, str]]] = defaultdict(set)
    rows_total = 0
    rows_in_window = 0
    latest_reported: date | None = None

    for row in reader:
        rows_total += 1
        rd = _parse_reported_date(row.get(date_col) or "")
        if rd is None:
            continue
        if latest_reported is None or rd > latest_reported:
            latest_reported = rd
        if rd < start_d or rd > end_d:
            continue
        rows_in_window += 1
        org = (row.get(org_col) or "").strip().lower()
        me = _month_end(date(rd.year, rd.month, 1))
        by_month[me].add((org or f"row:{rows_total}", rd.isoformat()))

    if rows_total < 100:
        raise RuntimeError(f"CA AG breach CSV suspiciously small: {rows_total} rows")

    last_d = latest_reported if (latest_reported and latest_reported < end_d) else end_d
    pts: list[dict[str, float]] = []
    cur = date(start_d.year, start_d.month, 1)
    last = date(last_d.year, last_d.month, 1)
    while cur <= last:
        me = _month_end(cur)
        pts.append({"date": me, "value": float(len(by_month.get(me) or ()))})
        if cur.month == 12:
            cur = date(cur.year + 1, 1, 1)
        else:
            cur = date(cur.year, cur.month + 1, 1)

    kept_unique = sum(len(v) for v in by_month.values())
    meta = {
        "source": "ca_ag_breaches",
        "url": CA_AG_CSV,
        "rows_total": rows_total,
        "rows_in_window": rows_in_window,
        "unique_filings": kept_unique,
        "latest_reported_date": latest_reported.isoformat() if latest_reported else None,
        "months": len(pts),
        "start": start_d.isoformat(),
        "end": last_d.isoformat(),
    }
    return pts, meta
