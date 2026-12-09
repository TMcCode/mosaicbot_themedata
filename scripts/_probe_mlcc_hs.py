#!/usr/bin/env python3
from __future__ import annotations
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
from lib.env import load_env, require_env
from lib import census_trade as census
from lib.fmp import _get

load_env()
key = require_env("CENSUS_API_KEY")["CENSUS_API_KEY"]
for hs in ["853210", "853221", "853222", "853223", "853224", "853229"]:
    try:
        val, qty, unit = census.fetch_hs6_world_monthly(
            hs, start_year=2023, end_year=2026, api_key=key
        )
        print(hs, "n", len(val), "last", val[-2:] if val else None, "qty_n", len(qty), unit)
    except Exception as e:
        print(hs, "ERR", e)

print("\nKN segment timeline (Precision / Specialty):")
rows = _get(
    "revenue-product-segmentation",
    {"symbol": "KN", "period": "quarter", "structure": "flat"},
)
for r in rows or []:
    d = r.get("data") or {}
    keep = {
        k: round(v / 1e6, 1)
        for k, v in d.items()
        if isinstance(v, (int, float))
        and any(t in k for t in ("Precis", "Special", "Capac", "Audio", "MEMS"))
    }
    if keep:
        print(r.get("date"), keep)
