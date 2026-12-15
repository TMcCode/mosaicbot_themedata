"""Databricks AI Index — enterprise Unity Gateway usage from public GitHub JSON.

Source of truth (weekly refresh in databricks/devhub):
  https://raw.githubusercontent.com/databricks/devhub/main/src/lib/ai-trends/data/industry.json

Stable series are provider aggregates + long-term mix + spend percentiles.
Per-model layers churn too fast for catalog keys.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime
from typing import Any

INDUSTRY_JSON_URL = (
    "https://raw.githubusercontent.com/databricks/devhub/main/"
    "src/lib/ai-trends/data/industry.json"
)
USER_AGENT = "mosaicbot-themedata/databricks-ai-index"

# Catalog ``dbx_metric`` → extractor in ``points_for_meta``.
PROVIDER_TOKEN = "provider_token_share"
PROVIDER_WALLET = "provider_wallet_share"
OPEN_WEIGHT = "open_weight_token_share"
PROPRIETARY = "proprietary_token_share"
MULTI_2PLUS = "multi_provider_2plus_pct"
MULTI_4PLUS = "multi_provider_4plus_pct"
SPEND_P50 = "user_spend_p50"
SPEND_P90 = "user_spend_p90"
SPEND_P99 = "user_spend_p99"


def fetch_industry(*, url: str = INDUSTRY_JSON_URL, timeout: int = 60) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or "share" not in data:
        raise RuntimeError("industry.json missing share block")
    return data


def parse_week_dates(weeks: list[str], as_of: str) -> list[str]:
    """Map labels like ``Jul 20`` onto ISO Mondays using ``as_of`` as the anchor year."""
    if not weeks:
        return []
    as_of_d = datetime.strptime(str(as_of)[:10], "%Y-%m-%d")
    year = as_of_d.year
    dates_rev: list[datetime] = []
    prev: datetime | None = None
    for label in reversed(weeks):
        label = str(label).strip()
        d = datetime.strptime(f"{label} {year}", "%b %d %Y")
        if prev is not None and d > prev:
            year -= 1
            d = datetime.strptime(f"{label} {year}", "%b %d %Y")
        dates_rev.append(d)
        prev = d
    return [d.strftime("%Y-%m-%d") for d in reversed(dates_rev)]


def _zip_values(
    weeks: list[str], values: list[float], *, as_of: str
) -> list[dict[str, float]]:
    dates = parse_week_dates(weeks, as_of)
    if len(dates) != len(values):
        raise RuntimeError(
            f"week/value length mismatch: weeks={len(dates)} values={len(values)}"
        )
    out: list[dict[str, float]] = []
    for d, v in zip(dates, values):
        out.append({"date": d, "value": float(v)})
    return out


def _provider_share_series(
    payload: dict[str, Any],
    *,
    provider: str,
    field: str,
) -> list[dict[str, float]]:
    share = payload.get("share") or {}
    as_of = str(share.get("as_of") or "")
    weeks = list(share.get("weeks") or [])
    if not as_of or not weeks:
        raise RuntimeError("share.as_of / share.weeks missing")

    totals = [0.0] * len(weeks)
    found = False
    for group in (share.get("groups") or {}).values():
        if not isinstance(group, dict):
            continue
        for row in group.get("series") or []:
            if str(row.get("provider") or "") != provider:
                continue
            found = True
            vals = list(row.get(field) or [])
            if len(vals) != len(weeks):
                raise RuntimeError(
                    f"{provider} {field}: len {len(vals)} != weeks {len(weeks)}"
                )
            for i, v in enumerate(vals):
                totals[i] += float(v)
    if not found:
        raise RuntimeError(f"provider {provider!r} not found in share.groups")
    return _zip_values(weeks, totals, as_of=as_of)


def _long_term_series(
    payload: dict[str, Any], *, block: str, label: str
) -> list[dict[str, float]]:
    lt = payload.get("long_term") or {}
    as_of = str(lt.get("as_of") or "")
    weeks = list(lt.get("weeks") or [])
    rows = lt.get(block) or []
    for row in rows:
        if str(row.get("label") or "") == label:
            return _zip_values(weeks, list(row.get("values") or []), as_of=as_of)
    raise RuntimeError(f"long_term.{block} missing label {label!r}")


def _multi_provider_2plus(payload: dict[str, Any]) -> list[dict[str, float]]:
    """Cumulative 2+ providers = 100 − single-provider share."""
    one = _long_term_series(payload, block="providers_used", label="1 provider")
    return [{"date": p["date"], "value": round(100.0 - float(p["value"]), 4)} for p in one]


def _multi_provider_4plus(payload: dict[str, Any]) -> list[dict[str, float]]:
    return _long_term_series(payload, block="providers_used", label="4+ providers")


def _spend_series(payload: dict[str, Any], *, field: str) -> list[dict[str, float]]:
    spend = payload.get("spend") or {}
    as_of = str(spend.get("as_of") or "")
    weeks = list(spend.get("weeks") or [])
    vals = list(spend.get(field) or [])
    if not vals:
        raise RuntimeError(f"spend.{field} missing")
    return _zip_values(weeks, vals, as_of=as_of)


def points_for_meta(meta: dict[str, Any], payload: dict[str, Any]) -> list[dict[str, float]]:
    metric = str(meta.get("dbx_metric") or "")
    if metric == PROVIDER_TOKEN:
        return _provider_share_series(
            payload, provider=str(meta["dbx_provider"]), field="token"
        )
    if metric == PROVIDER_WALLET:
        return _provider_share_series(
            payload, provider=str(meta["dbx_provider"]), field="wallet"
        )
    if metric == OPEN_WEIGHT:
        return _long_term_series(
            payload, block="open_weight_share", label="Open-weight"
        )
    if metric == PROPRIETARY:
        return _long_term_series(
            payload, block="open_weight_share", label="Proprietary"
        )
    if metric == MULTI_2PLUS:
        return _multi_provider_2plus(payload)
    if metric == MULTI_4PLUS:
        return _multi_provider_4plus(payload)
    if metric == SPEND_P50:
        return _spend_series(payload, field="p50")
    if metric == SPEND_P90:
        return _spend_series(payload, field="p90")
    if metric == SPEND_P99:
        return _spend_series(payload, field="p99")
    raise RuntimeError(f"unknown dbx_metric {metric!r}")


def citation(payload: dict[str, Any]) -> str:
    src = str(payload.get("source") or "Databricks AI Index")
    as_of = str((payload.get("share") or {}).get("as_of") or "")
    return f"{src[:80]} as_of={as_of}"
