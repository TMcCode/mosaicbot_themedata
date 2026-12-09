#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Toys & Hobbies '25: Board & Card Games"
SLUG = "toys-hobbies-25-board-card-games"
GROUP = "Toys & Hobbies"
GROUP_SLUG = "toys-hobbies"
PACK = "board_card_games"
FORUMS = "board_card_games_forums"

REUSE = [
    (
        "hobby_toy_store_sales",
        "trad_toys",
        "Reuse trad_toys FRED hobby/toy/game store sales — specialty retail envelope",
    ),
]


def main() -> None:
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    if not any(t.get("theme_slug") == SLUG for t in themes["themes"]):
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "status": "active",
                "stockthemes": True,
                "packs": [PACK, FORUMS],
                "notes": (
                    "v1: HAS Wizards + GAW/Asmodee/CMON/Bushiroad; hobby BGG; "
                    "Wikipedia MTG/D&D/Warhammer/Catan; transcripts; forums "
                    "(boardgames/magicTCG/Warhammer40k). Reuses hobby_toy_store_sales "
                    "from trad_toys. Differs from Trad Toys (dolls/collectibles spine)."
                ),
            }
        )
        themes_path.write_text(json.dumps(themes, indent=2) + "\n")
        print("themes: added")
    else:
        print("themes: exists")

    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text())
    ids = {d.get("id") for d in ds.get("datasets") or []}
    catalog = json.loads((ROOT / "config" / f"{PACK}_catalog.json").read_text())
    fcatalog = json.loads((ROOT / "config" / f"{FORUMS}_catalog.json").read_text())
    new_ds = []
    for cat, pack in ((catalog, PACK), (fcatalog, FORUMS)):
        for s in cat.get("series") or []:
            did = s.get("dataset_id") or s.get("key")
            if did in ids:
                # Prefer mapping pack if already registered (e.g. has_wizards).
                continue
            row = {
                "id": did,
                "label": s.get("display_name") or s.get("short_name") or did,
                "name": s.get("display_name") or s.get("short_name") or did,
                "description": s.get("official_name") or s.get("label") or did,
                "status": "active",
                "license": "public",
                "provider": s.get("source"),
                "access": s.get("access") or "api",
                "cadence": s.get("cadence") or "weekly",
                "as_of_semantics": s.get("as_of_semantics") or "period_end",
                "pack": pack,
                "series_keys": [s["key"]],
                "source": s.get("source"),
            }
            new_ds.append(row)
            ids.add(did)
    ds.setdefault("datasets", []).extend(new_ds)
    ds_path.write_text(json.dumps(ds, indent=2) + "\n")
    print("datasets added", len(new_ds))

    att_path = ROOT / "config" / "series_attachments.json"
    att = json.loads(att_path.read_text())
    existing_pairs = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in att.get("attachments") or []
    }
    forum_keys = {s["key"] for s in fcatalog["series"]}
    pack_keys = {s["key"] for s in catalog["series"]}

    def add_att(
        *,
        series_key: str | None,
        scope: str = "theme",
        ticker=None,
        pack: str | None = None,
        note: str | None = None,
    ) -> bool:
        key = (SLUG, series_key, ticker, scope)
        if key in existing_pairs:
            return False
        row = {
            "scope": scope,
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "series_key": series_key,
            "pack": pack
            or (FORUMS if series_key in forum_keys else PACK),
        }
        if note:
            row["note"] = note
        att.setdefault("attachments", []).append(row)
        existing_pairs.add(key)
        return True

    n_att = 0
    for k in pack_keys:
        if add_att(series_key=k):
            n_att += 1
    for k in forum_keys:
        if add_att(series_key=k):
            n_att += 1
    for series_key, pack, note in REUSE:
        if add_att(series_key=series_key, pack=pack, note=note):
            n_att += 1

    ticker_map = {
        "HAS": ["has_wizards", "has_revenue"],
        "GAW.LSE": ["gaw_revenue"],
        "ASMDEE-B.ST": ["asmodee_revenue"],
        "1792.HK": ["cmon_revenue"],
        "7803.T": ["bushiroad_revenue"],
        "7832.T": ["bandai_namco_revenue"],
        "MAT": ["mattel_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            if add_att(series_key=k, scope="ticker", ticker=ticker):
                n_att += 1
    for ticker, note in (
        ("9766.T", "Theme membership — Konami (video-game heavy; soft TCG adjacency)"),
        ("9684.T", "Theme membership — Square Enix (video-game heavy)"),
        ("7867.T", "Theme membership — TOMY (trad toys overlap)"),
    ):
        if add_att(series_key=None, scope="membership", ticker=ticker, note=note):
            n_att += 1

    att_path.write_text(json.dumps(att, indent=2) + "\n")
    print("attachments added", n_att)

    boards_path = ROOT / "config" / "default_boards.json"
    boards = json.loads(boards_path.read_text())
    boards_list = [
        b for b in (boards.get("boards") or []) if b.get("theme_slug") != SLUG
    ]
    boards_list.append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": None,
            "recipes": [
                {
                    "series_key": "has_wizards",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Wizards of the Coast (Magic / D&D) is the cleanest listed "
                        "TCG + RPG annuity inside Hasbro."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Tabletop pure-play revenue",
                    "series_keys": [
                        "gaw_revenue",
                        "asmodee_revenue",
                    ],
                    "sum_series_key": "tabletop_pureplay_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Games Workshop + Asmodee — specialist tabletop OEMs "
                        "outside Hasbro's toy conglomerate."
                    ),
                },
                {
                    "series_key": "hobby_toy_store_sales",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "US hobby, toy & game store sales — specialty retail "
                        "channel for FLGS and mass games."
                    ),
                },
                {
                    "series_key": "bgg_hobby_own_sum",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "BGG ownership of a hobby/strategy basket tracks collector "
                        "penetration beyond mass-market family titles."
                    ),
                },
                {
                    "series_key": "bgg_hobby_hot_count",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Hobby titles on the BGG hot list flag discovery heat that "
                        "often precedes print runs and FLGS restocks."
                    ),
                },
                {
                    "series_key": "wiki_board_game_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Wikipedia interest across MTG / D&D / Warhammer / Catan / "
                        "Ticket to Ride — cultural attention for tabletop IP."
                    ),
                },
                {
                    "series_key": "wiki_mtg_pageviews",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Magic: The Gathering pageviews track set-cycle hype and "
                        "Universes Beyond crossover attention."
                    ),
                },
                {
                    "series_key": "wiki_warhammer_pageviews",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Warhammer 40k interest is a leading read on Games Workshop "
                        "community engagement."
                    ),
                },
                {
                    "series_key": "bushiroad_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Bushiroad revenue proxies Japan TCG / Cardfight!! economics."
                    ),
                },
                {
                    "series_key": "bcg_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Earnings-call hits on Magic / Warhammer / TCG / hobby "
                        "stores track narrative intensity ahead of comps."
                    ),
                },
                {
                    "series_key": "bcg_kickstarter_tabletop_mentions",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "display_name": "Forum Kickstarter / crowdfunding talk",
                    "why_it_matters": (
                        "Crowdfunding talk share flags mid-tier publisher demand "
                        "and backer fatigue risk."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum named tabletop brands",
                    "series_keys": [
                        "bcg_magic_mentions",
                        "bcg_warhammer_mentions",
                        "bcg_asmodee_mentions",
                        "bcg_hasbro_games_mentions",
                    ],
                    "sum_series_key": "bcg_named_brand_mentions",
                    "section": "primary",
                    "why_it_matters": (
                        "Named Magic / Warhammer / Asmodee / Hasbro games chatter "
                        "separates franchise attention."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum community volume",
                    "series_keys": [
                        "bcg_boardgames_posts",
                        "bcg_magictcg_posts",
                        "bcg_warhammer40k_posts",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Community volume across boardgames / Magic / Warhammer "
                        "is the umbrella practitioner traffic backdrop."
                    ),
                },
                {
                    "series_key": "bcg_brand_sentiment",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "display_name": "Forum tabletop-brand sentiment",
                    "why_it_matters": (
                        "Lexicon sentiment on brand-hit posts — tone beside mention volume."
                    ),
                },
            ],
        }
    )
    for ticker, keys in (
        ("HAS", ["has_wizards", "has_revenue"]),
        ("GAW.LSE", ["gaw_revenue"]),
        ("ASMDEE-B.ST", ["asmodee_revenue"]),
        ("1792.HK", ["cmon_revenue"]),
        ("7803.T", ["bushiroad_revenue"]),
        ("7832.T", ["bandai_namco_revenue"]),
        ("MAT", ["mattel_revenue"]),
    ):
        boards_list.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "recipes": [
                    {"series_key": k, "metric": "raw", "chart_type": "bar"} for k in keys
                ],
            }
        )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards: rewritten for theme")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    scores_list = [
        t for t in (scores.get("themes") or []) if t.get("theme_slug") != SLUG
    ]
    scores_list.append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "score_id": "board_card_games_backdrop",
            "label": "Board & card games backdrop",
            "pack": PACK,
            "status": "active",
            "signal": {
                "yoy_clip_pct": 20.0,
                "exclude_incomplete_month": True,
                "history_smooth_months": 3,
                "note": (
                    "HAS Wizards + GAW + Asmodee + hobby store sales; soft CMON / "
                    "Bushiroad / wiki basket."
                ),
            },
            "components": [
                {
                    "series_key": "has_wizards",
                    "metric": "yoy_pct",
                    "weight": 0.28,
                    "polarity": 1.0,
                    "rationale": "Wizards Magic/D&D revenue rising → TCG/RPG annuity.",
                },
                {
                    "series_key": "gaw_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.22,
                    "polarity": 1.0,
                    "rationale": "Games Workshop rising → Warhammer hobby spend.",
                },
                {
                    "series_key": "asmodee_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.18,
                    "polarity": 1.0,
                    "rationale": "Asmodee rising → tabletop publish/distribute.",
                },
                {
                    "series_key": "hobby_toy_store_sales",
                    "metric": "yoy_pct",
                    "weight": 0.16,
                    "polarity": 1.0,
                    "source_pack": "trad_toys",
                    "rationale": "Hobby/toy/game store sales rising → FLGS channel.",
                },
                {
                    "series_key": "bushiroad_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.16,
                    "polarity": 1.0,
                    "rationale": "Bushiroad rising → Japan TCG.",
                },
            ],
        }
    )
    scores["themes"] = scores_list
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("scores: rewritten for theme")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = [
        p
        for p in (sched.get("packs") or [])
        if (p.get("id") or p.get("pack")) not in (PACK, FORUMS)
    ]
    packs.append(
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": (
                "Weekly board & card games — FMP Wizards/GAW/Asmodee + BGG + Wikipedia."
            ),
        }
    )
    packs.append(
        {
            "id": FORUMS,
            "job": f"jobs/{FORUMS}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS}/latest.json",
            },
            "description": (
                "Weekly board/card forums — Arctic Shift boardgames/magicTCG/Warhammer40k."
            ),
        }
    )
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("schedule: packs registered")
    print("done")


if __name__ == "__main__":
    main()
