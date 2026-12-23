#!/usr/bin/env python3
"""Wire top-card price baskets (Pokemon / One Piece / MTG / Yu-Gi-Oh / sports).

Adds, per basket, a chain-linked price index and a fixed-basket median USD price
to the ``adult_collectibles`` pack (source: PriceCharting, eBay-sold-derived).
Idempotent. Run ``python scripts/assign_serials.py --pack adult_collectibles
--stamp-latest`` afterwards to freeze chart serials.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = "adult_collectibles"
THEME = "Consumer Behavior '25: Adult Collectibles & Kidulting"
SLUG = "consumer-behavior-25-adult-collectibles-kidulting"

# basket id -> naming
BASKETS: list[dict] = [
    {
        "id": "pkmn_vintage_psa10",
        "name": "Vintage Pokemon PSA 10",
        "base": "2021",
        "cards": "Base Set Charizard, Pikachu, Blastoise, Venusaur & Mewtwo, Fossil Gengar, Team Rocket Dark Charizard and Neo Genesis Lugia (PSA 10)",
        "grade": "PSA 10",
        "use": 5,
    },
    {
        "id": "pkmn_modern_psa10",
        "name": "Modern chase Pokemon PSA 10",
        "base": "2022",
        "cards": "Umbreon VMAX, Rayquaza VMAX, Giratina V, Van Gogh Pikachu, 151 Charizard ex & Mew ex, Paldean Fates Charizard ex and Celebrations Charizard (PSA 10)",
        "grade": "PSA 10",
        "use": 5,
    },
    {
        "id": "pkmn_modern_raw",
        "name": "Modern chase Pokemon raw (ungraded)",
        "base": "2022",
        "cards": "Umbreon VMAX, Rayquaza VMAX, Giratina V, Van Gogh Pikachu, 151 Charizard ex & Mew ex, Paldean Fates Charizard ex and Celebrations Charizard (ungraded)",
        "grade": "ungraded",
        "use": 5,
    },
    {
        "id": "onepiece_psa10",
        "name": "One Piece TCG PSA 10",
        "base": "2023",
        "cards": "OP-01 Zoro, Shanks, Law, Yamato, Nami & Sanji chase cards (PSA 10)",
        "grade": "PSA 10",
        "use": 4,
    },
    {
        "id": "mtg_power9_raw",
        "name": "Magic: The Gathering Power Nine",
        "base": "2021",
        "cards": "Alpha Black Lotus, Mox Sapphire, Time Walk and Ancestral Recall (ungraded)",
        "grade": "ungraded",
        "use": 4,
    },
    {
        "id": "mtg_modern_raw",
        "name": "Magic: The Gathering modern chase",
        "base": "2022",
        "cards": "Ragavan, Sheoldred the Apocalypse and Force of Will (ungraded)",
        "grade": "ungraded",
        "use": 4,
    },
    {
        "id": "ygo_lob_psa10",
        "name": "Yu-Gi-Oh! Legend of Blue-Eyes PSA 10",
        "base": "2022",
        "cards": "Blue-Eyes White Dragon, Dark Magician, Red-Eyes Black Dragon and Exodia the Forbidden One (PSA 10)",
        "grade": "PSA 10",
        "use": 4,
    },
    {
        "id": "sports_psa10",
        "name": "Sports cards PSA 10",
        "base": "2021",
        "cards": "Jordan 1986 Fleer, LeBron 2003 Topps Chrome, Trout 2011 Topps Update, Doncic 2018 Prizm, Wembanyama 2023 Prizm, Mahomes 2017 Prizm, Ohtani 2018 Topps Update and Kobe 1996 Topps Chrome (PSA 10)",
        "grade": "PSA 10",
        "use": 4,
    },
]

WHY_INDEX = {
    "pkmn_vintage_psa10": "Tracks resale appreciation of graded vintage Pokemon grails; sustained gains signal durable collector demand rather than a modern-set hype cycle.",
    "pkmn_modern_psa10": "Tracks resale pricing of graded modern chase cards; a rolling-over trend flags fading speculative demand for recent sets.",
    "pkmn_modern_raw": "Tracks ungraded modern chase card prices, the entry point for new collectors and a read on mass-market TCG demand.",
    "onepiece_psa10": "Tracks graded One Piece TCG chase cards as a gauge of whether the franchise is sustaining collector demand after launch.",
    "mtg_power9_raw": "Tracks scarce Magic: The Gathering Power Nine pricing as a read on high-end collector and store-of-value demand.",
    "mtg_modern_raw": "Tracks modern-era Magic: The Gathering chase singles, a gauge of player-driven rather than investor-driven demand.",
    "ygo_lob_psa10": "Tracks graded Yu-Gi-Oh! first-generation grails as a gauge of nostalgia-driven collector demand.",
    "sports_psa10": "Tracks graded sports card prices as a comparison point for non-TCG collectible demand and speculative appetite.",
}

def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p: Path, d) -> None:
    # attachments / boards store raw UTF-8; catalog + datasets store ASCII escapes
    raw_utf8 = p.name in ("series_attachments.json", "default_boards.json")
    p.write_text(json.dumps(d, indent=2, ensure_ascii=not raw_utf8) + "\n", encoding="utf-8")


def _series(b: dict, kind: str) -> dict:
    key = f"pc_{b['id']}_{kind}"
    base = f"{b['base']}=100"
    if kind == "index":
        return {
            "key": key,
            "source": "pricecharting",
            "metric_field": key,
            "label": f"PriceCharting {b['name']} price index ({base})",
            "official_name": f"PriceCharting chain-linked geometric index \u2014 {b['cards']} ({base})",
            "short_name": f"{b['name']} index",
            "display_name": f"{b['name']} card price index ({base})",
            "frequency": "monthly",
            "unit": "index",
            "derived": ["yoy_pct", "m3_avg_yoy_pct"],
            "chart_type": "line",
            "scope_default": "theme",
            "usefulness": b["use"],
            "dataset_id": key,
            "access": "scrape",
            "cadence": "weekly",
            "as_of_semantics": "period_end",
        }
    return {
        "key": key,
        "source": "pricecharting",
        "metric_field": key,
        "label": f"PriceCharting {b['name']} median price (USD)",
        "official_name": f"PriceCharting fixed-basket median {b['grade']} price \u2014 {b['cards']} (USD)",
        "short_name": f"{b['name']} median $",
        "display_name": f"{b['name']}: typical card price (median, USD)",
        "frequency": "monthly",
        "unit": "usd",
        "derived": ["yoy_pct"],
        "chart_type": "line",
        "scope_default": "theme",
        "usefulness": max(b["use"] - 1, 3),
        "dataset_id": key,
        "access": "scrape",
        "cadence": "weekly",
        "as_of_semantics": "period_end",
    }


def main() -> None:
    new_series = [_series(b, k) for b in BASKETS for k in ("index", "median_usd")]

    # catalog
    cp = ROOT / "config" / f"{PACK}_catalog.json"
    cat = _load(cp)
    have = {s["key"] for s in cat["series"]}
    added = [s for s in new_series if s["key"] not in have]
    cat["series"].extend(added)
    _save(cp, cat)

    # datasets registry
    dp = ROOT / "config" / "datasets.json"
    ds = _load(dp)
    rows = ds["datasets"] if isinstance(ds, dict) else ds
    have_d = {r["id"] for r in rows}
    for s in new_series:
        if s["key"] in have_d:
            continue
        rows.append(
            {
                "id": s["key"],
                "name": s["display_name"],
                "source": "pricecharting",
                "license": "free",
                "status": "active",
                "access": "scrape",
                "cadence": "weekly",
                "as_of_semantics": "period_end",
                "pack": PACK,
                "series_keys": [s["key"]],
            }
        )
    _save(dp, ds)

    # attachments
    ap = ROOT / "config" / "series_attachments.json"
    att = _load(ap)
    rows_a = att["attachments"] if isinstance(att, dict) and "attachments" in att else att
    have_a = {r.get("series_key") for r in rows_a if r.get("theme_slug") == SLUG}
    for s in new_series:
        if s["key"] in have_a:
            continue
        rows_a.append(
            {
                "scope": "theme",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": None,
                "series_key": s["key"],
            }
        )
    _save(ap, att)

    # default board
    bp = ROOT / "config" / "default_boards.json"
    boards = _load(bp)
    board = next(
        b
        for b in boards["boards"]
        if b.get("theme_slug") == SLUG and b.get("scope") == "theme" and not b.get("ticker")
    )
    recipes = board["recipes"]
    existing = json.dumps(recipes)
    new_recipes: list[dict] = [
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "pc_pkmn_modern_psa10_index",
                "pc_pkmn_modern_raw_index",
                "pc_mtg_modern_raw_index",
            ],
            "display_name": "Modern chase card price indices: Pokemon PSA 10 vs. Pokemon raw vs. Magic: The Gathering (2022=100)",
            "why_it_matters": "Compares resale momentum of graded and ungraded modern Pokemon against Magic: The Gathering to show whether collector demand is broad or concentrated in one franchise.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": ["pc_pkmn_vintage_psa10_index", "pc_sports_psa10_index"],
            "display_name": "Graded card price indices: Vintage Pokemon vs. sports (PSA 10, 2021=100)",
            "why_it_matters": "Contrasts graded vintage Pokemon with graded sports cards to show whether TCG collecting is outperforming the traditional card market.",
        },
    ]
    for b in BASKETS:
        new_recipes.append(
            {
                "chart_type": "line",
                "metric": "level",
                "series_key": f"pc_{b['id']}_index",
                "why_it_matters": WHY_INDEX[b["id"]],
            }
        )
        new_recipes.append(
            {
                "chart_type": "line",
                "metric": "level",
                "series_key": f"pc_{b['id']}_median_usd",
                "why_it_matters": f"Median dollar price across a fixed basket of {b['name'].lower()} cards, showing the typical price a collector pays and how it is trending.",
            }
        )
    # insert after the existing PSA 10 / raw grading multiplier recipe, else append
    pos = next(
        (
            i + 1
            for i, r in enumerate(recipes)
            if r.get("series_key") == "pc_psa10_grading_multiplier"
        ),
        len(recipes),
    )
    to_add = []
    for r in new_recipes:
        sig = r.get("series_key") or ",".join(r["series_keys"])
        if f'"{sig}"' in existing and "series_key" in r:
            continue
        if "series_keys" in r and json.dumps(r["series_keys"])[1:-1] in existing:
            continue
        to_add.append(r)
    recipes[pos:pos] = to_add
    _save(bp, boards)

    print(f"catalog +{len(added)} series; recipes +{len(to_add)}")


if __name__ == "__main__":
    main()
