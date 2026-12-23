"""Financial Modeling Prep — CapEx, revenue, and earnings-transcript helpers.

Uses stable endpoints (same family as MosaicBotMain):
- cash-flow-statement → CapEx (outflow; we publish abs() spend)
- income-statement → revenue
- earning-call-transcript-dates / earning-call-transcript → keyword counts

Oracle (and some others) file on fiscal quarter-ends that are not calendar
quarter-ends. Aggregates and stacks map each print onto a calendar quarter
end (Mar/Jun/Sep/Dec) so series share dates.
"""

from __future__ import annotations

import json
import re
import time
from collections import defaultdict
from typing import Any, Iterable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from lib.env import load_env, require_env

FMP_BASE = "https://financialmodelingprep.com/stable"
UA = "mosaicbot_themedata/0.1 (+fmp)"

# Cloud CapEx proxy for optical & fiber demand (Big-4 + Oracle OCI).
DEFAULT_HYPERSCALERS = ("MSFT", "GOOGL", "META", "AMZN", "ORCL")

# Revenue stacks: drop sparse pre-coverage quarters (many names lack full panels).
REVENUE_HISTORY_START = "2017-01-01"


def revenue_history_start(start: str, meta: dict[str, Any] | None = None) -> str:
    """Effective floor for FMP revenue series (catalog may override via history_start)."""
    floor = str((meta or {}).get("history_start") or REVENUE_HISTORY_START)[:10]
    s = str(start or "")[:10] or floor
    return max(s, floor)


def _api_key() -> str:
    load_env()
    return require_env("FMP_API_KEY")["FMP_API_KEY"].strip()


def _get(endpoint: str, params: dict[str, Any]) -> Any:
    q = dict(params)
    q["apikey"] = _api_key()
    url = f"{FMP_BASE}/{endpoint}?{urlencode(q)}"
    req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urlopen(req, timeout=45) as resp:
        raw = resp.read()
        status = getattr(resp, "status", None) or resp.getcode()
    if status != 200:
        raise RuntimeError(f"FMP HTTP {status} for {endpoint}")
    return json.loads(raw.decode("utf-8"))


def fiscal_quarter_end(year: int, quarter: int) -> str:
    """Canonical period-end date for FMP fiscalYear + quarter (1..4).

    Assumes **calendar** fiscal year (Q1=Mar … Q4=Dec). Wrong for June/FYE
    filers (e.g. SLQT) — use ``transcript_period_end(call_date)`` instead.
    """
    q = int(quarter)
    y = int(year)
    if q not in (1, 2, 3, 4):
        raise ValueError(f"quarter must be 1..4, got {quarter!r}")
    month, day = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}[q]
    return f"{y:04d}-{month:02d}-{day:02d}"


def transcript_period_end(call_date: str) -> str:
    """Map an earnings-call date → calendar quarter end of the period discussed.

    Picks the latest Mar/Jun/Sep/Dec on or before the call date. Works for
    non-calendar FY filers (SLQT June FYE: FY2026 Q4 call 2026-08-25 →
    2026-06-30, not calendar ``fiscal_quarter_end`` 2026-12-31).

    Unlike ``calendar_quarter_end`` (nearest neighbor), never jumps forward
    past the call into a quarter that has not ended yet.
    """
    from datetime import date

    d = date.fromisoformat(str(call_date)[:10])
    candidates: list[date] = []
    for y in (d.year - 1, d.year):
        for month, day in ((3, 31), (6, 30), (9, 30), (12, 31)):
            c = date(y, month, day)
            if c <= d:
                candidates.append(c)
    if not candidates:
        return date(d.year - 1, 12, 31).isoformat()
    return max(candidates).isoformat()


def calendar_quarter_end(iso_date: str) -> str:
    """Map any period-end onto the nearest calendar quarter end (Mar/Jun/Sep/Dec).

    Month-truncated buckets break 52/53-week filers (e.g. TER Q1 ending 2023-04-02
    used to land in Jun instead of Mar, leaving a hole with only AEHR on the
    stack). Nearest-neighbor keeps fiscal prints aligned for stacked charts.

    For earnings-call transcripts prefer ``transcript_period_end(call_date)``
    (never maps past the call into a future quarter end).
    """
    from datetime import date

    d = date.fromisoformat(str(iso_date)[:10])
    candidates: list[date] = []
    for y in (d.year - 1, d.year, d.year + 1):
        for month, day in ((3, 31), (6, 30), (9, 30), (12, 31)):
            candidates.append(date(y, month, day))
    best = min(candidates, key=lambda c: abs((c - d).days))
    return best.isoformat()


def calendar_half_end(iso_date: str) -> str:
    """Map any period-end onto calendar H1 (Jun 30) or H2 (Dec 31).

    For UK/AU semi-annual filers that land on different quarter months
    (e.g. Mar/Sep vs Jun/Dec), half-year buckets let a stack sum without
    alternating single-name sawtooths.
    """
    from datetime import date

    d = date.fromisoformat(str(iso_date)[:10])
    if d.month <= 6:
        return date(d.year, 6, 30).isoformat()
    return date(d.year, 12, 31).isoformat()


