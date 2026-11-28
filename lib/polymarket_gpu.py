"""Polymarket GPU rental ladders → rolling front-month PIRP ($/GPU-hr).

Discovery: gamma ``tag_slug=gpu-prices`` events
``{chip}-average-rental-price-in-{month}-{year}``.

PIRP = trimmed mid-60% mean of the discrete outcome distribution implied by the
"above $X" strike ladder (matches Polymarket / Polycopy published forwards).

Unlike Kalshi binary auto-roll, this series **appends** across month rolls —
units stay USD/GPU-hr — so the chart is a continuous forward that survives
Dec '26 as new month events list.
"""

from __future__ import annotations

import json
import re
import time
from calendar import month_name
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from lib import polymarket as pmlib

GAMMA = pmlib.GAMMA
CLOB = pmlib.CLOB

_STRIKE_RE = re.compile(r"\$([0-9]+(?:\.[0-9]+)?)")
_SLUG_RE = re.compile(
    r"^(?P<chip>h100|h200|b200|b300)-average-rental-price-in-"
    r"(?P<month>january|february|march|april|may|june|july|august|september|"
    r"october|november|december)-(?P<year>\d{4})$",
    re.I,
)
_MONTH_NUM = {month_name[i].lower(): i for i in range(1, 13)}


def _get_json(url: str) -> Any:
    return pmlib._get_json(url)


def list_gpu_events(*, chip: str | None = None) -> list[dict[str, Any]]:
    """All gpu-prices tagged events (paginated). Optional chip filter."""
    want = (chip or "").strip().lower()
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for offset in range(0, 200, 20):
        body = _get_json(
            f"{GAMMA}/events?tag_slug=gpu-prices&limit=20&offset={offset}"
        )
        if not isinstance(body, list) or not body:
            break
        for ev in body:
            slug = str(ev.get("slug") or "")
            if not slug or slug in seen:
                continue
            m = _SLUG_RE.match(slug)
            if not m:
                continue
            if want and m.group("chip").lower() != want:
                continue
            seen.add(slug)
            out.append(ev)
        if len(body) < 20:
            break
    return out


def _contract_month(slug: str) -> tuple[int, int] | None:
    m = _SLUG_RE.match(slug)
    if not m:
        return None
    return int(m.group("year")), _MONTH_NUM[m.group("month").lower()]


def resolve_front_month_event(chip: str) -> dict[str, Any]:
    """Nearest unexpired (or still-open) month event for chip."""
    chip_l = (chip or "").strip().lower()
    if chip_l not in ("h100", "h200", "b200", "b300"):
        raise RuntimeError(f"unsupported Polymarket GPU chip {chip!r}")
    events = list_gpu_events(chip=chip_l)
    if not events:
        raise RuntimeError(f"no Polymarket gpu-prices events for {chip_l}")

    today = datetime.now(timezone.utc).date()
    openish: list[tuple[tuple[int, int], dict[str, Any]]] = []
    for ev in events:
        slug = str(ev.get("slug") or "")
        ym = _contract_month(slug)
        if not ym:
            continue
        if ev.get("closed") is True:
            continue
        # Prefer months whose calendar month has not fully settled yet.
        y, mo = ym
        # endDate is typically first day of next month UTC.
        end = str(ev.get("endDate") or "")[:10]
        if end:
            try:
                end_d = datetime.fromisoformat(end).date()
            except ValueError:
                end_d = None
            if end_d and end_d < today:
                continue
        else:
            # Fallback: skip past calendar months.
            if (y, mo) < (today.year, today.month):
                continue
        openish.append((ym, ev))

    if not openish:
        raise RuntimeError(f"no open front-month GPU event for {chip_l}")

    openish.sort(key=lambda t: t[0])
    return openish[0][1]


