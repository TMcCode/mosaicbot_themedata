#!/usr/bin/env python3
"""Wire Elder Care '26: Senior Living & Nursing Operators pack + forums into config registries."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Elder Care '26: Senior Living & Nursing Operators"
SLUG = "elder-care-26-senior-living-nursing-operators"
GROUP = "Elder Care '26"
GROUP_SLUG = "elder-care-26"


def _load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _save(rel: str, obj: dict) -> None:
    (ROOT / rel).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    cat = _load("config/elder_care_catalog.json")
    fcat = _load("config/elder_care_forums_catalog.json")

    # 1. themes.json
    themes = _load("config/themes.json")
    if not any(t.get("theme_slug") == SLUG for t in themes.get("themes") or []):
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "notes": "v1: BKD/ENSG/SNDA/NHC segments + PACS/EXE.TO/SIA.TO/Amvis/Charm Care; FRED/BLS NAICS 623 wages/ECI/employment/SNF PPI/healthcare construction; wiki; transcripts. Forums: r/nursing+cna+agingparents.",
            }
        )
        _save("config/themes.json", themes)

    # 2. datasets.json
    ds = _load("config/datasets.json")
    existing_ds = {d.get("id") for d in ds.get("datasets") or []}
    added_ds = 0
    for pack_name, c in (("elder_care", cat), ("elder_care_forums", fcat)):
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
        "bkd_resident_service",
        "ensg_skilled_services",
        "ensg_standard_bearer",
        "snda_resident_service",
        "nhc_inpatient_services",
        "nhc_homecare_services",
        "us_elder_care_revenue",
        "pacs_revenue",
        "exe_revenue",
        "sia_revenue",
        "amvis_revenue",
        "charm_care_revenue",
        "nursing_care_wages",
        "nursing_care_eci",
        "nursing_care_employment",
        "snf_ppi",
        "healthcare_construction",
        "wiki_elder_care_basket",
        "elder_care_transcript_keywords",
        "ec_brookdale_mentions",
        "ec_ensign_mentions",
        "ec_genesis_mentions",
        "ec_sunrise_atria_mentions",
        "ec_named_operator_mentions",
        "ec_staffing_waitlist_mentions",
        "ec_nursing_posts",
        "ec_cna_posts",
        "ec_agingparents_posts",
        "ec_operator_sentiment",
    ]
    for k in theme_keys:
        add_att("theme", None, k)

    ticker_map = {
        "BKD": ["bkd_resident_service"],
        "ENSG": ["ensg_skilled_services", "ensg_standard_bearer"],
        "SNDA": ["snda_resident_service"],
        "NHC": ["nhc_inpatient_services", "nhc_homecare_services"],
        "PACS": ["pacs_revenue"],
        "EXE.TO": ["exe_revenue"],
        "SIA.TO": ["sia_revenue"],
        "7071.T": ["amvis_revenue"],
        "6062.T": ["charm_care_revenue"],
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
                    "series_key": "bkd_resident_service",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Brookdale Resident Fees — cleanest private-pay assisted living & memory care revenue print.",
                },
                {
                    "series_key": "ensg_skilled_services",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Ensign Skilled Services — flagship US SNF roll-up and skilled-mix execution.",
                },
                {
                    "series_key": "snda_resident_service",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Sonida Resident Fees — occupancy recovery & turnaround portfolio growth.",
                },
                {
                    "series_key": "nhc_inpatient_services",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "NHC Inpatient Services — steady SNF & assisted living baseline.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "bkd_resident_service",
                        "ensg_skilled_services",
                        "snda_resident_service",
                        "nhc_inpatient_services",
                    ],
                    "sum_series_key": "us_elder_care_revenue",
                    "display_name": "US Elder Care Operator Revenue",
                    "section": "primary",
                    "why_it_matters": "Combined quarterly resident & inpatient revenue across US senior living and SNF operators.",
                },
                {
                    "series_key": "nursing_care_wages",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "BLS NAICS 623 Hourly Wages — #1 bear-case margin pressure (40-65% of opex).",
                },
                {
                    "series_key": "snf_ppi",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "BLS Nursing Care PPI — realized pricing power vs. caregiver wage inflation.",
                },
                {
                    "series_key": "nursing_care_employment",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "BLS NAICS 623 Employment — tracks direct roster recovery vs. contract agency reliance.",
                },
                {
                    "series_key": "nursing_care_eci",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "BLS ECI Total Comp (NAICS 623) — quarterly total compensation incl. benefits/bonuses.",
                },
                {
                    "series_key": "healthcare_construction",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "US Health Care Construction Spending — tracks depressed new bed supply pipeline.",
                },
                {
                    "series_key": "pacs_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "PACS Group — high-growth US SNF acquisition roll-up.",
                },
                {
                    "series_key": "exe_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Extendicare (USD) — Canadian LTC redevelopment & home health continuum.",
                },
                {
                    "series_key": "sia_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Sienna Senior Living (USD) — Canadian retirement & LTC occupancy.",
                },
                {
                    "series_key": "nhc_homecare_services",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "NHC Homecare Services — post-acute home health integration.",
                },
                {
                    "series_key": "wiki_elder_care_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Wikipedia pageviews basket (Assisted living, Nursing home, Memory care, Brookdale, SNF).",
                },
                {
                    "series_key": "elder_care_transcript_keywords",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Earnings call mentions of occupancy, agency/contract labor, skilled mix, Medicaid, and RevPOR.",
                },
                {
                    "series_key": "ec_staffing_waitlist_mentions",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Weekly Reddit talk on staffing ratios, agency shifts, memory care, and assisted living costs.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "ec_brookdale_mentions",
                        "ec_ensign_mentions",
                        "ec_genesis_mentions",
                        "ec_sunrise_atria_mentions",
                    ],
                    "sum_series_key": "ec_named_operator_mentions",
                    "display_name": "Forum Named Elder Care Operators",
                    "section": "primary",
                    "why_it_matters": "Weekly mentions of Brookdale, Ensign/PACS, Genesis, and Sunrise/Atria.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "ec_nursing_posts",
                        "ec_cna_posts",
                        "ec_agingparents_posts",
                    ],
                    "display_name": "Forum Community Volume",
                    "section": "primary",
                    "why_it_matters": "Weekly post volume across r/nursing, r/cna, and r/agingparents.",
                },
                {
                    "series_key": "ec_operator_sentiment",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Frontline and family sentiment on named senior living & SNF operators.",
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
            "pack": "elder_care",
            "score_id": "elder_care_backdrop",
            "history_smooth_months": 3,
            "components": [
                {"series_key": "bkd_resident_service", "metric": "yoy_pct", "weight": 0.14, "polarity": 1, "yoy_clip_pct": 15},
                {"series_key": "ensg_skilled_services", "metric": "yoy_pct", "weight": 0.18, "polarity": 1, "yoy_clip_pct": 20},
                {"series_key": "snda_resident_service", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 25},
                {"series_key": "nhc_inpatient_services", "metric": "yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 15},
                {"series_key": "snf_ppi", "metric": "yoy_pct", "weight": 0.16, "polarity": 1, "yoy_clip_pct": 10},
                {"series_key": "nursing_care_employment", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 10},
                {"series_key": "nursing_care_wages", "metric": "yoy_pct", "weight": 0.18, "polarity": -1, "yoy_clip_pct": 10},
            ],
        }
    )
    _save("config/theme_scores.json", sc)

    # 6. update_schedule.json
    sched = _load("config/update_schedule.json")
    packs = sched.get("packs") or []
    existing_p = {p.get("pack") for p in packs}
    if "elder_care" not in existing_p:
        packs.append(
            {
                "pack": "elder_care",
                "cadence": "monthly",
                "due_day": 16,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/elder_care.py", "--publish"],
            }
        )
    if "elder_care_forums" not in existing_p:
        packs.append(
            {
                "pack": "elder_care_forums",
                "cadence": "weekly",
                "due_weekday": 6,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/elder_care_forums.py"],
            }
        )
    _save("config/update_schedule.json", sched)
    print(f"Wired {THEME} ({SLUG}): +{added_ds} datasets, {len(theme_keys)} theme attachments")


if __name__ == "__main__":
    main()
