#!/usr/bin/env python3
"""Build config/kalshi_prism_entities.json from catalog + Carbon public Prisms.

Auto-maps only high-trust substring matches (same rules as lib/kalshi_carbon_prisms).
Manual overrides cover short names and ambiguous brands.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi_carbon_prisms import (  # noqa: E402
    MIN_FUZZY_NAME_LEN,
    _METRIC_CATEGORY,
    _entity_in_prism_pool,
    _normalize_name,
    fetch_public_prisms,
)

OUT_PATH = _ROOT / "config" / "kalshi_prism_entities.json"
CATALOG_PATH = _ROOT / "config" / "kalshi_company_kpi_catalog.json"

# Overrides when auto substring match fails or is wrong (kalshi_company_name, metric) -> entity_id
MANUAL_ENTITY_ID: dict[tuple[str, str], int] = {
    ("AMC", "foot_traffic"): 1441,
    ("BP", "credit_card_spend"): 7930,
    ("Hershey's", "point_of_sale"): 1087,
    ("Ro", "credit_card_spend"): 47377,
    ("Twix", "point_of_sale"): 27339,
}


def _index_prisms(payload: dict) -> tuple[dict[tuple[str, int], dict], dict[str, list[dict]]]:
    by_id: dict[tuple[str, int], dict] = {}
    pools: dict[str, list[dict]] = {}
    for prism in payload.get("prisms") or []:
        cat_name = str(prism.get("category") or "")
        title = str(prism.get("title") or "")
        for ent in prism.get("entities") or []:
            if not _entity_in_prism_pool(ent):
                continue
            eid = ent.get("entity_id")
            if eid is None:
                continue
            rec = {**ent, "prism_title": title, "prism_category": cat_name}
            by_id[(cat_name, int(eid))] = rec
            pools.setdefault(cat_name, []).append(rec)
    return by_id, pools


def _auto_entity_id(company: str, metric: str, pools: dict[str, list[dict]]) -> int | None:
    category = _METRIC_CATEGORY.get(metric)
    if not category:
        return None
    _ctoks, cstr = _normalize_name(company)
    if len(cstr) < MIN_FUZZY_NAME_LEN:
        return None
    best: tuple[float, int] | None = None
    for ent in pools.get(category, []):
        ename = str(ent.get("entity_name") or "")
        _etoks, estr = _normalize_name(ename)
        if not (cstr in estr or estr in cstr):
            continue
        score = 100.0 + min(len(cstr), len(estr))
        eid = int(ent["entity_id"])
        if best is None or score > best[0]:
            best = (score, eid)
    return best[1] if best else None


def main() -> int:
    catalog = json.loads(CATALOG_PATH.read_text())
    payload = fetch_public_prisms()
    by_id, pools = _index_prisms(payload)

    pairs: set[tuple[str, str]] = set()
    for s in catalog.get("series") or []:
        metric = s.get("kalshi_carbon_metric")
        if metric not in _METRIC_CATEGORY:
            continue
        name = s.get("kalshi_company_name")
        if name:
            pairs.add((name, str(metric)))

    entities: list[dict] = []
    for name, metric in sorted(pairs):
        key = (name, metric)
        source = "auto_substring"
        eid = MANUAL_ENTITY_ID.get(key)
        if eid is not None:
            source = "manual"
        else:
            eid = _auto_entity_id(name, metric, pools)
        if eid is None:
            continue
        cat_name = _METRIC_CATEGORY[metric]
        ent = by_id.get((cat_name, int(eid)))
        if not ent:
            continue
        entities.append(
            {
                "kalshi_company_name": name,
                "metric": metric,
                "entity_id": int(eid),
                "entity_name": ent.get("entity_name"),
                "prism_title": ent.get("prism_title"),
                "map_source": source,
            }
        )

    doc = {
        "version": 1,
        "description": (
            "Hard map Kalshi kalshi_company_name + kalshi_carbon_metric to Carbon Arc "
            "Prisms entity_id. Used before any fuzzy match; weak fuzzy never merges hist_yoy."
        ),
        "entities": entities,
    }
    OUT_PATH.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"Wrote {len(entities)} rows to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())