def rebucket_points(
    points: list[dict[str, Any]],
    *,
    bucket: str = "quarter",
) -> list[dict[str, Any]]:
    """Re-aggregate points onto calendar quarter or half-year ends."""
    b = str(bucket or "quarter").strip().lower()
    if b in ("", "quarter", "quarterly", "q", "true", "1"):
        key_fn = calendar_quarter_end
    elif b in ("half", "semiannual", "semi-annual", "semi", "h"):
        key_fn = calendar_half_end
    elif b in ("none", "raw", "false", "0"):
        return [
            {
                "date": str(p.get("date") or "")[:10],
                "value": float(p["value"]),
                **{
                    k: v
                    for k, v in p.items()
                    if k not in ("date", "value")
                },
            }
            for p in points
            if p.get("date") is not None and p.get("value") is not None
        ]
    else:
        raise ValueError(f"unknown calendar bucket {bucket!r}")

    by_date: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    extras: dict[str, dict[str, Any]] = {}
    for p in points:
        d, v = p.get("date"), p.get("value")
        if d is None or v is None:
            continue
        key = key_fn(str(d)[:10])
        by_date[key] += float(v)
        counts[key] += 1
        # Keep symbol if uniform; drop panel flags (recomputed on sums).
        if key not in extras and p.get("symbol"):
            extras[key] = {"symbol": p["symbol"]}
    # Quarterly→half expects 2 prints/half; native semi-annual stays at 1.
    expected = 2 if (counts and max(counts.values()) >= 2) else 1
    dates_sorted = sorted(by_date)
    latest_d = dates_sorted[-1] if dates_sorted else ""
    out: list[dict[str, Any]] = []
    for d in dates_sorted:
        n_hit = counts.get(d, 0)
        row: dict[str, Any] = {
            "date": d,
            "value": round(by_date[d], 4),
            "n_contributors": n_hit,
            "n_expected": expected,
        }
        row.update(extras.get(d) or {})
        # Trailing partial half only (e.g. TRI Q3 alone before Q4 prints).
        if expected > 1 and n_hit < expected and d == latest_d:
            row["incomplete"] = True
        out.append(row)
    return out


def _reported_currency(rows: list[dict[str, Any]]) -> str:
    for row in rows:
        c = row.get("reportedCurrency") or row.get("currency")
        if c:
            return str(c).strip().upper()
    return "USD"


def fetch_quarterly_capex(
    symbol: str,
    *,
    limit: int = 40,
    calendar_bucket: bool = True,
    scale: float = 1.0,
    to_usd: bool = False,
    fx_rates: dict[str, Any] | None = None,
    period: str = "quarter",
) -> list[dict[str, Any]]:
    """CapEx points for one ticker (abs spend).

    ``period`` is ``quarter`` (default) or ``annual``. Some tickers (e.g.
    Taiyo Yuden ``6976.T``) have empty quarterly CapEx on FMP but real annual.

    When calendar_bucket=True and period=quarter, dates are remapped to
    calendar Q ends and multiple prints in the same bucket are summed (rare).
    Annual leaves the fiscal period-end date as reported.

    ``to_usd=True`` converts reported currency → USD at the *latest* FRED
    cross (constant over history) via ``lib.fx_usd`` before ``scale``.
    """
    period_norm = str(period or "quarter").strip().lower()
    if period_norm not in ("quarter", "annual"):
        raise RuntimeError(f"unsupported CapEx period {period!r}")
    rows = _get(
        "cash-flow-statement",
        {
            "symbol": symbol.upper(),
            "period": period_norm,
            "limit": int(limit),
        },
    )
    if not isinstance(rows, list):
        raise RuntimeError(f"FMP cash-flow unexpected for {symbol}: {type(rows)}")

    by_date: dict[str, float] = defaultdict(float)
    for row in rows:
        d = row.get("date")
        cap = row.get("capitalExpenditure")
        if not d or cap is None or cap == "":
            continue
        # Skip explicit zeros so empty FMP quarterly panels don't pollute stacks.
        if float(cap) == 0.0:
            continue
        raw = str(d)[:10]
        if calendar_bucket and period_norm == "quarter":
            key = calendar_quarter_end(raw)
        else:
            key = raw
        by_date[key] += abs(float(cap))

    ccy = _reported_currency(rows) if to_usd else "USD"
    if to_usd and ccy != "USD":
        from lib import fx_usd as fxl

        rates = fx_rates if fx_rates is not None else fxl.latest_rates([ccy])
        by_date = {
            d: fxl.to_usd(v, ccy, rates=rates) for d, v in by_date.items()
        }

    out = [
        {
            "date": d,
            "value": round(v / scale, 4) if scale else round(v, 4),
            "symbol": symbol.upper(),
        }
        for d, v in sorted(by_date.items())
    ]
    return out


def fetch_capex_by_symbol(
    symbols: list[str] | tuple[str, ...] | None = None,
    *,
    limit: int = 40,
    scale: float = 1e9,
    calendar_bucket: bool = True,
    sleep_s: float = 0.15,
    to_usd: bool = False,
) -> dict[str, list[dict[str, Any]]]:
    """Fetch CapEx for each symbol (usd_billions when scale=1e9).

    Pass ``to_usd=True`` for non-USD filers (constant latest FX over history).
    """
    tickers = [str(s).upper() for s in (symbols or DEFAULT_HYPERSCALERS)]
    fx_rates = None
    if to_usd:
        from lib import fx_usd as fxl

        # Prefetch common Asian/EU/LatAm crosses; per-ticker currency still wins.
        fx_rates = fxl.latest_rates(
            [
                "JPY",
                "TWD",
                "KRW",
                "CNY",
                "EUR",
                "GBP",
                "SEK",
                "INR",
                "MXN",
                "BRL",
                "ARS",
                "CLP",
            ]
        )
    out: dict[str, list[dict[str, Any]]] = {}
    for i, sym in enumerate(tickers):
        out[sym] = fetch_quarterly_capex(
            sym,
            limit=limit,
            calendar_bucket=calendar_bucket,
            scale=scale,
            to_usd=to_usd,
            fx_rates=fx_rates,
        )
        if sleep_s and i + 1 < len(tickers):
            time.sleep(sleep_s)
    return out


