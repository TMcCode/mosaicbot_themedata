#!/usr/bin/env python3
"""Print Carbon Prisms match method per Kalshi catalog company + metric."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi_carbon_prisms import (  # noqa: E402
    PrismsIndex,
    _METRIC_CATEGORY,
    fetch_public_prisms,
)

CATALOG = _ROOT / "config" / "kalshi_company_kpi_catalog.json"


def main() -> int:
    catalog = json.loads(CATALOG.read_text())
    idx = PrismsIndex(fetch_public_prisms())
    pairs: set[tuple[str, str]] = set()
    for s in catalog.get("series") or []:
        metric = s.get("kalshi_carbon_metric")
        if metric not in _METRIC_CATEGORY:
            continue
        name = s.get("kalshi_company_name")
        if name:
            pairs.add((name, str(metric)))

    print("company\tmetric\tmethod\tentity_id\tentity_name\tprism_title\tscore")
    for name, metric in sorted(pairs):
        m = idx.match_entity(name, metric)
        if not m:
            print(f"{name}\t{metric}\tNONE")
            continue
        print(
            f"{name}\t{metric}\t{m.get('match_method')}\t{m.get('entity_id')}\t"
            f"{m.get('entity_name')}\t{m.get('prism_title')}\t{m.get('match_score')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())