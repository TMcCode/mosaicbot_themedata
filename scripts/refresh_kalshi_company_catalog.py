#!/usr/bin/env python3
"""Refresh kalshi_company_kpi catalog + company index from Kalshi series list.

Usage:
  python scripts/refresh_kalshi_company_catalog.py
  python scripts/refresh_kalshi_company_catalog.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib import kalshi as kalshilib  # noqa: E402
from lib.kalshi_carbon_kpi import (  # noqa: E402
    build_company_dashboard,
    discover_from_api_series,
)

_CATALOG = _ROOT / "config" / "kalshi_company_kpi_catalog.json"
_INDEX = _ROOT / "config" / "kalshi_company_index.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    body = kalshilib._get_json("/series", {"limit": 20000})
    rows = list(body.get("series") or [])
    series_entries, companies, arrays = discover_from_api_series(rows)
    fetched_at = datetime.now(timezone.utc).isoformat()

    catalog = {
        "schema_version": 0,
        "pack": "kalshi_company_kpi",
        "description": (
            "Kalshi ATM odds on Carbon Arc company KPIs "
            "(card spend, foot traffic, POS, app downloads) + sector arrays."
        ),
        "updated_at": fetched_at,
        "series": series_entries,
    }
    index = build_company_dashboard(companies, arrays, fetched_at=fetched_at)

    print(
        f"Discovered {len(series_entries)} series, "
        f"{len(companies)} companies, {len(arrays)} sector arrays"
    )
    if args.dry_run:
        print(json.dumps({"n_series": len(series_entries), "n_companies": len(companies)}, indent=2))
        return 0

    _CATALOG.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    _INDEX.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {_CATALOG.name} and {_INDEX.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())