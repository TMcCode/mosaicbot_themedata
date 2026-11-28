#!/usr/bin/env python3
"""Wire Business Services '24: Professional Services Consulting pack."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Business Services '24: Professional Services Consulting"
SLUG = "business-services-24-professional-services-consulting"
GROUP = "Business Services"
GROUP_SLUG = "business-services"
PACK = "professional_services_consulting"

# Pyramid series already published by billable_hours — attach, do not republish.
REUSE = [
    ("acn_consulting_revenue", "billable_hours", "Reuse ACN consulting layer"),
    ("acn_outsourcing_revenue", "billable_hours", "Reuse ACN outsourcing layer"),
    ("bah_tm_revenue", "billable_hours", "Reuse BAH T&M contract mix"),
    ("bah_fixed_price_revenue", "billable_hours", "Reuse BAH fixed-price mix"),
    ("bah_cost_reimbursable_revenue", "billable_hours", "Reuse BAH cost-reimbursable"),
    ("acn_revenue", "billable_hours", "Reuse ACN company total"),
    ("bah_revenue", "billable_hours", "Reuse BAH company total"),
    ("epam_revenue", "billable_hours", "Reuse EPAM company total"),
    ("cap_revenue", "billable_hours", "Reuse Capgemini total"),
    ("gib_revenue", "billable_hours", "Reuse CGI total"),
    ("professional_services_employment", "billable_hours", "Reuse NAICS 54 employment"),
    ("professional_services_jolts_openings", "billable_hours", "Reuse NAICS 54 JOLTS"),
    ("nonfarm_productivity", "billable_hours", "Reuse nonfarm productivity"),
    ("bah_federal_obligations", "billable_hours", "Reuse BAH USASpending"),
    ("kalshi_wa_prof_tech_emp_240k", "billable_hours", "Reuse Kalshi WA emp chart-only"),
    ("acn_revenue_per_employee", "billable_hours", "Reuse ACN rev/employee"),
]


def main() -> None:
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    notes = (
        "Specialist advisory: Huron healthcare/education/commercial, FTI disputes "
        "and restructuring, Exponent engineering vs environmental, CRA T&M vs "
        "fixed-price, EPAM regulated verticals, EDGAR utilization (HURN/FCN/CRAI/"
        "EXPO), NAICS 5416 employment, US business bankruptcies, Indeed Legal/"
        "Management postings, Kaufman Hall hospital margin, talent sidebar "
        "(RHI/RGP/KFY). Reuses billable_hours pyramid (ACN/BAH mix, NAICS 54, "
        "productivity). Differs from BS Jobs billable-hours pack."
    )
    found = False
    for t in themes["themes"]:
        if t.get("theme_slug") == SLUG:
            found = True
            packs = list(t.get("packs") or [])
            for p in (PACK, "billable_hours"):
                if p not in packs:
                    packs.append(p)
            t["packs"] = packs
            t["notes"] = notes
            t["theme"] = THEME
            t["group"] = GROUP
            t["group_slug"] = GROUP_SLUG
    if not found:
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "status": "active",
                "stockthemes": True,
                "packs": [PACK, "billable_hours"],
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
    new_ds = []
    for s in catalog.get("series") or []:
        did = s.get("dataset_id") or s.get("key")
        if did in ids:
            continue
        new_ds.append(
            {
                "id": did,
                "label": s.get("display_name") or s.get("short_name") or did,
                "name": s.get("display_name") or s.get("short_name") or did,
                "description": s.get("official_name") or s.get("label") or did,
                "status": "pull",
                "license": "free",
                "provider": s.get("source"),
                "access": s.get("access") or "api",
                "cadence": s.get("cadence") or "quarterly",
                "as_of_semantics": s.get("as_of_semantics") or "period_end",
                "pack": PACK,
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
    for series_key, pack, note in REUSE:
        if add_att(series_key=series_key, pack=pack, note=note):
            n_att += 1

    ticker_map = {
        "HURN": [
            "hurn_healthcare_revenue",
            "hurn_education_revenue",
            "hurn_commercial_revenue",
            "hurn_consulting_utilization",
            "hurn_digital_utilization",
            "hurn_revenue",
        ],
        "FCN": [
            "fcn_corporate_finance_revenue",
            "fcn_forensic_litigation_revenue",
            "fcn_economic_revenue",
            "fcn_cf_utilization",
            "fcn_flc_utilization",
            "fcn_revenue",
        ],
        "EXPO": [
            "expo_engineering_revenue",
            "expo_environmental_revenue",
            "expo_utilization",
            "expo_revenue",
        ],
        "CRAI": [
            "crai_tm_revenue",
            "crai_fixed_price_revenue",
            "crai_utilization",
            "crai_revenue",
        ],
        "EPAM": [
            "epam_financial_services_revenue",
            "epam_healthcare_vertical_revenue",
            "epam_software_hitech_revenue",
        ],
        "RHI": ["rhi_contract_talent_revenue", "rhi_permanent_placement_revenue"],
        "RGP": [
            "rgp_consulting_revenue",
            "rgp_ondemand_revenue",
            "rgp_outsourced_revenue",
        ],
        "KFY": [
            "kfy_industrial_revenue",
            "kfy_financial_revenue",
            "kfy_life_sciences_revenue",
        ],
        "ACN": ["acn_consulting_revenue", "acn_outsourcing_revenue"],
        "BAH": ["bah_tm_revenue", "bah_fixed_price_revenue"],
        "GLOB": ["glob_revenue"],
        "ICFI": ["icfi_revenue"],
        "HSII": ["hsii_revenue"],
        "NSP": ["nsp_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            pack = (
                "billable_hours"
                if k.startswith(("acn_", "bah_")) and k in {r[0] for r in REUSE}
                else PACK
            )
            if add_att(series_key=k, scope="ticker", ticker=ticker, pack=pack):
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
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Utilization (Huron / FTI CF / CRA / Exponent)",
                    "series_keys": [
                        "hurn_consulting_utilization",
                        "fcn_cf_utilization",
                        "crai_utilization",
                        "expo_utilization",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "The thesis watches utilization in the high-70s. Soft prints "
                        "below ~73% are the early warning for discretionary cuts."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Huron healthcare / education / commercial",
                    "series_keys": [
                        "hurn_healthcare_revenue",
                        "hurn_education_revenue",
                        "hurn_commercial_revenue",
                    ],
                    "sum_series_key": "hurn_advisory_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Regulated healthcare and education versus discretionary "
                        "commercial advisory — the specialist book billable hours "
                        "does not own."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "FTI disputes and restructuring",
                    "series_keys": [
                        "fcn_corporate_finance_revenue",
                        "fcn_forensic_litigation_revenue",
                        "fcn_economic_revenue",
                    ],
                    "sum_series_key": "fcn_disputes_restructuring_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Distress, litigation, and economic expert work that AI "
                        "commoditizes slowly."
                    ),
                },
                {
                    "series_key": "us_business_chapter11_filings",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Chapter 11 filings are the pipeline for FTI corporate "
                        "finance and restructuring demand."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Exponent engineering vs environmental",
                    "series_keys": [
                        "expo_engineering_revenue",
                        "expo_environmental_revenue",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Failure analysis and disputes versus environmental and "
                        "health — scarce technical judgment."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "CRA T&M vs fixed-price",
                    "series_keys": ["crai_tm_revenue", "crai_fixed_price_revenue"],
                    "section": "primary",
                    "why_it_matters": (
                        "Fixed-price share is the outcome-contract bear case inside "
                        "a specialist firm."
                    ),
                },
                {
                    "series_key": "crai_fixed_price_share",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Rising fixed-price share with flat utilization is margin "
                        "risk if productivity gains are passed through."
                    ),
                },
                {
                    "series_key": "management_consulting_employment",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "NAICS 5416 is this theme's own headcount — narrower than "
                        "the billable-hours NAICS 54 / 5415 pair."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Huron consulting vs digital utilization",
                    "series_keys": [
                        "hurn_consulting_utilization",
                        "hurn_digital_utilization",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Digital running ahead of consulting is the AI-delivery "
                        "book working; both soft is a freeze signal."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Huron billable vs managed-services headcount",
                    "series_keys": [
                        "hurn_revenue_generating_professionals",
                        "hurn_managed_services_professionals",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Shift into managed services is the outcome-contract "
                        "insulation the thesis describes."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "FTI CF utilization vs bill rate",
                    "series_keys": ["fcn_cf_utilization", "fcn_cf_bill_rate"],
                    "section": "more",
                    "why_it_matters": (
                        "Soft utilization with rising rates means idle capacity "
                        "has not yet forced price cuts."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "CRA consultant pyramid",
                    "series_keys": [
                        "crai_officers",
                        "crai_senior_staff",
                        "crai_junior_staff",
                    ],
                    "sum_series_key": "crai_consultant_headcount",
                    "section": "more",
                    "why_it_matters": (
                        "Junior share inside a specialist firm is the AI "
                        "substitution surface Accenture's total headcount hides."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "EPAM regulated vs software verticals",
                    "series_keys": [
                        "epam_financial_services_revenue",
                        "epam_healthcare_vertical_revenue",
                        "epam_software_hitech_revenue",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Whether regulated verticals take share from software and "
                        "hi-tech inside EPAM's client mix."
                    ),
                },
                {
                    "series_key": "kaufman_hospital_operating_margin",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "more",
                    "why_it_matters": (
                        "Hospital margin stress feeds Huron's healthcare "
                        "cost-takeout and RCM managed-services demand."
                    ),
                },
                {
                    "series_key": "indeed_legal_postings",
                    "metric": "wma4",
                    "chart_type": "line",
                    "section": "more",
                    "why_it_matters": (
                        "Legal hiring is the free public proxy closest to "
                        "forensic and economic expert demand."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Robert Half contract vs permanent",
                    "series_keys": [
                        "rhi_contract_talent_revenue",
                        "rhi_permanent_placement_revenue",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Permanent growing faster than contract is clients "
                        "internalizing capacity — talent-market sidebar."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Resources Connection mix",
                    "series_keys": [
                        "rgp_consulting_revenue",
                        "rgp_ondemand_revenue",
                        "rgp_outsourced_revenue",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Consulting versus on-demand talent at RGP — only the "
                        "post-2024 professional-services taxonomy."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Accenture consulting vs outsourcing (reuse)",
                    "series_keys": [
                        "acn_consulting_revenue",
                        "acn_outsourcing_revenue",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Pyramid context from billable_hours — managed delivery "
                        "versus classic consulting."
                    ),
                },
                {
                    "series_key": "us_business_bankruptcy_filings",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": "Broader business-filing backdrop for distress work.",
                },
            ],
        }
    )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards: theme board rewritten")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    recipes = [
        r
        for r in (scores.get("themes") or scores.get("recipes") or [])
        if r.get("theme_slug") != SLUG
    ]
    # Support both shapes used in this repo.
    container_key = "themes" if "themes" in scores else "recipes"
    recipes.append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "score_id": "professional_services_consulting_backdrop",
            "label": "Professional services consulting backdrop",
            "pack": PACK,
            "status": "active",
            "signal": {
                "yoy_clip_pct": 12.0,
                "exclude_incomplete_month": True,
                "history_smooth_months": 3,
                "note": (
                    "Specialist utilization + regulated practice growth + 5416 "
                    "employment + Chapter 11. Staffing names and pyramid totals "
                    "stay chart-only."
                ),
            },
            "components": [
                {
                    "series_key": "hurn_consulting_utilization",
                    "metric": "yoy_pct",
                    "weight": 1.2,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "Huron consulting utilization — thesis watchpoint.",
                },
                {
                    "series_key": "hurn_healthcare_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.1,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "Huron healthcare advisory demand.",
                },
                {
                    "series_key": "fcn_disputes_restructuring_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.1,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "FTI distress / litigation / economic book.",
                },
                {
                    "series_key": "fcn_cf_utilization",
                    "metric": "yoy_pct",
                    "weight": 0.9,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "FTI corporate-finance utilization.",
                },
                {
                    "series_key": "expo_engineering_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.8,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "Exponent engineering / scientific demand.",
                },
                {
                    "series_key": "crai_utilization",
                    "metric": "yoy_pct",
                    "weight": 0.7,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "CRA companywide utilization.",
                },
                {
                    "series_key": "epam_regulated_verticals_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.6,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "EPAM financial + healthcare vertical mix.",
                },
                {
                    "series_key": "management_consulting_employment",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.7,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "NAICS 5416 management-consulting employment.",
                },
                {
                    "series_key": "us_business_chapter11_filings",
                    "metric": "yoy_pct",
                    "weight": 0.5,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "Chapter 11 pipeline for restructuring advisory.",
                },
                {
                    "series_key": "acn_consulting_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.35,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": "billable_hours",
                    "rationale": "Reuse ACN consulting growth as pyramid context.",
                },
            ],
            "notes": (
                "Staffing (RHI/RGP/KFY/HSII/NSP), forums, Kalshi, and IT-pyramid "
                "totals chart-only. Utilization YoY can be jumpy — smooth 3m."
            ),
        }
    )
    scores[container_key] = recipes
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("theme_scores: recipe rewritten")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = sched.get("packs") or []
    if not any(p.get("id") == PACK for p in packs):
        packs.append(
            {
                "id": PACK,
                "job": f"jobs/{PACK}.py",
                "enabled": True,
                "hosts": ["vps", "any"],
                "cadence": "weekly",
                "due": {"weekdays": ["Wed"], "max_age_days": 8},
                "freshness": {
                    "r2_key": f"themedata/{PACK}/metrics_latest.json",
                    "as_of_field": "as_of",
                    "local_relative": f"data/{PACK}/latest.json",
                },
                "description": (
                    "Professional services consulting — specialist segments, "
                    "EDGAR utilization, NAICS 5416, bankruptcies, Indeed, "
                    "Kaufman Hall."
                ),
            }
        )
        sched["packs"] = packs
        sched_path.write_text(json.dumps(sched, indent=2) + "\n")
        print("schedule: added")
    else:
        print("schedule: exists")


if __name__ == "__main__":
    main()
