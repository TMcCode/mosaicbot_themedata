"""TCGdex official GraphQL client for physical Pokemon TCG quarterly release cadence.

Single GraphQL call to ``https://api.tcgdex.net/v2/graphql`` returns all 220+
Pokemon TCG sets with release dates and total card counts (including secret rares).
Excludes digital-only ``tcgp`` (Pokemon TCG Pocket mobile app) so the series
cleanly tracks physical card printing & set-drop velocity.
"""

from __future__ import annotations

import json
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any

UA = "mosaicbot_themedata/0.1 (+tcgdex; research read-only)"
_ENDPOINT = "https://api.tcgdex.net/v2/graphql"
_QUERY = "{ sets { id name releaseDate cardCount { official total } serie { id name } } }"


def _quarter_end(iso_date: str) -> str | None:
    try:
        d = date.fromisoformat(str(iso_date)[:10])
    except ValueError:
        return None
    q = (d.month - 1) // 3 + 1
    end_md = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}[q]
    return f"{d.year:04d}-{end_md}"


def _last_completed_quarter_end(today: date | None = None) -> str:
    d = today or datetime.now(timezone.utc).date()
    q = (d.month - 1) // 3 + 1
    if q == 1:
        return f"{d.year - 1:04d}-12-31"
    prev_md = {2: "03-31", 3: "06-30", 4: "09-30"}[q]
    return f"{d.year:04d}-{prev_md}"


def fetch_quarterly_release_cadence(
    *, start_year: int = 2017
) -> dict[str, list[dict[str, float]]]:
    """Return ``{'sets_released': [...], 'cards_printed': [...]}`` by calendar quarter."""
    req = urllib.request.Request(
        _ENDPOINT,
        data=json.dumps({"query": _QUERY}).encode("utf-8"),
        headers={"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    sets = (payload.get("data") or {}).get("sets") or []

    cutoff_end = _last_completed_quarter_end()
    min_q = f"{int(start_year):04d}-03-31"

    sets_by_q: dict[str, int] = defaultdict(int)
    cards_by_q: dict[str, int] = defaultdict(int)

    for s in sets:
        serie_id = str(((s.get("serie") or {}).get("id")) or "").strip().lower()
        if serie_id == "tcgp":
            continue  # Exclude mobile-only Pokemon TCG Pocket
        rd = s.get("releaseDate")
        if not rd:
            continue
        qe = _quarter_end(str(rd))
        if not qe or qe < min_q or qe > cutoff_end:
            continue
        cc = s.get("cardCount") or {}
        total_cards = int(cc.get("total") or cc.get("official") or 0)
        sets_by_q[qe] += 1
        cards_by_q[qe] += total_cards

    # Ensure continuous quarterly grid from start_year-Q1 through cutoff_end
    y0 = int(start_year)
    y1 = int(cutoff_end[:4])
    grid: list[str] = []
    for y in range(y0, y1 + 1):
        for md in ("03-31", "06-30", "09-30", "12-31"):
            q_d = f"{y:04d}-{md}"
            if min_q <= q_d <= cutoff_end:
                grid.append(q_d)

    return {
        "sets_released": [{"date": d, "value": float(sets_by_q.get(d, 0))} for d in grid],
        "cards_printed": [{"date": d, "value": float(cards_by_q.get(d, 0))} for d in grid],
    }
