#!/usr/bin/env python3
"""Wire Data Owners '25: Legal, Regulatory & IP Information pack + forums."""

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

THEME = "Data Owners '25: Legal, Regulatory & IP Information"
SLUG = "data-owners-25-legal-regulatory-ip-information"
GROUP = "Data Owners"
GROUP_SLUG = "data-owners"
PACK = "legal_regulatory_ip"
FORUMS_PACK = "legal_regulatory_ip_forums"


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
            "v1: BR Recurring + CLVT Subscription + DOCU Subscription + VERX Cloud "
            "+ WK License stack + TRI/RELX/WKL spine + MSCI ESG + NWSA Dow Jones + "
            "LAW Software + TYL SaaS + NOTE + Federal Register mandates + "
            "USASpending + transcripts + wiki. Includes legal-services emp/BFS/PPI + "
            "legal-AI brands (CoCounsel/Lexis/Westlaw). Forums: r/legaltech+RegTech+accounting. "
            "Differs from Legal Software (demand backdrop) and Regulatory Testing "
            "(WK/BSY/CDNS)."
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
                "cadence": s.get("cadence", "weekly"),
                "as_of_semantics": s.get("as_of_semantics", "period_end"),
                "pack": pack_name,
                "series_keys": [s["key"]],
            }
            if did in by_id:
                rows[by_id[did]].update(rec)
            else:
                by_id[did] = len(rows)
                rows.append(rec)
    _save(p, d)
    return d


THEME_KEYS = [
    "lri_data_owner_recurring_stack",
    "lri_br_recurring",
    "lri_clvt_subscription",
    "lri_docu_subscription",
    "lri_verx_cloud",
    "lri_wk_license",
    "lri_legal_research_spine",
    "lri_tri_revenue",
    "lri_relx_revenue",
    "lri_wkl_revenue",
    "lri_msci_esg",
    "lri_nwsa_dow_jones",
    "lri_law_software",
    "lri_tyl_saas",
    "lri_note_subscription",
    "lri_reg_mandate_docs",
    "lri_uspto_upr_allowances",
    "lri_edgar_compliance_filings",
    "lri_edgar_form_sd",
    "usaspending_legal_public_tech",
    "lri_transcript_keywords",
    "lri_wiki_basket",
    "lri_named_brand_mentions",
    "lri_vertex_mentions",
    "lri_workiva_mentions",
    "lri_docusign_mentions",
    "lri_clarivate_mentions",
    "lri_category_mentions",
    "lri_sub_legaltech_volume",
    "lri_sub_regtech_volume",
    "lri_sub_accounting_volume",
    "lri_reg_sentiment",
]

REUSE_KEYS = [
    "legal_services_employment",
    "bfs_business_applications",
    "corporate_profits_after_tax",
    "legal_services_ppi",
    "legaltech_named_product_mentions",
    "legaltech_cocounsel_mentions",
    "legaltech_lexis_mentions",
    "legaltech_westlaw_mentions",
    "legaltech_ai_tools_sentiment",
]

