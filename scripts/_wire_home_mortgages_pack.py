#!/usr/bin/env python3
"""Wire Buying a House '26: Home Mortgages pack + forums into repo configs and R2."""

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

THEME = "Buying a House '26: Home Mortgages"
SLUG = "buying-a-house-26-home-mortgages"
GROUP = "Buying a House"
GROUP_SLUG = "buying-a-house"
PACK = "home_mortgages"
FORUMS_PACK = "home_mortgages_forums"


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
        "notes": (
            "v1: NY Fed purchase/cash-out/refi originations; listings + days-on-market; "
            "SF delinquency + mortgage debt service; 15y/FHA rates; Kalshi year-end 30y "
            "ATM ladder + below-5.75%; PFSI/ONIT prod-serv stacks; RKT DTC/Partner; "
            "ESNT MI + FMCC SF; PMI revenue stack; wiki + transcripts. Reuses "
            "mortgage_30y / existing_home_sales / case_shiller from home_improvement "
            "(score source_pack). Forums: r/Mortgages, r/FirstTimeHomeBuyer. Differs "
            "from Home Improvement (retail/remodel)."
        ),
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
    "nyfed_purchase_originations",
    "nyfed_cashout_refi",
    "nyfed_rate_term_refi",
    "active_listings",
    "median_days_on_market",
    "sf_mortgage_delinquency",
    "mortgage_debt_service",
    "mortgage_15y",
    "fha_30y_rate",
    "kalshi_fm30y_atm",
    "kalshi_fm30y_below_575",
    "pfsi_prod_serv_stack",
    "pfsi_production",
    "pfsi_servicing",
    "onit_prod_serv_stack",
    "rkt_channel_stack",
    "rkt_dtc",
    "rkt_partner",
    "rkt_revenue",
    "uwmc_revenue",
    "esnt_mortgage_insurance",
    "fmcc_single_family",
    "pmi_revenue_stack",
    "wiki_mortgage_basket",
    "mortgage_transcript_keywords",
    "hm_named_brand_mentions",
    "hm_rate_afford_mentions",
    "hm_sub_mortgages_volume",
    "hm_sub_fthb_volume",
    "hm_sentiment",
]

TICKER_MAP = [
    ("RKT", "rkt_dtc"),
    ("RKT", "rkt_partner"),
    ("RKT", "rkt_revenue"),
    ("UWMC", "uwmc_revenue"),
    ("PFSI", "pfsi_production"),
    ("PFSI", "pfsi_servicing"),
    ("ONIT", "onit_originations"),
    ("ONIT", "onit_servicing"),
    ("LDI", "ldi_revenue"),
    ("BETR", "betr_revenue"),
    ("ESNT", "esnt_mortgage_insurance"),
    ("ESNT", "esnt_revenue"),
    ("ACT", "act_revenue"),
    ("MTG", "mtg_revenue"),
    ("NMIH", "nmih_revenue"),
    ("RDN", "rdn_revenue"),
    ("FMCC", "fmcc_single_family"),
]


def wire_attachments():
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    atts = d["attachments"] if isinstance(d, dict) and "attachments" in d else d
    atts[:] = [a for a in atts if a.get("theme_slug") != SLUG]

    def add_theme(series_key: str):
        atts.append(
            {
                "scope": "theme",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": None,
                "series_key": series_key,
            }
        )

    def add_ticker(ticker: str, series_key: str):
        atts.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "series_key": series_key,
            }
        )

    for k in THEME_KEYS:
        add_theme(k)
    # Reuse home-improvement macros on this theme board via attachments to same keys
    for k in ("mortgage_30y", "existing_home_sales", "case_shiller_national"):
        add_theme(k)
    for tkr, k in TICKER_MAP:
        add_ticker(tkr, k)

    _save(p, d)
    return d


