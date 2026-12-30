#!/usr/bin/env python3
"""Append series_attachments rows from config/kalshi_cc_theme_map.json (dry-run default)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

_MAP = _ROOT / "config" / "kalshi_cc_theme_map.json"
_ATTACH = _ROOT / "config" / "series_attachments.json"
_THEMES = _ROOT / "config" / "themes.json"

# Extra theme context (same series, theme-scoped attachments).
_SECONDARY_SLUGS: dict[str, list[str]] = {
    "KXWMTCC": ["agentic-utilities-26-agentic-payments"],
    "KXTGTCC": ["agentic-utilities-26-agentic-payments"],
    "KXCOSTCC": ["agentic-utilities-26-agentic-payments"],
    "KXKRCC": ["agentic-utilities-26-agentic-payments"],
    "KXDGCC": ["agentic-utilities-26-agentic-payments"],
    "KXDLTRCC": ["agentic-utilities-26-agentic-payments"],
    "KXMCDCC": ["return-to-office-24-downtown-lunch-coffee"],
    "KXWENCC": ["return-to-office-24-downtown-lunch-coffee"],
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="Update series_attachments.json")
    args = ap.parse_args()

    mapping = json.loads(_MAP.read_text(encoding="utf-8"))
    themes = {
        t["theme_slug"]: t["theme"]
        for t in json.loads(_THEMES.read_text(encoding="utf-8"))["themes"]
    }
    suffix_odds = mapping.get("metric_pairs", {}).get("odds_series_suffix", "_cc_atm")
    suffix_monthly = mapping.get("metric_pairs", {}).get(
        "monthly_series_suffix", "_cc_monthly"
    )
    strip_suffixes = (suffix_odds, "_cc_index", suffix_monthly)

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

    new_rows: list[dict] = []
    for row in mapping.get("assignments") or []:
        slug = row["primary_theme_slug"]
        atm_key = row["series_key_atm"]
        ticker = row.get("ticker")
        primary_scope = "ticker" if ticker else "theme"
        _attach_rows(
            slug=slug, atm_key=atm_key, ticker=ticker, scope=primary_scope
        )
        for extra in row.get("secondary_theme_slugs") or []:
            _attach_rows(
                slug=extra, atm_key=atm_key, ticker=None, scope="theme"
            )
        for extra in _SECONDARY_SLUGS.get(row.get("kalshi_series", ""), []):
            if extra != slug:
                _attach_rows(
                    slug=extra, atm_key=atm_key, ticker=None, scope="theme"
                )

    att = json.loads(_ATTACH.read_text(encoding="utf-8"))
    map_atm_keys = {
        str(r.get("series_key_atm") or "")
        for r in mapping.get("assignments") or []
    }
    strip_keys: set[str] = set()
    for atm_key in map_atm_keys:
        if not atm_key:
            continue
        for suf in strip_suffixes:
            if atm_key.endswith(suffix_odds):
                strip_keys.add(atm_key.replace(suffix_odds, suf))
    att["attachments"] = [
        a
        for a in att.get("attachments") or []
        if str(a.get("series_key") or "") not in strip_keys
    ]
    removed = len(strip_keys)  # approx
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

    print(f"would_add={added} total_new_rows={len(new_rows)}")
    if args.write and added:
        _ATTACH.write_text(json.dumps(att, indent=2) + "\n", encoding="utf-8")
        print("wrote", _ATTACH)
    elif not args.write:
        print("dry-run; pass --write to persist")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())