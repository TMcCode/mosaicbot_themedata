"""Pack-job helpers for Kalshi: auto-roll, chart reset, drop if no successor.

Catalog fields:
  - ``kalshi_series`` (required)
  - ``kalshi_ticker`` preferred pin (updated on roll)
  - ``kalshi_strike`` optional ``T5.8``-style (normalized into match)
  - ``kalshi_match`` optional ticker substring that must survive year rollover.
    Use ``\"*\"`` / ``\"ANY\"`` for annual series-level yes/no contracts
    (``KXPRICEINCREASESPOTIFY-26B`` → ``…-27B``): any open market on the
    series; farthest ``close_time`` wins once the preferred pin expires.
  - ``kalshi_ladder`` if true, band-retarget across sibling strikes that share
    a family prefix (e.g. ``MAU-820000000`` → ``MAU-830000000``). Stays on
    the pin while yes-mid is inside ``kalshi_atm_band`` (default 15–85%);
    after ``kalshi_atm_patience`` outside runs (default 2), picks the open
    sibling closest to 50% (OI/volume tie-break). Retarget archives + resets
    like a year roll — does not stitch odds across strikes.
  - ``kalshi_ladder_family`` optional override (default: infer from match)
  - ``kalshi_auto_roll`` default True
  - ``kalshi_stitch_periods`` if true, same-``match`` period rolls (e.g. monthly
    credit-card spend ``…-05JAN27B-T100`` → ``…-05FEB27B-T100``) **append** the
    prior path instead of chart reset. Ladder strike retargets still reset.
  - ``kalshi_chain_settled`` if true, backfill from settled markets on the same
    series+match (oldest → newest) before the live contract — one-time depth.

If no open successor matches, raises so the pack omits the series (page drop).
On roll: archives prior contract offline and resets live history to the new ticker
unless ``kalshi_stitch_periods`` (period roll only).
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from lib import kalshi as kalshilib
from lib import r2 as r2lib

_DATE_PART = re.compile(r"^\d{2}[A-Z]{3}\d{0,2}$")  # 26NOV / 26NOV02 / 27FEB28
# Kalshi reporting-period event tokens (credit-card spend, arrays): 26DEC07, 05JAN27B
_KALSHI_PERIOD_EVENT = re.compile(r"^\d{2}[A-Z]{3}\d{2}[A-Z]?$")
_YEAR = re.compile(r"^20\d{2}$")
_YY = re.compile(r"^\d{2}$")
# Annual event suffix: bare YY (26) or YY + letter variant (26B / 27A).
_YY_EVENT = re.compile(r"^\d{2}[A-Z]?$")
_DATE_PREFIX = re.compile(r"^\d{2}[A-Z]{3}")  # 26NOV glued onto ECVOL / CUST…
_NUMERIC_STRIKE = re.compile(r"^\d+(\.\d+)?$")
_PRETTY_M = re.compile(r"\d+M")


def infer_roll_match(series_ticker: str, market_ticker: str) -> str | None:
    """Derive a year-stable ticker fragment for matching the next contract.

    Year-only suffixes (``26``, ``26B``) are dropped so annual series like
    ``KXPRICEINCREASESPOTIFY-26B`` → ``…-27B`` still resolve. Empty result
    means any open market on the series (farthest close_time wins).
    """
    series = str(series_ticker or "").strip().upper()
    ticker = str(market_ticker or "").strip().upper()
    if not ticker:
        return None
    rest = ticker
    if series and ticker.startswith(series):
        rest = ticker[len(series) :].lstrip("-")
    kept: list[str] = []
    for part in rest.split("-"):
        if not part:
            continue
        if (
            _DATE_PART.fullmatch(part)
            or _KALSHI_PERIOD_EVENT.fullmatch(part)
            or _YEAR.fullmatch(part)
            or _YY.fullmatch(part)
            or _YY_EVENT.fullmatch(part)
        ):
            continue
        stripped = _DATE_PREFIX.sub("", part)
        if stripped:
            kept.append(stripped)
    return "-".join(kept) if kept else None


def resolve_match(meta: dict[str, Any]) -> str | None:
    """Explicit ticker match wins; else strike; else infer from preferred ticker.

    Prefer ``kalshi_match`` (e.g. ``COMP-6`` / ``TXGRW-0``) over strike so
    decimal siblings like ``COMP-6.5`` are not selected via subtitle ``Above 6%``.
    ``kalshi_match`` of ``*`` / ``ANY`` / ``SERIES`` means any open market
    (annual series roll). Inferred year-only suffixes (``26``, ``26B``) also
    yield ``None`` so those contracts roll without a catalog edit.
    """
    explicit = str(meta.get("kalshi_match") or "").strip().upper()
    if explicit in ("*", "ANY", "SERIES"):
        return None
    if explicit:
        return explicit
    strike = meta.get("kalshi_strike")
    if strike not in (None, ""):
        return kalshilib._norm_strike(strike)
    series = str(meta.get("kalshi_series") or "").strip()
    ticker = str(meta.get("kalshi_ticker") or "").strip()
    return infer_roll_match(series, ticker)


_T_STRIKE = re.compile(r"^T\d+(\.\d+)?$")
# Kalshi index ladders encode decimals as ``P``: ``T100P5`` = above 100.5
_KALSHI_T_INDEX = re.compile(r"^T\d+(?:P\d+)?$")


def _is_t_index_fragment(frag: str) -> bool:
    f = str(frag or "").strip().upper()
    return bool(_T_STRIKE.fullmatch(f) or _KALSHI_T_INDEX.fullmatch(f))


def ladder_family(match: str | None) -> str | None:
    """``MAU-820000000`` → ``MAU``; ``COMP-6`` → ``COMP``; ``T7.25`` → ``T``."""
    m = str(match or "").strip().upper()
    if not m or m in ("*", "ANY", "SERIES"):
        return None
    if _is_t_index_fragment(m):
        return "T"
    parts = [p for p in m.split("-") if p]
    if len(parts) >= 2 and _NUMERIC_STRIKE.fullmatch(parts[-1]):
        return "-".join(parts[:-1])
    return None


def parse_atm_band(meta: dict[str, Any]) -> tuple[float, float]:
    raw = meta.get("kalshi_atm_band")
    lo, hi = 0.15, 0.85
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        try:
            lo, hi = float(raw[0]), float(raw[1])
        except (TypeError, ValueError):
            pass
    if lo > hi:
        lo, hi = hi, lo
    return max(0.0, min(lo, 1.0)), max(0.0, min(hi, 1.0))


def _fragment_in_family(frag: str | None, family: str) -> bool:
    if not frag or not family:
        return False
    f = frag.upper()
    fam = family.upper()
    if fam in ("T", "TSTRIKE"):
        return _is_t_index_fragment(f)
    if f == fam:
        return True
    if not f.startswith(fam + "-"):
        return False
    rest = f[len(fam) + 1 :]
    first = rest.split("-", 1)[0]
    return bool(_NUMERIC_STRIKE.fullmatch(first))


def pick_atm_ladder_market(
    markets: list[dict[str, Any]],
    *,
    series_ticker: str,
    family: str,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    """Open sibling closest to 50% yes-mid; tie-break higher OI then volume."""
    series = str(series_ticker or "").strip().upper()
    fam = str(family or "").strip().upper()
    if not series or not fam:
        return None
    live = [m for m in markets if not kalshilib.market_close_passed(m, now=now)]
    if not live:
        live = list(markets)
    scored: list[tuple[float, float, float, dict[str, Any]]] = []
    for m in live:
        frag = infer_roll_match(series, str(m.get("ticker") or ""))
        if not _fragment_in_family(frag, fam):
            continue
        mid = kalshilib._market_mid(m)
        if mid is None:
            continue
        try:
            oi = float(m.get("open_interest_fp") or m.get("open_interest") or 0.0)
        except (TypeError, ValueError):
            oi = 0.0
        try:
            vol = float(m.get("volume_fp") or m.get("volume") or 0.0)
        except (TypeError, ValueError):
            vol = 0.0
        scored.append((abs(float(mid) - 0.5), -oi, -vol, m))
    if not scored:
        return None
    scored.sort(key=lambda row: (row[0], row[1], row[2]))
    return scored[0][3]


def _pretty_ladder_strike(match: str | None) -> str | None:
    m = str(match or "").strip().upper()
    parts = m.split("-")
    if len(parts) < 2 or not _NUMERIC_STRIKE.fullmatch(parts[-1]):
        return None
    n = float(parts[-1])
    if n >= 1_000_000 and abs(n % 1_000_000) < 1e-9:
        return f"{int(n // 1_000_000)}M"
    if n == int(n):
        return f"{int(n):,}"
    return str(parts[-1])


def _refresh_strike_labels(
    row: dict[str, Any], *, old_match: str | None, new_match: str | None
) -> bool:
    new_pretty = _pretty_ladder_strike(new_match)
    if not new_pretty:
        return False
    old_pretty = _pretty_ladder_strike(old_match)
    changed = False
    for field in ("display_name", "short_name", "label", "official_name"):
        val = row.get(field)
        if not isinstance(val, str) or not val:
            continue
        updated = val
        if old_pretty and old_pretty in updated:
            updated = updated.replace(old_pretty, new_pretty)
        elif _PRETTY_M.search(updated) and new_pretty.endswith("M"):
            updated = _PRETTY_M.sub(new_pretty, updated, count=1)
        if updated != val:
            row[field] = updated
            changed = True
    return changed


def maybe_ladder_retarget(
    meta: dict[str, Any],
    *,
    series_ticker: str,
    match: str | None,
    preferred_ticker: str | None,
    prior_meta: dict[str, Any],
    now: datetime | None = None,
) -> tuple[str | None, str | None, dict[str, Any]]:
    """Band-retarget ladder strikes; returns (match, preferred, state)."""
    state: dict[str, Any] = {
        "atm_outside_streak": int(prior_meta.get("atm_outside_streak") or 0),
        "ladder_retarget": False,
    }
    if not meta.get("kalshi_ladder"):
        return match, preferred_ticker, state

    family = (
        str(meta.get("kalshi_ladder_family") or "").strip().upper()
        or ladder_family(match)
    )
    if not family:
        return match, preferred_ticker, state

    lo, hi = parse_atm_band(meta)
    patience = max(1, int(meta.get("kalshi_atm_patience") or 2))
    streak = int(prior_meta.get("atm_outside_streak") or 0)
    state["ladder_family"] = family

    open_mkts = kalshilib.list_series_markets(series_ticker, status="open")
    active = [
        m
        for m in open_mkts
        if str(m.get("status") or "").lower() in ("", "open", "active", "initialized")
    ]
    if not active:
        active = open_mkts
    live = [m for m in active if not kalshilib.market_close_passed(m, now=now)]
    if not live:
        live = active

    current: dict[str, Any] | None = None
    pref = str(preferred_ticker or "").strip().upper()
    if pref:
        for m in live:
            if str(m.get("ticker") or "").upper() == pref:
                current = m
                break
    if current is None and match:
        matched = [m for m in live if kalshilib.market_matches_roll(m, match)]
        if matched:
            matched.sort(
                key=lambda m: str(m.get("close_time") or m.get("expiration_time") or ""),
                reverse=True,
            )
            current = matched[0]

    mid = kalshilib._market_mid(current) if current is not None else None
    state["atm_mid"] = mid

    if current is None:
        should_retarget = True
    elif mid is None:
        should_retarget = False
    elif mid < lo or mid > hi:
        streak += 1
        should_retarget = streak >= patience
    else:
        streak = 0
        should_retarget = False
    state["atm_outside_streak"] = streak

    if not should_retarget:
        return match, preferred_ticker, state

    atm = pick_atm_ladder_market(
        live, series_ticker=series_ticker, family=family, now=now
    )
    if atm is None:
        return match, preferred_ticker, state

    new_ticker = str(atm.get("ticker") or "").strip()
    if not new_ticker:
        return match, preferred_ticker, state
    if current is not None and new_ticker.upper() == str(current.get("ticker") or "").upper():
        state["atm_outside_streak"] = 0
        return match, preferred_ticker, state

    new_match = infer_roll_match(series_ticker, new_ticker) or match
    state["ladder_retarget"] = True
    state["atm_outside_streak"] = 0
    state["atm_from"] = match
    state["atm_to"] = new_match
    return new_match, new_ticker, state


def _history_path(out_dir: Path, series_key: str) -> Path:
    return out_dir / f"{series_key}_kalshi_history.jsonl"


def _meta_path(out_dir: Path, series_key: str) -> Path:
    return out_dir / f"{series_key}_kalshi_meta.json"


def load_history(out_dir: Path, series_key: str, r2_prefix: str) -> list[dict[str, Any]]:
    path = _history_path(out_dir, series_key)
    rows: list[dict[str, Any]] = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
        return rows
    try:
        raw = r2lib.get_bytes(f"{r2_prefix}/{series_key}_kalshi_history.jsonl")
        if raw:
            for line in raw.decode("utf-8").splitlines():
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    except Exception:
        pass
    return rows


def write_history(
    out_dir: Path,
    series_key: str,
    r2_prefix: str,
    points: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = _history_path(out_dir, series_key)
    path.write_text(
        "".join(
            json.dumps({"date": p["date"], "value": p["value"]}, separators=(",", ":"))
            + "\n"
            for p in points
        ),
        encoding="utf-8",
    )
    try:
        r2lib.put_bytes(
            f"{r2_prefix}/{series_key}_kalshi_history.jsonl",
            path.read_bytes(),
            content_type="application/x-ndjson",
        )
    except Exception:
        pass


def load_meta(out_dir: Path, series_key: str, r2_prefix: str) -> dict[str, Any]:
    path = _meta_path(out_dir, series_key)
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    try:
        remote = r2lib.get_json(f"{r2_prefix}/{series_key}_kalshi_meta.json")
        if isinstance(remote, dict):
            return remote
    except Exception:
        pass
    return {}


def write_meta(
    out_dir: Path,
    series_key: str,
    r2_prefix: str,
    meta: dict[str, Any],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    slim = {
        k: meta.get(k)
        for k in (
            "resolved_ticker",
            "prior_ticker",
            "strike",
            "match",
            "rolled",
            "title",
            "close_time",
            "status",
            "fetched_at",
            "atm_outside_streak",
            "ladder_family",
            "atm_mid",
            "ladder_retarget",
        )
        if meta.get(k) is not None
    }
    path = _meta_path(out_dir, series_key)
    path.write_text(json.dumps(slim, indent=2) + "\n", encoding="utf-8")
    try:
        r2lib.put_json(f"{r2_prefix}/{series_key}_kalshi_meta.json", slim)
    except Exception:
        pass


def archive_contract(
    out_dir: Path,
    series_key: str,
    r2_prefix: str,
    *,
    ticker: str,
    points: list[dict[str, Any]],
) -> None:
    if not ticker or not points:
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", ticker)
    path = out_dir / f"{series_key}_kalshi_archive_{safe}.jsonl"
    path.write_text(
        "".join(
            json.dumps({"date": p["date"], "value": p["value"]}, separators=(",", ":"))
            + "\n"
            for p in points
        ),
        encoding="utf-8",
    )
    try:
        r2lib.put_bytes(
            f"{r2_prefix}/{series_key}_kalshi_archive_{safe}.jsonl",
            path.read_bytes(),
            content_type="application/x-ndjson",
        )
    except Exception:
        pass


def persist_catalog_ticker(
    catalog_path: Path | None,
    series_key: str,
    ticker: str,
    *,
    match: str | None = None,
    old_match: str | None = None,
) -> None:
    if not catalog_path or not catalog_path.exists() or not ticker:
        return
    cat = json.loads(catalog_path.read_text(encoding="utf-8"))
    changed = False
    for row in cat.get("series") or []:
        if row.get("key") != series_key:
            continue
        if str(row.get("kalshi_ticker") or "") != ticker:
            row["kalshi_ticker"] = ticker
            changed = True
        if match and str(row.get("kalshi_match") or "").upper() != str(match).upper():
            prev = str(row.get("kalshi_match") or "") or old_match
            row["kalshi_match"] = match
            changed = True
            if _refresh_strike_labels(row, old_match=prev, new_match=match):
                changed = True
        break
    if changed:
        catalog_path.write_text(json.dumps(cat, indent=2) + "\n", encoding="utf-8")


def stamp_contract_close(meta: dict[str, Any], mm: dict[str, Any]) -> None:
    """Copy Kalshi close onto catalog meta for ``series_shell`` / chart caption."""
    ct = mm.get("close_time") or mm.get("expiration_time")
    if not ct:
        return
    day = str(ct)[:10]
    if len(day) == 10 and day[4] == "-" and day[7] == "-":
        meta["contract_close"] = day


def _until_or_day_before_first(
    explicit: str | None, live_pts: list[dict[str, Any]]
) -> str:
    until = str(explicit or "").strip()[:10]
    if len(until) == 10:
        return until
    if live_pts:
        first = str(live_pts[0].get("date") or "")[:10]
        if len(first) == 10:
            from datetime import date, timedelta

            try:
                return (date.fromisoformat(first) - timedelta(days=1)).isoformat()
            except ValueError:
                return ""
    return ""


def _merge_chain_segment(
    live_pts: list[dict[str, Any]],
    pred_pts: list[dict[str, Any]],
    *,
    until: str,
    pred_label: str,
    out_dir: Path | None = None,
    r2_prefix: str | None = None,
    series_key: str | None = None,
) -> tuple[list[dict[str, Any]], str]:
    pred = [
        {"date": str(p["date"])[:10], "value": float(p["value"])}
        for p in pred_pts
        if str(p.get("date") or "")[:10] <= until
    ]
    live = [
        {"date": str(p["date"])[:10], "value": float(p["value"])}
        for p in live_pts
        if str(p.get("date") or "")[:10] > until
    ]
    if not pred:
        return live_pts, f"chain empty before {until} for {pred_label}"
    if out_dir is not None and r2_prefix and series_key:
        try:
            archive_contract(
                out_dir,
                series_key,
                r2_prefix,
                ticker=pred_label.replace(":", "_")[:80],
                points=pred,
            )
        except Exception:
            pass
    note = (
        f"chained {pred_label} through {until} "
        f"({len(pred)} pts) + live ({len(live)} pts)"
    )
    return pred + live, note


def chain_settled_periods(
    live_pts: list[dict[str, Any]],
    meta: dict[str, Any],
    *,
    resolved_ticker: str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Prepend settled markets on the same series+match (credit-card spend periods)."""
    if not meta.get("kalshi_chain_settled"):
        return live_pts, None
    series_t = str(meta.get("kalshi_series") or "").strip()
    match = resolve_match(meta)
    if not series_t:
        return live_pts, None
    lookback = int(meta.get("kalshi_chain_lookback_days") or 900)
    live_ticker = str(resolved_ticker or meta.get("kalshi_ticker") or "").strip().upper()
    settled = kalshilib.list_all_series_markets(series_t, status="settled", limit=200)
    matched = [m for m in settled if kalshilib.market_matches_roll(m, match)]
    if not matched:
        return live_pts, None

    def _event_key(m: dict[str, Any]) -> str:
        t = str(m.get("ticker") or "")
        parts = t.split("-")
        return parts[1] if len(parts) >= 3 else t

    def _sort_key(m: dict[str, Any]) -> str:
        return str(m.get("close_time") or m.get("expiration_time") or m.get("ticker") or "")

    # One representative market per reporting period (event), oldest first.
    by_event: dict[str, dict[str, Any]] = {}
    for m in matched:
        ev = _event_key(m)
        prior = by_event.get(ev)
        if prior is None or _sort_key(m) < _sort_key(prior):
            by_event[ev] = m
    events = sorted(by_event.values(), key=_sort_key)
    if live_ticker:
        events = [
            m
            for m in events
            if str(m.get("ticker") or "").upper() != live_ticker
        ]
    if not events:
        return live_pts, None

    from datetime import date, timedelta

    segments: list[tuple[str, list[dict[str, Any]]]] = []
    notes: list[str] = []
    for m in events:
        ticker = str(m.get("ticker") or "").strip()
        if not ticker:
            continue
        try:
            pred_pts, _mm = kalshilib.fetch_daily_probability(
                series_ticker=series_t,
                market_ticker=ticker,
                lookback_days=lookback,
            )
            segments.append((ticker, pred_pts))
        except Exception as e:
            notes.append(f"settled skip {ticker}: {e}")
    if not segments:
        return live_pts, None

    segments.append(("live", list(live_pts)))
    merged: list[dict[str, Any]] = []
    for i, (label, seg) in enumerate(segments):
        norm = [
            {"date": str(p["date"])[:10], "value": float(p["value"])}
            for p in seg
            if p.get("date") is not None and p.get("value") is not None
        ]
        if i + 1 < len(segments):
            nxt = segments[i + 1][1]
            next_dates = [str(p.get("date") or "")[:10] for p in nxt if p.get("date")]
            if next_dates:
                first_next = min(next_dates)
                try:
                    until = (
                        date.fromisoformat(first_next) - timedelta(days=1)
                    ).isoformat()
                except ValueError:
                    until = first_next
                norm = [p for p in norm if p["date"] <= until]
        merged.extend(norm)
        if label != "live" and norm:
            notes.append(f"settled {label} through {norm[-1]['date']} ({len(norm)} pts)")

    by_day: dict[str, float] = {}
    for p in merged:
        by_day[p["date"]] = p["value"]
    pts = [{"date": d, "value": by_day[d]} for d in sorted(by_day)]
    if len(pts) <= len(live_pts):
        return live_pts, None
    return pts, "; ".join(notes)


