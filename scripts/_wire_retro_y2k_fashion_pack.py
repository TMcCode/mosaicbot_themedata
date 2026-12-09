#!/usr/bin/env python3
"""Wire Fashion Styles '26: Retro, Y2K & '90s Revival pack + forums into config registries."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Fashion Styles '26: Retro, Y2K & '90s Revival"
SLUG = "fashion-styles-26-retro-y2k-90s-revival"
GROUP = "Fashion Styles '26"
GROUP_SLUG = "fashion-styles-26"


def _load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _save(rel: str, obj: dict) -> None:
    (ROOT / rel).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    cat = _load("config/retro_y2k_fashion_catalog.json")
    fcat = _load("config/retro_y2k_forums_catalog.json")

    # 1. themes.json
    themes = _load("config/themes.json")
    if not any(t.get("theme_slug") == SLUG for t in themes.get("themes") or []):
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "notes": "v1: ANF (Abercrombie/Hollister) + AEO (AE/Aerie) + URBN Nuuly + TPR Coach + DECK UGG + GAP/LEVI/PVH/ITX/PUM; FRED RSCCAS/CUSR0000SAC/WPU03; wiki; transcripts. Forums: r/y2kaesthetic+90sFashion+femalefashionadvice.",
            }
        )
        _save("config/themes.json", themes)

    # 2. datasets.json
    ds = _load("config/datasets.json")
    existing_ds = {d.get("id") for d in ds.get("datasets") or []}
    added_ds = 0
    for pack_name, c in (("retro_y2k_fashion", cat), ("retro_y2k_forums", fcat)):
        for s in c.get("series") or []:
            did = s.get("dataset_id") or s["key"]
            if did in existing_ds:
                continue
            ds["datasets"].append(
                {
                    "id": did,
                    "source": s.get("source"),
                    "pack": pack_name,
                    "series_keys": [s["key"]],
                    "description": s.get("official_name") or s.get("label"),
                    "license": "free",
                    "status": "active",
                    "access": s.get("access", "api"),
                    "cadence": s.get("cadence", "monthly"),
                    "as_of_semantics": s.get("as_of_semantics", "period_end"),
                }
            )
            existing_ds.add(did)
            added_ds += 1
    _save("config/datasets.json", ds)

    # 3. series_attachments.json
    att = _load("config/series_attachments.json")
    rows = att.get("attachments") or []
    existing_att = {
        (r.get("scope"), r.get("theme_slug"), r.get("ticker"), r.get("series_key"))
        for r in rows
    }

    def add_att(scope: str, ticker: str | None, key: str) -> None:
        tup = (scope, SLUG, ticker, key)
        if tup not in existing_att:
            rows.append(
                {
                    "scope": scope,
                    "theme": THEME,
                    "theme_slug": SLUG,
                    "ticker": ticker,
                    "series_key": key,
                }
            )
            existing_att.add(tup)

    theme_keys = [
        "anf_abercrombie",
        "anf_hollister",
        "aeo_american_eagle",
        "aeo_aerie",
        "urbn_nuuly",
        "tpr_coach",
        "deck_ugg",
        "retro_revival_revenue",
        "gap_revenue",
        "levi_revenue",
        "pvh_revenue",
        "itx_revenue",
        "pum_revenue",
        "clothing_retail_sales",
        "apparel_cpi",
        "textile_apparel_ppi",
        "wiki_retro_fashion_basket",
        "retro_fashion_transcript_keywords",
        "ry2k_levis_mentions",
        "ry2k_coach_mentions",
        "ry2k_ugg_mentions",
        "ry2k_abercrombie_mentions",
        "ry2k_gap_aeo_mentions",
        "ry2k_nuuly_urbn_mentions",
        "ry2k_named_brand_mentions",
        "ry2k_silhouette_mentions",
        "ry2k_y2k_posts",
        "ry2k_90s_posts",
        "ry2k_ffa_posts",
        "ry2k_brand_sentiment",
    ]
    for k in theme_keys:
        add_att("theme", None, k)

    ticker_map = {
        "ANF": ["anf_abercrombie", "anf_hollister"],
        "AEO": ["aeo_american_eagle", "aeo_aerie"],
        "URBN": ["urbn_nuuly"],
        "TPR": ["tpr_coach"],
        "DECK": ["deck_ugg"],
        "GAP": ["gap_revenue"],
        "LEVI": ["levi_revenue"],
        "PVH": ["pvh_revenue"],
        "ITX.MC": ["itx_revenue"],
        "PUM.DE": ["pum_revenue"],
    }
    for tkr, keys in ticker_map.items():
        for k in keys:
            add_att("ticker", tkr, k)
    _save("config/series_attachments.json", att)

    # 4. default_boards.json
    boards = _load("config/default_boards.json")
    boards["boards"] = [
        b
        for b in (boards.get("boards") or [])
        if not (b.get("theme_slug") == SLUG and b.get("scope") == "theme")
    ]
    boards["boards"].append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "recipes": [
                {
                    "series_key": "anf_abercrombie",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Abercrombie brand revenue — flagship '90s/Y2K mall revival bellwether.",
                },
                {
                    "series_key": "anf_hollister",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Hollister brand revenue — Gen Z low-rise denim & Y2K tops demand.",
                },
                {
                    "series_key": "aeo_american_eagle",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "American Eagle Brand — baggy & low-rise denim cycle health.",
                },
                {
                    "series_key": "urbn_nuuly",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "URBN Nuuly — circular fashion rental subscription scaling.",
                },
                {
                    "series_key": "tpr_coach",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Coach Segment — archival Tabby/Kisslock bag waitlists and AUR power.",
                },
                {
                    "series_key": "deck_ugg",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Deckers UGG — Y2K Classic Mini footwear revival (isolated from Hoka).",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "anf_abercrombie",
                        "anf_hollister",
                        "aeo_american_eagle",
                        "tpr_coach",
                        "deck_ugg",
                        "urbn_nuuly",
                    ],
                    "sum_series_key": "retro_revival_revenue",
                    "display_name": "Retro & Y2K Brand Revenue",
                    "section": "primary",
                    "why_it_matters": "Combined quarterly revenue across core '90s/Y2K revival brand segments.",
                },
                {
                    "series_key": "clothing_retail_sales",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "US Clothing & Accessory Store retail sales — baseline discretionary demand.",
                },
                {
                    "series_key": "apparel_cpi",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "US Apparel CPI — tests full-price AUR vs. promotional markdown pressure.",
                },
                {
                    "series_key": "textile_apparel_ppi",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Textile & Apparel PPI — input/sourcing cost headwind on gross margins.",
                },
                {
                    "series_key": "gap_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Gap Inc. total revenue — '90s heritage capsules & Fashiontainment.",
                },
                {
                    "series_key": "levi_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Levi Strauss revenue — core 501 & baggy denim demand.",
                },
                {
                    "series_key": "itx_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Inditex (Zara) revenue — fast-fashion replication bellwether.",
                },
                {
                    "series_key": "aeo_aerie",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Aerie Brand — adjacent lifestyle & OFFLINE growth.",
                },
                {
                    "series_key": "wiki_retro_fashion_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Wikipedia pageviews basket (2000s/1990s fashion, low-rise, Levi's, UGG, Coach).",
                },
                {
                    "series_key": "retro_fashion_transcript_keywords",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Earnings call mentions of low-rise, baggy denim, archive, Nuuly, tariffs, and promos.",
                },
                {
                    "series_key": "ry2k_silhouette_mentions",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Weekly Reddit talk on low-rise, baggy denim, slip dresses, and Y2K/'90s styles.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "ry2k_levis_mentions",
                        "ry2k_coach_mentions",
                        "ry2k_ugg_mentions",
                        "ry2k_abercrombie_mentions",
                        "ry2k_gap_aeo_mentions",
                        "ry2k_nuuly_urbn_mentions",
                    ],
                    "sum_series_key": "ry2k_named_brand_mentions",
                    "display_name": "Forum Named Retro & Y2K Brands",
                    "section": "primary",
                    "why_it_matters": "Weekly mentions of Levi's, Coach, UGG, Abercrombie/Hollister, Gap/AEO, and Nuuly/URBN.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "ry2k_y2k_posts",
                        "ry2k_90s_posts",
                        "ry2k_ffa_posts",
                    ],
                    "display_name": "Forum Community Volume",
                    "section": "primary",
                    "why_it_matters": "Weekly post volume across r/y2kaesthetic, r/90sFashion, and r/femalefashionadvice.",
                },
                {
                    "series_key": "ry2k_brand_sentiment",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Consumer sentiment on named Retro/Y2K brands.",
                },
            ],
        }
    )
    _save("config/default_boards.json", boards)

    # 5. theme_scores.json
    sc = _load("config/theme_scores.json")
    sc["themes"] = [
        t for t in (sc.get("themes") or []) if t.get("theme_slug") != SLUG
    ]
    sc["themes"].append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "pack": "retro_y2k_fashion",
            "score_id": "retro_y2k_fashion_backdrop",
            "history_smooth_months": 3,
            "components": [
                {"series_key": "anf_abercrombie", "metric": "yoy_pct", "weight": 0.16, "polarity": 1, "yoy_clip_pct": 25},
                {"series_key": "anf_hollister", "metric": "yoy_pct", "weight": 0.14, "polarity": 1, "yoy_clip_pct": 25},
                {"series_key": "aeo_american_eagle", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 20},
                {"series_key": "urbn_nuuly", "metric": "yoy_pct", "weight": 0.14, "polarity": 1, "yoy_clip_pct": 40},
                {"series_key": "tpr_coach", "metric": "yoy_pct", "weight": 0.14, "polarity": 1, "yoy_clip_pct": 20},
                {"series_key": "deck_ugg", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 25},
                {"series_key": "clothing_retail_sales", "metric": "m3_avg_yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 10},
                {"series_key": "textile_apparel_ppi", "metric": "yoy_pct", "weight": 0.08, "polarity": -1, "yoy_clip_pct": 10},
            ],
        }
    )
    _save("config/theme_scores.json", sc)

    # 6. update_schedule.json
    sched = _load("config/update_schedule.json")
    packs = sched.get("packs") or []
    existing_p = {p.get("pack") for p in packs}
    if "retro_y2k_fashion" not in existing_p:
        packs.append(
            {
                "pack": "retro_y2k_fashion",
                "cadence": "monthly",
                "due_day": 15,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/retro_y2k_fashion.py", "--publish"],
            }
        )
    if "retro_y2k_forums" not in existing_p:
        packs.append(
            {
                "pack": "retro_y2k_forums",
                "cadence": "weekly",
                "due_weekday": 5,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/retro_y2k_forums.py"],
            }
        )
    _save("config/update_schedule.json", sched)
    print(f"Wired {THEME} ({SLUG}): +{added_ds} datasets, {len(theme_keys)} theme attachments")


if __name__ == "__main__":
    main()