TICKER_MAP = [
    ("BR", "lri_br_recurring"),
    ("CLVT", "lri_clvt_subscription"),
    ("DOCU", "lri_docu_subscription"),
    ("VERX", "lri_verx_cloud"),
    ("WK", "lri_wk_license"),
    ("TRI", "lri_tri_revenue"),
    ("RELX", "lri_relx_revenue"),
    ("WKL.AS", "lri_wkl_revenue"),
    ("MSCI", "lri_msci_esg"),
    ("NWSA", "lri_nwsa_dow_jones"),
    ("LAW", "lri_law_software"),
    ("TYL", "lri_tyl_saas"),
    ("NOTE", "lri_note_subscription"),
    ("LZ", "lri_lz_revenue"),
    ("OTEX", "lri_otex_revenue"),
    ("LSEG.L", "lri_lseg_revenue"),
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
    for k in REUSE_KEYS:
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
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "lri_br_recurring",
                "lri_clvt_subscription",
                "lri_docu_subscription",
                "lri_verx_cloud",
                "lri_wk_license",
            ],
            "sum_series_key": "lri_data_owner_recurring_stack",
            "display_name": "Data-owner recurring revenue (BR+CLVT+DOCU+VERX+WK)",
            "section": "primary",
            "why_it_matters": "Core thesis — proprietary recurring content/compliance seats.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "lri_tri_revenue",
                "lri_relx_revenue",
                "lri_wkl_revenue",
            ],
            "sum_series_key": "lri_legal_research_spine",
            "display_name": "Legal research / professional info (TRI+RELX+WKL, half-year)",
            "section": "primary",
            "why_it_matters": "Westlaw/Lexis/Wolters spine — half-year (RELX/WKL semi-annual; TRI summed into H1/H2).",
        },
        {
            "series_key": "lri_msci_esg",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "CSRD / climate-disclosure adjacency.",
        },
        {
            "series_key": "lri_nwsa_dow_jones",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Factiva / professional news-intel adjacency.",
        },
        {
            "series_key": "lri_verx_cloud",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Tax / e-invoicing cloud mandate hero.",
        },
        {
            "series_key": "lri_law_software",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "DISCO eDiscovery software cut.",
        },
        {
            "series_key": "lri_tyl_saas",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Public-sector SaaS system-of-record modernization.",
        },
        {
            "series_key": "lri_reg_mandate_docs",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Federal Register e-invoicing/CSRD/BOI mandate intensity.",
        },
        {
            "series_key": "lri_uspto_upr_allowances",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "USPTO UPR allowance cadence — IP leaf for Clarivate/Derwent-style patent data demand.",
        },
        {
            "series_key": "lri_edgar_compliance_filings",
            "metric": "m3_avg",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "EDGAR filings mentioning CSRD/BOI/e-invoicing/climate disclosure — public compliance intensity.",
        },
        {
            "series_key": "lri_edgar_form_sd",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Form SD specialized disclosures (conflict minerals) — May filing season; use Level, not YoY (off-season bases near zero).",
        },
        {
            "series_key": "usaspending_legal_public_tech",
            "metric": "m3_avg",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Federal awards for Tyler / Westlaw / Lexis / legal-tech keywords — public-sector demand. Prefer level/3M avg; YoY blows up on deobligation months.",
        },
        {
            "series_key": "legal_services_employment",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "US legal-services employment — seat base for research and practice software.",
        },
        {
            "series_key": "bfs_business_applications",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "US new business applications — formation funnel for transactional legal products.",
        },
        {
            "series_key": "lri_transcript_keywords",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "AI monetization + mandate language on earnings calls.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "legaltech_cocounsel_mentions",
                "legaltech_lexis_mentions",
                "legaltech_westlaw_mentions",
            ],
            "sum_series_key": "legaltech_named_product_mentions",
            "display_name": "Forum legal-AI research brands",
            "section": "primary",
            "why_it_matters": "CoCounsel / Lexis / Westlaw practitioner talk on r/legaltech.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "lri_vertex_mentions",
                "lri_workiva_mentions",
                "lri_docusign_mentions",
                "lri_clarivate_mentions",
            ],
            "sum_series_key": "lri_named_brand_mentions",
            "display_name": "Forum data-owner brand mentions",
            "section": "primary",
            "why_it_matters": "r/legaltech + RegTech/accounting discourse on compliance data owners.",
        },
        {
            "series_key": "lri_category_mentions",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "E-invoicing / CSRD / regtech category talk — not stacked into brands.",
        },
        {
            "series_key": "lri_sub_legaltech_volume",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "r/legaltech practitioner traffic — do not stack with r/accounting (general sub dwarfs theme talk).",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": ["legaltech_ai_tools_sentiment", "lri_reg_sentiment"],
            "display_name": "Forum sentiment — legal AI tools vs data-owner brands",
            "section": "primary",
            "why_it_matters": "Legal-AI tools sentiment vs data-owner brand sentiment.",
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
        "score_id": "legal_regulatory_ip_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "label": "Legal / Regulatory / IP backdrop",
        "status": "active",
        "signal": {
            "yoy_clip_pct": 40.0,
            "exclude_incomplete_month": True,
            "history_smooth_months": 3,
        },
        "components": [
            {
                "series_key": "lri_data_owner_recurring_stack",
                "metric": "yoy_pct",
                "weight": 1.3,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Recurring data-owner seats — primary pricing-power signal.",
            },
            {
                "series_key": "lri_legal_research_spine",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "TRI+RELX+WKL professional-information spine.",
            },
            {
                "series_key": "lri_verx_cloud",
                "metric": "yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "E-invoicing / tax cloud mandate growth.",
            },
            {
                "series_key": "lri_msci_esg",
                "metric": "yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "CSRD / ESG disclosure adjacency.",
            },
            {
                "series_key": "lri_reg_mandate_docs",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 80.0,
                "rationale": "Federal Register mandate intensity pulse.",
            },
            {
                "series_key": "legal_services_employment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "legal_software",
                "rationale": "Soft seat-demand backdrop.",
            },
            {
                "series_key": "lri_transcript_keywords",
                "metric": "yoy_pct",
                "weight": 0.25,
                "polarity": 1.0,
                "enabled": False,
                "rationale": "Chart-only — lumpy keyword intensity.",
            },
        ],
        "notes": (
            "Data-owner recurring + research spine dominate. Employment soft. "
            "Forums chart-only. Differs from legal_software (no FMP stack) and "
            "regulatory_testing (no BSY/CDNS)."
        ),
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
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Fri"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "Legal/Regulatory/IP — recurring stack + research spine + FR/USPTO/EDGAR/USASpending.",
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Sun"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS_PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS_PACK}/latest.json",
            },
            "description": "Weekly Legal/Reg/IP forums (r/legaltech + r/RegTech + r/accounting).",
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
