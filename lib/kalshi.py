"""Kalshi — public read API for binary / bucket market probability history.

Uses daily candlesticks (mid of yes bid/ask close) → 0–100 probability points.
No auth for market + candlestick GETs on the elections trade API.

Also: snapshot helpers for counting “close” federal race markets (spend proxy).
"""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://api.elections.kalshi.com/trade-api/v2"
UA = "mosaicbot_themedata/0.1 (+kalshi)"


def _get_json(path: str, params: dict[str, Any] | None = None) -> Any:
    qs = f"?{urlencode(params)}" if params else ""
    url = f"{API}{path}{qs}"
    last: Exception | None = None
    for i in range(5):
        req = Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urlopen(req, timeout=45) as resp:
                raw = resp.read()
                status = getattr(resp, "status", None) or resp.getcode()
            if status != 200:
                raise RuntimeError(f"Kalshi HTTP {status} for {path}")
            return json.loads(raw.decode("utf-8"))
        except HTTPError as e:
            last = e
            if e.code == 429:
                time.sleep(1.5 * (i + 1))
                continue
            raise
        except Exception as e:
            last = e
            time.sleep(0.8 * (i + 1))
    assert last is not None
    raise last


def fetch_market(ticker: str) -> dict[str, Any]:
    body = _get_json(f"/markets/{ticker}")
    return body.get("market") or body


def _dollars(x: Any) -> float | None:
    if x is None or x == "":
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# Max yes bid/ask spread (dollars) we'll trust as a mid. Thin Kalshi books
# sometimes print 3¢/94¢ on zero-volume days — that mid is not a real print.
_MAX_BOOK_SPREAD = 0.20


def candlestick_mid_prob(stick: dict[str, Any]) -> float | None:
    """Yes probability 0–100 from a daily candlestick.

    Prefer last trade when present. Use bid/ask mid only when the book is
    tight; otherwise fall back to previous trade so flash-crash quote
    artifacts (zero volume, absurd spreads) do not become chart spikes.
    """
    price = stick.get("price") or {}
    close = _dollars(price.get("close_dollars"))
    vol = _dollars(stick.get("volume_fp") or stick.get("volume"))
    # Zero close with zero volume is "no trade", not a 0% probability print.
    if close is not None and not (close == 0.0 and (vol is None or vol == 0.0)):
        return close * 100.0

    bid = _dollars(((stick.get("yes_bid") or {}).get("close_dollars")))
    ask = _dollars(((stick.get("yes_ask") or {}).get("close_dollars")))
    if bid is not None and ask is not None and ask >= bid:
        if (ask - bid) <= _MAX_BOOK_SPREAD:
            return ((bid + ask) / 2.0) * 100.0
        # Wide book, no print — omit the day rather than invent a mid/spike.
        return None

    prev = _dollars(price.get("previous_dollars"))
    if prev is not None and not (prev == 0.0 and (vol is None or vol == 0.0)):
        return prev * 100.0
    return None


def _norm_strike(strike: str | float | int | None) -> str | None:
    """Normalize ``5.8`` / ``T5.8`` / ``t5.8`` → ``T5.8``."""
    if strike is None or strike == "":
        return None
    s = str(strike).strip().upper()
    if not s:
        return None
    if not s.startswith("T"):
        s = f"T{s}"
    return s


