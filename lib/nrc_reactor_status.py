"""U.S. NRC Power Reactor Status Report — nuclear refueling & outage fleet share.

Public daily pipe-delimited files published by the U.S. Nuclear Regulatory Commission:
- Rolling 365 days:
  https://www.nrc.gov/reading-rm/doc-collections/event-status/reactor-status/PowerReactorStatusForLast365Days.txt
- Annual archives (2018+):
  https://www.nrc.gov/reading-rm/doc-collections/event-status/reactor-status/{yr}/{yr}PowerStatus.txt
  (some years use lowercase ``{yr}powerstatus.txt``)

Each row is ``ReportDt|Unit|Power`` (0..100). A reactor at ``Power == 0`` is offline
(refueling or forced outage — primary ASME Section XI in-service NDT & calibration
inspection window).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

UA = "MosaicBotResearch/1.0 (contact@mosaicbot.ai)"
_BASE = "https://www.nrc.gov/reading-rm/doc-collections/event-status/reactor-status"
_LAST_365 = f"{_BASE}/PowerReactorStatusForLast365Days.txt"


def _fetch_text(url: str, *, retries: int = 4, timeout: int = 30) -> str:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": UA,
                "Accept": "text/plain,*/*",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            last = e
            if isinstance(e, urllib.error.HTTPError) and e.code == 404:
                raise
            time.sleep(1.2 * (i + 1))
    assert last is not None
    raise last


def _parse_pipe_text(text: str) -> dict[str, dict[str, float]]:
    """Return ``{YYYY-MM-DD: {unit_name: power_pct}}``."""
    by_day: dict[str, dict[str, float]] = defaultdict(dict)
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("ReportDt"):
            continue
        parts = line.split("|")
        if len(parts) < 3:
            continue
        raw_dt, unit, raw_pwr = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if not raw_dt or not unit:
            continue
        dt_token = raw_dt.split()[0]
        try:
            if "/" in dt_token:
                d = datetime.strptime(dt_token, "%m/%d/%Y").date().isoformat()
            else:
                d = dt_token[:10]
            pwr = float(raw_pwr)
        except ValueError:
            continue
        by_day[d][unit] = pwr
    return by_day


def _aggregate_monthly_from_days(
    by_day: dict[str, dict[str, float]],
) -> dict[str, dict[str, float]]:
    """Aggregate daily unit readings into monthly fleet outage share (%) & count."""
    month_pcts: dict[str, list[float]] = defaultdict(list)
    month_offline: dict[str, list[float]] = defaultdict(list)
    for d, units in by_day.items():
        if len(units) < 50:
            continue
        offline = sum(1 for v in units.values() if v <= 0.0)
        pct = 100.0 * offline / len(units)
        m = d[:7] + "-01"
        month_pcts[m].append(pct)
        month_offline[m].append(float(offline))
    out: dict[str, dict[str, float]] = {}
    for m in sorted(month_pcts):
        n = len(month_pcts[m])
        out[m] = {
            "outage_pct": round(sum(month_pcts[m]) / n, 2),
            "offline_units": round(sum(month_offline[m]) / n, 2),
            "days": float(n),
        }
    return out


def fetch_monthly_outages(
    *,
    start_year: int = 2018,
    cache_path: Path | None = None,
    r2_key: str | None = None,
    r2_mod: Any = None,
    drop_incomplete_month: bool = True,
) -> tuple[list[dict[str, float]], list[dict[str, float]], dict[str, Any]]:
    """Fetch monthly U.S. nuclear fleet outage share (%) and offline reactor count.

    Caches completed historical months in ``cache_path`` (and optional R2 key) so
    subsequent weekly runs only fetch ``PowerReactorStatusForLast365Days.txt``.
    """
    today = date.today()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"

    monthly_cache: dict[str, dict[str, float]] = {}
    if cache_path and cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("months"), dict):
                monthly_cache.update(raw["months"])
        except Exception:
            pass
    if not monthly_cache and r2_mod and r2_key:
        try:
            remote = r2_mod.get_json(r2_key)
            if isinstance(remote, dict) and isinstance(remote.get("months"), dict):
                monthly_cache.update(remote["months"])
        except Exception:
            pass

    fetched_years: list[int] = []
    skipped_years: list[int] = []

    # Backfill missing completed historical years up to last calendar year.
    for yr in range(max(2016, int(start_year)), today.year):
        yr_months = [
            f"{yr:04d}-{m:02d}-01"
            for m in range(1, 13)
            if f"{yr:04d}-{m:02d}-01" < cur_month
        ]
        if all(
            m in monthly_cache and float(monthly_cache[m].get("days") or 0) >= 25
            for m in yr_months
        ):
            continue
        text = None
        for fname in (f"{yr}PowerStatus.txt", f"{yr}powerstatus.txt"):
            url = f"{_BASE}/{yr}/{fname}"
            try:
                cand = _fetch_text(url, retries=3, timeout=30)
                if "ReportDt" in cand[:200]:
                    text = cand
                    break
            except Exception:
                time.sleep(0.5)
        if text:
            by_day = _parse_pipe_text(text)
            agg = _aggregate_monthly_from_days(by_day)
            monthly_cache.update(agg)
            fetched_years.append(yr)
        else:
            skipped_years.append(yr)
        time.sleep(0.6)

    # Always pull rolling last-365-days file for latest year & current months.
    live_text = _fetch_text(_LAST_365, retries=4, timeout=30)
    live_agg = _aggregate_monthly_from_days(_parse_pipe_text(live_text))
    for m, row in live_agg.items():
        # Only overwrite a cached month if live file has at least as many days
        prev_days = float((monthly_cache.get(m) or {}).get("days") or 0)
        if float(row.get("days") or 0) >= prev_days:
            monthly_cache[m] = row

    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"months": dict(sorted(monthly_cache.items()))}
        cache_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        if r2_mod and r2_key:
            try:
                r2_mod.put_json(r2_key, payload)
            except Exception:
                pass

    start_iso = f"{start_year:04d}-01-01"
    pct_pts: list[dict[str, float]] = []
    cnt_pts: list[dict[str, float]] = []
    for m in sorted(monthly_cache):
        if m < start_iso:
            continue
        if drop_incomplete_month and m >= cur_month:
            continue
        row = monthly_cache[m]
        pct_pts.append({"date": m, "value": float(row["outage_pct"])})
        cnt_pts.append({"date": m, "value": float(row["offline_units"])})

    meta = {
        "months": len(pct_pts),
        "fetched_years": fetched_years,
        "skipped_years": skipped_years,
        "latest": pct_pts[-1] if pct_pts else None,
    }
    return pct_pts, cnt_pts, meta
