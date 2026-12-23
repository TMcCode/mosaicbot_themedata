#!/usr/bin/env python3
"""Wire AI '24: Hyperscalers pack + forums into repo configs and R2."""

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

THEME = "AI '24: Hyperscalers"
SLUG = "ai-24-hyperscalers"
GROUP = "AI"
GROUP_SLUG = "ai"
PACK = "hyperscalers"
FORUMS_PACK = "hyperscalers_forums"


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
            "v1: GCP+AWS+Azure+OCI cloud stack + CapEx/FCF (incl. ORCL) + "
            "CapEx/cloud intensity + electric power PPI + USASpending cloud + "
            "Kalshi Americas DC / construction + transcripts + wiki. Reuses "
            "software IPP / Ramp AI / OpenRouter / info-processing / transformer "
            "PPI via attachments. Forums: r/sysadmin + r/cloudcomputing. Differs "
            "from Model Developers (no Anthropic/OSS), Neoclouds (GPU rental), "
            "Data Center Buildout (E&C)."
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
    "hs_cloud_stack",
    "hs_googl_cloud_revenue",
    "hs_amzn_aws_revenue",
    "hs_msft_azure_revenue",
    "hs_orcl_cloud_revenue",
    "hs_capex_stack",
    "hs_googl_capex",
    "hs_msft_capex",
    "hs_amzn_capex",
    "hs_meta_capex",
    "hs_orcl_capex",
    "hs_fcf_stack",
    "hs_capex_to_cloud_pct",
    "hs_electric_power_ppi",
    "usaspending_hyperscaler_cloud",
    "hs_kalshi_americas_dc_capacity",
    "hs_kalshi_dc_construction",
    "hs_transcript_keywords",
    "hs_wiki_cloud_basket",
    "hs_baba_ai_cloud",
    "hs_ibm_software",
    "hs_ibm_infra_services",
    "hs_named_cloud_mentions",
    "hs_aws_mentions",
    "hs_azure_mentions",
    "hs_gcp_mentions",
    "hs_oci_mentions",
    "hs_power_capex_mentions",
    "hs_sub_sysadmin_volume",
    "hs_sub_cloud_volume",
    "hs_cloud_sentiment",
]

REUSE_KEYS = [
    "software_ipp_investment",
    "us_info_processing_investment",
    "ramp_ai_adoption",
    "ramp_ai_spend_pepm",
    "openrouter_total_tokens",
    "fred_transformer_ppi",
]

