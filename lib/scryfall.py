"""Scryfall Magic: The Gathering official API — physical set & collector drop cadence.

Public endpoint (no API key):
    GET https://api.scryfall.com/sets

Aggregates physical (non-digital) MTG releases by calendar quarter:
- ``major_sets``: expansion, commander, masters, draft_innovation, core, funny
- ``collector_drops``: box (incl. Secret Lair), masterpiece, promo, memorabilia
"""

from __future__ import annotations

import json
import urllib.request
from collections import Counter
from datetime import date

UA = "mosaicbot_themedata/0.1 (+lib.scryfall; research read-only)"
API = "https://api.scryfall.com/sets"

MAJOR_TYPES = frozenset(
    {"expansion", "commander", "masters", "draft_innovation", "core", "funny"}
)
COLLECTOR_DROP_TYPES = frozenset({"box", "masterpiece", "promo", "memorabilia"})

_Q_END = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}


def _all_sets(timeout: int = 30) -> list[dict]:
    req = urllib.request.Request(
        API, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return list(payload.get("data") or [])


def _quarter_end_for(iso_date: str) -> str:
    y = int(iso_date[:4])
    m = int(iso_date[5:7])
    q = (m - 1) // 3 + 1
    return f"{y:04d}-{_Q_END[q]}"


def fetch_quarterly_release_counts(
    *,
    start_year: int = 2017,
    include_current_quarter: bool = False,
) -> dict[str, list[dict[str, float]]]:
    """Return quarterly counts for ``major_sets`` and ``collector_drops``."""
    sets = _all_sets()
    today = date.today()
    cur_q = (today.month - 1) // 3 + 1
    cur_q_end = f"{today.year:04d}-{_Q_END[cur_q]}"

    major = Counter()
    drops = Counter()

    for s in sets:
        if s.get("digital"):
            continue
        rel = str(s.get("released_at") or "").strip()[:10]
        if len(rel) < 10:
            continue
        y = int(rel[:4])
        if y < start_year:
            continue
        q_end = _quarter_end_for(rel)
        if not include_current_quarter and q_end >= cur_q_end:
            continue
        if q_end > cur_q_end:
            continue
        st = str(s.get("set_type") or "").strip().lower()
        if st in MAJOR_TYPES:
            major[q_end] += 1
        elif st in COLLECTOR_DROP_TYPES:
            drops[q_end] += 1

    # Generate continuous quarterly grid from start_year-03-31 up to last completed quarter
    grid: list[str] = []
    for y in range(start_year, today.year + 1):
        for q in (1, 2, 3, 4):
            qe = f"{y:04d}-{_Q_END[q]}"
            if not include_current_quarter and qe >= cur_q_end:
                break
            if qe > cur_q_end:
                break
            grid.append(qe)

    return {
        "major_sets": [{"date": d, "value": float(major[d])} for d in grid],
        "collector_drops": [{"date": d, "value": float(drops[d])} for d in grid],
    }
