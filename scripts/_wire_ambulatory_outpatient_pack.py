#!/usr/bin/env python3
"""Wire Hospitals '26 ambulatory / outpatient migration pack."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Hospitals '26: Ambulatory Surgery & Outpatient Migration"
SLUG = "hospitals-26-ambulatory-surgery-outpatient-migration"
GROUP = "Hospitals"
GROUP_SLUG = "hospitals"
PACK = "ambulatory_outpatient"
FORUMS = "ambulatory_outpatient_forums"

REUSE = [
    (
        "cms_ma_enrollment",
        "life_health_distribution",
        "Reuse MA enrollment — steerage backdrop, not the procedure migration",
    ),
    (
        "cms_ma_penetration",
        "life_health_distribution",
        "Reuse MA penetration — commercial/MA site-of-care steerage",
    ),
    (
        "physician_offices_employment",
        "diagnostic_platforms",
        "Reuse physician-office jobs (NAICS 6211) — office leakage, not ASCs",
    ),
]


def main() -> None:
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    notes = (
        "Tenet Ambulatory Care vs Hospital Operations, Surgery Partners + RadNet "
        "totals, Medical Facilities, HCA payer mix, BLS 6214 vs 622 jobs and wages, "
        "CPI hospital vs physician services, NHS RTT incomplete pathways, Ramsay + "
        "Spire. Forums: r/anesthesiology + r/CRNA + r/surgery site-of-care talk, "
        "r/doctorsUK surgical hubs kept separate. Reuses MA penetration and "
        "physician-office employment. One Health Group has no FMP symbol. "
        "Differs from life-and-health distribution and diagnostic platforms."
    )
    found = False
    for t in themes["themes"]:
        if t.get("theme_slug") == SLUG:
            found = True
            packs = list(t.get("packs") or [])
            for p in (
                PACK,
                FORUMS,
                "life_health_distribution",
                "diagnostic_platforms",
            ):
                if p not in packs:
                    packs.append(p)
            t["packs"] = packs
            t["notes"] = notes
    if not found:
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "status": "active",
                "stockthemes": True,
                "packs": [
                    PACK,
                    FORUMS,
                    "life_health_distribution",
                    "diagnostic_platforms",
                ],
                "notes": notes,
            }
        )
        print("themes: added")
    else:
        print("themes: exists (packs refreshed)")
    themes_path.write_text(json.dumps(themes, indent=2) + "\n")

    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text())
    ids = {d.get("id") for d in ds.get("datasets") or []}
    catalog = json.loads((ROOT / "config" / f"{PACK}_catalog.json").read_text())
    fcatalog = json.loads((ROOT / "config" / f"{FORUMS}_catalog.json").read_text())
    new_ds = []
    for pack_name, cat in ((PACK, catalog), (FORUMS, fcatalog)):
        for s in cat.get("series") or []:
            did = s.get("dataset_id") or s.get("key")
            if did in ids:
                continue
            new_ds.append(
                {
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
                    "pack": pack_name,
                    "series_keys": [s["key"]],
                    "source": s.get("source"),
                }
            )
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
    pack_keys = {s["key"] for s in catalog["series"]}
    forum_keys = {s["key"] for s in fcatalog["series"]}

    def add_att(*, series_key, scope="theme", ticker=None, pack=None, note=None):
        key = (SLUG, series_key, ticker, scope)
        if key in existing_pairs:
            return False
        row = {
            "scope": scope,
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "series_key": series_key,
            "pack": pack or PACK,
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
        if add_att(series_key=k, pack=FORUMS):
            n_att += 1
    for series_key, pack, note in REUSE:
        if add_att(series_key=series_key, pack=pack, note=note):
            n_att += 1
    ticker_map = {
        "THC": ["thc_ambulatory_revenue", "thc_hospital_operations_revenue"],
        "SGRY": ["sgry_revenue"],
        "RDNT": ["rdnt_revenue"],
        "HCA": [
            "hca_managed_care_revenue",
            "hca_managed_medicare_revenue",
            "hca_medicare_revenue",
            "hca_medicaid_revenue",
            "hca_managed_medicaid_revenue",
        ],
        "DR.TO": ["medical_facilities_revenue"],
        "RHC.AU": ["ramsay_revenue"],
        "SPI.LSE": ["spire_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            if add_att(series_key=k, scope="ticker", ticker=ticker):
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
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Tenet ambulatory vs hospital",
                    "series_keys": [
                        "thc_ambulatory_revenue",
                        "thc_hospital_operations_revenue",
                    ],
                    "sum_series_key": "thc_care_delivery",
                    "section": "primary",
                    "why_it_matters": (
                        "The only listed facility split. Ambulatory Care is USPI "
                        "and the freestanding business; hospital operations is the "
                        "acute book."
                    ),
                },
                {
                    "series_key": "thc_ambulatory_share",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Share of the two-segment sum. Growth has been in "
                        "ambulatory dollars; the mix has stayed near a quarter."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Freestanding outpatient platforms",
                    "series_keys": ["sgry_revenue", "rdnt_revenue"],
                    "sum_series_key": "outpatient_platform_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Surgery Partners is the ASC operator. RadNet is "
                        "freestanding imaging. Neither is an acute hospital."
                    ),
                },
                {
                    "series_key": "medical_facilities_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Specialty surgical hospitals — a step down from acute "
                        "care, smaller than the ASC and imaging platforms."
                    ),
                },
                {
                    "series_key": "outpatient_vs_hospital_employment",
                    "metric": "m3_avg",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Outpatient care center jobs per 100 hospital jobs. "
                        "NAICS 6214 versus 622 — the macro migration."
                    ),
                },
                {
                    "series_key": "hospital_vs_physician_cpi",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Hospital prices relative to physician services. A wider "
                        "gap is the cost reason payers steer cases out."
                    ),
                },
                {
                    "series_key": "hospital_vs_outpatient_wage",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Hospital hourly pay versus outpatient care centers, "
                        "from the BLS CES API. FRED does not carry these series."
                    ),
                },
                {
                    "series_key": "nhs_rtt_incomplete",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "England's consultant-led waiting list, from the NHS "
                        "overview timeseries workbook."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "HCA revenue by payer",
                    "series_keys": [
                        "hca_managed_care_revenue",
                        "hca_managed_medicare_revenue",
                        "hca_medicare_revenue",
                        "hca_medicaid_revenue",
                        "hca_managed_medicaid_revenue",
                        "hca_international_revenue",
                    ],
                    "sum_series_key": "hca_payer_mix",
                    "section": "other",
                    "why_it_matters": (
                        "HCA does not report an ambulatory segment. This is the "
                        "hospital incumbent's payer book."
                    ),
                },
                {
                    "series_key": "spire_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "other",
                    "why_it_matters": "UK private hospitals. Kept off the US stack.",
                },
                {
                    "series_key": "ramsay_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "other",
                    "why_it_matters": (
                        "Ramsay in USD. Australia and Europe, not a US ASC series."
                    ),
                },
                {
                    "series_key": "cms_ma_penetration",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "other",
                    "why_it_matters": (
                        "Medicare Advantage penetration (reused) — the payer "
                        "channel that steers site of care."
                    ),
                },
                {
                    "series_key": "physician_offices_employment",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "other",
                    "why_it_matters": (
                        "Physician offices (reused, NAICS 6211). Site-neutral "
                        "payment can push simpler cases here, past the ASC."
                    ),
                },
                {
                    "series_key": "aso_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Earnings-call hits on the IPO list, ASCs, site-neutral "
                        "pay, USPI, and CRNA/locum staffing."
                    ),
                },
                {
                    "series_key": "aso_site_of_care_mentions",
                    "metric": "wma4",
                    "chart_type": "bar",
                    "section": "forum",
                    "why_it_matters": (
                        "ASC, site-neutral, inpatient-only, and CRNA/locum talk "
                        "on r/anesthesiology, r/CRNA, and r/surgery."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "US clinician forum volume",
                    "series_keys": [
                        "aso_anesthesiology_posts",
                        "aso_crna_posts",
                        "aso_surgery_posts",
                    ],
                    "sum_series_key": "aso_community_volume",
                    "section": "forum",
                    "why_it_matters": (
                        "Weekly posts on the three clinician subs. Category "
                        "mentions stay off this stack."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Site-of-care vs UK hub sentiment",
                    "series_keys": [
                        "aso_site_of_care_sentiment",
                        "aso_uk_hub_sentiment",
                    ],
                    "section": "forum",
                    "why_it_matters": (
                        "US staffing and site-of-care tone versus UK surgical-hub "
                        "talk. The UK series is not blended into the US line."
                    ),
                },
                {
                    "series_key": "aso_uk_surgical_hub_mentions",
                    "metric": "wma4",
                    "chart_type": "bar",
                    "section": "forum",
                    "why_it_matters": (
                        "r/doctorsUK surgical hubs, waiting lists, and private "
                        "hospitals. Kept off the US mention series."
                    ),
                },
                {
                    "series_key": "aso_doctorsuk_posts",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "forum",
                    "why_it_matters": "r/doctorsUK weekly volume, separate from the US stack.",
                },
            ],
        }
    )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards: theme board written")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    recipes = [r for r in (scores.get("themes") or []) if r.get("theme_slug") != SLUG]
    recipes.append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "pack": PACK,
            "status": "active",
            "signal": {"yoy_clip_pct": 10, "exclude_incomplete_month": True},
            "components": [
                {
                    "series_key": "thc_ambulatory_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.4,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "outpatient_platform_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.1,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "medical_facilities_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.35,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "outpatient_vs_hospital_employment",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.9,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "hospital_vs_physician_cpi",
                    "metric": "yoy_pct",
                    "weight": 0.45,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "hospital_vs_outpatient_wage",
                    "metric": "yoy_pct",
                    "weight": 0.4,
                    "polarity": -1,
                    "enabled": True,
                },
                {
                    "series_key": "nhs_rtt_incomplete",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.35,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "spire_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.25,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "ramsay_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.25,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "cms_ma_penetration",
                    "metric": "yoy_pct",
                    "weight": 0.25,
                    "polarity": 1,
                    "enabled": True,
                    "source_pack": "life_health_distribution",
                },
            ],
        }
    )
    scores["themes"] = recipes
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("theme_scores: recipe written")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = sched.get("packs") or []
    if PACK not in {p.get("id") for p in packs}:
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
                    "Ambulatory surgery / outpatient migration — Tenet segments, "
                    "ASC and imaging totals, BLS jobs and wages, CPI gap, NHS RTT."
                ),
            }
        )
        print("schedule: added", PACK)
    if FORUMS not in {p.get("id") for p in packs}:
        packs.append(
            {
                "id": FORUMS,
                "job": f"jobs/{FORUMS}.py",
                "enabled": True,
                "hosts": ["vps", "any"],
                "cadence": "weekly",
                "due": {"weekdays": ["Sun"], "max_age_days": 8},
                "freshness": {
                    "r2_key": f"themedata/{FORUMS}/metrics_latest.json",
                    "as_of_field": "as_of",
                    "local_relative": f"data/{FORUMS}/latest.json",
                },
                "description": "Weekly Arctic Shift clinician forums. Soft-fail OK.",
            }
        )
        print("schedule: added", FORUMS)
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("done")


if __name__ == "__main__":
    main()
