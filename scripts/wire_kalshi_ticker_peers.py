#!/usr/bin/env python3
"""Add Kalshi peer-compare charts to listed ticker pages.

Each listed ticker that owns a series in a peer group gets a multi-line
compare of that group. Private brands can appear as compare layers; they
do not get ticker pages.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi_company_equity import resolve_company_tickers  # noqa: E402

_ATTACH = _ROOT / "config" / "series_attachments.json"
_BOARDS = _ROOT / "config" / "default_boards.json"
_PEERS = _ROOT / "config" / "kalshi_ticker_peers.json"
_LATEST = _ROOT / "data" / "kalshi_company_kpi" / "latest.json"
_INDEX = _ROOT / "config" / "kalshi_company_index.json"

_PRIVATE_TICKERS = {
    "ALDI",
    "CFIL",
    "CANES",
    "GROK",
    "SHEIN",
    "TEMU",
    "REGAL",
    "RO",
    "ROGUE",
    "TWIX",
    "ALANI",
    "GPT",
    "CLAUDE",
    "GEMINI",
    "HULU",
    "ESPN",
    "MAX",
    "BK",
    "KFC",
    "YUMPH",
    "YUMTB",
    "UBERE",
    "ZYN",
    "ON",
    "VELO",
    "IHOP",
    "GRUB",
}


def _monthly_key(metric: dict) -> str | None:
    mon = metric.get("history_series_key")
    if isinstance(mon, str) and mon:
        return mon
    atm = str(metric.get("series_key") or "")
    for src, dst in (
        ("_cc_atm", "_cc_monthly"),
        ("_ft_atm", "_ft_monthly"),
        ("_pos_atm", "_pos_monthly"),
        ("_app_atm", "_app_monthly"),
    ):
        if atm.endswith(src):
            return atm[: -len(src)] + dst
    return None


def _recipe_key(recipe: dict) -> str:
    keys = recipe.get("series_keys")
    if isinstance(keys, list) and keys:
        return "multi:" + "+".join(sorted(str(k) for k in keys if k))
    return "one:" + str(recipe.get("series_key") or "")


def main() -> int:
    latest = json.loads(_LATEST.read_text(encoding="utf-8"))
    series = latest.get("series") or {}
    companies = (latest.get("company_dashboard") or {}).get("companies")
    if not companies:
        companies = json.loads(_INDEX.read_text(encoding="utf-8")).get("companies") or []
    peers = json.loads(_PEERS.read_text(encoding="utf-8"))
    att = json.loads(_ATTACH.read_text(encoding="utf-8"))
    boards = json.loads(_BOARDS.read_text(encoding="utf-8"))

    series_tickers: dict[str, list[str]] = {}
    for company in companies:
        tickers = resolve_company_tickers(
            str(company.get("id") or ""),
            str(company.get("name") or ""),
            list(company.get("tickers") or []),
        )
        tickers = [t for t in tickers if t not in _PRIVATE_TICKERS]
        for metric in company.get("metrics") or []:
            if "daily" in str(metric.get("metric") or ""):
                continue
            mon = _monthly_key(metric)
            if not mon:
                continue
            series_tickers.setdefault(mon, [])
            for tick in tickers:
                if tick not in series_tickers[mon]:
                    series_tickers[mon].append(tick)

    ticker_theme: dict[str, tuple[str | None, str | None]] = {}
    for row in att.get("attachments") or []:
        tick = str(row.get("ticker") or "").upper()
        if tick and tick not in ticker_theme:
            ticker_theme[tick] = (row.get("theme"), row.get("theme_slug"))

    existing_att = {
        (
            a.get("series_key"),
            a.get("scope"),
            str(a.get("ticker") or "").upper() or None,
        )
        for a in att.get("attachments") or []
    }

    ticker_boards: dict[str, list[dict]] = {}
    for board in boards.get("boards") or []:
        if board.get("scope") == "ticker" and board.get("ticker"):
            ticker_boards.setdefault(str(board["ticker"]).upper(), []).append(board)

    why = peers.get("why_it_matters") or {}
    names = peers.get("display_name") or {}
    added_att = 0
    added_board = 0

    for group in peers.get("groups") or []:
        metric = str(group.get("metric") or "cc")
        present = [k for k in group.get("series_keys") or [] if k in series]
        if len(present) < 2:
            print("skip", group.get("id"), "need 2+ series, have", len(present))
            continue

        owners: dict[str, list[str]] = {}
        for key in present:
            for tick in series_tickers.get(key) or []:
                owners.setdefault(tick, [])
                if key not in owners[tick]:
                    owners[tick].append(key)

        for symbol, own_keys in sorted(owners.items()):
            compare_keys = own_keys + [k for k in present if k not in own_keys]
            theme_name, theme_slug = ticker_theme.get(symbol, (None, None))

            for key in compare_keys:
                att_key = (key, "ticker", symbol)
                if att_key in existing_att:
                    continue
                att.setdefault("attachments", []).append(
                    {
                        "series_key": key,
                        "scope": "ticker",
                        "theme": theme_name,
                        "theme_slug": theme_slug,
                        "ticker": symbol,
                    }
                )
                existing_att.add(att_key)
                added_att += 1

            boards_for = ticker_boards.get(symbol) or []
            if not boards_for:
                board = {
                    "scope": "ticker",
                    "theme": theme_name,
                    "theme_slug": theme_slug,
                    "ticker": symbol,
                    "recipes": [],
                }
                boards.setdefault("boards", []).append(board)
                boards_for = [board]
                ticker_boards[symbol] = boards_for

            target = boards_for[0]
            for board in boards_for:
                keys_on_board = {
                    r.get("series_key")
                    for r in board.get("recipes") or []
                    if isinstance(r, dict)
                }
                if any(k in keys_on_board for k in own_keys):
                    target = board
                    break

            already = {_recipe_key(r) for r in target.get("recipes") or [] if isinstance(r, dict)}
            recipe = {
                "chart_type": "multi_line",
                "metric": "raw",
                "display_name": group.get("display_name")
                or names.get(metric)
                or "Index vs peers",
                "series_keys": compare_keys,
                "why_it_matters": why.get(metric)
                or "Peer indexes show whether this company is moving with competitors or independently.",
            }
            if _recipe_key(recipe) in already:
                continue
            target.setdefault("recipes", []).append(recipe)
            added_board += 1
            print("peer", group.get("id"), "->", symbol, ",".join(compare_keys))

    _ATTACH.write_text(json.dumps(att, indent=2) + "\n", encoding="utf-8")
    _BOARDS.write_text(json.dumps(boards, indent=2) + "\n", encoding="utf-8")
    print(f"wrote attachments+={added_att} peer_recipes+={added_board}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
