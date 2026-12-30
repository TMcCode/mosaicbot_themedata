"""Discover Kalshi × Carbon Arc company KPI series and build catalog rows."""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Literal

from lib.kalshi_company_equity import resolve_company_tickers

MetricKind = Literal[
    "credit_card_spend",
    "credit_card_spend_daily",
    "foot_traffic",
    "point_of_sale",
    "app_downloads",
    "sector_array",
]

_CC_SUFFIX = re.compile(r"CC(D)?$", re.I)
_ARRAY_SUFFIX = re.compile(r"ARRAY$", re.I)

_METRIC_PHRASES: list[tuple[MetricKind, re.Pattern[str]]] = [
    ("credit_card_spend_daily", re.compile(r"daily credit card spend", re.I)),
    ("credit_card_spend", re.compile(r"credit card spend", re.I)),
    ("foot_traffic", re.compile(r"foot traffic", re.I)),
    ("point_of_sale", re.compile(r"point of sale", re.I)),
    ("app_downloads", re.compile(r"app download", re.I)),
]

_WHY: dict[MetricKind, str] = {
    "credit_card_spend": (
        "Implied odds on year-over-year credit card spend versus the same month a year ago."
    ),
    "credit_card_spend_daily": (
        "Implied odds on daily credit card spend growth versus the prior year (higher-frequency panel)."
    ),
    "foot_traffic": (
        "Implied odds on year-over-year store visits versus the same month a year ago."
    ),
    "point_of_sale": (
        "Implied odds on year-over-year retail scanner sales versus the same month a year ago."
    ),
    "app_downloads": (
        "Implied odds on year-over-year mobile app download growth versus the same month a year ago."
    ),
    "sector_array": (
        "Implied odds on the equal-weight sector composite for this metric family."
    ),
}

_LABEL: dict[MetricKind, str] = {
    "credit_card_spend": "Credit card spend",
    "credit_card_spend_daily": "Credit card spend (daily)",
    "foot_traffic": "Foot traffic",
    "point_of_sale": "Point of sale",
    "app_downloads": "App downloads",
    "sector_array": "Sector composite",
}


def slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", name)
    s = s.encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.strip().lower())
    return re.sub(r"-+", "-", s).strip("-") or "unknown"


def classify_series(ticker: str, title: str) -> MetricKind | None:
    t = str(ticker or "").strip().upper()
    blob = f"{t} {title}"
    if _ARRAY_SUFFIX.search(t) and "array" in title.lower():
        if any(
            p in title.lower()
            for p in (
                "credit card",
                "foot traffic",
                "point of sale",
                "app download",
                "ad spend",
            )
        ):
            return "sector_array"
        return None
    for kind, pat in _METRIC_PHRASES:
        if pat.search(blob):
            if kind.startswith("credit_card"):
                if not _CC_SUFFIX.search(t) and "credit card" not in title.lower():
                    continue
                if kind == "credit_card_spend_daily" and not t.endswith("CCD"):
                    continue
                if kind == "credit_card_spend" and t.endswith("CCD"):
                    continue
            if kind == "foot_traffic" and not (
                t.endswith("FT") or "foot traffic" in title.lower()
            ):
                continue
            if kind == "point_of_sale" and not (
                t.endswith("POS") or "point of sale" in title.lower()
            ):
                continue
            return kind
    return None


def _is_cc_noise(ticker: str, title: str) -> bool:
    t = ticker.upper()
    noise = {
        "FCC",
        "KXAUWPCC",
        "KXANIMEMPAACC",
        "KXCANCARBON",
        "KXCARBONTAX",
        "CARBONTAX",
    }
    if t in noise or "carbon tax" in title.lower():
        return True
    if "westpac" in title.lower():
        return True
    return False


def company_name_from_title(title: str, metric: MetricKind) -> str:
    t = title.strip()
    cuts = [
        r"\s+daily credit card spend.*$",
        r"\s+credit card spend.*$",
        r"\s+foot traffic.*$",
        r"\s+point of sale.*$",
        r"\s+app download.*$",
        r"\s+level in .*$",
        r"\s+array.*$",
    ]
    for pat in cuts:
        t = re.sub(pat, "", t, flags=re.I).strip()
    t = re.sub(r"\s+in\s+\w+\s+\d{4}.*$", "", t, flags=re.I).strip()
    if metric == "sector_array":
        t = re.sub(r"\s+carbon arc\s+", " ", t, flags=re.I).strip()
    return t or title.strip()


