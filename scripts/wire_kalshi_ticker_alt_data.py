#!/usr/bin/env python3
"""Ensure listed-company Kalshi monthly series appear on that ticker's page.

Theme maps cover merchants already assigned to a theme. This fills remaining
public tickers (and brand → parent equity) when the series exists in the pack.
Private guessed symbols are skipped.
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
_LATEST = _ROOT / "data" / "kalshi_company_kpi" / "latest.json"
_INDEX = _ROOT / "config" / "kalshi_company_index.json"

_WHY = {
    "_cc_monthly": "Monthly card-spend index: settled months plus open-month estimate (100 ≈ flat YoY).",
    "_ft_monthly": "Monthly foot-traffic index: settled months plus open-month estimate (100 ≈ flat YoY).",
    "_pos_monthly": "Monthly POS scan index: settled months plus open-month estimate (100 ≈ flat YoY).",
    "_app_monthly": "Monthly app-download index: settled months plus open-month estimate (100 ≈ flat YoY).",
}

# Guessed Kalshi slugs that are not listed equities.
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
}


def _why(series_key: str) -> str:
    for suffix, text in _WHY.items():
        if series_key.endswith(suffix):
            return text
    return "Monthly Carbon Arc index: settled months plus open-month estimate (100 ≈ flat YoY)."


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


def main() -> int:
    latest = json.loads(_LATEST.read_text(encoding="utf-8"))
    series = latest.get("series") or {}
    companies = (latest.get("company_dashboard") or {}).get("companies")
    if not companies:
        companies = json.loads(_INDEX.read_text(encoding="utf-8")).get("companies") or []

    att = json.loads(_ATTACH.read_text(encoding="utf-8"))
    boards = json.loads(_BOARDS.read_text(encoding="utf-8"))

    theme_for_series: dict[str, tuple[str, str]] = {}
    ticker_theme: dict[str, tuple[str, str]] = {}
    for row in att.get("attachments") or []:
        key = row.get("series_key")
        slug = row.get("theme_slug")
        theme = row.get("theme")
        if key and slug and theme and key not in theme_for_series:
            theme_for_series[str(key)] = (str(theme), str(slug))
        tick = str(row.get("ticker") or "").upper()
        if tick and theme and slug and tick not in ticker_theme:
            ticker_theme[tick] = (str(theme), str(slug))

    wanted: dict[str, list[str]] = {}
    for company in companies:
        guessed = list(company.get("tickers") or [])
        tickers = resolve_company_tickers(
            str(company.get("id") or ""),
            str(company.get("name") or ""),
            guessed,
        )
        for metric in company.get("metrics") or []:
            metric_name = str(metric.get("metric") or "")
            if "daily" in metric_name:
                continue
            mon = _monthly_key(metric)
            if not mon or mon not in series:
                continue
            if mon.endswith("_ccd_monthly"):
                continue
            for tick in tickers:
                symbol = str(tick).upper()
                if not symbol or symbol in _PRIVATE_TICKERS:
                    continue
                wanted.setdefault(symbol, [])
                if mon not in wanted[symbol]:
                    wanted[symbol].append(mon)

    existing_att = {
        (
            a.get("series_key"),
            a.get("scope"),
            str(a.get("ticker") or "").upper() or None,
        )
        for a in att.get("attachments") or []
    }
    added_att = 0
    added_board = 0

    ticker_boards: dict[str, list[dict]] = {}
    for board in boards.get("boards") or []:
        if board.get("scope") == "ticker" and board.get("ticker"):
            ticker_boards.setdefault(str(board["ticker"]).upper(), []).append(board)

    for symbol, keys in sorted(wanted.items()):
        theme_name = None
        theme_slug = None
        if symbol in ticker_theme:
            theme_name, theme_slug = ticker_theme[symbol]
        for key in keys:
            if key in theme_for_series:
                theme_name, theme_slug = theme_for_series[key]
                break

        for key in keys:
            att_key = (key, "ticker", symbol)
            if att_key not in existing_att:
                row = {
                    "series_key": key,
                    "scope": "ticker",
                    "theme": theme_name,
                    "theme_slug": theme_slug,
                    "ticker": symbol,
                }
                att.setdefault("attachments", []).append(row)
                existing_att.add(att_key)
                added_att += 1
                print("attach", key, "->", symbol)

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
            print("board", symbol)

        # One ticker board is enough; the ticker page unions every board.
        already = set()
        for board in boards_for:
            for r in board.get("recipes") or []:
                if isinstance(r, dict) and r.get("series_key"):
                    already.add(r["series_key"])
        target = boards_for[0]
        recipes = target.setdefault("recipes", [])
        for key in keys:
            if key in already:
                continue
            recipes.append(
                {
                    "series_key": key,
                    "metric": "raw",
                    "chart_type": "line",
                    "why_it_matters": _why(key),
                }
            )
            already.add(key)
            added_board += 1
            print("recipe", key, "->", symbol, target.get("theme"))

    _ATTACH.write_text(json.dumps(att, indent=2) + "\n", encoding="utf-8")
    _BOARDS.write_text(json.dumps(boards, indent=2) + "\n", encoding="utf-8")
    print(f"wrote attachments+={added_att} board_recipes+={added_board}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
