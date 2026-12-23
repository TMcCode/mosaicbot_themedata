#!/usr/bin/env python3
"""Attach top-card price series to related themes + tickers (idempotent).

Series live in the ``adult_collectibles`` pack (PriceCharting). Tickers are
attached under a theme they already belong to so no ticker gains new theme
membership. Run after ``_wire_card_price_baskets.py``.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = "adult_collectibles"

AC = ("Consumer Behavior '25: Adult Collectibles & Kidulting", "consumer-behavior-25-adult-collectibles-kidulting")
BCG = ("Toys & Hobbies '25: Board & Card Games", "toys-hobbies-25-board-card-games")
VG = ("Video Games '25: Premium PC & Console Publishers", "video-games-25-premium-pc-console-publishers")

# Theme-scope (rebased indices only; medians stay on Adult Collectibles).
THEME_SERIES: list[tuple[tuple[str, str], str]] = [
    (BCG, "pc_mtg_power9_raw_index"),
    (BCG, "pc_mtg_modern_raw_index"),
    (BCG, "pc_ygo_lob_psa10_index"),
    (BCG, "pc_onepiece_psa10_index"),
    (BCG, "pc_pkmn_modern_psa10_index"),
]

# Ticker-scope: (ticker, theme, series_key)
GRADED_BROAD = [
    "pc_pkmn_vintage_psa10_index",
    "pc_pkmn_modern_psa10_index",
    "pc_sports_psa10_index",
    "pc_psa10_grading_multiplier",
]
TICKER_SERIES: list[tuple[str, tuple[str, str], str]] = [
    ("HAS", BCG, "pc_mtg_power9_raw_index"),
    ("HAS", BCG, "pc_mtg_power9_raw_median_usd"),
    ("HAS", BCG, "pc_mtg_modern_raw_index"),
    ("HAS", BCG, "pc_mtg_modern_raw_median_usd"),
    ("7832.T", BCG, "pc_onepiece_psa10_index"),
    ("7832.T", BCG, "pc_onepiece_psa10_median_usd"),
    ("9766.T", BCG, "pc_ygo_lob_psa10_index"),
    ("9766.T", BCG, "pc_ygo_lob_psa10_median_usd"),
    ("7974.T", VG, "pc_pkmn_vintage_psa10_index"),
    ("7974.T", VG, "pc_pkmn_modern_psa10_index"),
    ("7974.T", VG, "pc_pkmn_modern_raw_index"),
] + [(t, AC, k) for t in ("EBAY", "GME") for k in GRADED_BROAD]

# Board recipes added to the Board & Card Games theme board.
BCG_BOARD_MULTI = {
    "chart_type": "multi_line",
    "metric": "level",
    "series_keys": ["pc_mtg_modern_raw_index", "pc_pkmn_modern_psa10_index"],
    "display_name": "Modern chase card price indices: Magic: The Gathering vs. Pokemon PSA 10 (2022=100)",
    "why_it_matters": "Compares resale momentum of Magic: The Gathering chase singles against graded Pokemon to show whether card-game collector demand is broad or concentrated in one franchise.",
}
BCG_BOARD_SINGLES = [
    "pc_mtg_power9_raw_index",
    "pc_ygo_lob_psa10_index",
    "pc_onepiece_psa10_index",
]


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p: Path, d) -> None:
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    cat = {s["key"]: s for s in _load(ROOT / "config" / f"{PACK}_catalog.json")["series"]}
    wanted = {k for _, k in THEME_SERIES} | {k for _, _, k in TICKER_SERIES}
    missing = sorted(k for k in wanted if k not in cat)
    if missing:
        raise SystemExit(f"series not in {PACK} catalog: {missing}")

    ap = ROOT / "config" / "series_attachments.json"
    att = _load(ap)
    rows = att["attachments"] if isinstance(att, dict) and "attachments" in att else att
    have = {(r.get("scope"), r.get("theme_slug"), r.get("ticker"), r.get("series_key")) for r in rows}
    added = 0

    for (theme, slug), key in THEME_SERIES:
        sig = ("theme", slug, None, key)
        if sig in have:
            continue
        rows.append({"scope": "theme", "theme": theme, "theme_slug": slug, "ticker": None, "series_key": key, "pack": PACK})
        added += 1
    for ticker, (theme, slug), key in TICKER_SERIES:
        sig = ("ticker", slug, ticker, key)
        if sig in have:
            continue
        rows.append({"scope": "ticker", "theme": theme, "theme_slug": slug, "ticker": ticker, "series_key": key, "pack": PACK})
        added += 1
    _save(ap, att)

    # Board & Card Games theme board
    bp = ROOT / "config" / "default_boards.json"
    boards = _load(bp)
    adult = next(b for b in boards["boards"] if b["theme_slug"] == AC[1] and not b.get("ticker"))
    why = {r["series_key"]: r["why_it_matters"] for r in adult["recipes"] if r.get("series_key")}
    bcg = next(b for b in boards["boards"] if b["theme_slug"] == BCG[1] and not b.get("ticker"))
    existing = json.dumps(bcg["recipes"])
    new: list[dict] = []
    if json.dumps(BCG_BOARD_MULTI["series_keys"])[1:-1] not in existing:
        new.append(BCG_BOARD_MULTI)
    for key in BCG_BOARD_SINGLES:
        if f'"{key}"' not in existing:
            new.append({"chart_type": "line", "metric": "level", "series_key": key, "why_it_matters": why[key]})
    bcg["recipes"].extend(new)
    _save(bp, boards)
    print(f"attachments +{added}; BCG board recipes +{len(new)}")


if __name__ == "__main__":
    main()
