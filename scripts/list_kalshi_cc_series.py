#!/usr/bin/env python3
"""List Kalshi alt-data ladder series (card spend, arrays, daily CC) and catalog stubs.

Merchant credit card spend (~76 ``*CC``), daily CC (``*CCD``), and composite
arrays (``*ARRAY``: fast food, big box, teen apparel, POS soda/beer, app
downloads, coffee foot traffic, etc.) share the same ``T`` / ``T100P5`` strike
ladder on monthly reporting events.

Usage:
  python scripts/list_kalshi_cc_series.py
  python scripts/list_kalshi_cc_series.py --kind cc --atm
  python scripts/list_kalshi_cc_series.py --kind array --json
  python scripts/list_kalshi_cc_series.py --kind all --series KXTEENARRAY

Catalog fields (see lib/kalshi_pack.py):
  kalshi_stitch_periods: true
  kalshi_chain_settled: true
  kalshi_ladder: true
  kalshi_ladder_family: T
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib import kalshi as kalshilib  # noqa: E402
from lib.kalshi_pack import infer_roll_match, pick_atm_ladder_market  # noqa: E402

_CC_SUFFIX = re.compile(r"CC$", re.I)
_CCD_SUFFIX = re.compile(r"CCD$", re.I)
_ARRAY_SUFFIX = re.compile(r"ARRAY$", re.I)


def classify_altdata_series(ticker: str, title: str) -> str | None:
    """Return kind: ``cc`` | ``ccd`` | ``array`` or None."""
    t = str(ticker or "").upper()
    blob = (t + " " + str(title or "")).lower()
    if _ARRAY_SUFFIX.search(t) or " array" in blob:
        return "array"
    if _CCD_SUFFIX.search(t) or "daily credit card" in blob:
        return "ccd"
    if _CC_SUFFIX.search(t) and (
        "credit card" in blob or "card spend" in blob
    ):
        return "cc"
    return None


def list_altdata_series(*, kind: str = "all") -> list[dict]:
    body = kalshilib._get_json("/series", {"limit": 20000})
    rows = []
    for s in body.get("series") or []:
        ticker = str(s.get("ticker") or "")
        title = str(s.get("title") or "")
        k = classify_altdata_series(ticker, title)
        if not k:
            continue
        if kind != "all" and k != kind:
            continue
        rows.append({"series": ticker, "title": title, "kind": k})
    return sorted(rows, key=lambda r: (r["kind"], r["series"]))


def sample_open_market(series: str) -> dict | None:
    mkts = kalshilib.list_all_series_markets(series, status="open", limit=200)
    live = [m for m in mkts if not kalshilib.market_close_passed(m)]
    if not live:
        live = mkts
    if not live:
        return None
    atm = pick_atm_ladder_market(live, series_ticker=series, family="T")
    return atm or live[0]


def catalog_stub(
    series: str, title: str, market: dict | None, *, kind: str = "cc"
) -> dict:
    slug = series.lower().replace("kx", "")
    key = f"kalshi_{slug}_{kind}_atm"
    ticker = str((market or {}).get("ticker") or "")
    match = infer_roll_match(series, ticker) if ticker else "T"
    strike = None
    if match and match.startswith("T"):
        strike = match[1:].replace("P", ".")
    return {
        "key": key,
        "source": "kalshi",
        "kalshi_series": series,
        "kalshi_ticker": ticker or None,
        "kalshi_match": match,
        "kalshi_strike": strike,
        "kalshi_auto_roll": True,
        "kalshi_stitch_periods": True,
        "kalshi_chain_settled": True,
        "kalshi_ladder": True,
        "kalshi_ladder_family": "T",
        "kalshi_atm_band": [0.15, 0.85],
        "kalshi_atm_patience": 2,
        "display_name": f"Kalshi: {title} (ATM index)",
        "short_name": f"Kalshi {series.replace('KX', '')} card spend",
        "unit": "probability_pct",
        "frequency": "daily",
        "chart_type": "line",
        "access": "api",
        "cadence": "weekly",
        "as_of_semantics": "vendor_as_of",
        "notes": (
            f"Kalshi alt-data ({kind}): index ladder odds; "
            "period rolls stitch, ladder retarget resets."
        ),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--kind",
        choices=("all", "cc", "ccd", "array"),
        default="all",
        help="cc=merchant monthly, ccd=daily, array=composite baskets",
    )
    ap.add_argument("--series", action="append", help="Filter to series ticker(s)")
    ap.add_argument("--json", action="store_true", help="Print catalog JSON array")
    ap.add_argument("--atm", action="store_true", help="Resolve ATM open market per series")
    args = ap.parse_args()

    rows = list_altdata_series(kind=args.kind)
    if args.series:
        want = {s.upper() for s in args.series}
        rows = [r for r in rows if r["series"] in want]

    stubs = []
    for row in rows:
        market = sample_open_market(row["series"]) if args.atm else None
        stub = catalog_stub(
            row["series"], row["title"], market, kind=row["kind"]
        )
        stubs.append(stub)
        if not args.json:
            print(f"[{row['kind']}]\t{row['series']}\t{row['title'][:55]}")
            if market:
                print(f"  → {market.get('ticker')}")

    if args.json:
        print(json.dumps(stubs, indent=2))


if __name__ == "__main__":
    main()