def list_series_markets(
    series_ticker: str,
    *,
    status: str | None = "open",
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List markets under a series (status ``open`` ≈ active contracts)."""
    return list_all_series_markets(series_ticker, status=status, limit=limit)


def list_all_series_markets(
    series_ticker: str,
    *,
    status: str | None = "open",
    limit: int = 200,
) -> list[dict[str, Any]]:
    """Paginate markets under a series."""
    series = str(series_ticker).strip().upper()
    out: list[dict[str, Any]] = []
    cursor: str | None = None
    while True:
        params: dict[str, Any] = {"series_ticker": series, "limit": int(limit)}
        if status:
            params["status"] = status
        if cursor:
            params["cursor"] = cursor
        body = _get_json("/markets", params)
        out.extend(body.get("markets") or [])
        cursor = body.get("cursor") or None
        if not cursor:
            break
    return out


def market_matches_strike(market: dict[str, Any], strike: str) -> bool:
    want = _norm_strike(strike)
    if not want:
        return True
    ticker = str(market.get("ticker") or "").upper()
    if ticker.endswith(f"-{want}") or f"-{want}-" in f"-{ticker}-":
        return True
    # Subtitle e.g. "Above 5.8 million barrels/day"
    blob = " ".join(
        str(market.get(k) or "")
        for k in ("yes_sub_title", "no_sub_title", "title", "subtitle")
    ).upper()
    num = want[1:]  # 5.8
    # Do not let "Above 6%" match "Above 6.5%" (word-boundary after 6 is true
    # before the decimal). Require the number not continue as another digit/decimal.
    return bool(
        num
        and re.search(
            rf"(?:ABOVE|OVER|>)\s*{re.escape(num)}(?!\.?\d)",
            blob,
        )
    )


def market_matches_roll(market: dict[str, Any], match: str | None) -> bool:
    """True if market ticker contains the year-stable ``match`` fragment.

    Substring match, but reject numeric-prefix hits so ``COMP-6`` does not
    match ``COMP-6.5`` / ``COMP-60``. Fragments like ``TXGRW-0`` still match
    ``…JANTXGRW-0`` (no hyphen before ``TXGRW``).
    """
    if not match:
        return True
    want = str(match).strip().upper()
    if not want:
        return True
    if want.startswith("T") and re.fullmatch(r"T[0-9.]+", want):
        return market_matches_strike(market, want)
    ticker = str(market.get("ticker") or "").upper()
    start = 0
    while True:
        idx = ticker.find(want, start)
        if idx < 0:
            return False
        after = ticker[idx + len(want) : idx + len(want) + 1]
        if after == "." or after.isdigit():
            start = idx + 1
            continue
        return True


def _parse_close_ts(market: dict[str, Any]) -> datetime | None:
    raw = market.get("close_time") or market.get("expiration_time")
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def market_close_passed(
    market: dict[str, Any], *, now: datetime | None = None
) -> bool:
    """True when the contract's close/expiration is at or before ``now`` (UTC)."""
    ct = _parse_close_ts(market)
    if ct is None:
        return False
    if ct.tzinfo is None:
        ct = ct.replace(tzinfo=timezone.utc)
    ref = now or datetime.now(timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    return ct <= ref


def resolve_series_market(
    series_ticker: str,
    *,
    strike: str | float | int | None = None,
    match: str | None = None,
    preferred_ticker: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Pick the live market for an annual/rolling Kalshi series.

    Prefer ``preferred_ticker`` while it is still active, not past
    ``close_time``, and matches ``strike`` / ``match``. Otherwise choose the
    open market matching the roll fingerprint with the farthest
    ``close_time``. ``match=None`` / empty means any open market on the
    series (annual yes/no contracts like ``…-26B`` → ``…-27B``). Raises if
    none match (caller should omit the series from the pack / page).
    """
    series = str(series_ticker or "").strip().upper()
    if not series:
        raise RuntimeError("kalshi series_ticker required")
    want_strike = _norm_strike(strike)
    want_match = str(match or want_strike or "").strip().upper() or None
    preferred = str(preferred_ticker or "").strip().upper() or None
    ref = now or datetime.now(timezone.utc)

    open_mkts = list_series_markets(series, status="open")
    # API sometimes returns status=active without filtering — keep open-ish.
    active = [
        m
        for m in open_mkts
        if str(m.get("status") or "").lower() in ("", "open", "active", "initialized")
    ]
    if not active:
        active = open_mkts

    # Drop contracts past close even if Kalshi still lists them as active.
    live = [m for m in active if not market_close_passed(m, now=ref)]
    if not live:
        live = active

    if preferred:
        for m in live:
            if str(m.get("ticker") or "").upper() == preferred:
                if market_matches_roll(m, want_match):
                    return m

    matched = [m for m in live if market_matches_roll(m, want_match)]
    if not matched:
        tickers = [str(m.get("ticker") or "") for m in live[:12]]
        raise RuntimeError(
            f"no open Kalshi market for {series} match={want_match or '*'}; "
            f"open={tickers}"
        )

    def _close_key(m: dict[str, Any]) -> str:
        return str(m.get("close_time") or m.get("expiration_time") or "")

    matched.sort(key=_close_key, reverse=True)
    return matched[0]


def fetch_daily_probability(
    *,
    series_ticker: str,
    market_ticker: str,
    lookback_days: int = 400,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Daily mid probability history + market meta snapshot."""
    meta = fetch_market(market_ticker)
    end_ts = int(time.time())
    start_ts = end_ts - max(lookback_days, 30) * 86400
    body = _get_json(
        f"/series/{series_ticker}/markets/{market_ticker}/candlesticks",
        {
            "start_ts": start_ts,
            "end_ts": end_ts,
            "period_interval": 1440,  # daily
        },
    )
    points: list[dict[str, Any]] = []
    for stick in body.get("candlesticks") or []:
        ts = stick.get("end_period_ts")
        prob = candlestick_mid_prob(stick)
        if ts is None or prob is None:
            continue
        day = datetime.fromtimestamp(int(ts), tz=timezone.utc).date().isoformat()
        points.append({"date": day, "value": round(prob, 4)})
    # Dedupe by date (keep last)
    by_day: dict[str, float] = {}
    for p in points:
        by_day[str(p["date"])] = float(p["value"])
    pts = [{"date": d, "value": by_day[d]} for d in sorted(by_day)]

    # Tip: prefer a real last trade. Kalshi often returns last_price_dollars
    # "0.0000" with empty volume when there is no print — treat that as missing
    # and fall back to a tight bid/ask mid so the chart tip is not a fake 0.
    last = _dollars(meta.get("last_price_dollars"))
    vol = _dollars(meta.get("volume_fp") or meta.get("volume"))
    if last is not None and last == 0.0 and (vol is None or vol == 0.0):
        last = None
    if last is None:
        bid = _dollars(meta.get("yes_bid_dollars"))
        ask = _dollars(meta.get("yes_ask_dollars"))
        if bid is not None and ask is not None and ask >= bid:
            if (ask - bid) <= _MAX_BOOK_SPREAD:
                last = (bid + ask) / 2.0
    if last is not None:
        today = datetime.now(timezone.utc).date().isoformat()
        if not pts or pts[-1]["date"] < today:
            pts.append({"date": today, "value": round(last * 100.0, 4)})
        else:
            pts[-1] = {"date": today, "value": round(last * 100.0, 4)}

    mm = {
        "ticker": market_ticker,
        "series_ticker": series_ticker,
        "event_ticker": meta.get("event_ticker"),
        "title": meta.get("title") or meta.get("yes_sub_title") or meta.get("no_sub_title"),
        "last_price": last,
        "volume": meta.get("volume_fp") or meta.get("volume"),
        "open_interest": meta.get("open_interest_fp") or meta.get("open_interest"),
        "close_time": meta.get("close_time"),
        "status": meta.get("status"),
        "url": f"https://kalshi.com/markets/{series_ticker.lower()}",
    }
    return pts, mm


def _merge_stitched_periods(
    prior_points: list[dict[str, Any]],
    new_points: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Keep prior through the day before the first new-contract print."""
    from datetime import date, timedelta

    live = [
        {"date": str(p["date"])[:10], "value": float(p["value"])}
        for p in new_points
        if p.get("date") is not None and p.get("value") is not None
    ]
    if not live:
        return [
            {"date": str(p["date"])[:10], "value": float(p["value"])}
            for p in prior_points
            if p.get("date") is not None and p.get("value") is not None
        ]
    first = str(live[0]["date"])[:10]
    try:
        until = (date.fromisoformat(first) - timedelta(days=1)).isoformat()
    except ValueError:
        until = first
    pred = [
        {"date": str(p["date"])[:10], "value": float(p["value"])}
        for p in prior_points
        if str(p.get("date") or "")[:10] <= until
    ]
    tail = [p for p in live if str(p["date"])[:10] > until]
    return pred + tail


def fetch_daily_probability_auto(
    *,
    series_ticker: str,
    strike: str | float | int | None = None,
    match: str | None = None,
    preferred_ticker: str | None = None,
    lookback_days: int = 400,
    prior_ticker: str | None = None,
    prior_points: list[dict[str, Any]] | None = None,
    stitch_on_roll: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Resolve open market for series+strike/match and pull that contract's path.

    On rollover (resolved ticker ≠ prior/preferred), **reset** the published
    series to the new contract only — do not stitch old-year odds onto the new
    path (different underlyings). ``prior_points`` are returned in meta as
    ``archived_points`` for optional offline retention, not merged into the chart.

    If no open successor matches, raises ``RuntimeError`` so the pack omits the
    series (chart drops from the page) rather than showing a stale path.
    """
    prev = str(prior_ticker or preferred_ticker or "").strip().upper() or None
    resolved = resolve_series_market(
        series_ticker,
        strike=strike,
        match=match,
        preferred_ticker=preferred_ticker,
    )
    ticker = str(resolved.get("ticker") or "").strip()
    if not ticker:
        raise RuntimeError(f"Kalshi resolve returned empty ticker for {series_ticker}")
    pts, mm = fetch_daily_probability(
        series_ticker=series_ticker,
        market_ticker=ticker,
        lookback_days=lookback_days,
    )
    rolled = bool(prev and prev != ticker.upper())
    archived: list[dict[str, Any]] = []
    stitched = False
    if rolled and prior_points:
        archived = [
            {"date": str(p.get("date") or "")[:10], "value": float(p["value"])}
            for p in prior_points
            if p.get("date") and p.get("value") is not None
        ]
        if stitch_on_roll and archived:
            pts = _merge_stitched_periods(archived, pts)
            stitched = True
    mm = {
        **mm,
        "resolved_ticker": ticker,
        "preferred_ticker": preferred_ticker,
        "prior_ticker": prior_ticker or preferred_ticker,
        "strike": _norm_strike(strike),
        "match": str(match or _norm_strike(strike) or "").strip().upper() or None,
        "rolled": rolled,
        "reset_on_roll": rolled and not stitched,
        "stitched": stitched,
        "archived_points": archived if rolled and not stitched else [],
        "title": resolved.get("title")
        or resolved.get("yes_sub_title")
        or mm.get("title"),
        "close_time": resolved.get("close_time") or mm.get("close_time"),
        "status": resolved.get("status") or mm.get("status"),
    }
    return pts, mm


def _market_mid(m: dict[str, Any]) -> float | None:
    bid = _dollars(m.get("yes_bid_dollars"))
    ask = _dollars(m.get("yes_ask_dollars"))
    if bid is not None and ask is not None:
        return (bid + ask) / 2.0
    last = _dollars(m.get("last_price_dollars"))
    if last is not None:
        return last
    if bid is not None:
        return bid
    return None


def _list_series_tickers() -> list[str]:
    body = _get_json("/series", {"limit": 20000})
    return [str(s.get("ticker") or "") for s in (body.get("series") or []) if s.get("ticker")]


def _is_senate_race_series(ticker: str) -> bool:
    # SENATEXX / SENATEXXS (special) — not CONTROLS, SENATEMOV, etc.
    return bool(re.match(r"^SENATE[A-Z]{2}S?$", ticker))


def _is_house_race_series(ticker: str) -> bool:
    # HOUSEMI4, HOUSECA13, HOUSENJ09 — district series with a digit
    if not ticker.startswith("HOUSE"):
        return False
    if ticker in {"HOUSE", "HOUSEMOV"}:
        return False
    return any(ch.isdigit() for ch in ticker)


def snapshot_close_federal_races(
    *,
    cycle_token: str = "-26-",
    lo: float = 0.35,
    hi: float = 0.65,
    sleep_s: float = 0.25,
) -> dict[str, Any]:
    """Count open 2026 Senate/House *party* markets priced near a toss-up.

    Uses Democratic ``…-26-D`` (or ``…-26-D``-style) legs only so each race
    counts once. Snapshot only — append history in the pack job.
    """
    series = _list_series_tickers()
    senate_series = sorted({t for t in series if _is_senate_race_series(t)})
    house_series = sorted({t for t in series if _is_house_race_series(t)})

    def _scan(series_list: list[str]) -> tuple[int, int, list[dict[str, Any]]]:
        scanned = 0
        close_rows: list[dict[str, Any]] = []
        for st in series_list:
            time.sleep(sleep_s)
            try:
                body = _get_json(
                    "/markets",
                    {"series_ticker": st, "status": "open", "limit": 20},
                )
            except Exception:
                continue
            for m in body.get("markets") or []:
                ticker = str(m.get("ticker") or "")
                if cycle_token not in ticker:
                    continue
                if not ticker.endswith("-D"):
                    continue
                mid = _market_mid(m)
                if mid is None:
                    continue
                scanned += 1
                if lo <= mid <= hi:
                    close_rows.append(
                        {
                            "series": st,
                            "ticker": ticker,
                            "mid": round(mid, 4),
                            "title": (m.get("title") or "")[:80],
                        }
                    )
        return scanned, len(close_rows), close_rows

    s_scan, s_close, s_rows = _scan(senate_series)
    h_scan, h_close, h_rows = _scan(house_series)
    today = datetime.now(timezone.utc).date().isoformat()
    return {
        "date": today,
        "senate_close": s_close,
        "house_close": h_close,
        "federal_close": s_close + h_close,
        "senate_scanned": s_scan,
        "house_scanned": h_scan,
        "lo": lo,
        "hi": hi,
        "cycle_token": cycle_token,
        "senate_close_markets": s_rows,
        "house_close_markets": h_rows,
    }
