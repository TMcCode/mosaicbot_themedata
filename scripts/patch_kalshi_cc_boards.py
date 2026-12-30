#!/usr/bin/env python3
"""Add theme stacked + ticker Kalshi CC monthly charts to default_boards.json."""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

_CC_LEGACY = re.compile(r"kalshi_.+_cc_(atm|index)$")

_ROOT = Path(__file__).resolve().parents[1]
_BOARDS = _ROOT / "config/default_boards.json"
_MAP = _ROOT / "config/kalshi_cc_theme_map.json"
_THEMES = _ROOT / "config/themes.json"

_BAR_THEMES = frozenset(
    {
        "payments-24-integrated-pos",
        "agentic-utilities-26-agentic-payments",
    }
)


def main() -> int:
    write = "--write" in sys.argv
    mapping = json.loads(_MAP.read_text(encoding="utf-8"))
    themes = {
        t["theme_slug"]: t["theme"]
        for t in json.loads(_THEMES.read_text(encoding="utf-8"))["themes"]
    }
    suffix = mapping.get("metric_pairs", {}).get("monthly_series_suffix", "_cc_monthly")
    atm_suffix = mapping.get("metric_pairs", {}).get("odds_series_suffix", "_cc_atm")

    by_theme: dict[str, list[dict]] = defaultdict(list)
    by_ticker: dict[tuple[str, str], dict] = {}
    for row in mapping.get("assignments") or []:
        slug = row["primary_theme_slug"]
        atm = row["series_key_atm"]
        mon = atm.replace(atm_suffix, suffix)
        by_theme[slug].append(
            {
                "mon": mon,
                "company": row.get("rationale", "")[:40],
                "ticker": row.get("ticker"),
            }
        )
        tick = row.get("ticker")
        if tick:
            by_ticker[(slug, str(tick).upper())] = {
                "theme": themes.get(slug, ""),
                "theme_slug": slug,
                "ticker": tick,
                "mon": mon,
            }

    boards = json.loads(_BOARDS.read_text(encoding="utf-8"))
    added = 0
    stripped = 0

    def _strip_legacy(recipes: list) -> list:
        nonlocal stripped
        out: list = []
        for r in recipes:
            if not isinstance(r, dict):
                out.append(r)
                continue
            sk = r.get("series_key")
            if isinstance(sk, str) and _CC_LEGACY.match(sk):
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
            "display_name": "Card spend index by merchant",
            "series_keys": mon_keys,
            "section": "primary",
            "why_it_matters": (
                "Each line is one merchant's Carbon Arc card-spend index "
                "(100 ≈ flat YoY vs last year); dashed month is an estimate."
            ),
        }
        recipes = board.setdefault("recipes", [])
        if not any(
            r.get("series_keys") == mon_keys
            and r.get("chart_type") in ("multi_line", "stacked_bar")
            for r in recipes
            if isinstance(r, dict)
        ):
            recipes.append(stack_recipe)
            added += 1

    for (slug, tick), info in by_ticker.items():
        found = False
        for board in boards.get("boards") or []:
            if (
                board.get("scope") == "ticker"
                and board.get("theme_slug") == slug
                and str(board.get("ticker") or "").upper() == tick
            ):
                found = True
                recipes = board.setdefault("recipes", [])
                mon = info["mon"]
                if any(r.get("series_key") == mon for r in recipes if isinstance(r, dict)):
                    break
                recipes.append(
                    {
                        "series_key": mon,
                        "metric": "raw",
                        "chart_type": "bar" if slug in _BAR_THEMES else "line",
                        "why_it_matters": (
                            "Monthly card-spend index: settled months plus "
                            "open-month estimate (100 ≈ flat YoY)."
                        ),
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
                            "series_key": info["mon"],
                            "metric": "raw",
                            "chart_type": "bar" if slug in _BAR_THEMES else "line",
                        }
                    ],
                }
            )
            added += 1

    print(f"board_recipes_added={added} legacy_recipes_removed={stripped}")
    if write and (added or stripped):
        _BOARDS.write_text(json.dumps(boards, indent=2) + "\n", encoding="utf-8")
        print("wrote", _BOARDS)
    elif not write:
        print("dry-run; pass --write")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())