def wire_boards():
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    recipes = [
        {
            "series_key": "nyfed_purchase_originations",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Large-bank purchase origination volumes — closest free proxy to MBA purchase apps.",
        },
        {
            "series_key": "nyfed_cashout_refi",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Cash-out refinance demand when rate lock-in blocks full refis — HELOC/seconds thesis.",
        },
        {
            "series_key": "nyfed_rate_term_refi",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Classic rate/term refinance cycle — stays suppressed while legacy loans sit below market rates.",
        },
        {
            "series_key": "mortgage_30y",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Freddie Mac 30y PMMS — primary affordability and refinance gate (reused from Home Improvement).",
        },
        {
            "series_key": "existing_home_sales",
            "metric": "yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Housing turnover drives purchase originations and PMI new insurance written.",
        },
        {
            "series_key": "active_listings",
            "metric": "yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Listing inventory unlocks purchase mortgage volume — distinct from remodel spend.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["pfsi_production", "pfsi_servicing"],
            "sum_series_key": "pfsi_prod_serv_stack",
            "display_name": "PennyMac Production + Servicing",
            "section": "primary",
            "why_it_matters": "Cleanest public production-vs-servicing split — origination cyclicality vs recurring MSR fees.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["rkt_dtc", "rkt_partner"],
            "sum_series_key": "rkt_channel_stack",
            "display_name": "Rocket DTC + Partner Network",
            "section": "primary",
            "why_it_matters": "Retail DTC vs partner/wholesale mix — share capture as broker channel expands.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["onit_originations", "onit_servicing"],
            "sum_series_key": "onit_prod_serv_stack",
            "display_name": "Onity Originations + Servicing",
            "section": "primary",
            "why_it_matters": "Servicing-heavy platform: recurring fee book vs thin origination leg.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "act_revenue",
                "mtg_revenue",
                "esnt_revenue",
                "nmih_revenue",
                "rdn_revenue",
            ],
            "sum_series_key": "pmi_revenue_stack",
            "display_name": "PMI Insurer Revenue Stack",
            "section": "primary",
            "why_it_matters": "Private MI complex — purchase volume + LTV mix feeds new insurance written.",
        },
        {
            "series_key": "sf_mortgage_delinquency",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Credit quality for PMI claims and MSR valuations.",
        },
        {
            "series_key": "mortgage_debt_service",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Household mortgage burden — affordability constraint beyond sticker rates.",
        },
        {
            "series_key": "kalshi_fm30y_atm",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Market-implied odds year-end 30y clears the ATM strike — rate-path narrative.",
        },
        {
            "series_key": "uwmc_revenue",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Wholesale broker-channel aggregator run-rate (no FMP segments).",
        },
        {
            "series_key": "hm_rate_afford_mentions",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Reddit rate/affordability/HELOC talk — consumer stress surface.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["hm_sub_mortgages_volume", "hm_sub_fthb_volume"],
            "display_name": "Reddit Community Volume (Mortgages / FirstTimeHomeBuyer)",
            "section": "primary",
        },
        {
            "series_key": "hm_sentiment",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Mean sentiment over posts naming lenders, PMI, or HELOC brands.",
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
        "score_id": "home_mortgages_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "components": [
            {
                "series_key": "nyfed_purchase_originations",
                "metric": "yoy_pct",
                "weight": 0.22,
                "polarity": 1,
                "yoy_clip_pct": 40,
            },
            {
                "series_key": "mortgage_30y",
                "metric": "yoy_pct",
                "weight": 0.18,
                "polarity": -1,
                "yoy_clip_pct": 15,
                "source_pack": "home_improvement",
            },
            {
                "series_key": "existing_home_sales",
                "metric": "yoy_pct",
                "weight": 0.15,
                "polarity": 1,
                "yoy_clip_pct": 25,
                "source_pack": "home_improvement",
            },
            {
                "series_key": "nyfed_cashout_refi",
                "metric": "yoy_pct",
                "weight": 0.10,
                "polarity": 1,
                "yoy_clip_pct": 50,
            },
            {
                "series_key": "pfsi_production",
                "metric": "yoy_pct",
                "weight": 0.10,
                "polarity": 1,
                "yoy_clip_pct": 40,
            },
            {
                "series_key": "pfsi_servicing",
                "metric": "yoy_pct",
                "weight": 0.08,
                "polarity": 1,
                "yoy_clip_pct": 25,
            },
            {
                "series_key": "pmi_revenue_stack",
                "metric": "yoy_pct",
                "weight": 0.07,
                "polarity": 1,
                "yoy_clip_pct": 25,
            },
            {
                "series_key": "active_listings",
                "metric": "yoy_pct",
                "weight": 0.05,
                "polarity": 1,
                "yoy_clip_pct": 30,
            },
            {
                "series_key": "sf_mortgage_delinquency",
                "metric": "yoy_pct",
                "weight": 0.05,
                "polarity": -1,
                "yoy_clip_pct": 20,
            },
        ],
        "notes": (
            "Purchase originations + rate (inverted) + existing sales lead; cash-out, "
            "PFSI prod/serv, PMI, listings; delinquency as credit headwind. Reuses "
            "mortgage_30y + existing_home_sales from home_improvement."
        ),
    }
    assert abs(sum(c["weight"] for c in recipe["components"]) - 1.0) < 1e-9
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
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["mac_mini", "contabo"],
            "cadence": "monthly",
            "due": {
                "day_of_month_from": 12,
                "day_of_month_to": 18,
                "max_age_days": 35,
            },
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
            },
            "description": "Home mortgages: NY Fed originations + inventory/credit + FMP prod/serv/PMI + Kalshi 30y.",
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "enabled": True,
            "hosts": ["mac_mini", "contabo"],
            "cadence": "weekly",
            "due": {"weekday": "sun", "max_age_days": 10},
            "freshness": {
                "r2_key": f"themedata/{FORUMS_PACK}/latest.json",
                "as_of_field": "as_of",
            },
            "description": "Home mortgages forums: r/Mortgages + r/FirstTimeHomeBuyer.",
        },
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
