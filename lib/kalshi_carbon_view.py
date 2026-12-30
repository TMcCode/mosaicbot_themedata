"""Client-ready KPI view: monthly history + open-month consensus."""

from __future__ import annotations

from datetime import date
from typing import Any

from lib import kalshi as kalshilib
from lib.kalshi_carbon_index import list_series_events, period_end_from_event_subtitle
from lib.kalshi_carbon_monthly import strike_match_to_index
from lib.kalshi_pack import resolve_match


def _month_label(period_end: str) -> str:
    try:
        y, m, _d = period_end.split("-")
        d = date(int(y), int(m), 1)
        return d.strftime("%b %Y")
    except (ValueError, TypeError):
        return period_end


def _fetch_open_context(
    series_ticker: str, kalshi_ticker: str | None
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if kalshi_ticker:
        try:
            body = kalshilib._get_json(f"/markets/{kalshi_ticker}", {})
            m = body.get("market") or body
            out["market_ticker"] = kalshi_ticker
            out["question"] = str(m.get("rules_primary") or m.get("title") or "")[:240]
            out["yes_subtitle"] = m.get("yes_sub_title")
            for k in ("last_price", "yes_bid", "yes_ask"):
                if m.get(k) not in (None, ""):
                    try:
                        out["yes_pct"] = float(m.get("last_price") or m.get(k))
                        break
                    except (TypeError, ValueError):
                        pass
        except Exception:
            pass
    for ev in list_series_events(series_ticker):
        et = str(ev.get("event_ticker") or "")
        sub = str(ev.get("sub_title") or "").strip()
        pe = period_end_from_event_subtitle(sub)
        if not pe:
            continue
        out.setdefault("reporting_month_label", sub or _month_label(pe))
        out.setdefault("reporting_period_end", pe)
        if et and kalshi_ticker and et in kalshi_ticker:
            break
    return out


def build_metric_kpi_view(
    atm_meta: dict[str, Any],
    *,
    atm_series: dict[str, Any] | None,
    monthly_series: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not monthly_series:
        return None
    pts = list((monthly_series.get("raw") or {}).get("points") or [])
    if not pts:
        return None

    monthly_rows: list[dict[str, Any]] = []
    for p in pts:
        if p.get("value") is None:
            continue
        idx = float(p["value"])
        monthly_rows.append(
            {
                "period_end": str(p["date"])[:10],
                "month_label": _month_label(str(p["date"])[:10]),
                "index": round(idx, 2),
                "yoy_pct": round(idx - 100.0, 2),
                "status": "consensus" if p.get("incomplete") else "settled",
            }
        )

    strike = strike_match_to_index(resolve_match(atm_meta))
    odds_pts = list((atm_series or {}).get("raw", {}).get("points") or [])
    yes_latest = None
    if odds_pts:
        try:
            yes_latest = round(float(odds_pts[-1]["value"]), 2)
        except (TypeError, ValueError):
            pass

    ctx = _fetch_open_context(
        str(atm_meta.get("kalshi_series") or ""),
        str(atm_meta.get("kalshi_ticker") or "") or None,
    )
    if ctx.get("yes_pct") is not None:
        yes_latest = round(float(ctx["yes_pct"]), 2)

    open_row = next((r for r in reversed(monthly_rows) if r["status"] == "consensus"), None)
    consensus_daily: list[dict[str, Any]] = []
    implied = strike
    if open_row and implied is not None:
        for p in odds_pts[-90:]:
            try:
                consensus_daily.append(
                    {
                        "date": str(p["date"])[:10],
                        "yes_pct": round(float(p["value"]), 2),
                        "implied_index": round(float(implied), 2),
                    }
                )
            except (TypeError, ValueError):
                continue

    upcoming: list[dict[str, Any]] = []
    settled_ends = {r["period_end"] for r in monthly_rows if r["status"] == "settled"}
    for ev in list_series_events(str(atm_meta.get("kalshi_series") or "")):
        sub = str(ev.get("sub_title") or "").strip()
        pe = period_end_from_event_subtitle(sub)
        if not pe or pe in settled_ends:
            continue
        upcoming.append(
            {
                "period_end": pe,
                "month_label": sub or _month_label(pe),
                "event_ticker": ev.get("event_ticker"),
            }
        )
    upcoming.sort(key=lambda r: r["period_end"])

    return {
        "metric_label": atm_meta.get("kalshi_carbon_metric"),
        "monthly": monthly_rows,
        "open_month": {
            "period_end": open_row["period_end"] if open_row else ctx.get("reporting_period_end"),
            "month_label": (
                open_row["month_label"]
                if open_row
                else ctx.get("reporting_month_label")
            ),
            "consensus_index": open_row["index"] if open_row else strike,
            "consensus_yoy_pct": open_row["yoy_pct"] if open_row else (
                round(float(strike) - 100.0, 2) if strike is not None else None
            ),
            "strike_index": strike,
            "yes_pct": yes_latest,
            "question": ctx.get("question"),
            "yes_subtitle": ctx.get("yes_subtitle"),
        }
        if open_row or strike is not None
        else None,
        "consensus_daily": consensus_daily,
        "upcoming_months": upcoming[:3],
    }