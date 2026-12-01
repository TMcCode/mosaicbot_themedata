#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Return to Office '24: Downtown Lunch & Coffee"
SLUG = "return-to-office-24-downtown-lunch-coffee"
GROUP = "Restaurants"
GROUP_SLUG = "restaurants"
PACK = "downtown_lunch_coffee"
FORUMS = "downtown_lunch_coffee_forums"

REUSE = [
    (
        "food_services_retail_sales",
        "value_sit_down",
        "Reuse value_sit_down FAFH retail sales — national restaurant demand envelope",
    ),
    (
        "cpi_food_away_from_home",
        "value_sit_down",
        "Reuse value_sit_down CPI food away — menu price / brown-bag pressure",
    ),
    (
        "opentable_us_seated_diners_yoy",
        "value_sit_down",
        "Reuse value_sit_down OpenTable seated YoY — soft national dining (not CBD-only)",
    ),
    (
        "food_services_ahe",
        "value_sit_down",
        "Reuse value_sit_down food-services AHE — labor cost backdrop",
    ),
    (
        "indeed_food_service_postings",
        "value_sit_down",
        "Reuse value_sit_down Indeed food-service postings — hiring / peak staffing",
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
                    "v1: MTA weekday subway/rail + CBD entries + TWaT; CAVA+SG; "
                    "SBUX Beverage; JMKE royalty; GRG; Doutor+Hidakaya; transcripts; "
                    "Kalshi. Reuses FAFH sales/CPI/OpenTable/AHE/Indeed from "
                    "value_sit_down. Differs from chicken (COGS brands) and "
                    "value_sit_down (beef/grocery)."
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
        "CAVA": ["cava_revenue"],
        "SG": ["sg_revenue"],
        "SBUX": ["sbux_beverage_revenue", "sbux_food_revenue"],
        "JMKE": ["jmke_royalty_revenue"],
        "GRG.L": ["grg_revenue"],
        "3087.T": ["doutor_revenue"],
        "7611.T": ["hidaka_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            if add_att(series_key=k, scope="ticker", ticker=ticker):
                n_att += 1
    for ticker, note in (
        ("2593.T", "Theme membership — Ito En (tea; soft JP beverage adjacency)"),
        ("3329.T", "Theme membership — Towa Food Service"),
        ("3395.T", "Theme membership — Saint Marc Holdings"),
        ("9853.T", "Theme membership — Ginza Renoir"),
        ("9887.T", "Theme membership — Matsuya Foods"),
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
                    "series_key": "mta_subway_weekday_ridership",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "NYC subway weekday ridership is the cleanest free commute "
                        "pulse into the densest CBD lunch market."
                    ),
                },
                {
                    "series_key": "mta_rail_commute_weekday",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "LIRR + Metro-North weekday riders track suburban office "
                        "commuters who buy breakfast/coffee/lunch downtown."
                    ),
                },
                {
                    "series_key": "mta_cbd_vehicle_entries",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "CBD/CRZ vehicle entries proxy Midtown office-district "
                        "activity under congestion pricing."
                    ),
                },
                {
                    "series_key": "mta_subway_twat_ratio",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Tue–Thu vs Mon/Fri subway intensity — hybrid TWaT "
                        "compression that squeezes lunch economics into three days."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "CAVA vs Sweetgreen revenue",
                    "series_keys": ["cava_revenue", "sg_revenue"],
                    "sum_series_key": "cava_sg_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "US premium fast-casual CBD lunch pure-plays — unit "
                        "economics levered to weekday office traffic."
                    ),
                },
                {
                    "series_key": "sbux_beverage_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Starbucks beverage revenue is the commute-coffee daypart "
                        "closest to downtown morning traffic."
                    ),
                },
                {
                    "series_key": "jmke_royalty_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Jersey Mike's royalty tracks franchise lunch-system demand "
                        "including office catering adjacency."
                    ),
                },
                {
                    "series_key": "food_services_retail_sales",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "US food-services retail sales are the national FAFH "
                        "envelope around downtown lunch recovery."
                    ),
                },
                {
                    "series_key": "opentable_us_seated_diners_yoy",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "OpenTable seated diners YoY — soft national dining "
                        "backdrop (not CBD-only)."
                    ),
                },
                {
                    "series_key": "grg_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Greggs is the UK transit-hub breakfast/lunch franchise "
                        "most leveraged to commute recovery."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Doutor + Hidakaya revenue",
                    "series_keys": ["doutor_revenue", "hidaka_revenue"],
                    "sum_series_key": "jp_urban_cafe_ramen_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Tokyo urban coffee + quick lunch — international CBD "
                        "food-to-go adjacency."
                    ),
                },
                {
                    "series_key": "cpi_food_away_from_home",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Food-away CPI — price vs brown-bag trade-off for office "
                        "workers."
                    ),
                },
                {
                    "series_key": "dlc_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Earnings-call hits on RTO / catering / Outpost / commute "
                        "track narrative intensity ahead of lagged comps."
                    ),
                },
                {
                    "series_key": "kalshi_sg_restaurant_margin",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Kalshi Sweetgreen restaurant-level margin odds — downtown "
                        "utilization recovery (chart-only)."
                    ),
                },
                {
                    "series_key": "kalshi_cava_comps",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Kalshi CAVA same-restaurant sales odds (chart-only)."
                    ),
                },
                {
                    "series_key": "kalshi_sbux_transactions",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Kalshi Starbucks comparable transactions odds — coffee "
                        "frequency (chart-only)."
                    ),
                },
                {
                    "series_key": "dlc_rto_lunch_talk_mentions",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "display_name": "Forum RTO / downtown lunch talk",
                    "why_it_matters": (
                        "Practitioner / CRE talk on RTO, office lunch, and CBD "
                        "foot traffic."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum named lunch brands",
                    "series_keys": [
                        "dlc_sweetgreen_mentions",
                        "dlc_cava_mentions",
                        "dlc_starbucks_mentions",
                        "dlc_greggs_mentions",
                    ],
                    "sum_series_key": "dlc_named_brand_mentions",
                    "section": "primary",
                    "why_it_matters": (
                        "Named Sweetgreen / CAVA / Starbucks / Greggs chatter "
                        "separates franchise attention."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum community volume",
                    "series_keys": [
                        "dlc_sweetgreen_posts",
                        "dlc_starbucks_posts",
                        "dlc_cava_posts",
                        "dlc_cre_posts",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Community volume across brand subs + CRE is the umbrella "
                        "practitioner traffic backdrop."
                    ),
                },
                {
                    "series_key": "sbux_food_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Starbucks food revenue — soft food daypart beside beverage."
                    ),
                },
                {
                    "series_key": "food_services_ahe",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Food-services wages — peak-hour labor cost pressure on "
                        "downtown units."
                    ),
                },
                {
                    "series_key": "indeed_food_service_postings",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Indeed food-service postings — hiring for lunch-rush staffing."
                    ),
                },
                {
                    "series_key": "dlc_brand_sentiment",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "display_name": "Forum lunch-brand sentiment",
                    "why_it_matters": (
                        "Lexicon sentiment on brand-hit posts — tone beside mention volume."
                    ),
                },
            ],
        }
    )
    for ticker, keys in ticker_map.items():
        boards_list.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "recipes": [
                    {"series_key": k, "metric": "raw", "chart_type": "bar"}
                    for k in keys
                ],
            }
        )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards: rewritten for theme")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    scores["themes"] = [
        t for t in (scores.get("themes") or []) if t.get("theme_slug") != SLUG
    ]
    scores["themes"].append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "score_id": "downtown_lunch_coffee_backdrop",
            "label": "Downtown lunch & coffee backdrop",
            "pack": PACK,
            "status": "active",
            "signal": {
                "yoy_clip_pct": 20.0,
                "exclude_incomplete_month": True,
                "history_smooth_months": 3,
                "note": (
                    "MTA subway + rail commute + CAVA/SG + SBUX beverage + "
                    "food-services sales; soft OpenTable / JMKE / GRG / JP / CPI."
                ),
            },
            "components": [
                {
                    "series_key": "mta_subway_weekday_ridership",
                    "metric": "yoy_pct",
                    "weight": 0.18,
                    "polarity": 1.0,
                    "rationale": "NYC subway weekday ridership rising → CBD commute / lunch demand.",
                },
                {
                    "series_key": "mta_rail_commute_weekday",
                    "metric": "yoy_pct",
                    "weight": 0.12,
                    "polarity": 1.0,
                    "rationale": "LIRR+MNR weekday ridership rising → suburban office commute.",
                },
                {
                    "series_key": "cava_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.14,
                    "polarity": 1.0,
                    "rationale": "CAVA revenue rising → premium fast-casual CBD lunch.",
                },
                {
                    "series_key": "sg_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.12,
                    "polarity": 1.0,
                    "rationale": "Sweetgreen revenue rising → urban bowl / Outpost lunch.",
                },
                {
                    "series_key": "sbux_beverage_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.12,
                    "polarity": 1.0,
                    "rationale": "SBUX beverage rising → commute coffee daypart.",
                },
                {
                    "series_key": "food_services_retail_sales",
                    "metric": "yoy_pct",
                    "weight": 0.1,
                    "polarity": 1.0,
                    "source_pack": "value_sit_down",
                    "rationale": "US food-services sales rising → FAFH envelope.",
                },
                {
                    "series_key": "opentable_us_seated_diners_yoy",
                    "metric": "raw",
                    "weight": 0.06,
                    "polarity": 1.0,
                    "source_pack": "value_sit_down",
                    "rationale": "OpenTable seated YoY rising → soft dining recovery.",
                },
                {
                    "series_key": "jmke_royalty_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.06,
                    "polarity": 1.0,
                    "rationale": "JMKE royalty rising → franchise lunch-system demand.",
                },
                {
                    "series_key": "grg_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.05,
                    "polarity": 1.0,
                    "rationale": "Greggs rising → UK transit-hub breakfast/lunch.",
                },
                {
                    "series_key": "jp_urban_cafe_ramen_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.05,
                    "polarity": 1.0,
                    "rationale": "Doutor+Hidakaya rising → Tokyo urban cafe/lunch.",
                },
            ],
            "notes": (
                "Kalshi + transcripts + forums + TWaT ratio + SBUX food + CPI/AHE/Indeed "
                "chart-only. Differs from chicken QSR and value sit-down."
            ),
            "summary": (
                "Blends NYC commute ridership, CAVA/Sweetgreen, Starbucks beverage, "
                "food-services sales, and soft OpenTable/JMKE/Greggs/JP cafe signals. "
                "Rising score = downtown weekday lunch & coffee demand accelerating."
            ),
        }
    )
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("theme_scores: rewritten for theme")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = [
        p
        for p in (sched.get("packs") or [])
        if p.get("id") not in (PACK, FORUMS)
    ]
    packs.append(
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Sat"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": (
                "Weekly downtown lunch & coffee — MTA + FMP CAVA/SG/SBUX/JMKE + Kalshi."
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
            "due": {"weekdays": ["Sat"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS}/latest.json",
            },
            "description": (
                "Weekly downtown lunch forums (Arctic Shift sweetgreen+starbucks+cava+CRE)."
            ),
        }
    )
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("update_schedule: packs registered")


if __name__ == "__main__":
    main()