def guess_equity_ticker(series_ticker: str) -> str | None:
    t = series_ticker.upper()
    if not t.startswith("KX"):
        return None
    rest = t[2:]
    for suffix in ("CCD", "CC", "FT", "POS", "APP"):
        if rest.endswith(suffix):
            sym = rest[: -len(suffix)]
            if 2 <= len(sym) <= 5 and sym.isalpha():
                return sym
    return None


def series_key_for(series_ticker: str, metric: MetricKind) -> str:
    t = series_ticker.upper()
    tail = t[2:].lower() if t.startswith("KX") else t.lower()
    suffix = {
        "credit_card_spend": "cc_atm",
        "credit_card_spend_daily": "ccd_atm",
        "foot_traffic": "ft_atm",
        "point_of_sale": "pos_atm",
        "app_downloads": "app_atm",
        "sector_array": "array_atm",
    }[metric]
    return f"kalshi_{tail}_{suffix}"


def catalog_entry(
    series_ticker: str,
    title: str,
    metric: MetricKind,
    *,
    usefulness: int = 2,
) -> dict[str, Any]:
    company = company_name_from_title(title, metric)
    key = series_key_for(series_ticker, metric)
    display = f"Kalshi: {company} — {_LABEL[metric]} (ATM)"
    return {
        "key": key,
        "source": "kalshi",
        "kalshi_series": series_ticker.upper(),
        "kalshi_auto_roll": True,
        "kalshi_stitch_periods": True,
        "kalshi_chain_settled": True,
        "kalshi_ladder": True,
        "kalshi_ladder_family": "T",
        "kalshi_atm_band": [0.15, 0.85],
        "kalshi_atm_patience": 2,
        "display_name": display,
        "short_name": f"{_LABEL[metric]} odds",
        "label": f"Kalshi {series_ticker} {title}",
        "official_name": f"Kalshi — {company} {_LABEL[metric]}",
        "frequency": "daily",
        "unit": "probability_pct",
        "derived": [],
        "chart_type": "line",
        "usefulness": usefulness,
        "dataset_id": key,
        "access": "api",
        "cadence": "weekly",
        "as_of_semantics": "vendor_as_of",
        "scope_default": "ticker",
        "notes": _WHY[metric],
        "kalshi_carbon_metric": metric,
        "kalshi_company_name": company,
    }


def discover_from_api_series(
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (catalog_series, company_index_companies)."""
    entries: list[dict[str, Any]] = []
    by_company: dict[str, dict[str, Any]] = {}
    arrays: list[dict[str, Any]] = []

    for s in rows:
        ticker = str(s.get("ticker") or "")
        title = str(s.get("title") or "")
        if not ticker.startswith("KX"):
            continue
        if _is_cc_noise(ticker, title):
            continue
        metric = classify_series(ticker, title)
        if not metric:
            continue
        meta = catalog_entry(ticker, title, metric)
        entries.append(meta)
        if metric == "sector_array":
            arrays.append(
                {
                    "id": slugify(meta["kalshi_company_name"]),
                    "name": meta["kalshi_company_name"],
                    "series_key": meta["key"],
                    "kalshi_series": ticker.upper(),
                    "metric": metric,
                    "metric_label": _LABEL[metric],
                }
            )
            continue
        cid = slugify(meta["kalshi_company_name"])
        tick = guess_equity_ticker(ticker)
        bucket = by_company.setdefault(
            cid,
            {
                "id": cid,
                "name": meta["kalshi_company_name"],
                "tickers": [],
                "metrics": [],
            },
        )
        if tick and tick not in bucket["tickers"]:
            bucket["tickers"].append(tick)
        bucket["metrics"].append(
            {
                "metric": metric,
                "metric_label": _LABEL[metric],
                "series_key": meta["key"],
                "kalshi_series": ticker.upper(),
                "why_it_matters": _WHY[metric],
            }
        )

    companies = sorted(by_company.values(), key=lambda c: c["name"].lower())
    for c in companies:
        c["metrics"] = sorted(c["metrics"], key=lambda m: m["metric_label"])
        c["tickers"] = resolve_company_tickers(
            str(c.get("id") or ""),
            str(c.get("name") or ""),
            list(c.get("tickers") or []),
        )
    arrays.sort(key=lambda a: a["name"].lower())
    entries.sort(key=lambda e: e["key"])
    return entries, companies, arrays


def build_company_dashboard(
    companies: list[dict],
    arrays: list[dict],
    *,
    fetched_at: str,
) -> dict[str, Any]:
    from lib.kalshi_company_equity import apply_equity_map_to_dashboard

    return apply_equity_map_to_dashboard(
        {
            "schema_version": 0,
            "fetched_at": fetched_at,
            "settlement_vendor": "Carbon Arc",
            "companies": companies,
            "sector_arrays": arrays,
            "metric_labels": _LABEL,
        }
    )