def aggregate_capex_points(
    by_symbol: dict[str, list[dict[str, Any]]],
    *,
    require_all: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sum CapEx across symbols on shared dates."""
    tickers = list(by_symbol.keys())
    by_date: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    per_ticker = {sym: len(pts) for sym, pts in by_symbol.items()}

    for sym, pts in by_symbol.items():
        for p in pts:
            d = p["date"]
            by_date[d] += float(p["value"])
            counts[d] += 1

    n = len(tickers)
    dates_sorted = sorted(by_date)
    peak = max((int(counts[d]) for d in dates_sorted), default=0)
    # Only the latest print can be "incomplete" (current earnings season).
    # Older thinner panels are structural history, not partial reports.
    latest_d = dates_sorted[-1] if dates_sorted else None
    latest_incomplete = bool(
        latest_d
        and peak > 0
        and 0 < int(counts[latest_d]) < peak
    )

    points: list[dict[str, Any]] = []
    for d in dates_sorted:
        n_hit = int(counts[d])
        if require_all and n_hit < n:
            continue
        row: dict[str, Any] = {
            "date": d,
            "value": round(by_date[d], 4),
            "n_contributors": n_hit,
            "n_expected": n,
        }
        if latest_incomplete and d == latest_d:
            # Partial member panel (earnings season). Charts may show this;
            # scores / YoY derived metrics must ignore it.
            row["incomplete"] = True
        points.append(row)

    meta = {
        "symbols": tickers,
        "require_all": require_all,
        "per_ticker_points": per_ticker,
        "quarters": len(points),
        "incomplete_quarters": sum(1 for p in points if p.get("incomplete")),
        "source": "fmp_cash_flow_statement",
        "unit": "usd_billions",
        "calendar_bucket": True,
    }
    return points, meta


def fetch_hyperscaler_capex_aggregate(
    symbols: list[str] | tuple[str, ...] | None = None,
    *,
    limit: int = 40,
    require_all: bool = True,
    scale: float = 1e9,
    sleep_s: float = 0.15,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sum quarterly CapEx across hyperscalers (calendar-quarter aligned)."""
    by_sym = fetch_capex_by_symbol(
        symbols, limit=limit, scale=scale, sleep_s=sleep_s
    )
    return aggregate_capex_points(by_sym, require_all=require_all)


# ---------------------------------------------------------------------------
# Revenue (income statement)
# ---------------------------------------------------------------------------


def fetch_quarterly_revenue(
    symbol: str,
    *,
    limit: int = 40,
    calendar_bucket: bool = True,
    scale: float = 1.0,
    to_usd: bool = False,
    fx_rates: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Quarterly revenue points for one ticker.

    ``to_usd=True`` converts ``reportedCurrency`` → USD at the *latest* FRED
    cross (constant over history) via ``lib.fx_usd`` before ``scale``.
    """
    rows = _get(
        "income-statement",
        {"symbol": symbol.upper(), "period": "quarter", "limit": int(limit)},
    )
    if not isinstance(rows, list):
        raise RuntimeError(f"FMP income-statement unexpected for {symbol}: {type(rows)}")

    by_date: dict[str, float] = defaultdict(float)
    for row in rows:
        d = row.get("date")
        rev = row.get("revenue")
        if not d or rev is None or rev == "":
            continue
        key = calendar_quarter_end(str(d)[:10]) if calendar_bucket else str(d)[:10]
        by_date[key] += float(rev)

    ccy = _reported_currency(rows) if to_usd else "USD"
    if to_usd and ccy != "USD":
        from lib import fx_usd as fxl

        rates = fx_rates if fx_rates is not None else fxl.latest_rates([ccy])
        by_date = {
            d: fxl.to_usd(v, ccy, rates=rates) for d, v in by_date.items()
        }

    return [
        {
            "date": d,
            "value": round(v / scale, 4) if scale else round(v, 4),
            "symbol": symbol.upper(),
        }
        for d, v in sorted(by_date.items())
    ]


def fetch_revenue_by_symbol(
    symbols: list[str] | tuple[str, ...] | None,
    *,
    limit: int = 40,
    scale: float = 1e9,
    calendar_bucket: bool = True,
    sleep_s: float = 0.15,
    to_usd: bool = False,
) -> dict[str, list[dict[str, Any]]]:
    """Fetch revenue for each symbol (usd_billions when scale=1e9).

    Pass ``to_usd=True`` for non-USD filers (constant latest FX over history).
    """
    tickers = [str(s).upper() for s in (symbols or ())]
    fx_rates = None
    if to_usd:
        from lib import fx_usd as fxl

        fx_rates = fxl.latest_rates(
            [
                "JPY",
                "TWD",
                "KRW",
                "CNY",
                "EUR",
                "GBP",
                "AUD",
                "SEK",
                "DKK",
                "HKD",
                "INR",
                "MXN",
                "BRL",
                "ARS",
                "CLP",
                "CAD",
                "CHF",
                "SAR",
            ]
        )
    out: dict[str, list[dict[str, Any]]] = {}
    for i, sym in enumerate(tickers):
        out[sym] = fetch_quarterly_revenue(
            sym,
            limit=limit,
            calendar_bucket=calendar_bucket,
            scale=scale,
            to_usd=to_usd,
            fx_rates=fx_rates,
        )
        if sleep_s and i + 1 < len(tickers):
            time.sleep(sleep_s)
    return out


def aggregate_revenue_points(
    by_symbol: dict[str, list[dict[str, Any]]],
    *,
    require_all: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sum revenue across symbols on shared dates (default: allow partial)."""
    pts, meta = aggregate_capex_points(by_symbol, require_all=require_all)
    meta = {
        **meta,
        "source": "fmp_income_statement",
        "unit": "usd_billions",
    }
    return pts, meta


# ---------------------------------------------------------------------------
# Product-segment revenue (revenue-product-segmentation)
# ---------------------------------------------------------------------------


def _pick_segment_value(
    data: dict[str, Any],
    aliases: list[str] | tuple[str, ...],
    *,
    exact_only: bool = False,
) -> tuple[str | None, float | None]:
    """Return (matched_label, value) for the first alias hit (case-insensitive).

    Prefer exact match, then substring either way unless ``exact_only``.
    Use exact for labels that are prefixes of older splits (e.g. NOW
    ``License and Service`` vs ``License and Service, Digital Workflow…``).
    """
    if not isinstance(data, dict) or not aliases:
        return None, None
    keys = list(data.keys())
    lower_map = {str(k).lower(): k for k in keys}
    for alias in aliases:
        a = str(alias or "").strip()
        if not a:
            continue
        al = a.lower()
        if al in lower_map:
            k = lower_map[al]
            v = data.get(k)
            if v is not None and v != "":
                return k, float(v)
        if exact_only:
            continue
        # Prefer alias ⊆ key (e.g. "Consumable" → "Consumable And Other Products").
        # Avoid key ⊆ alias for short keys ("Product" ⊆ "... Other Products").
        # Avoid "China" ⊆ "Taiwan, Province of China" (KLAC geo labels).
        # Avoid "Other {alias}" (LLY "Other cardiometabolic health" ≠ rollup).
        for k in keys:
            kl = str(k).lower()
            if al in kl:
                if al == "china" and "taiwan" in kl:
                    continue
                if kl.startswith("other ") and kl[len("other ") :].strip() == al:
                    continue
                if kl.startswith("other_") and kl[len("other_") :].strip() == al:
                    continue
                v = data.get(k)
                if v is not None and v != "":
                    return k, float(v)
        for k in keys:
            kl = str(k).lower()
            if len(kl) >= 10 and kl in al:
                v = data.get(k)
                if v is not None and v != "":
                    return k, float(v)
    return None, None


def _quarterly_revenue_by_date(
    symbol: str, *, limit: int = 80, calendar_bucket: bool = True
) -> dict[str, float]:
    """Map calendar-quarter date → company total revenue (USD, unscaled)."""
    rows = _get(
        "income-statement",
        {"symbol": symbol.upper(), "period": "quarter", "limit": int(limit)},
    )
    if not isinstance(rows, list):
        return {}
    by_date: dict[str, float] = defaultdict(float)
    for row in rows:
        d = row.get("date")
        rev = row.get("revenue")
        if not d or rev is None or rev == "":
            continue
        key = calendar_quarter_end(str(d)[:10]) if calendar_bucket else str(d)[:10]
        by_date[key] += float(rev)
    return dict(by_date)


def _segment_sum_excluding_rollups(
    data: dict[str, Any],
    *,
    company_revenue: float | None = None,
) -> float:
    """Sum segment values, dropping parent keys that equal the sum of siblings.

    FMP often nests Product = Consumable + Instrument (PACB) alongside the
    leaves; counting both inflates the print vs income-statement revenue.

    When ``company_revenue`` is set, also drop labels larger than company
    total (GTLB-style garbage parents: Subscription and Software 1.6× total
    while leaf License+Circ+SaaS already reconcile to revenue).
    """
    items: list[tuple[str, float]] = []
    for k, v in data.items():
        if v is None or v == "":
            continue
        try:
            items.append((str(k), float(v)))
        except (TypeError, ValueError):
            continue
    if not items:
        return 0.0
    rollups: set[str] = set()
    for i, (k, v) in enumerate(items):
        if v <= 0:
            continue
        rest = [ov for j, (_ok, ov) in enumerate(items) if j != i]
        if len(rest) >= 2 and abs(sum(rest) - v) <= max(1.0, 0.02 * abs(v)):
            rollups.add(k)
            continue
        for a in range(len(rest)):
            for b in range(a + 1, len(rest)):
                if abs(rest[a] + rest[b] - v) <= max(1.0, 0.02 * abs(v)):
                    rollups.add(k)
                    break
            if k in rollups:
                break
    total_cap = float(company_revenue) if company_revenue and company_revenue > 0 else None
    out = 0.0
    for k, v in items:
        if k in rollups:
            continue
        if total_cap is not None and v > total_cap * 1.05:
            continue
        out += v
    return out


def fetch_quarterly_segment_revenue(
    symbol: str,
    segment_aliases: list[str] | tuple[str, ...],
    *,
    limit: int = 40,
    calendar_bucket: bool = True,
    scale: float = 1e9,
    max_segment_sum_vs_revenue: float = 1.15,
    skip_segment_sum_guard: bool = False,
    to_usd: bool = False,
    fx_rates: dict[str, Any] | None = None,
    period: str = "quarter",
    segment_dimension: str = "product",
    exact_segment_match: bool = False,
    skip_uniform_rescale: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Segment revenue for one ticker (product or geographic; quarterly/annual).

    ``skip_uniform_rescale`` disables the leaf-tree double heuristic (scale the
    matched leaf by total/seg_sum). Needed when FMP adds an overlapping parent
    row (e.g. MSGE ``Entertainment`` ≈ Ticketing + F&B) so seg_sum inflates
    and a correct leaf is wrongly scaled down.

    ``segment_aliases`` is an ordered prefer list (first match wins per print).
    ``segment_dimension`` is ``product`` (default) or ``geographic`` — picks the
    FMP endpoint (``revenue-product-segmentation`` vs
    ``revenue-geographic-segmentation``).
    ``exact_segment_match`` skips substring fallback (needed when an alias is a
    prefix of older FMP labels).

    Drops prints where the sum of non-rollup product segments exceeds company
    income-statement revenue by ``max_segment_sum_vs_revenue`` (FMP sometimes
    doubles Q4 brand splits — e.g. YUM 2024-12-31). Parent+child trees
    (PACB Product = Consumable+Instrument) are de-duplicated before the sum
    check. Set ``skip_segment_sum_guard`` for messy trees (QTRX) where leaves
    still oversum after rollup stripping — single-segment ceiling still applies.

    Also drops non-positive matched segment values (FMP restatement artifacts —
    e.g. DE PPA 2022-09-30 ≈ −$14B) and single-segment values that alone exceed
    company revenue by the same inflation guard.

    ``to_usd=True`` converts at latest FRED FX *after* inflation checks (same
    currency as company revenue), then applies ``scale``.

    ``period="annual"`` uses annual segmentation + annual income-statement
    guards (no calendar-quarter bucketing).
    """
    aliases = [str(a).strip() for a in segment_aliases if str(a).strip()]
    if not aliases:
        raise RuntimeError("segment_aliases required")
    period_norm = str(period or "quarter").strip().lower()
    if period_norm not in ("quarter", "annual"):
        raise RuntimeError(f"unsupported segment period {period!r}")
    dim = str(segment_dimension or "product").strip().lower()
    if dim in ("geo", "geography", "geographic", "region"):
        dim = "geographic"
        endpoint = "revenue-geographic-segmentation"
    elif dim in ("product", "products", "brand"):
        dim = "product"
        endpoint = "revenue-product-segmentation"
    else:
        raise RuntimeError(f"unsupported segment_dimension {segment_dimension!r}")
    use_q_bucket = bool(calendar_bucket) and period_norm == "quarter"
    rows = _get(
        endpoint,
        {
            "symbol": symbol.upper(),
            "structure": "flat",
            "period": period_norm,
        },
    )
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP {endpoint} unexpected for {symbol}: {type(rows)}"
        )

    if period_norm == "annual":
        company_rev = {}
        inc_rows = _get(
            "income-statement",
            {
                "symbol": symbol.upper(),
                "period": "annual",
                "limit": max(40, int(limit) * 2),
            },
        )
        if isinstance(inc_rows, list):
            for row in inc_rows:
                d = row.get("date")
                rev = row.get("revenue")
                if not d or rev is None or rev == "":
                    continue
                company_rev[str(d)[:10]] = float(rev)
    else:
        company_rev = _quarterly_revenue_by_date(
            symbol, limit=max(80, int(limit) * 2), calendar_bucket=use_q_bucket
        )

    by_date: dict[str, float] = defaultdict(float)
    labels_used: dict[str, int] = defaultdict(int)
    matched = 0
    skipped_inflated: list[str] = []
    skipped_nonpositive: list[str] = []
    for row in rows:
        d = row.get("date")
        data = row.get("data")
        if not d or not isinstance(data, dict):
            continue
        label, val = _pick_segment_value(
            data, aliases, exact_only=bool(exact_segment_match)
        )
        if label is None or val is None:
            continue
        key = calendar_quarter_end(str(d)[:10]) if use_q_bucket else str(d)[:10]
        try:
            val_f = float(val)
        except (TypeError, ValueError):
            continue
        if val_f <= 0:
            skipped_nonpositive.append(key)
            continue
        total = company_rev.get(key)
        if total is None and period_norm == "annual":
            # Fiscal year-ends can drift a day vs segmentation date.
            y = key[:4]
            for ck, cv in company_rev.items():
                if ck.startswith(y):
                    total = cv
                    break
        # Any leaf > company → whole print is unusable (NBR 2025-12: International
        # Drilling $1.2B vs ~$0.8B company while Rig Tech also prints ~2×). Drop
        # before rollup stripping can hide the bad sibling and keep a junk leaf.
        if total and total > 0:
            leaf_cap = total * float(max_segment_sum_vs_revenue)
            bad_sibling = False
            for _lv in data.values():
                if _lv in (None, ""):
                    continue
                try:
                    if float(_lv) > leaf_cap:
                        bad_sibling = True
                        break
                except (TypeError, ValueError):
                    continue
            if bad_sibling:
                # Tracking-stock / conglomerate trees (e.g. FWONK) often ship
                # unrelated siblings (Sirius, Baseball) next to a good leaf.
                # When the caller opts out of uniform rescale and the matched
                # leaf itself is within the company ceiling, keep the leaf.
                if not (
                    skip_uniform_rescale
                    and total
                    and total > 0
                    and val_f <= total * float(max_segment_sum_vs_revenue)
                ):
                    skipped_inflated.append(key)
                    continue
        # Uncapped sum: detect uniform leaf doubles (MDB/PANW).
        # Capped sum: ignore labels > company revenue so GTLB garbage parents
        # (Subscription and Software ≫ total) do not fake inflation.
        seg_sum = _segment_sum_excluding_rollups(data)
        seg_sum_guard = _segment_sum_excluding_rollups(
            data, company_revenue=total if total and total > 0 else None
        )
        # Single-segment ceiling always applies. Sum-of-leaves guard catches
        # doubled brand splits (YUM) but false-fires on parent+child trees
        # even after rollup stripping (QTRX Product vs Consumable+Instruments
        # with a parallel Service bucket). Callers may set
        # skip_segment_sum_guard via kwargs.
        inflated_self = bool(
            total
            and total > 0
            and val_f > total * float(max_segment_sum_vs_revenue)
        )
        inflated_sum = bool(
            total
            and total > 0
            and seg_sum_guard > total * float(max_segment_sum_vs_revenue)
            and not skip_segment_sum_guard
            and not skip_uniform_rescale
        )
        share = val_f / total if total else 0.0
        ratio = seg_sum / total if total else 0.0
        # Uniform leaf-tree double (PANW; MDB FYE) — scale even when the
        # matched leaf alone is still under company (Other Subscription) or
        # when capped-guard looks clean because the oversized sibling was
        # clipped. Share floor keeps GTLB SaaS (~32%) from being crushed
        # when parents+children fake an uncapped double.
        can_scale = bool(
            not skip_uniform_rescale
            and total
            and seg_sum > 0
            and share >= 0.35
            and 1.4 <= ratio <= 2.8
        )
        if can_scale and (inflated_self or inflated_sum or ratio >= 1.4):
            val_f = val_f * (total / seg_sum)
            if val_f > total * float(max_segment_sum_vs_revenue):
                skipped_inflated.append(key)
                continue
        elif inflated_self:
            skipped_inflated.append(key)
            continue
        elif inflated_sum:
            # Parent/rollup noise: uncapped sum ≫ capped (GTLB parents larger
            # than company while leaves already reconcile). Keep the leaf.
            # True leaf-tree doubles (YUM brands) have uncapped ≈ capped → drop.
            parent_noise = bool(
                seg_sum_guard > 0 and seg_sum > seg_sum_guard * 1.2
            )
            if not (
                parent_noise
                and val_f <= total * float(max_segment_sum_vs_revenue)
            ):
                skipped_inflated.append(key)
                continue
        by_date[key] += val_f
        labels_used[label] += 1
        matched += 1
    dates_sorted = sorted(by_date.keys())
    if len(dates_sorted) > int(limit):
        keep = set(dates_sorted[-int(limit) :])
        by_date = {d: by_date[d] for d in dates_sorted if d in keep}

    fx_meta: dict[str, Any] = {}
    if to_usd and by_date:
        from lib import fx_usd as fxl

        inc = _get(
            "income-statement",
            {
                "symbol": symbol.upper(),
                "period": period_norm,
                "limit": 4,
            },
        )
        ccy = _reported_currency(inc if isinstance(inc, list) else [])
        if ccy != "USD":
            rates = fx_rates if fx_rates is not None else fxl.latest_rates([ccy])
            by_date = {
                d: fxl.to_usd(v, ccy, rates=rates) for d, v in by_date.items()
            }
            fx = rates.get(ccy)
            fx_meta = {
                "currency_source": ccy,
                "fx_as_of": getattr(fx, "as_of", None),
                "fx_foreign_per_usd": getattr(fx, "foreign_per_usd", None),
                "fx_method": "latest_spot_constant_history",
            }

    pts = [
        {
            "date": d,
            "value": round(v / scale, 4) if scale else round(v, 4),
            "symbol": symbol.upper(),
        }
        for d, v in sorted(by_date.items())
    ]
    meta = {
        "symbol": symbol.upper(),
        "segment_aliases": aliases,
        "period": period_norm,
        "labels_used": dict(labels_used),
        "matched_prints": matched,
        "skipped_inflated_dates": sorted(set(skipped_inflated)),
        "skipped_nonpositive_dates": sorted(set(skipped_nonpositive)),
        "source": f"fmp_revenue_{dim}_segmentation",
        "segment_dimension": dim,
        "unit": "usd_billions",
        **fx_meta,
    }
    return pts, meta


# ---------------------------------------------------------------------------
# Generic income-statement field (e.g. R&D)
# ---------------------------------------------------------------------------


def fetch_quarterly_income_field(
    symbol: str,
    field: str,
    *,
    limit: int = 40,
    calendar_bucket: bool = True,
    scale: float = 1.0,
    to_usd: bool = False,
    fx_rates: dict[str, Any] | None = None,
    abs_value: bool = True,
    skip_zeros: bool = True,
) -> list[dict[str, Any]]:
    """Quarterly points for one income-statement numeric field.

    Default ``field`` use: ``researchAndDevelopmentExpenses``. Values are
    taken as absolute spend when ``abs_value`` (FMP sometimes signs expenses).
    """
    fname = str(field or "").strip()
    if not fname:
        raise RuntimeError("income field name required")
    rows = _get(
        "income-statement",
        {"symbol": symbol.upper(), "period": "quarter", "limit": int(limit)},
    )
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP income-statement unexpected for {symbol}: {type(rows)}"
        )

    by_date: dict[str, float] = defaultdict(float)
    for row in rows:
        d = row.get("date")
        raw = row.get(fname)
        if not d or raw is None or raw == "":
            continue
        try:
            v = float(raw)
        except (TypeError, ValueError):
            continue
        if abs_value:
            v = abs(v)
        if skip_zeros and v == 0.0:
            continue
        key = calendar_quarter_end(str(d)[:10]) if calendar_bucket else str(d)[:10]
        by_date[key] += v

    ccy = _reported_currency(rows) if to_usd else "USD"
    if to_usd and ccy != "USD":
        from lib import fx_usd as fxl

        rates = fx_rates if fx_rates is not None else fxl.latest_rates([ccy])
        by_date = {
            d: fxl.to_usd(v, ccy, rates=rates) for d, v in by_date.items()
        }

    return [
        {
            "date": d,
            "value": round(v / scale, 4) if scale else round(v, 4),
            "symbol": symbol.upper(),
        }
        for d, v in sorted(by_date.items())
    ]


def fetch_income_field_by_symbol(
    symbols: list[str] | tuple[str, ...] | None,
    field: str,
    *,
    limit: int = 40,
    scale: float = 1e9,
    calendar_bucket: bool = True,
    sleep_s: float = 0.15,
    to_usd: bool = False,
    abs_value: bool = True,
) -> dict[str, list[dict[str, Any]]]:
    """Fetch one income-statement field for each symbol (usd_billions default)."""
    tickers = [str(s).upper() for s in (symbols or ())]
    fx_rates = None
    if to_usd:
        from lib import fx_usd as fxl

        fx_rates = fxl.latest_rates(
            [
                "JPY",
                "TWD",
                "KRW",
                "CNY",
                "EUR",
                "GBP",
                "SEK",
                "INR",
                "MXN",
                "BRL",
                "ARS",
                "CLP",
            ]
        )
    out: dict[str, list[dict[str, Any]]] = {}
    for i, sym in enumerate(tickers):
        out[sym] = fetch_quarterly_income_field(
            sym,
            field,
            limit=limit,
            calendar_bucket=calendar_bucket,
            scale=scale,
            to_usd=to_usd,
            fx_rates=fx_rates,
            abs_value=abs_value,
        )
        if sleep_s and i + 1 < len(tickers):
            time.sleep(sleep_s)
    return out


# ---------------------------------------------------------------------------
# Generic cash-flow-statement field (e.g. commonDividendsPaid, freeCashFlow)
# ---------------------------------------------------------------------------


def fetch_quarterly_cashflow_field(
    symbol: str,
    field: str,
    *,
    limit: int = 40,
    calendar_bucket: bool = True,
    scale: float = 1.0,
    to_usd: bool = False,
    fx_rates: dict[str, Any] | None = None,
    abs_value: bool = True,
    skip_zeros: bool = True,
    period: str = "quarter",
) -> list[dict[str, Any]]:
    """Quarterly/annual points for one cash-flow-statement numeric field.

    Default use: ``commonDividendsPaid`` / ``freeCashFlow``. FMP signs
    dividends as outflows (negative); ``abs_value`` publishes spend magnitude.
    """
    fname = str(field or "").strip()
    if not fname:
        raise RuntimeError("cash-flow field name required")
    period_norm = str(period or "quarter").strip().lower()
    if period_norm not in ("quarter", "annual"):
        raise RuntimeError(f"unsupported cash-flow period {period!r}")
    rows = _get(
        "cash-flow-statement",
        {
            "symbol": symbol.upper(),
            "period": period_norm,
            "limit": int(limit),
        },
    )
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP cash-flow-statement unexpected for {symbol}: {type(rows)}"
        )

    by_date: dict[str, float] = defaultdict(float)
    for row in rows:
        d = row.get("date")
        raw = row.get(fname)
        if not d or raw is None or raw == "":
            continue
        try:
            v = float(raw)
        except (TypeError, ValueError):
            continue
        if abs_value:
            v = abs(v)
        if skip_zeros and v == 0.0:
            continue
        key = (
            calendar_quarter_end(str(d)[:10])
            if calendar_bucket and period_norm == "quarter"
            else str(d)[:10]
        )
        by_date[key] += v

    ccy = _reported_currency(rows) if to_usd else "USD"
    if to_usd and ccy != "USD":
        from lib import fx_usd as fxl

        rates = fx_rates if fx_rates is not None else fxl.latest_rates([ccy])
        by_date = {
            d: fxl.to_usd(v, ccy, rates=rates) for d, v in by_date.items()
        }

    return [
        {
            "date": d,
            "value": round(v / scale, 4) if scale else round(v, 4),
            "symbol": symbol.upper(),
        }
        for d, v in sorted(by_date.items())
    ]


def fetch_cashflow_field_by_symbol(
    symbols: list[str] | tuple[str, ...] | None,
    field: str,
    *,
    limit: int = 40,
    scale: float = 1e9,
    calendar_bucket: bool = True,
    sleep_s: float = 0.15,
    to_usd: bool = False,
    abs_value: bool = True,
    period: str = "quarter",
) -> dict[str, list[dict[str, Any]]]:
    """Fetch one cash-flow field for each symbol (usd_billions default)."""
    tickers = [str(s).upper() for s in (symbols or ())]
    fx_rates = None
    if to_usd:
        from lib import fx_usd as fxl

        fx_rates = fxl.latest_rates(
            [
                "JPY",
                "TWD",
                "KRW",
                "CNY",
                "EUR",
                "GBP",
                "SEK",
                "INR",
                "MXN",
                "BRL",
                "ARS",
                "CLP",
            ]
        )
    out: dict[str, list[dict[str, Any]]] = {}
    for i, sym in enumerate(tickers):
        out[sym] = fetch_quarterly_cashflow_field(
            sym,
            field,
            limit=limit,
            calendar_bucket=calendar_bucket,
            scale=scale,
            to_usd=to_usd,
            fx_rates=fx_rates,
            abs_value=abs_value,
            period=period,
        )
        if sleep_s and i + 1 < len(tickers):
            time.sleep(sleep_s)
    return out


# ---------------------------------------------------------------------------
# Generic balance-sheet-statement field (e.g. totalDebt)
# ---------------------------------------------------------------------------


def fetch_quarterly_balance_field(
    symbol: str,
    field: str,
    *,
    limit: int = 40,
    calendar_bucket: bool = True,
    scale: float = 1.0,
    to_usd: bool = False,
    fx_rates: dict[str, Any] | None = None,
    abs_value: bool = False,
    skip_zeros: bool = True,
    period: str = "quarter",
) -> list[dict[str, Any]]:
    """Quarterly/annual points for one balance-sheet-statement numeric field."""
    fname = str(field or "").strip()
    if not fname:
        raise RuntimeError("balance-sheet field name required")
    period_norm = str(period or "quarter").strip().lower()
    if period_norm not in ("quarter", "annual"):
        raise RuntimeError(f"unsupported balance-sheet period {period!r}")
    rows = _get(
        "balance-sheet-statement",
        {
            "symbol": symbol.upper(),
            "period": period_norm,
            "limit": int(limit),
        },
    )
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP balance-sheet-statement unexpected for {symbol}: {type(rows)}"
        )

    by_date: dict[str, float] = defaultdict(float)
    for row in rows:
        d = row.get("date")
        raw = row.get(fname)
        if not d or raw is None or raw == "":
            continue
        try:
            v = float(raw)
        except (TypeError, ValueError):
            continue
        if abs_value:
            v = abs(v)
        if skip_zeros and v == 0.0:
            continue
        key = (
            calendar_quarter_end(str(d)[:10])
            if calendar_bucket and period_norm == "quarter"
            else str(d)[:10]
        )
        by_date[key] = v  # levels — last print wins, don't sum

    ccy = _reported_currency(rows) if to_usd else "USD"
    if to_usd and ccy != "USD":
        from lib import fx_usd as fxl

        rates = fx_rates if fx_rates is not None else fxl.latest_rates([ccy])
        by_date = {
            d: fxl.to_usd(v, ccy, rates=rates) for d, v in by_date.items()
        }

    return [
        {
            "date": d,
            "value": round(v / scale, 4) if scale else round(v, 4),
            "symbol": symbol.upper(),
        }
        for d, v in sorted(by_date.items())
    ]


def fetch_balance_field_by_symbol(
    symbols: list[str] | tuple[str, ...] | None,
    field: str,
    *,
    limit: int = 40,
    scale: float = 1e9,
    calendar_bucket: bool = True,
    sleep_s: float = 0.15,
    to_usd: bool = False,
    abs_value: bool = False,
    period: str = "quarter",
) -> dict[str, list[dict[str, Any]]]:
    """Fetch one balance-sheet field for each symbol (usd_billions default)."""
    tickers = [str(s).upper() for s in (symbols or ())]
    fx_rates = None
    if to_usd:
        from lib import fx_usd as fxl

        fx_rates = fxl.latest_rates(
            ["JPY", "TWD", "KRW", "CNY", "EUR", "GBP", "SEK", "INR", "MXN", "BRL", "ARS", "CLP"]
        )
    out: dict[str, list[dict[str, Any]]] = {}
    for i, sym in enumerate(tickers):
        out[sym] = fetch_quarterly_balance_field(
            sym,
            field,
            limit=limit,
            calendar_bucket=calendar_bucket,
            scale=scale,
            to_usd=to_usd,
            fx_rates=fx_rates,
            abs_value=abs_value,
            period=period,
        )
        if sleep_s and i + 1 < len(tickers):
            time.sleep(sleep_s)
    return out


# ---------------------------------------------------------------------------
# Headcount (SEC 10-K via FMP historical-employee-count)
# ---------------------------------------------------------------------------


def fetch_employee_count(
    symbol: str,
    *,
    limit: int = 40,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Annual employee counts from FMP historical-employee-count (10-K)."""
    rows = _get(
        "historical-employee-count",
        {"symbol": str(symbol).upper(), "limit": int(limit)},
    )
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP historical-employee-count unexpected for {symbol}: {type(rows)}"
        )
    by_date: dict[str, float] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        d = str(row.get("periodOfReport") or row.get("date") or "")[:10]
        n = row.get("employeeCount")
        if not d or n is None or n == "":
            continue
        try:
            v = float(n)
        except (TypeError, ValueError):
            continue
        if v <= 0:
            continue
        by_date[d] = v
    pts = [
        {"date": d, "value": v, "symbol": str(symbol).upper()}
        for d, v in sorted(by_date.items())
    ]
    meta = {
        "symbol": str(symbol).upper(),
        "n": len(pts),
        "source": "fmp_historical_employee_count",
        "unit": "employees",
    }
    return pts, meta


def fetch_revenue_per_employee(
    symbol: str,
    *,
    limit: int = 40,
    scale_revenue: float = 1.0,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Annual revenue / employeeCount (USD or reported currency per head)."""
    emp_pts, emp_meta = fetch_employee_count(symbol, limit=limit)
    rows = _get(
        "income-statement",
        {
            "symbol": str(symbol).upper(),
            "period": "annual",
            "limit": max(20, int(limit)),
        },
    )
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP annual income-statement unexpected for {symbol}: {type(rows)}"
        )
    rev_by_year: dict[str, float] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        d = str(row.get("date") or "")[:10]
        rev = row.get("revenue")
        if not d or rev is None or rev == "":
            continue
        rev_by_year[d[:4]] = float(rev) / float(scale_revenue)

    pts: list[dict[str, Any]] = []
    for p in emp_pts:
        year = str(p["date"])[:4]
        rev = rev_by_year.get(year)
        emp = float(p["value"])
        if rev is None or emp <= 0:
            continue
        pts.append(
            {
                "date": p["date"],
                "value": round(rev / emp, 2),
                "symbol": str(symbol).upper(),
            }
        )
    meta = {
        "symbol": str(symbol).upper(),
        "n": len(pts),
        "employee_n": emp_meta.get("n"),
        "source": "fmp_revenue_per_employee",
        "unit": "usd_per_employee",
    }
    return pts, meta


# ---------------------------------------------------------------------------
# Earnings transcripts → keyword hit counts
# ---------------------------------------------------------------------------


def list_transcript_dates(symbol: str) -> list[dict[str, Any]]:
    """Newest-first list of {quarter, fiscalYear, date} for available transcripts."""
    rows = _get("earning-call-transcript-dates", {"symbol": symbol.upper()})
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP transcript-dates unexpected for {symbol}: {type(rows)}"
        )
    return rows


def fetch_transcript(
    symbol: str, *, year: int, quarter: int
) -> dict[str, Any] | None:
    """One earnings-call transcript (content + date) or None if missing."""
    rows = _get(
        "earning-call-transcript",
        {
            "symbol": symbol.upper(),
            "year": int(year),
            "quarter": int(quarter),
        },
    )
    if not isinstance(rows, list) or not rows:
        return None
    return rows[0] if isinstance(rows[0], dict) else None


def count_keyword_hits(text: str, keywords: Iterable[str]) -> dict[str, int]:
    """Case-insensitive phrase counts; multi-word keywords allowed."""
    blob = text or ""
    out: dict[str, int] = {}
    for raw in keywords:
        kw = str(raw or "").strip()
        if not kw:
            continue
        # Word-ish boundaries for single tokens; substring for multi-word phrases.
        if " " in kw or "-" in kw:
            pat = re.compile(re.escape(kw), re.I)
        else:
            pat = re.compile(rf"\b{re.escape(kw)}\b", re.I)
        out[kw] = len(pat.findall(blob))
    return out


def fetch_transcript_keyword_points(
    symbol: str,
    keywords: list[str] | tuple[str, ...],
    *,
    limit: int = 16,
    calendar_bucket: bool = True,
    sleep_s: float = 0.12,
) -> list[dict[str, Any]]:
    """Quarterly total keyword-hit counts for one ticker (sum across keywords)."""
    kws = [str(k).strip() for k in keywords if str(k).strip()]
    if not kws:
        raise RuntimeError("keywords required")
    dates = list_transcript_dates(symbol)[: max(int(limit), 1)]
    by_date: dict[str, float] = defaultdict(float)
    for i, row in enumerate(dates):
        year = int(row.get("fiscalYear") or row.get("year") or 0)
        quarter = int(row.get("quarter") or 0)
        if not year or not quarter:
            continue
        tr = fetch_transcript(symbol, year=year, quarter=quarter)
        if sleep_s:
            time.sleep(sleep_s)
        if not tr:
            continue
        content = str(tr.get("content") or "")
        hits = count_keyword_hits(content, kws)
        total = float(sum(hits.values()))
        # Call date → prior calendar QE. Handles June FYE (SLQT) and keeps
        # Jan/Feb calendar-FY Q4 calls on Dec (not nearest-neighbor into Mar).
        call_d = str(row.get("date") or tr.get("date") or "")[:10]
        if calendar_bucket:
            if call_d:
                key = transcript_period_end(call_d)
            else:
                key = fiscal_quarter_end(year, quarter)
        else:
            if not call_d:
                continue
            key = call_d
        by_date[key] += total
    return [
        {"date": d, "value": round(v, 4), "symbol": symbol.upper()}
        for d, v in sorted(by_date.items())
    ]


def fetch_transcript_keywords_by_symbol(
    symbols: list[str] | tuple[str, ...],
    keywords: list[str] | tuple[str, ...],
    *,
    limit: int = 16,
    sleep_s: float = 0.12,
) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for i, sym in enumerate(symbols):
        out[str(sym).upper()] = fetch_transcript_keyword_points(
            str(sym), keywords, limit=limit, sleep_s=sleep_s
        )
        if sleep_s and i + 1 < len(symbols):
            time.sleep(sleep_s)
    return out


def aggregate_transcript_keyword_points(
    by_symbol: dict[str, list[dict[str, Any]]],
    *,
    require_all: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sum keyword-hit counts across symbols per calendar quarter."""
    pts, meta = aggregate_capex_points(by_symbol, require_all=require_all)
    meta = {
        **meta,
        "source": "fmp_earning_call_transcript",
        "unit": "keyword_hits",
    }
    return pts, meta
