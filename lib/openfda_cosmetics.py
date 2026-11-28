"""openFDA cosmetic adverse-event monthly counts.

Free public API (``/cosmetic/event.json``). Uses per-month ``search`` +
``meta.results.total`` — same pattern as FAERS — so we don't depend on
``count=`` pagination.

Proxy for safety/scrutiny demand that drives independent lab testing and
claims substantiation (Beauty Suppliers & Testers thesis).
"""

from __future__ import annotations

import calendar
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from typing import Any

UA = "mosaicbot_themedata/0.1 (+lib.openfda_cosmetics; openFDA research use)"
BASE = "https://api.fda.gov/cosmetic/event.json"


def _api_key() -> str | None:
    for env in ("OPENFDA_API_KEY", "FDA_API_KEY"):
        v = (os.environ.get(env) or "").strip()
        if v:
            return v
    return None


def _get(params: dict[str, str]) -> dict[str, Any]:
    key = _api_key()
    if key:
        params = {**params, "api_key": key}
    url = f"{BASE}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    last: Exception | None = None
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            body = e.read().decode("utf-8", errors="replace")
            if e.code == 404 or "NOT_FOUND" in body:
                return {"meta": {"results": {"total": 0}}, "results": []}
            if e.code in (403, 429):
                time.sleep(1.5 * (i + 1))
                continue
            raise RuntimeError(f"openFDA cosmetic HTTP {e.code}: {body[:200]}") from e
        except Exception as e:
            last = e
            time.sleep(0.8 * (i + 1))
    assert last is not None
    raise last


def _month_ends(start: date, end: date) -> list[tuple[date, date]]:
    out: list[tuple[date, date]] = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        first = date(y, m, 1)
        last = date(y, m, calendar.monthrange(y, m)[1])
        out.append((first, last))
        if m == 12:
            y, m = y + 1, 1
        else:
            m += 1
    return out


def monthly_ae_counts(
    *,
    start: str = "2018-01-01",
    end: str | None = None,
    sleep_s: float = 0.35,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Monthly cosmetic AE report counts by ``initial_received_date``.

    Point date = month-start ISO. Drops the current incomplete calendar month.
    """
    start_d = date.fromisoformat(str(start)[:10]).replace(day=1)
    today = date.today()
    end_d = date.fromisoformat(str(end)[:10]) if end else today
    # Cap at prior complete month
    if end_d.year == today.year and end_d.month == today.month:
        end_d = date(today.year, today.month, 1) - timedelta(days=1)

    pts: list[dict[str, Any]] = []
    months = _month_ends(start_d, end_d)
    for first, last in months:
        search = (
            f"initial_received_date:[{first.strftime('%Y%m%d')} "
            f"TO {last.strftime('%Y%m%d')}]"
        )
        data = _get({"search": search, "limit": "1"})
        total = int(((data.get("meta") or {}).get("results") or {}).get("total") or 0)
        pts.append({"date": first.isoformat(), "value": float(total)})
        if sleep_s:
            time.sleep(sleep_s)

    # openFDA cosmetic events often lag / stop printing — strip trailing
    # all-zero months so YoY / score tips aren't fake −100% prints.
    while pts and float(pts[-1].get("value") or 0) == 0.0:
        pts.pop()

    meta = {
        "source": "openfda_cosmetic_event",
        "url": BASE,
        "months": len(pts),
        "start": start_d.isoformat(),
        "end": (pts[-1]["date"] if pts else end_d.isoformat()),
        "trailing_zeros_trimmed": True,
    }
    return pts, meta
