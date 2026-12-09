#!/usr/bin/env python3
"""Wire Biotech '26: AI Drug Discovery pack + forums into config registries."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Biotech '26: AI Drug Discovery"
SLUG = "biotech-26-ai-drug-discovery"
GROUP = "Biotech '26"
GROUP_SLUG = "biotech-26"


def _load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _save(rel: str, obj: dict) -> None:
    (ROOT / rel).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    cat = _load("config/ai_drug_discovery_catalog.json")
    fcat = _load("config/ai_drug_discovery_forums_catalog.json")

    # 1. themes.json
    themes = _load("config/themes.json")
    if not any(t.get("theme_slug") == SLUG for t in themes.get("themes") or []):
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "notes": "v1: SDGR Hosted/Software + TWST Antibody Discovery/NGS + RXRX License/Service + ABCL Research Fees + Insilico/XtalPi/ABSI/RLAY; ClinicalTrials AI & Ph2/3; PubMed generative biology; NIH RePORTER; FRED DFF; wiki; transcripts. Forums: r/bioinformatics+computationalchemistry+biotech.",
            }
        )
        _save("config/themes.json", themes)

    # 2. datasets.json
    ds = _load("config/datasets.json")
    existing_ds = {d.get("id") for d in ds.get("datasets") or []}
    added_ds = 0
    for pack_name, c in (("ai_drug_discovery", cat), ("ai_drug_discovery_forums", fcat)):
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
        "sdgr_hosted_software",
        "sdgr_software_revenue",
        "twst_antibody_discovery",
        "twst_ngs_tools",
        "rxrx_license_service",
        "abcl_research_fees",
        "ai_discovery_platform_revenue",
        "sdgr_revenue",
        "twst_revenue",
        "ct_ai_drug_trials",
        "ct_ai_drug_phase23_trials",
        "pubmed_ai_drug_discovery",
        "nih_ai_drug_grants",
        "fed_funds_rate",
        "wiki_ai_drug_basket",
        "ai_drug_transcript_keywords",
        "aidd_alphafold_mentions",
        "aidd_schrodinger_mentions",
        "aidd_recursion_mentions",
        "aidd_insilico_mentions",
        "aidd_twist_mentions",
        "aidd_absci_abcellera_mentions",
        "aidd_named_platform_mentions",
        "aidd_genbio_mentions",
        "aidd_bioinformatics_posts",
        "aidd_compchem_posts",
        "aidd_biotech_posts",
        "aidd_platform_sentiment",
    ]
    for k in theme_keys:
        add_att("theme", None, k)

    ticker_map = {
        "SDGR": ["sdgr_hosted_software", "sdgr_software_revenue", "sdgr_revenue"],
        "TWST": ["twst_antibody_discovery", "twst_ngs_tools", "twst_revenue"],
        "RXRX": ["rxrx_license_service", "rxrx_revenue"],
        "ABCL": ["abcl_research_fees", "abcl_revenue"],
        "ABSI": ["absi_revenue"],
        "RLAY": ["rlay_revenue"],
        "3696.HK": ["insilico_revenue"],
        "2228.HK": ["xtalpi_revenue"],
        "LLY": ["ai_drug_transcript_keywords"],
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
                    "series_key": "sdgr_hosted_software",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Schrödinger Hosted Software — cleanest SaaS / Bunsen cloud adoption print.",
                },
                {
                    "series_key": "twst_antibody_discovery",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Twist Antibody Discovery — wet-dry loop synthetic DNA & screening demand from AI biopharma.",
                },
                {
                    "series_key": "rxrx_license_service",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Recursion License & Service — pharma co-development monetization.",
                },
                {
                    "series_key": "abcl_research_fees",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "AbCellera Research Fees — partner-funded antibody discovery activity.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "sdgr_software_revenue",
                        "twst_antibody_discovery",
                        "rxrx_license_service",
                        "abcl_research_fees",
                    ],
                    "sum_series_key": "ai_discovery_platform_revenue",
                    "display_name": "AI Discovery Platform Revenue",
                    "section": "primary",
                    "why_it_matters": "Combined quarterly revenue across pure-play computational software, wet-dry DNA/antibody, and partner fees.",
                },
                {
                    "series_key": "ct_ai_drug_phase23_trials",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Phase II/III AI drug trials — direct test of the bear case on human clinical translation.",
                },
                {
                    "series_key": "ct_ai_drug_trials",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Total new AI/ML drug clinical trials posted monthly.",
                },
                {
                    "series_key": "pubmed_ai_drug_discovery",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "PubMed generative protein design & AI drug discovery papers — scientific velocity & open-source pace.",
                },
                {
                    "series_key": "nih_ai_drug_grants",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "NIH RePORTER grant awards for AI drug discovery — non-dilutive research funding.",
                },
                {
                    "series_key": "twst_ngs_tools",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Twist NGS Tools — adjacent sequencing/biofoundry consumables demand.",
                },
                {
                    "series_key": "fed_funds_rate",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Fed Funds rate — cost of capital for cash-burning AI biotech platforms.",
                },
                {
                    "series_key": "wiki_ai_drug_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Wikipedia pageviews basket (AlphaFold, Schrödinger, Recursion, Protein design).",
                },
                {
                    "series_key": "ai_drug_transcript_keywords",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Earnings call mentions of AI drug discovery, generative biology, Bunsen, and biofoundries.",
                },
                {
                    "series_key": "aidd_genbio_mentions",
                    "metric": "w4_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Practitioner discussion of generative biology, protein design, and molecular docking.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "aidd_alphafold_mentions",
                        "aidd_schrodinger_mentions",
                        "aidd_recursion_mentions",
                        "aidd_insilico_mentions",
                        "aidd_twist_mentions",
                        "aidd_absci_abcellera_mentions",
                    ],
                    "sum_series_key": "aidd_named_platform_mentions",
                    "display_name": "Forum Named AI Drug Platforms",
                    "section": "primary",
                    "why_it_matters": "Weekly mentions of AlphaFold/ESMFold, Schrödinger/Bunsen, Recursion, Insilico, Twist, and Absci/AbCellera.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "aidd_bioinformatics_posts",
                        "aidd_compchem_posts",
                        "aidd_biotech_posts",
                    ],
                    "display_name": "Forum Community Volume",
                    "section": "primary",
                    "why_it_matters": "Weekly post volume across r/bioinformatics, r/computationalchemistry, and r/biotech.",
                },
                {
                    "series_key": "aidd_platform_sentiment",
                    "metric": "w4_avg",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Combined practitioner sentiment on named AI drug discovery platforms.",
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
            "pack": "ai_drug_discovery",
            "score_id": "ai_drug_discovery_backdrop",
            "history_smooth_months": 3,
            "components": [
                {"series_key": "sdgr_hosted_software", "metric": "yoy_pct", "weight": 0.18, "polarity": 1, "yoy_clip_pct": 40},
                {"series_key": "twst_antibody_discovery", "metric": "yoy_pct", "weight": 0.18, "polarity": 1, "yoy_clip_pct": 40},
                {"series_key": "rxrx_license_service", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 50},
                {"series_key": "abcl_research_fees", "metric": "yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 50},
                {"series_key": "ct_ai_drug_phase23_trials", "metric": "m3_avg_yoy_pct", "weight": 0.18, "polarity": 1, "yoy_clip_pct": 40},
                {"series_key": "wiki_ai_drug_basket", "metric": "m3_avg_yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 40},
                {"series_key": "fed_funds_rate", "metric": "yoy_pct", "weight": 0.14, "polarity": -1, "yoy_clip_pct": 25},
            ],
        }
    )
    _save("config/theme_scores.json", sc)

    # 6. update_schedule.json
    sched = _load("config/update_schedule.json")
    packs = sched.get("packs") or []
    existing_p = {p.get("pack") for p in packs}
    if "ai_drug_discovery" not in existing_p:
        packs.append(
            {
                "pack": "ai_drug_discovery",
                "cadence": "monthly",
                "due_day": 14,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/ai_drug_discovery.py", "--publish"],
            }
        )
    if "ai_drug_discovery_forums" not in existing_p:
        packs.append(
            {
                "pack": "ai_drug_discovery_forums",
                "cadence": "weekly",
                "due_weekday": 4,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/ai_drug_discovery_forums.py", "--publish"],
            }
        )
    _save("config/update_schedule.json", sched)
    print(f"Wired {THEME} ({SLUG}): +{added_ds} datasets, {len(theme_keys)} theme attachments")


if __name__ == "__main__":
    main()