def chain_predecessor_history(
    live_pts: list[dict[str, Any]],
    meta: dict[str, Any],
    *,
    out_dir: Path | None = None,
    r2_prefix: str | None = None,
    series_key: str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Prepend prior market path(s), then continue with ``live_pts``.

    Applies in time order (nearest predecessor first):

    1. Kalshi ``kalshi_chain_*`` through ``kalshi_chain_until``
    2. Polymarket ``polymarket_chain_*`` through ``polymarket_chain_until``
       (falls back to ``chain_until`` when no Kalshi step is configured)

    Example Congress path: Polymarket 2024 Dem control → Kalshi CONTROL*-2026-D
    → live CONTROL*-2028-D.
    """
    notes: list[str] = []
    pts = list(live_pts)
    chain_kwargs = dict(
        out_dir=out_dir, r2_prefix=r2_prefix, series_key=series_key
    )

    chain_series = str(meta.get("kalshi_chain_series") or "").strip()
    chain_ticker = str(meta.get("kalshi_chain_ticker") or "").strip()
    if chain_series and chain_ticker:
        until = _until_or_day_before_first(
            str(meta.get("kalshi_chain_until") or meta.get("chain_until") or ""),
            pts,
        )
        if until:
            try:
                pred_pts, _mm = kalshilib.fetch_daily_probability(
                    series_ticker=chain_series,
                    market_ticker=chain_ticker,
                    lookback_days=int(
                        meta.get("kalshi_chain_lookback_days") or 900
                    ),
                )
                pts, note = _merge_chain_segment(
                    pts, pred_pts, until=until, pred_label=chain_ticker, **chain_kwargs
                )
                notes.append(note)
            except Exception as e:
                notes.append(f"chain skip {chain_ticker}: {e}")

    pm_slug = str(meta.get("polymarket_chain_event_slug") or "").strip()
    if pm_slug:
        # When both legs exist, Polymarket must stop before the Kalshi pred starts.
        until_key = (
            "polymarket_chain_until"
            if chain_series and chain_ticker
            else "chain_until"
        )
        until = _until_or_day_before_first(
            str(
                meta.get("polymarket_chain_until")
                or meta.get(until_key)
                or meta.get("chain_until")
                or ""
            ),
            pts,
        )
        if until:
            from lib import polymarket as polymarketlib

            outcome = str(meta.get("polymarket_chain_outcome") or "").strip()
            try:
                pred_pts, _mm = polymarketlib.fetch_daily_probability(
                    event_slug=pm_slug,
                    question_contains=str(
                        meta.get("polymarket_chain_question_contains") or ""
                    ).strip()
                    or None,
                    outcome_contains=outcome or None,
                    token_id=str(meta.get("polymarket_chain_token_id") or "").strip()
                    or None,
                )
                pred_label = f"polymarket:{pm_slug}:{outcome or 'yes'}"
                pts, note = _merge_chain_segment(
                    pts, pred_pts, until=until, pred_label=pred_label, **chain_kwargs
                )
                notes.append(note)
            except Exception as e:
                notes.append(f"chain skip polymarket {pm_slug}: {e}")

    if not notes:
        return live_pts, None
    return pts, "; ".join(notes)


def fetch_from_meta(
    meta: dict[str, Any],
    *,
    out_dir: Path,
    r2_prefix: str,
    catalog_path: Path | None = None,
    fetched_at: str | None = None,
    start: str | None = None,
) -> tuple[list[dict[str, Any]], str]:
    """Fetch one catalog Kalshi series. Raises if no open successor (omit series)."""
    key = str(meta.get("key") or "")
    series_t = str(meta.get("kalshi_series") or "").strip()
    ticker = str(meta.get("kalshi_ticker") or "").strip()
    auto_roll = meta.get("kalshi_auto_roll")
    if auto_roll is None:
        auto_roll = True
    auto_roll = bool(auto_roll)

    if not series_t:
        raise RuntimeError("kalshi_series required")

    if not auto_roll:
        if not ticker:
            raise RuntimeError("kalshi_ticker required when kalshi_auto_roll is false")
        pts, mm = kalshilib.fetch_daily_probability(
            series_ticker=series_t,
            market_ticker=ticker,
            lookback_days=int(meta.get("kalshi_lookback_days") or 400),
        )
        stamp_contract_close(meta, mm)
        if start:
            pts = [p for p in pts if p["date"] >= start]
        pts, settled_note = chain_settled_periods(pts, meta, resolved_ticker=ticker)
        settled_notes: list[str] = []
        if settled_note:
            settled_notes.append(settled_note)
            write_history(out_dir, key, r2_prefix, pts)
        chained, chain_note = chain_predecessor_history(
            pts,
            meta,
            out_dir=out_dir,
            r2_prefix=r2_prefix,
            series_key=key,
        )
        notes = list(settled_notes)
        if chain_note:
            pts = chained
            notes.append(chain_note)
            write_history(out_dir, key, r2_prefix, pts)
        notes.append(
            f"{key}: Kalshi {ticker} last={mm.get('last_price')} "
            f"oi={mm.get('open_interest')}"
        )
        return pts, "; ".join(notes)

    match = resolve_match(meta)
    kmeta = load_meta(out_dir, key, r2_prefix)
    prior_ticker = str(kmeta.get("resolved_ticker") or ticker or "").strip() or None
    prior_pts = load_history(out_dir, key, r2_prefix)
    prior_match = str(kmeta.get("match") or match or "").strip() or None

    match, ticker_pref, ladder_state = maybe_ladder_retarget(
        meta,
        series_ticker=series_t,
        match=match,
        preferred_ticker=ticker or None,
        prior_meta=kmeta,
    )
    if ladder_state.get("ladder_retarget") and match:
        meta["kalshi_match"] = match
    if ticker_pref:
        ticker = ticker_pref

    lookback = int(meta.get("kalshi_lookback_days") or 400)
    stitch_periods = bool(meta.get("kalshi_stitch_periods"))
    pts, mm = kalshilib.fetch_daily_probability_auto(
        series_ticker=series_t,
        strike=meta.get("kalshi_strike"),
        match=match,
        preferred_ticker=ticker or None,
        lookback_days=lookback,
        prior_ticker=prior_ticker,
        prior_points=prior_pts,
        stitch_on_roll=stitch_periods,
    )
    resolved = str(mm.get("resolved_ticker") or "")
    notes: list[str] = []
    if mm.get("rolled") or ladder_state.get("ladder_retarget"):
        ladder_roll = bool(ladder_state.get("ladder_retarget"))
        stitched_roll = bool(mm.get("stitched")) and stitch_periods and not ladder_roll
        if ladder_roll or not stitched_roll:
            archive_contract(
                out_dir,
                key,
                r2_prefix,
                ticker=str(prior_ticker or ""),
                points=list(mm.get("archived_points") or prior_pts),
            )
        if ladder_roll:
            notes.append(
                f"{key}: Kalshi ladder ATM retarget {prior_ticker} → {resolved}; "
                "chart reset (prior archived)"
            )
        elif stitched_roll:
            notes.append(
                f"{key}: Kalshi period stitch {prior_ticker} → {resolved}; "
                "history appended"
            )
        else:
            notes.append(
                f"{key}: Kalshi rolled {prior_ticker} → {resolved}; "
                "chart reset (prior archived)"
            )
        mm["rolled"] = True
    write_history(out_dir, key, r2_prefix, pts)
    if fetched_at:
        mm["fetched_at"] = fetched_at
    mm["match"] = match
    for lk in (
        "atm_outside_streak",
        "ladder_family",
        "atm_mid",
        "ladder_retarget",
        "atm_from",
        "atm_to",
    ):
        if lk in ladder_state and ladder_state.get(lk) is not None:
            mm[lk] = ladder_state[lk]
    write_meta(out_dir, key, r2_prefix, mm)
    stamp_contract_close(meta, mm)
    if resolved:
        meta["kalshi_ticker"] = resolved
        if mm.get("rolled") or ladder_state.get("ladder_retarget"):
            persist_catalog_ticker(
                catalog_path,
                key,
                resolved,
                match=match if ladder_state.get("ladder_retarget") else None,
                old_match=prior_match,
            )
    if start:
        pts = [p for p in pts if p["date"] >= start]

    settled_pts, settled_note = chain_settled_periods(
        pts, meta, resolved_ticker=resolved
    )
    if settled_note:
        pts = settled_pts
        notes.append(settled_note)
        write_history(out_dir, key, r2_prefix, pts)

    chained, chain_note = chain_predecessor_history(
        pts,
        meta,
        out_dir=out_dir,
        r2_prefix=r2_prefix,
        series_key=key,
    )
    if chain_note:
        pts = chained
        notes.append(chain_note)
        # Persist stitched path so subsequent rolls archive the chain.
        write_history(out_dir, key, r2_prefix, pts)

    streak = ladder_state.get("atm_outside_streak")
    notes.append(
        f"{key}: Kalshi auto {resolved} match={match or '*'} "
        f"rolled={mm.get('rolled')} last={mm.get('last_price')} "
        f"oi={mm.get('open_interest')}"
        + (f" atm_streak={streak}" if meta.get("kalshi_ladder") else "")
    )
    return pts, "; ".join(notes)
