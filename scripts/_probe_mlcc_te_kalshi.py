#!/usr/bin/env python3
"""Probe TE nickel symbols + Kalshi DC-capacity markets."""
from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
from lib.env import load_env
from lib import kalshi

load_env()

# --- Kalshi: find Americas DC / datacenter capacity series ---
print("=== Kalshi series matching datacent / capacity / usdcc ===")
tickers = kalshi._list_series_tickers()
hits = [
    t
    for t in tickers
    if any(
        x in t.upper()
        for x in (
            "DATACENT",
            "USDCC",
            "DCCAP",
            "CAPACITY",
            "SEMIPROD",
            "KXSEMI",
        )
    )
]
print("hits", len(hits))
for t in sorted(hits)[:80]:
    print(" ", t)

# Probe specific known markets
for series, market in [
    ("KXUSDCCAPACITY", None),
    ("KXDATACENTCON", "KXDATACENTCON-26NOV02-T90.0"),
]:
    print(f"\n--- {series} ---")
    try:
        body = kalshi._get_json(f"/series/{series}")
        print(json.dumps({k: body.get(k) for k in list(body)[:12]}, indent=2)[:800])
    except Exception as e:
        print("series err", e)
    if market:
        try:
            pts, mm = kalshi.fetch_daily_probability(
                series_ticker=series, market_ticker=market, lookback_days=60
            )
            print("market", mm.get("title"), "n", len(pts), "last", pts[-2:] if pts else None)
        except Exception as e:
            print("market err", e)

# List markets under USDCCAPACITY if series exists
for series in ("KXUSDCCAPACITY", "KXUSDCCAP", "KXAMERDC", "KXDATACAP"):
    try:
        body = kalshi._get_json("/markets", {"series_ticker": series, "limit": 20})
        mkts = body.get("markets") or []
        if mkts:
            print(f"\nmarkets for {series}: {len(mkts)}")
            for m in mkts[:10]:
                print(
                    " ",
                    m.get("ticker"),
                    m.get("title") or m.get("yes_sub_title"),
                    "last",
                    m.get("last_price_dollars"),
                )
    except Exception as e:
        print(series, e)

# --- TE nickel ---
print("\n=== TE nickel search ===")
try:
    from lib import trading_economics as te

    # try common symbols
    for sym in (
        "LNI:COM",
        "LNICASH:COM",
        "NICKEL:COM",
        "NI1:COM",
        "XNI:COM",
        "LMNIDY:COM",
        "NICKELDY:COM",
        "CNI:COM",
    ):
        try:
            # peek whatever helper exists
            if hasattr(te, "fetch_historical"):
                pts = te.fetch_historical(sym, start="2024-01-01")
            elif hasattr(te, "fetch_symbol_history"):
                pts = te.fetch_symbol_history(sym)
            else:
                print("te helpers", [n for n in dir(te) if not n.startswith("_")])
                break
            print(sym, "n", len(pts) if pts else 0, "sample", (pts[-2:] if pts else None))
        except Exception as e:
            print(sym, "ERR", str(e)[:120])
except Exception as e:
    print("te import", e)
    import traceback

    traceback.print_exc()
