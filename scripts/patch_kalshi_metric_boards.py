#!/usr/bin/env python3
"""Add theme multi-line + ticker monthly charts from a Kalshi Carbon metric theme map."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_BOARDS = _ROOT / "config/default_boards.json"
_THEMES = _ROOT / "config/themes.json"

_BAR_THEMES = frozenset(
    {
        "payments-24-integrated-pos",
        "agentic-utilities-26-agentic-payments",
    }
)


def patch_boards(map_path: Path, *, write: bool) -> int:
    mapping = json.loads(map_path.read_text(encoding="utf-8"))
    themes = {
        t["theme_slug"]: t["theme"]
        for t in json.loads(_THEMES.read_text(encoding="utf-8"))["themes"]
    }
    pairs = mapping.get("metric_pairs") or {}
    suffix = pairs.get("monthly_series_suffix", "_cc_monthly")
    atm_suffix = pairs.get("odds_series_suffix", "_cc_atm")
    chart = mapping.get("chart_defaults") or {}
    theme_display = chart.get(
        "theme_display_name",
        "Carbon Arc index by merchant",
    )
    theme_why = chart.get(
        "theme_why_it_matters",
        "Each line is one merchant index (100 ≈ flat YoY vs last year); "
        "dashed month is an estimate.",
    )
    ticker_why = chart.get(
        "ticker_why_it_matters",
        "Monthly index: settled months plus open-month estimate (100 ≈ flat YoY).",
    )
    legacy_re = None
    if pairs.get("legacy_board_series_re"):
        legacy_re = re.compile(str(pairs["legacy_board_series_re"]))

    by_theme: dict[str, list[dict]] = defaultdict(list)
    by_ticker: dict[tuple[str, str], dict] = {}
    for row in mapping.get("assignments") or []:
        slug = row.get("primary_theme_slug") or None
        atm = row["series_key_atm"]
        mon = atm.replace(atm_suffix, suffix)
        if slug:
            by_theme[slug].append(
                {
                    "mon": mon,
                    "ticker": row.get("ticker"),
                }
            )
        tick = row.get("ticker")
        if tick:
            key = (slug, str(tick).upper())
            info = by_ticker.setdefault(
                key,
                {
                    "theme": themes.get(slug, "") if slug else None,
                    "theme_slug": slug,
                    "ticker": tick,
                    "mons": [],
                },
            )
            if mon not in info["mons"]:
                info["mons"].append(mon)

    boards = json.loads(_BOARDS.read_text(encoding="utf-8"))
    added = 0
    stripped = 0

    def _strip_legacy(recipes: list) -> list:
        nonlocal stripped
        if not legacy_re:
            return recipes
        out: list = []
        for r in recipes:
            if not isinstance(r, dict):
                out.append(r)
                continue
            sk = r.get("series_key")
            if isinstance(sk, str) and legacy_re.match(sk):
                stripped += 1
                continue
            out.append(r)
        return out

    for board in boards.get("boards") or []:
        if board.get("recipes"):
            board["recipes"] = _strip_legacy(board["recipes"])

    for board in boards.get("boards") or []:
        slug = board.get("theme_slug")
        if not slug or slug not in by_theme:
            continue
        if board.get("scope") != "theme" or board.get("ticker"):
            continue
        members = by_theme[slug]
        mon_keys = sorted({m["mon"] for m in members})
        stack_recipe = {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": theme_display,
            "series_keys": mon_keys,
            "section": "primary",
            "why_it_matters": theme_why,
        }
        recipes = board.setdefault("recipes", [])
        existing = next(
            (
                r
                for r in recipes
                if isinstance(r, dict)
                and r.get("chart_type") in ("multi_line", "stacked_bar")
                and r.get("display_name") == theme_display
            ),
            None,
        )
        if existing is None:
            recipes.append(stack_recipe)
            added += 1
        else:
            keys = list(existing.get("series_keys") or [])
            missing = [k for k in mon_keys if k not in keys]
            if missing:
                existing["series_keys"] = keys + missing
                existing["chart_type"] = "multi_line"
                existing["metric"] = "raw"
                added += 1

    for (slug, tick), info in by_ticker.items():
        found = False
        chart_type = "bar" if slug in _BAR_THEMES else "line"
        for board in boards.get("boards") or []:
            if (
                board.get("scope") == "ticker"
                and (board.get("theme_slug") or None) == slug
                and str(board.get("ticker") or "").upper() == tick
            ):
                found = True
                recipes = board.setdefault("recipes", [])
                have = {
                    r.get("series_key")
                    for r in recipes
                    if isinstance(r, dict) and r.get("series_key")
                }
                for mon in info["mons"]:
                    if mon in have:
                        continue
                    recipes.append(
                        {
                            "series_key": mon,
                            "metric": "raw",
                            "chart_type": chart_type,
                            "why_it_matters": ticker_why,
                        }
                    )
                    added += 1
                break
        if not found:
            boards.setdefault("boards", []).append(
                {
                    "scope": "ticker",
                    "theme": info["theme"],
                    "theme_slug": slug,
                    "ticker": tick,
                    "recipes": [
                        {
                            "series_key": mon,
                            "metric": "raw",
                            "chart_type": chart_type,
                            "why_it_matters": ticker_why,
                        }
                        for mon in info["mons"]
                    ],
                }
            )
            added += 1

    print(
        f"map={map_path.name} board_recipes_added={added} legacy_recipes_removed={stripped}"
    )
    if write and (added or stripped):
        _BOARDS.write_text(json.dumps(boards, indent=2) + "\n", encoding="utf-8")
        print("wrote", _BOARDS)
    elif not write:
        print("dry-run; pass --write")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", type=Path, required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    path = args.map if args.map.is_absolute() else _ROOT / args.map
    return patch_boards(path, write=args.write)


if __name__ == "__main__":
    raise SystemExit(main())