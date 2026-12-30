"""Monthly Carbon Arc KPI index: settled history + open-period estimate."""

from __future__ import annotations

import re
from typing import Any

from lib import kalshi as kalshilib
from lib.kalshi_carbon_index import (
    atm_monthly_key,
    fetch_settled_index_history,
    metric_supports_monthly_index,
)
from lib.kalshi_carbon_prisms import PrismsIndex, merge_monthly_with_prisms
from lib.kalshi_pack import infer_roll_match, pick_atm_ladder_market

_T_STRIKE_VAL = re.compile(r"^T(\d+)(?:P(\d+))?$", re.I)

_MONTHLY_LABELS = {
    "credit_card_spend": "card spend",
    "foot_traffic": "foot traffic",
    "point_of_sale": "point of sale",
    "app_downloads": "app downloads",
}


def strike_match_to_index(match: str | None) -> float | None:
    """``T100`` → 100.0; ``T100P5`` → 100.5."""
    m = _T_STRIKE_VAL.match(str(match or "").strip().upper())
    if not m:
        return None
    base = float(m.group(1))
    if m.group(2) is not None:
        dec = m.group(2)
        place = len(dec)
        base += int(dec) / (10**place)
    return base


def _open_period_month_end(market: dict[str, Any]) -> str | None:
    from lib.kalshi_carbon_index import _period_end_date, period_end_from_event_subtitle

    title = str(market.get("title") or "")
    day = _period_end_date(market)
    if len(day) == 10:
        return day
    et = str(market.get("event_ticker") or "")
    if et:
        try:
            ev = kalshilib._get_json(f"/events/{et}", {})
            sub = str((ev.get("event") or ev).get("sub_title") or "")
            return period_end_from_event_subtitle(sub)
        except Exception:
            pass
    return None


def build_carbon_monthly_points(
    series_ticker: str,
    *,
    atm_match: str | None,
    company_name: str | None = None,
    metric: str | None = None,
    prisms: PrismsIndex | None = None,
) -> list[dict[str, Any]]:
    """Settled months (realized) + current open month (ATM strike as index estimate).

    When ``prisms`` is set, merges Carbon Arc ``hist_yoy`` (complete months) under
    Kalshi ``expiration_value`` settlements and the open-month ATM estimate.
    """
    series = str(series_ticker or "").strip().upper()
    settled = fetch_settled_index_history(series)
    points: list[dict[str, Any]] = [
        {
            "date": p["date"],
            "value": p["value"],
            "incomplete": False,
            "source": "kalshi_settlement",
        }
        for p in settled
    ]
    mkts = kalshilib.list_all_series_markets(series, status="open", limit=200)
    live = [m for m in mkts if not kalshilib.market_close_passed(m)]
    atm = pick_atm_ladder_market(live, series_ticker=series, family="T") if live else None
    if atm is None and live and atm_match:
        matched = [m for m in live if kalshilib.market_matches_roll(m, atm_match)]
        atm = matched[0] if matched else None
    if atm is not None:
        frag = infer_roll_match(series, str(atm.get("ticker") or "")) or atm_match
        est = strike_match_to_index(frag)
        period_end = _open_period_month_end(atm) if est is not None else None
        if est is not None and not period_end:
            ct = atm.get("close_time") or atm.get("expected_expiration_time")
            period_end = str(ct or "")[:10]
        if est is not None and len(str(period_end or "")) == 10:
            points = [p for p in points if str(p["date"])[:10] != period_end]
            points.append(
                {
                    "date": period_end,
                    "value": round(est, 4),
                    "incomplete": True,
                    "source": "kalshi_consensus",
                }
            )
    points.sort(key=lambda p: str(p["date"]))
    if prisms and company_name and metric:
        carbon = prisms.hist_yoy_points(company_name, metric)
        if carbon:
            points = merge_monthly_with_prisms(points, carbon)
    return points


def monthly_catalog_meta(atm_meta: dict[str, Any]) -> dict[str, Any]:
    atm_key = str(atm_meta.get("key") or "")
    key = atm_monthly_key(atm_key)
    if not key:
        raise ValueError(f"no monthly companion for {atm_key!r}")
    company = atm_meta.get("kalshi_company_name") or "Company"
    metric = str(atm_meta.get("kalshi_carbon_metric") or "")
    family = _MONTHLY_LABELS.get(metric, "KPI")
    return {
        "key": key,
        "source": "kalshi",
        "kalshi_series": atm_meta.get("kalshi_series"),
        "display_name": f"Kalshi: {company} — {family} index by month",
        "short_name": str(company),
        "kalshi_company_name": company,
        "label": f"Kalshi monthly index {atm_meta.get('kalshi_series')}",
        "official_name": f"Kalshi — {company} Carbon Arc monthly {family} index",
        "frequency": "monthly",
        "unit": "index",
        "derived": ["yoy_index_pct"],
        "chart_type": "line",
        "usefulness": int(atm_meta.get("usefulness") or 2) + 1,
        "dataset_id": key,
        "access": "api",
        "cadence": "weekly",
        "as_of_semantics": "period_end",
        "scope_default": atm_meta.get("scope_default") or "ticker",
        "notes": (
            "Carbon Arc growth index by month (100 ≈ flat YoY): historical "
            "months from public Prisms, Kalshi settlement when available, "
            "open month from ATM strike consensus (incomplete)."
        ),
        "kalshi_carbon_metric": f"{metric}_monthly"
        if metric and not metric.endswith("_monthly")
        else metric,
        "kalshi_company_name": company,
        "kalshi_parent_series_key": atm_key,
    }


# Backward-compatible alias
build_cc_monthly_points = build_carbon_monthly_points