def ladder_from_event(event: dict[str, Any]) -> list[dict[str, Any]]:
    """Strike ladder rows: strike, yes_price (0–1), token_id, question."""
    rows: list[dict[str, Any]] = []
    for m in event.get("markets") or []:
        q = str(m.get("question") or m.get("groupItemTitle") or "")
        mm = _STRIKE_RE.search(q)
        if not mm:
            continue
        strike = float(mm.group(1))
        ids = pmlib._parse_jsonish(m.get("clobTokenIds")) or []
        if not isinstance(ids, list) or not ids:
            continue
        prices = pmlib._parse_jsonish(m.get("outcomePrices")) or []
        yes = None
        if isinstance(prices, list) and prices:
            try:
                yes = float(prices[0])
            except (TypeError, ValueError):
                yes = None
        rows.append(
            {
                "strike": strike,
                "yes_price": yes,
                "token_id": str(ids[0]),
                "question": q,
                "closed": bool(m.get("closed")),
                "volume": m.get("volumeNum") or m.get("volume"),
            }
        )
    rows.sort(key=lambda r: float(r["strike"]))
    return rows


def pirp_from_ladder(
    strikes_probs: list[tuple[float, float]],
    *,
    trim: float = 0.20,
) -> float | None:
    """Polymarket-style PIRP: trimmed mid-(1-2*trim) mean of ladder mass.

    ``strikes_probs`` = (strike USD, P(above strike) in 0–1), ascending strikes.
    """
    if len(strikes_probs) < 2:
        return None
    strikes = [float(s) for s, _ in strikes_probs]
    ps = [float(p) for _, p in strikes_probs]
    # Guard against inverted / noisy books.
    for i in range(1, len(ps)):
        if ps[i] > ps[i - 1]:
            ps[i] = ps[i - 1]

    step = strikes[1] - strikes[0]
    if step <= 0:
        step = 0.1
    lo_bound = max(0.0, strikes[0] - step)
    hi_bound = strikes[-1] + step

    masses: list[tuple[float, float]] = []
    masses.append(((lo_bound + strikes[0]) / 2.0, max(0.0, 1.0 - ps[0])))
    for i in range(len(strikes) - 1):
        mid = (strikes[i] + strikes[i + 1]) / 2.0
        masses.append((mid, max(0.0, ps[i] - ps[i + 1])))
    masses.append(((strikes[-1] + hi_bound) / 2.0, max(0.0, ps[-1])))

    tot = sum(m for _, m in masses) or 1.0
    masses = [(x, m / tot) for x, m in masses]

    trim = max(0.0, min(0.45, float(trim)))
    band_lo, band_hi = trim, 1.0 - trim
    cum = 0.0
    kept: list[tuple[float, float]] = []
    for x, m in masses:
        a, b = cum, cum + m
        cum = b
        o_lo = max(a, band_lo)
        o_hi = min(b, band_hi)
        if o_hi > o_lo:
            kept.append((x, o_hi - o_lo))
    w = sum(m for _, m in kept) or 1.0
    return round(sum(x * m for x, m in kept) / w, 4)


def _clob_daily(token_id: str) -> dict[str, float]:
    """date → yes prob 0–1 from CLOB history."""
    by_day: dict[str, float] = {}
    for interval, fidelity in (("max", 1440), ("1m", 1440), ("1w", 60)):
        qs = urlencode(
            {"market": token_id, "interval": interval, "fidelity": fidelity}
        )
        try:
            body = _get_json(f"{CLOB}/prices-history?{qs}")
        except Exception:
            continue
        rows = body.get("history") or []
        if not rows:
            continue
        for row in rows:
            ts = row.get("t")
            p = row.get("p")
            if ts is None or p is None:
                continue
            day = datetime.fromtimestamp(int(ts), tz=timezone.utc).date().isoformat()
            by_day[day] = float(p)
        if by_day:
            break
        time.sleep(0.15)
    return by_day


