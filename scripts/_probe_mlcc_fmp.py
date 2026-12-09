#!/usr/bin/env python3
"""One-off FMP segment probe for Electronic Components '26: MLCCs."""
from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))

from lib.env import load_env
from lib.fmp import _get

load_env()

SYMS = {
    "SEMCO": "009150.KS",
    "Yageo": "2327.TW",
    "Kyocera": "6971.T",
    "Murata": "6981.T",
    "Knowles": "KN",
    "Fenghua? 000636": "000636.SZ",
    "Walsin 2492": "2492.TW",
    "300285": "300285.SZ",
    "300408": "300408.SZ",
    "Holy Stone 3026": "3026.TW",
    "Toho Titanium": "5727.T",
    "TDK": "6762.T",
    "Taiyo Yuden": "6976.T",
    "Darfon? 8163": "8163.TW",
    "Murata ADR": "MRAAY",
}


def segs(sym: str, period: str = "quarter", limit: int = 8):
    rows = _get(
        "revenue-product-segmentation",
        {"symbol": sym, "period": period, "structure": "flat", "limit": limit},
    )
    return rows if isinstance(rows, list) else []


def main() -> int:
    out = {}
    for name, sym in SYMS.items():
        q = segs(sym, "quarter")
        a = segs(sym, "annual", limit=5)
        inc = _get("income-statement", {"symbol": sym, "period": "quarter", "limit": 2})
        has_inc = isinstance(inc, list) and bool(inc)

        def labels(rows):
            labs = set()
            latest = None
            for r in rows:
                d = r.get("data") or {}
                if not isinstance(d, dict):
                    continue
                labs.update(d.keys())
                if latest is None:
                    latest = (
                        r.get("date"),
                        {
                            k: (round(v / 1e6, 1) if isinstance(v, (int, float)) else v)
                            for k, v in d.items()
                        },
                    )
            return sorted(labs), latest

        qlab, qlat = labels(q)
        alab, alat = labels(a)
        out[f"{name}|{sym}"] = {
            "income": bool(has_inc),
            "rev_m": (
                round(float(inc[0]["revenue"]) / 1e6, 1)
                if has_inc and inc[0].get("revenue") is not None
                else None
            ),
            "ccy": inc[0].get("reportedCurrency") if has_inc else None,
            "q_n": len(q),
            "q_latest": qlat,
            "q_labels": qlab,
            "a_n": len(a),
            "a_latest": alat,
            "a_labels": alab,
        }

    # Print detail for any with capacitor/MLCC-ish labels
    print(json.dumps(out, indent=2, default=str))
    print("\n=== INTERESTING LABELS ===")
    for k, v in out.items():
        labs = set(v.get("q_labels") or []) | set(v.get("a_labels") or [])
        hit = [
            x
            for x in labs
            if any(
                t in x.lower()
                for t in (
                    "capac",
                    "mlcc",
                    "ceramic",
                    "passive",
                    "component",
                    "electronic",
                    "device",
                    "module",
                    "sensor",
                    "battery",
                    "magnetic",
                    "titanium",
                    "chemical",
                )
            )
        ]
        if hit or labs:
            print(k, "→", sorted(labs) if labs else "(income only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
