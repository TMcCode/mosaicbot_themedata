from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi_carbon_prisms import (  # noqa: E402
    PrismsIndex,
    load_prism_entity_registry,
    merge_monthly_with_prisms,
    month_end_from_prism_month,
)


def _sample_payload() -> dict:
    return {
        "prisms": [
            {
                "title": "Off-Price",
                "category": "Credit Card",
                "entities": [
                    {
                        "entity_id": 99901,
                        "entity_representation": "retailer",
                        "entity_name": "Kohl's Corporation",
                        "hist_yoy": [
                            {
                                "month": "2026-10",
                                "value": 50.0,
                                "status": "complete",
                            }
                        ],
                    }
                ],
            },
            {
                "title": "Casual Dining - Breakfast",
                "category": "Credit Card",
                "entities": [
                    {
                        "entity_id": 7448,
                        "entity_representation": "service",
                        "entity_name": "Denny's",
                        "hist_yoy": [
                            {
                                "month": "2026-10",
                                "value": 88.0,
                                "status": "complete",
                            }
                        ],
                    }
                ],
            },
            {
                "title": "QSR",
                "category": "Credit Card",
                "entities": [
                    {
                        "entity_id": 64634,
                        "entity_representation": "company",
                        "entity_name": "Starbucks Coffee Company",
                        "hist_yoy": [
                            {
                                "month": "2026-09",
                                "value": 101.0,
                                "status": "complete",
                            },
                            {
                                "month": "2026-10",
                                "value": 102.0,
                                "status": "complete",
                            },
                            {
                                "month": "2026-11",
                                "value": 103.0,
                                "status": "in_progress",
                            },
                        ],
                    }
                ],
            }
        ]
    }


def test_month_end_from_prism_month():
    assert month_end_from_prism_month("2026-02") == "2026-02-28"
    assert month_end_from_prism_month("2026-11") == "2026-11-30"


def test_prisms_match_and_hist(monkeypatch):
    monkeypatch.setattr(
        "lib.kalshi_carbon_prisms.load_prism_entity_registry",
        lambda: {("Starbucks", "credit_card_spend"): 64634},
    )
    load_prism_entity_registry.cache_clear()
    idx = PrismsIndex(_sample_payload())
    pts = idx.hist_yoy_points("Starbucks", "credit_card_spend")
    assert len(pts) == 2
    assert pts[0]["date"] == "2026-09-30"
    assert pts[0]["source"] == "carbon_arc"


def test_weak_fuzzy_does_not_match_kohls(monkeypatch):
    """Token-overlap used to map apostrophe-s names to Kohl's (score ~25)."""
    monkeypatch.setattr(
        "lib.kalshi_carbon_prisms.load_prism_entity_registry",
        lambda: {},
    )
    load_prism_entity_registry.cache_clear()
    payload = {
        "prisms": [
            {
                "title": "Off-Price",
                "category": "Credit Card",
                "entities": [
                    {
                        "entity_id": 99901,
                        "entity_representation": "retailer",
                        "entity_name": "Kohl's Corporation",
                        "hist_yoy": [],
                    }
                ],
            }
        ]
    }
    idx = PrismsIndex(payload)
    assert idx.match_entity("Denny's", "credit_card_spend") is None


def test_registry_resolves_dennys(monkeypatch):
    monkeypatch.setattr(
        "lib.kalshi_carbon_prisms.load_prism_entity_registry",
        lambda: {("Denny's", "credit_card_spend"): 7448},
    )
    load_prism_entity_registry.cache_clear()
    idx = PrismsIndex(_sample_payload())
    ent = idx.match_entity("Denny's", "credit_card_spend")
    assert ent is not None
    assert ent["entity_name"] == "Denny's"
    assert ent["match_method"] == "registry"


def test_merge_prefers_kalshi_settlement():
    carbon = [
        {"date": "2026-09-30", "value": 101.0, "incomplete": False, "source": "carbon_arc"},
        {"date": "2026-10-31", "value": 102.0, "incomplete": False, "source": "carbon_arc"},
    ]
    kalshi = [
        {
            "date": "2026-10-31",
            "value": 99.5,
            "incomplete": False,
            "source": "kalshi_settlement",
        },
        {
            "date": "2026-12-31",
            "value": 98.0,
            "incomplete": True,
            "source": "kalshi_consensus",
        },
    ]
    merged = merge_monthly_with_prisms(kalshi, carbon)
    assert len(merged) == 3
    oct = next(p for p in merged if p["date"] == "2026-10-31")
    assert oct["value"] == 99.5
    assert merged[-1]["incomplete"] is True