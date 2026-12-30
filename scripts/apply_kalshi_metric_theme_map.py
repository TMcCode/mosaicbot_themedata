#!/usr/bin/env python3
"""Append series_attachments rows from a Kalshi Carbon metric theme map (dry-run default)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

_ATTACH = _ROOT / "config" / "series_attachments.json"
_THEMES = _ROOT / "config" / "themes.json"

_CC_SECONDARY_SLUGS: dict[str, list[str]] = {
    "KXWMTCC": ["agentic-utilities-26-agentic-payments"],
    "KXTGTCC": ["agentic-utilities-26-agentic-payments"],
    "KXCOSTCC": ["agentic-utilities-26-agentic-payments"],
    "KXKRCC": ["agentic-utilities-26-agentic-payments"],
    "KXDGCC": ["agentic-utilities-26-agentic-payments"],
    "KXDLTRCC": ["agentic-utilities-26-agentic-payments"],
    "KXMCDCC": ["return-to-office-24-downtown-lunch-coffee"],
    "KXWENCC": ["return-to-office-24-downtown-lunch-coffee"],
}


def apply_map(map_path: Path, *, write: bool) -> int:
    mapping = json.loads(map_path.read_text(encoding="utf-8"))
    themes = {
        t["theme_slug"]: t["theme"]
        for t in json.loads(_THEMES.read_text(encoding="utf-8"))["themes"]
    }
    pairs = mapping.get("metric_pairs") or {}
    suffix_odds = pairs.get("odds_series_suffix", "_cc_atm")
    suffix_index = pairs.get("index_series_suffix", "_cc_index")
    suffix_monthly = pairs.get("monthly_series_suffix", "_cc_monthly")
    strip_suffixes = (suffix_odds, suffix_index, suffix_monthly)
    secondary_by_kalshi = {
        **(_CC_SECONDARY_SLUGS if suffix_odds == "_cc_atm" else {}),
        **(mapping.get("secondary_by_kalshi_series") or {}),
    }

    new_rows: list[dict] = []

    def _attach_rows(
        *,
        slug: str,
        atm_key: str,
        ticker: str | None,
        scope: str,
    ) -> None:
        theme = themes.get(slug)
        if not theme:
            raise SystemExit(f"unknown theme_slug: {slug}")
        mon_key = atm_key.replace(suffix_odds, suffix_monthly)
        new_rows.append(
            {
                "series_key": mon_key,
                "scope": scope,
                "theme": theme,
                "theme_slug": slug,
                "ticker": ticker if scope == "ticker" else None,
            }
        )

    for row in mapping.get("assignments") or []:
        slug = row.get("primary_theme_slug")
        atm_key = row["series_key_atm"]
        ticker = row.get("ticker")
        mon_key = atm_key.replace(suffix_odds, suffix_monthly)
        if not slug:
            # Ticker-only: keep the company chart without attaching a theme.
            if ticker:
                new_rows.append(
                    {
                        "series_key": mon_key,
                        "scope": "ticker",
                        "theme": None,
                        "theme_slug": None,
                        "ticker": ticker,
                    }
                )
            continue
        if ticker:
            # Company chart on the ticker page, plus theme-scoped context.
            _attach_rows(
                slug=slug, atm_key=atm_key, ticker=ticker, scope="ticker"
            )
            _attach_rows(
                slug=slug, atm_key=atm_key, ticker=None, scope="theme"
            )
        else:
            _attach_rows(
                slug=slug, atm_key=atm_key, ticker=None, scope="theme"
            )
        for extra in row.get("secondary_theme_slugs") or []:
            _attach_rows(slug=extra, atm_key=atm_key, ticker=None, scope="theme")
        kalshi_id = str(row.get("kalshi_series") or "")
        for extra in secondary_by_kalshi.get(kalshi_id, []):
            if extra != slug:
                _attach_rows(slug=extra, atm_key=atm_key, ticker=None, scope="theme")

    att = json.loads(_ATTACH.read_text(encoding="utf-8"))
    original_n = len(att.get("attachments") or [])
    map_atm_keys = {
        str(r.get("series_key_atm") or "") for r in mapping.get("assignments") or []
    }
    strip_keys: set[str] = set()
    for atm_key in map_atm_keys:
        if not atm_key:
            continue
        if not atm_key.endswith(suffix_odds):
            continue
        for suf in strip_suffixes:
            strip_keys.add(atm_key.replace(suffix_odds, suf))
    att["attachments"] = [
        a
        for a in att.get("attachments") or []
        if str(a.get("series_key") or "") not in strip_keys
    ]
    existing = {
        (a.get("series_key"), a.get("theme_slug"), a.get("scope"), a.get("ticker"))
        for a in att.get("attachments") or []
    }
    added = 0
    for r in new_rows:
        key = (r["series_key"], r["theme_slug"], r["scope"], r["ticker"])
        if key in existing:
            continue
        att.setdefault("attachments", []).append(r)
        existing.add(key)
        added += 1
        print("add", r["series_key"], "->", r["theme_slug"], r["scope"], r.get("ticker"))

    print(f"map={map_path.name} would_add={added} total_new_rows={len(new_rows)}")
    stripped = original_n - len(att.get("attachments") or [])
    if write and (added or stripped):
        _ATTACH.write_text(json.dumps(att, indent=2) + "\n", encoding="utf-8")
        print("wrote", _ATTACH)
    elif not write:
        print("dry-run; pass --write to persist")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--map",
        type=Path,
        required=True,
        help="e.g. config/kalshi_ft_theme_map.json",
    )
    ap.add_argument("--write", action="store_true", help="Update series_attachments.json")
    args = ap.parse_args()
    path = args.map if args.map.is_absolute() else _ROOT / args.map
    return apply_map(path, write=args.write)


if __name__ == "__main__":
    raise SystemExit(main())