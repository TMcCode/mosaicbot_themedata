#!/usr/bin/env python3
"""Wire Consumer Trends '25: Experience Economy pack + forums into repo configs and R2."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from lib import r2 as r2lib

THEME = "Consumer Trends '25: Experience Economy"
SLUG = "consumer-trends-25-experience-economy"
GROUP = "Consumer Trends"
GROUP_SLUG = "consumer-trends"
PACK = "experience_economy"
FORUMS_PACK = "experience_economy_forums"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p: Path, obj):
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def wire_themes():
    p = ROOT / "config" / "themes.json"
    d = _load(p)
    items = d["themes"] if isinstance(d, dict) and "themes" in d else d
    entry = {
        "theme": THEME,
        "theme_slug": SLUG,
        "group": GROUP,
        "group_slug": GROUP_SLUG,
        "status": "active",
        "stockthemes": True,
        "packs": [PACK, FORUMS_PACK],
        "notes": "v1: live-venue admissions stack (LYV concerts + RHP admissions + MSGE ticketing + CHDN live racing) + venue F&B/merch stack + TKO/EVD/GLO/BVB/JUVE/HYBE revenue (total, no FMP segments) + admissions CPI vs real DPI affordability spread + PCE services + arts/rec employment + Wikipedia live-event basket + Kalshi Orlando hotel demand + transcript keywords. Forums: r/LiveEvents, r/Concerts, r/formula1, r/UFC, r/LasVegas. Excluded: MSGR (1q), MANU (ends 2023), THH (no FMP), BATRK (Liberty-level segments).",
    }
    found = False
    for i, row in enumerate(items):
        if row.get("theme_slug") == SLUG:
            items[i] = entry
            found = True
            break
    if not found:
        items.append(entry)
    _save(p, d)


def _catalog_series(name: str) -> list[dict]:
    return _load(ROOT / "config" / f"{name}_catalog.json").get("series") or []


def wire_datasets():
    p = ROOT / "config" / "datasets.json"
    d = _load(p)
    rows = d["datasets"] if isinstance(d, dict) and "datasets" in d else d
    by_id = {r["id"]: i for i, r in enumerate(rows) if isinstance(r, dict) and "id" in r}

    for pack_name in (PACK, FORUMS_PACK):
        for s in _catalog_series(pack_name):
            did = s["dataset_id"]
            rec = {
                "id": did,
                "name": s.get("display_name") or s.get("label"),
                "source": s.get("source"),
                "license": "free",
                "status": "active",
                "access": s.get("access", "api"),
                "cadence": s.get("cadence", "monthly"),
                "as_of_semantics": s.get("as_of_semantics", "period_end"),
                "pack": pack_name,
                "series_keys": [s["series_key"]],
            }
            if did in by_id:
                rows[by_id[did]].update(rec)
            else:
                by_id[did] = len(rows)
                rows.append(rec)
    _save(p, d)
    return d


THEME_KEYS = [
    # Live-venue revenue (FMP segments)
    "live_venue_admissions_stack",
    "lyv_concerts",
    "lyv_ticketing",
    "rhp_entertainment_admissions",
    "rhp_hotel_group_rooms",
    "msge_ticketing_venue",
    "chdn_live_racing",
    "sphr_ticketing_venue",
    "venu_ticket_fees",
    "imax_tech_rentals",
    "msgk_event_related",
    "fwonk_formula1",
    # Premium spend
    "premium_fb_merch_stack",
    "rhp_entertainment_fb",
    "msge_fb_merch",
    # Totals for names without FMP segments
    "tko_revenue",
    "evd_revenue",
    "glo_revenue",
    "bvb_revenue",
    "juve_revenue",
    "hybe_revenue",
    # Macro / affordability
    "cpi_admissions",
    "real_dpi",
    "services_pce",
    "rec_employment",
    "admissions_income_spread",
    # Alt
    "wiki_experience_basket",
    "kalshi_orlando_hotel_demand",
    "xp_transcript_keywords",
    # Forums
    "xp_named_brand_mentions",
    "xp_pricing_backlash_mentions",
    "xp_sub_liveevents_volume",
    "xp_sub_concerts_volume",
    "xp_sentiment",
]

TICKER_MAP = [
    ("LYV", "lyv_concerts"),
    ("LYV", "lyv_ticketing"),
    ("RHP", "rhp_entertainment_admissions"),
    ("RHP", "rhp_hotel_group_rooms"),
    ("RHP", "rhp_entertainment_fb"),
    ("MSGE", "msge_ticketing_venue"),
    ("MSGE", "msge_fb_merch"),
    ("SPHR", "sphr_ticketing_venue"),
    ("CHDN", "chdn_live_racing"),
    ("IMAX", "imax_tech_rentals"),
    ("MSGK", "msgk_event_related"),
    ("FWONK", "fwonk_formula1"),
    ("VENU", "venu_ticket_fees"),
    ("TKO", "tko_revenue"),
    ("EVD.XETRA", "evd_revenue"),
    ("GLO.PA", "glo_revenue"),
    ("BVB.XETRA", "bvb_revenue"),
    ("JUVE.MI", "juve_revenue"),
    ("352820.KS", "hybe_revenue"),
]


def wire_attachments():
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    rows = d["attachments"] if isinstance(d, dict) and "attachments" in d else d
    rows[:] = [r for r in rows if r.get("theme_slug") != SLUG]
    for sk in THEME_KEYS:
        rows.append({"scope": "theme", "theme": THEME, "theme_slug": SLUG, "ticker": None, "series_key": sk})
    for tk, sk in TICKER_MAP:
        rows.append({"scope": "ticker", "theme": THEME, "theme_slug": SLUG, "ticker": tk, "series_key": sk})
    _save(p, d)
    return d


def wire_boards():
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    recipes = [
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "lyv_concerts",
                "rhp_entertainment_admissions",
                "msge_ticketing_venue",
                "chdn_live_racing",
            ],
            "sum_series_key": "live_venue_admissions_stack",
            "display_name": "Live Venue Admissions Revenue (Stack)",
            "section": "primary",
            "why_it_matters": "Disjoint venue admissions across concerts, hospitality, arena ticketing, and live racing: the core experience-economy revenue pool.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["rhp_entertainment_fb", "msge_fb_merch"],
            "sum_series_key": "premium_fb_merch_stack",
            "display_name": "Venue Food, Beverage & Merch Spend (Stack)",
            "section": "primary",
            "why_it_matters": "Per-attendee spend proxy: food, beverage, and merchandise inside venues (premiumization bull case).",
        },
        {
            "series_key": "lyv_concerts",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Trailing 4Q avg of Live Nation Concerts: seasonal touring swings smoothed into the run-rate demand signal.",
        },
        {
            "series_key": "rhp_entertainment_admissions",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Trailing 4Q avg of Opry/attractions admissions: seasonal venue demand without the quarterly spike.",
        },
        {
            "series_key": "tko_revenue",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Trailing 4Q avg of UFC/WWE total revenue: sports-IP run-rate (no FMP segments).",
        },
        {
            "series_key": "admissions_income_spread",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Ticket inflation minus real income growth: when this gap widens, pricing power is running ahead of consumers (bear case).",
        },
        {
            "series_key": "cpi_admissions",
            "metric": "yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "BLS admission price inflation for movies, theaters and concerts.",
        },
        {
            "series_key": "real_dpi",
            "metric": "yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Real after-tax income growth: the capacity to keep spending on live events.",
        },
        {
            "series_key": "rec_employment",
            "metric": "yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Arts, entertainment and recreation payroll growth: labor intensity of the live-event build-out.",
        },
        {
            "series_key": "services_pce",
            "metric": "yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Services PCE: the broad discretionary-services pool that live events compete for.",
        },
        {
            "series_key": "wiki_experience_basket",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Public attention to UFC, WWE, F1, Sphere, Kentucky Derby, and Grand Ole Opry.",
        },
        {
            "series_key": "kalshi_orlando_hotel_demand",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Market-implied odds that Orlando hotel demand clears 34.5M room nights in 2026 (thin market, read with caution).",
        },
        {
            "series_key": "xp_transcript_keywords",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Management call mentions of premium, VIP, suites, dynamic pricing, sellouts, and attendance.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["xp_sub_liveevents_volume", "xp_sub_concerts_volume"],
            "display_name": "Reddit Community Volume (LiveEvents / Concerts)",
            "section": "primary",
        },
        {
            "series_key": "xp_pricing_backlash_mentions",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Weekly Reddit posts on dynamic pricing, junk fees, resale, and presales: the fan-backlash bear signal.",
        },
        {
            "series_key": "xp_sentiment",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Mean sentiment over posts naming live-event brands.",
        },
    ]
    d["boards"] = [
        b
        for b in (d.get("boards") or [])
        if not (b.get("theme_slug") == SLUG and b.get("scope") == "theme")
    ]
    d["boards"].append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": None,
            "recipes": recipes,
        }
    )
    _save(p, d)
    return d


def wire_scores():
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d["themes"] if isinstance(d, dict) and "themes" in d else d
    recipe = {
        "score_id": "experience_economy_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "components": [
            {"series_key": "lyv_concerts", "metric": "yoy_pct", "weight": 0.18, "polarity": 1, "yoy_clip_pct": 40},
            {"series_key": "rhp_entertainment_admissions", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 30},
            {"series_key": "msge_ticketing_venue", "metric": "yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 30},
            {"series_key": "tko_revenue", "metric": "yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 30},
            {"series_key": "premium_fb_merch_stack", "metric": "yoy_pct", "weight": 0.06, "polarity": 1, "yoy_clip_pct": 30},
            {"series_key": "real_dpi", "metric": "yoy_pct", "weight": 0.13, "polarity": 1, "yoy_clip_pct": 10},
            {"series_key": "rec_employment", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 10},
            {"series_key": "cpi_admissions", "metric": "yoy_pct", "weight": 0.09, "polarity": -1, "yoy_clip_pct": 8},
            {"series_key": "wiki_experience_basket", "metric": "m3_avg_yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 30},
        ],
    }
    if isinstance(themes, dict):
        themes[SLUG] = recipe
    else:
        found = False
        for i, row in enumerate(themes):
            if row.get("theme_slug") == SLUG:
                themes[i] = recipe
                found = True
                break
        if not found:
            themes.append(recipe)
    _save(p, d)


def wire_schedule():
    p = ROOT / "config" / "update_schedule.json"
    d = _load(p)
    packs = d.get("packs") or []
    by_id = {r["id"]: i for i, r in enumerate(packs) if isinstance(r, dict) and "id" in r}
    for rec in [
        {"id": PACK, "job": f"jobs/{PACK}.py", "cadence": "monthly", "day_of_month": 12, "hosts": ["mac_mini", "contabo"]},
        {"id": FORUMS_PACK, "job": f"jobs/{FORUMS_PACK}.py", "cadence": "weekly", "weekday": "sun", "hosts": ["mac_mini", "contabo"]},
    ]:
        if rec["id"] in by_id:
            packs[by_id[rec["id"]]].update(rec)
        else:
            packs.append(rec)
    _save(p, d)


def main():
    wire_themes()
    ds = wire_datasets()
    att = wire_attachments()
    bds = wire_boards()
    wire_scores()
    wire_schedule()

    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", bds)
    print(f"Wired {PACK} + {FORUMS_PACK} and synced editorial configs to R2.")


if __name__ == "__main__":
    main()
