"""Settled Carbon Arc index levels from Kalshi (``expiration_value`` per period)."""

from __future__ import annotations

import calendar
import re
from datetime import date
from typing import Any

from lib import kalshi as kalshilib

_PERIOD_IN_TITLE = re.compile(
    r"for\s+([A-Za-z]+)\s+(\d{4})",
    re.I,
)

_METRICS_WITH_INDEX = frozenset(
    {
        "credit_card_spend",
        "foot_traffic",
        "point_of_sale",
        "app_downloads",
    }
)


def _event_segment(ticker: str, series_ticker: str) -> str | None:
    series = str(series_ticker or "").strip().upper()
    t = str(ticker or "").strip().upper()
    if series and t.startswith(series + "-"):
        rest = t[len(series) + 1 :]
        part = rest.split("-", 1)[0]
        return part or None
    parts = t.split("-")
    return parts[1] if len(parts) >= 3 else None


def _period_end_date(market: dict[str, Any]) -> str:
    title = str(market.get("title") or "")
    m = _PERIOD_IN_TITLE.search(title)
    if m:
        import calendar
        from datetime import date

        month_name, year = m.group(1), int(m.group(2))
        try:
            month = list(calendar.month_name).index(month_name.title())
            if month >= 1:
                last = calendar.monthrange(year, month)[1]
                return date(year, month, last).isoformat()
        except (ValueError, TypeError):
            pass
    raw = market.get("close_time") or market.get("expected_expiration_time")
    return str(raw or "")[:10]


def period_end_from_event_subtitle(subtitle: str) -> str | None:
    """``November 2026`` → ``2026-11-30`` (reporting month end)."""
    parts = str(subtitle or "").strip().split()
    if len(parts) != 2:
        return None
    try:
        month = list(calendar.month_name).index(parts[0].title())
        year = int(parts[1])
        if month < 1:
            return None
        last = calendar.monthrange(year, month)[1]
        return date(year, month, last).isoformat()
    except (ValueError, TypeError):
        return None


def list_series_events(series_ticker: str) -> list[dict[str, Any]]:
    series = str(series_ticker or "").strip().upper()
    out: list[dict[str, Any]] = []
    cursor: str | None = None
    while True:
        params: dict[str, Any] = {"series_ticker": series, "limit": 200}
        if cursor:
            params["cursor"] = cursor
        body = kalshilib._get_json("/events", params)
        out.extend(body.get("events") or [])
        cursor = body.get("cursor") or None
        if not cursor:
            break
    return out


def _index_by_event_ticker(series_ticker: str) -> dict[str, float]:
    """Map event_ticker → Carbon Arc index (expiration_value) from one markets sweep."""
    series = str(series_ticker or "").strip().upper()
    out: dict[str, float] = {}
    for m in kalshilib.list_all_series_markets(series, status=None, limit=500):
        raw = m.get("expiration_value")
        if raw in (None, ""):
            continue
        et = str(m.get("event_ticker") or "").strip()
        if not et:
            continue
        try:
            out[et] = round(float(raw), 4)
        except (TypeError, ValueError):
            continue
    return out


def fetch_settled_index_history(series_ticker: str) -> list[dict[str, Any]]:
    """One point per reporting month: Carbon Arc index at Kalshi settlement."""
    series = str(series_ticker or "").strip().upper()
    if not series:
        return []
    by_event = _index_by_event_ticker(series)
    by_date: dict[str, float] = {}
    for ev in list_series_events(series):
        et = str(ev.get("event_ticker") or "").strip()
        if et not in by_event:
            continue
        sub = str(ev.get("sub_title") or "").strip()
        day = period_end_from_event_subtitle(sub) if sub else None
        if not day and ev.get("title"):
            day = _period_end_date({"title": ev.get("title")})
        if len(str(day or "")) != 10:
            continue
        by_date[str(day)] = by_event[et]
    return [{"date": d, "value": by_date[d]} for d in sorted(by_date.keys())]


def atm_monthly_key(atm_key: str) -> str | None:
    if atm_key.endswith("_cc_atm"):
        return atm_key.replace("_cc_atm", "_cc_monthly")
    if atm_key.endswith("_ft_atm"):
        return atm_key.replace("_ft_atm", "_ft_monthly")
    if atm_key.endswith("_pos_atm"):
        return atm_key.replace("_pos_atm", "_pos_monthly")
    if atm_key.endswith("_app_atm"):
        return atm_key.replace("_app_atm", "_app_monthly")
    return None


def metric_supports_monthly_index(metric: str | None) -> bool:
    return str(metric or "") in _METRICS_WITH_INDEX