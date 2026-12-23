#!/usr/bin/env python3
"""One-shot: list FMP product segments for hyperscaler tickers."""
from __future__ import annotations

import time
from collections import defaultdict

from lib import fmp

TICKERS = [
    "MSFT",
    "GOOGL",
    "AMZN",
    "META",
    "ORCL",
    "BABA",
    "BIDU",
    "IBM",
    "0700.HK",
    "OVH.PA",
]


def summarize(sym: str) -> dict:
    rows = fmp._get(
        "revenue-product-segmentation",
        {
            "symbol": sym,
            "structure": "flat",
            "period": "quarter",
        },
    )
    if not isinstance(rows, list):
        return {"error": type(rows).__name__, "sample": str(rows)[:200]}
    name_dates: dict[str, list] = defaultdict(list)
    latest_date = None
    latest_data: dict = {}
    for row in rows:
        d = str(row.get("date") or "")[:10]
        data = row.get("data")
        if not isinstance(data, dict):
            continue
        if latest_date is None or d > latest_date:
            latest_date = d
            latest_data = data
        for k, v in data.items():
            if isinstance(v, (int, float)):
                name_dates[k].append((d, v))
    segs = sorted(
        (
            (
                k,
                latest_data.get(k),
                len(name_dates[k]),
                min(x[0] for x in name_dates[k]),
                max(x[0] for x in name_dates[k]),
            )
            for k in name_dates
        ),
        key=lambda x: -(abs(x[1] or 0)),
    )
    return {"n_prints": len(rows), "latest": latest_date, "segments": segs}


def main() -> None:
    for sym in TICKERS:
        print(f"\n=== {sym} ===")
        try:
            s = summarize(sym)
            if "error" in s:
                print(s)
                continue
            print(f"prints={s['n_prints']} latest={s['latest']}")
            for name, val, n, d0, d1 in s["segments"]:
                if val is None:
                    print(f"  {name:55} (not in latest) n={n} {d0}->{d1}")
                elif abs(val) >= 1e6:
                    print(f"  {name:55} {val / 1e9:8.2f}B  n={n} {d0}->{d1}")
                else:
                    print(f"  {name:55} {val}  n={n} {d0}->{d1}")
        except Exception as e:
            print("ERR", type(e).__name__, e)
        time.sleep(0.25)


if __name__ == "__main__":
    main()