TICKER_MAP = [
    ("MSFT", "hs_msft_azure_revenue"),
    ("MSFT", "hs_msft_capex"),
    ("MSFT", "hs_msft_fcf"),
    ("GOOGL", "hs_googl_cloud_revenue"),
    ("GOOGL", "hs_googl_capex"),
    ("GOOGL", "hs_googl_fcf"),
    ("AMZN", "hs_amzn_aws_revenue"),
    ("AMZN", "hs_amzn_capex"),
    ("AMZN", "hs_amzn_fcf"),
    ("META", "hs_meta_capex"),
    ("META", "hs_meta_fcf"),
    ("ORCL", "hs_orcl_cloud_revenue"),
    ("ORCL", "hs_orcl_capex"),
    ("ORCL", "hs_orcl_fcf"),
    ("BABA", "hs_baba_ai_cloud"),
    ("IBM", "hs_ibm_software"),
    ("IBM", "hs_ibm_infra_services"),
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
                "hs_googl_cloud_revenue",
                "hs_amzn_aws_revenue",
                "hs_msft_azure_revenue",
                "hs_orcl_cloud_revenue",
            ],
            "sum_series_key": "hs_cloud_stack",
            "display_name": "Hyperscaler cloud revenue (GCP+AWS+Azure+OCI)",
            "section": "primary",
            "why_it_matters": "Core monetization of AI/cloud demand — includes Oracle vs Model Developers Big-3.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "hs_googl_capex",
                "hs_msft_capex",
                "hs_amzn_capex",
                "hs_meta_capex",
                "hs_orcl_capex",
            ],
            "sum_series_key": "hs_capex_stack",
            "display_name": "Hyperscaler CapEx (incl. Oracle)",
            "section": "primary",
            "why_it_matters": "Infrastructure build intensity — bear case when CapEx outruns cloud revenue.",
        },
        {
            "series_key": "hs_capex_to_cloud_pct",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Thesis intensity: CapEx as % of cloud revenue — ROIC / FCF pressure pulse.",
        },
        {
            "series_key": "hs_fcf_stack",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Aggregate free cash flow — funding capacity for the AI cycle.",
        },
        {
            "series_key": "hs_electric_power_ppi",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Power-cost proxy — electricity is a binding opex/siting constraint.",
        },
        {
            "series_key": "usaspending_hyperscaler_cloud",
            "metric": "m3_avg",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Federal AWS/Azure/GCP/OCI awards — sticky gov cloud demand.",
        },
        {
            "series_key": "hs_kalshi_americas_dc_capacity",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Market odds on Americas DC capacity — physical supply of compute.",
        },
        {
            "series_key": "hs_kalshi_dc_construction",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Odds on US private DC construction spending — CapEx realization pulse.",
        },
        {
            "series_key": "software_ipp_investment",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Macro software investment demand (reused) — enterprise cloud budget backdrop.",
        },
        {
            "series_key": "ramp_ai_adoption",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Enterprise AI adoption (reused) — soft demand leading indicator.",
        },
        {
            "series_key": "openrouter_total_tokens",
            "metric": "wma4",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Public API token volume (reused) — inference demand soft pulse.",
        },
        {
            "series_key": "hs_transcript_keywords",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Earnings-call CapEx/cloud/power keyword intensity.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "hs_aws_mentions",
                "hs_azure_mentions",
                "hs_gcp_mentions",
                "hs_oci_mentions",
            ],
            "sum_series_key": "hs_named_cloud_mentions",
            "display_name": "Forum named cloud mentions",
            "section": "primary",
            "why_it_matters": "Sysadmin/cloud discourse share across AWS/Azure/GCP/OCI.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["hs_sub_sysadmin_volume", "hs_sub_cloud_volume"],
            "display_name": "Forum community volume",
            "section": "primary",
        },
        {
            "series_key": "hs_cloud_sentiment",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Sentiment on posts naming hyperscaler clouds.",
        },
        {
            "series_key": "hs_baba_ai_cloud",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Soft China AI cloud leg (RMB).",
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
        "score_id": "hyperscalers_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "label": "Hyperscalers backdrop",
        "status": "active",
        "signal": {
            "yoy_clip_pct": 40.0,
            "note": "Cloud growth +; CapEx growth and CapEx/cloud intensity −; FCF +; soft IPP/Ramp/OR.",
        },
        "components": [
            {
                "series_key": "hs_cloud_stack",
                "metric": "yoy_pct",
                "weight": 1.4,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Hyperscaler cloud revenue growth (incl. OCI).",
            },
            {
                "series_key": "hs_capex_stack",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": -1.0,
                "enabled": True,
                "rationale": "Rising CapEx pressures FCF/ROIC (bear).",
            },
            {
                "series_key": "hs_capex_to_cloud_pct",
                "metric": "yoy_pct",
                "weight": 0.9,
                "polarity": -1.0,
                "enabled": True,
                "rationale": "CapEx intensity vs cloud monetization.",
            },
            {
                "series_key": "hs_fcf_stack",
                "metric": "yoy_pct",
                "weight": 0.8,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Aggregate FCF improving funds the cycle.",
            },
            {
                "series_key": "hs_electric_power_ppi",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.4,
                "polarity": -1.0,
                "enabled": True,
                "rationale": "Rising power costs squeeze DC economics.",
            },
            {
                "series_key": "software_ipp_investment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "ai_resilient_software",
                "rationale": "Macro software investment demand.",
            },
            {
                "series_key": "ramp_ai_adoption",
                "metric": "yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "ai_resilient_software",
                "rationale": "Enterprise AI adoption soft lead.",
            },
            {
                "series_key": "openrouter_total_tokens",
                "metric": "wma4_yoy_pct",
                "weight": 0.25,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "ai_resilient_software",
                "rationale": "Public API token volume soft pulse.",
            },
        ],
        "notes": (
            "Cloud monetization vs CapEx intensity is the spine; power PPI soft "
            "bear; IPP/Ramp/OpenRouter soft demand via source_pack."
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
            "due": {"weekdays": ["Wed"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "Hyperscalers — cloud/CapEx/FCF + intensity + power PPI + USASpending + Kalshi DC.",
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
            "description": "Weekly hyperscalers forums (r/sysadmin + r/cloudcomputing).",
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