def reconstruct_pirp_history(
    ladder: list[dict[str, Any]],
    *,
    min_strikes: int = 4,
) -> list[dict[str, Any]]:
    """Rebuild daily PIRP from per-strike CLOB paths where enough strikes print."""
    per_strike: list[tuple[float, dict[str, float]]] = []
    for row in ladder:
        yes = row.get("yes_price")
        tid = row.get("token_id")
        if tid is None:
            continue
        hist = _clob_daily(str(tid))
        # Ensure today live mid is present when gamma has a price.
        if yes is not None:
            today = datetime.now(timezone.utc).date().isoformat()
            hist[today] = float(yes)
        if hist:
            per_strike.append((float(row["strike"]), hist))
        time.sleep(0.12)

    if len(per_strike) < min_strikes:
        return []

    all_days: set[str] = set()
    for _, hist in per_strike:
        all_days.update(hist)
    pts: list[dict[str, Any]] = []
    for day in sorted(all_days):
        pairs: list[tuple[float, float]] = []
        for strike, hist in per_strike:
            if day in hist:
                pairs.append((strike, hist[day]))
        if len(pairs) < min_strikes:
            continue
        pairs.sort(key=lambda t: t[0])
        pirp = pirp_from_ladder(pairs)
        if pirp is None:
            continue
        pts.append({"date": day, "value": pirp})
    return pts


def points_from_history(path: Path) -> list[dict[str, Any]]:
    return pmlib.points_from_history(path)


def fetch_front_month_pirp(
    chip: str,
    *,
    history_path: Path | None = None,
    meta_path: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Resolve front-month ladder, compute live PIRP, merge CLOB + local history."""
    event = resolve_front_month_event(chip)
    slug = str(event.get("slug") or "")
    ladder = ladder_from_event(event)
    live_pairs = [
        (float(r["strike"]), float(r["yes_price"]))
        for r in ladder
        if r.get("yes_price") is not None and not r.get("closed")
    ]
    if len(live_pairs) < 2:
        # Fall back to including closed strikes with prices.
        live_pairs = [
            (float(r["strike"]), float(r["yes_price"]))
            for r in ladder
            if r.get("yes_price") is not None
        ]
    live_pirp = pirp_from_ladder(live_pairs)
    if live_pirp is None:
        raise RuntimeError(f"could not compute PIRP for {slug}")

    by_day: dict[str, float] = {}
    if history_path is not None:
        for p in points_from_history(history_path):
            by_day[p["date"]] = float(p["value"])

    for p in reconstruct_pirp_history(ladder):
        by_day[p["date"]] = float(p["value"])

    today = datetime.now(timezone.utc).date().isoformat()
    by_day[today] = float(live_pirp)

    prior_slug = None
    if meta_path is not None and meta_path.exists():
        try:
            prior = json.loads(meta_path.read_text(encoding="utf-8"))
            prior_slug = prior.get("event_slug")
        except Exception:
            prior = {}
    else:
        prior = {}

    rolled = bool(prior_slug and prior_slug != slug)

    mm: dict[str, Any] = {
        "chip": chip.strip().lower(),
        "event_slug": slug,
        "event_title": event.get("title"),
        "end_date": event.get("endDate"),
        "pirp": live_pirp,
        "n_strikes": len(live_pairs),
        "strikes": [s for s, _ in live_pairs],
        "url": f"https://polymarket.com/event/{slug}",
        "rolled": rolled,
        "prior_event_slug": prior_slug,
        "source": "polymarket",
        "as_of_semantics": "vendor_as_of",
    }

    if history_path is not None and by_day:
        history_path.parent.mkdir(parents=True, exist_ok=True)
        fetched_at = datetime.now(timezone.utc).isoformat()
        lines = []
        for d in sorted(by_day):
            row: dict[str, Any] = {
                "date": d,
                "value": round(float(by_day[d]), 4),
            }
            if d == today:
                row.update(
                    {
                        "fetched_at": fetched_at,
                        "event_slug": slug,
                        "source": "polymarket",
                    }
                )
            lines.append(json.dumps(row, separators=(",", ":")))
        history_path.write_text(
            "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
        )

    if meta_path is not None:
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        slim = {
            "resolved_at": datetime.now(timezone.utc).isoformat(),
            "event_slug": slug,
            "pirp": live_pirp,
            "chip": mm["chip"],
            "url": mm["url"],
            "rolled": rolled,
            "prior_event_slug": prior_slug,
        }
        meta_path.write_text(json.dumps(slim, indent=2) + "\n", encoding="utf-8")

    pts = [{"date": d, "value": round(by_day[d], 4)} for d in sorted(by_day)]
    return pts, mm
