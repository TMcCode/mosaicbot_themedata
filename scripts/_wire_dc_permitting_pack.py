#!/usr/bin/env python3
"""Wire Data Centers '26: Permitting & Environmental Compliance pack + forums."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from lib import r2 as r2lib  # noqa: E402

THEME = "Data Centers '26: Permitting & Environmental Compliance"
SLUG = "data-centers-26-permitting-environmental-compliance"
GROUP = "Data Centers"
GROUP_SLUG = "data-centers"
PACK = "dc_permitting"
FORUMS_PACK = "dc_permitting_forums"

# Soft-attach related cross-pack series (no duplicate fetching).
SOFT_ATTACH = [
    (
        "j_advanced_facilities_revenue",
        "data_center_buildout",
        "Jacobs Infrastructure & Advanced Facilities — mission-critical design/permitting leader.",
    ),
    (
        "acm_revenue",
        "data_center_buildout",
        "AECOM total revenue — environmental, water & US private data-center advisory.",
    ),
    (
        "hs_capex_stack",
        "hyperscalers",
        "Hyperscaler CapEx backdrop — upstream demand for site due diligence & permitting.",
    ),
    (
        "hs_kalshi_dc_construction",
        "hyperscalers",
        "Kalshi US data-center construction market — forward spend expectations.",
    ),
    (
        "vip_power",
        "aec_software",
        "US power construction spending — grid & generation buildout backdrop.",
    ),
    (
        "pjm_bra_rto_clearing_price",
        "ldes",
        "PJM capacity clearing price — grid tightness forcing behind-the-meter power permits.",
    ),
    (
        "fred_transformer_ppi",
        "ldes",
        "US transformer PPI — interconnect equipment bottleneck driving onsite gas microgrids.",
    ),
    (
        "kalshi_va_data_center_clean_energy",
        "ldes",
        "Kalshi Virginia clean-energy mandate — Tier-1 hub regulatory scope expansion.",
    ),
    (
        "kalshi_dc_ratepayer_power_cost",
        "ldes",
        "Kalshi data-center ratepayer power-cost standards — utility tariff friction.",
    ),
]


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _catalog_series(name: str) -> list[dict]:
    return _load(ROOT / "config" / f"{name}_catalog.json").get("series") or []


def wire_themes() -> dict:
    p = ROOT / "config" / "themes.json"
    d = _load(p)
    items = d["themes"] if isinstance(d, dict) and "themes" in d else d
    notes = (
        "Pure-play environmental & permitting consultancies (TTEK Comm/Intl + STN + "
        "WSP + MEG + BWMN) + official Census Private Data Center construction SAAR "
        "+ EIA-860M planned regulatory-pending & gas peaker GW + BLS NAICS 54162 "
        "environmental consulting payrolls + FRED Engineering PPI / QSS / Water VIP "
        "+ Indeed Civil/Electrical Engineering postings + Federal Register NEPA/EIS/"
        "Title V/CWA 404 + Kalshi state DC moratorium & water laws + USASpending + "
        "transcripts. Forums: r/datacenter + r/environmental_science siting/permitting; "
        "r/civilengineering consultancy backlog separate. Soft-attaches Jacobs, AECOM, "
        "hyperscaler CapEx, PJM BRA, transformer PPI, and VA/ratepayer Kalshi markets."
    )
    entry = {
        "theme": THEME,
        "theme_slug": SLUG,
        "group": GROUP,
        "group_slug": GROUP_SLUG,
        "status": "active",
        "stockthemes": True,
        "packs": [
            PACK,
            FORUMS_PACK,
            "data_center_buildout",
            "hyperscalers",
            "aec_software",
            "ldes",
        ],
        "notes": notes,
    }
    found = False
    for i, row in enumerate(items):
        if row.get("theme_slug") == SLUG:
            packs = list(row.get("packs") or [])
            for pk in entry["packs"]:
                if pk not in packs:
                    packs.append(pk)
            entry["packs"] = packs
            items[i] = entry
            found = True
            break
    if not found:
        items.append(entry)
    _save(p, d)
    return d


def wire_datasets() -> dict:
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


def wire_attachments() -> dict:
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    atts = d.setdefault("attachments", [])
    existing = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in atts
    }

    def add(*, series_key, scope="theme", ticker=None, pack=None, note=None):
        key = (SLUG, series_key, ticker, scope)
        if key in existing:
            return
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
        atts.append(row)
        existing.add(key)

    for s in _catalog_series(PACK):
        add(series_key=s["key"], pack=PACK)
    for s in _catalog_series(FORUMS_PACK):
        add(series_key=s["key"], pack=FORUMS_PACK)
    for series_key, pack, note in SOFT_ATTACH:
        add(series_key=series_key, pack=pack, note=note)

    ticker_map = {
        "TTEK": ["ttek_commercial_intl_revenue", "ttek_government_revenue", "ttek_commercial_share_pct"],
        "ACM": ["acm_revenue"],
        "J": ["j_advanced_facilities_revenue"],
        "MEG": ["meg_revenue", "meg_assessment_permitting_annual"],
        "STN": ["stn_revenue", "stn_environmental_annual", "stn_water_annual"],
        "WSP.TO": ["wsp_revenue"],
        "BWMN": ["bwmn_revenue"],
        "ARCAD.AS": ["arcadis_revenue"],
        "ITRK.L": ["intertek_revenue"],
    }
    pack_override = {
        "acm_revenue": "data_center_buildout",
        "j_advanced_facilities_revenue": "data_center_buildout",
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            add(series_key=k, scope="ticker", ticker=ticker, pack=pack_override.get(k, PACK))

    _save(p, d)
    return d


def wire_boards() -> dict:
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    recipes = [
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": [
                "ttek_commercial_intl_revenue",
                "stn_revenue",
                "wsp_revenue",
                "meg_revenue",
                "bwmn_revenue",
            ],
            "sum_series_key": "dc_env_consultancy_stack",
            "display_name": "Pure-play environmental & permitting consultancies (TTEK Comm/Intl + STN + WSP + MEG + BWMN)",
            "section": "primary",
            "why_it_matters": "Core thesis stack — asset-light environmental, water, and grid-permitting fee pools.",
        },
        {
            "series_key": "ttek_commercial_share_pct",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Tetra Tech private/commercial mix vs federal — hyperscaler & industrial water expansion.",
        },
        {
            "series_key": "census_private_dc_construction",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Official Census Bureau US private data center construction spending (SAAR) — primary demand pipeline.",
        },
        {
            "series_key": "census_dc_share_of_office_pct",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Data center share of US private office construction — structural re-allocation of commercial engineering.",
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "series_keys": [
                "eia_planned_reg_pending_gw",
                "eia_planned_gas_peaker_gw",
            ],
            "display_name": "EIA-860M power stuck in regulatory approvals vs planned gas CT/RICE (GW)",
            "section": "primary",
            "why_it_matters": "Grid permitting backlog (Status L) and behind-the-meter gas surge driving Title V air permits.",
        },
        {
            "series_key": "eia_planned_pre_approval_share_pct",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Share of all planned US power GW not yet cleared for construction (Status P+L).",
        },
        {
            "series_key": "dc_env_fr_permitting_docs",
            "metric": "m3_avg",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Federal Register monthly EIS, NEPA, Clean Water Act 404, Title V & FERC Order 2023 notices.",
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "series_keys": [
                "kalshi_state_dc_moratorium",
                "kalshi_il_dc_energy_water_law",
                "kalshi_va_data_center_clean_energy",
                "kalshi_tn_dc_water_law",
            ],
            "display_name": "Kalshi state DC moratorium & energy/water regulation odds (%)",
            "section": "primary",
            "why_it_matters": "Bull compliance scope (IL/VA/TN rules) vs bear pipeline freeze risk (state moratorium).",
        },
        {
            "series_key": "env_consulting_employment",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "BLS NAICS 54162 pure-play environmental consulting payroll growth — billable headcount expansion.",
        },
        {
            "series_key": "engineering_services_ppi",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Engineering services billing-rate PPI — tracks consulting pricing power vs hyperscaler compression.",
        },
        {
            "chart_type": "multi_line",
            "metric": "wma4",
            "series_keys": [
                "indeed_civil_engineering_postings",
                "indeed_electrical_engineering_postings",
            ],
            "display_name": "Indeed Civil vs Electrical Engineering job postings (4W avg)",
            "section": "primary",
            "why_it_matters": "Real-time hiring demand for site-civil permitting & grid-interconnection engineers.",
        },
        {
            "series_key": "qss_engineering_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "US Quarterly Services Survey NAICS 5413 A&E sector revenue growth.",
        },
        {
            "series_key": "water_supply_construction",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "US water supply construction spend — municipal/industrial cooling & hydrology capex backdrop.",
        },
        {
            "series_key": "dc_permitting_transcript_keywords",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Permitting, interconnection, behind-the-meter, water, NEPA & moratorium mentions on earnings calls.",
        },
        {
            "series_key": "dcp_siting_permitting_mentions",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "r/datacenter + r/environmental_science weekly permitting, water, Title V & moratorium talk.",
        },
        {
            "series_key": "dcp_consultancy_backlog_mentions",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "r/civilengineering consultancy utilization, backlog & land-dev permitting talk (separate from siting).",
        },
        {
            "series_key": "dcp_siting_permitting_sentiment",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Community sentiment on data-center siting, permitting, and local pushback posts.",
        },
        {
            "series_key": "usaspending_env_engineering_awards",
            "metric": "m3_avg",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Federal contract obligations to Tetra Tech, AECOM, Jacobs & Montrose (3M avg level).",
        },
        {
            "series_key": "meg_assessment_permitting_annual",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Montrose Assessment, Permitting & Response (annual pure-play permitting segment).",
        },
        {
            "series_key": "j_advanced_facilities_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Jacobs Infrastructure & Advanced Facilities revenue YoY.",
        },
        {
            "series_key": "acm_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "AECOM total revenue YoY.",
        },
        {
            "series_key": "arcadis_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Arcadis EU/global environmental & water consultancy revenue (semiannual).",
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


def wire_scores() -> dict:
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d["themes"] if isinstance(d, dict) and "themes" in d else d
    recipe = {
        "score_id": "dc_permitting_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "label": "Data center permitting & environmental compliance backdrop",
        "status": "active",
        "signal": {
            "yoy_clip_pct": 35.0,
            "exclude_incomplete_month": True,
            "history_smooth_months": 3,
        },
        "components": [
            {
                "series_key": "dc_env_consultancy_stack",
                "metric": "yoy_pct",
                "weight": 1.3,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Pure-play environmental/permitting consultancy revenue stack (TTEK Comm/Intl + STN + WSP + MEG + BWMN).",
            },
            {
                "series_key": "census_private_dc_construction",
                "metric": "m3_avg_yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 60.0,
                "rationale": "Official Census private data center construction spending — primary front-end demand driver.",
            },
            {
                "series_key": "engineering_services_ppi",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.65,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 12.0,
                "rationale": "Engineering services billing-rate PPI — consultancy pricing power.",
            },
            {
                "series_key": "env_consulting_employment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.6,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 15.0,
                "rationale": "BLS NAICS 54162 environmental consulting payroll expansion.",
            },
            {
                "series_key": "qss_engineering_revenue",
                "metric": "yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 20.0,
                "rationale": "US NAICS 5413 A&E sector quarterly revenue growth.",
            },
            {
                "series_key": "eia_planned_gas_peaker_gw",
                "metric": "yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 60.0,
                "rationale": "Planned natural gas CT/RICE GW — behind-the-meter power driving Title V air permits.",
            },
            {
                "series_key": "eia_planned_reg_pending_gw",
                "metric": "yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 50.0,
                "rationale": "Planned power GW stuck pending regulatory approvals — permitting advisory complexity.",
            },
            {
                "series_key": "water_supply_construction",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.3,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 25.0,
                "rationale": "US water supply construction spend — municipal/industrial cooling infrastructure.",
            },
            {
                "series_key": "dc_env_fr_permitting_docs",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.25,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 60.0,
                "rationale": "Federal Register EIS/NEPA/Title V/CWA 404 workload intensity (more complexity = more advisory hours).",
            },
        ],
        "notes": (
            "Consultancy stack + Census DC construction + Engineering PPI + BLS 54162 "
            "payrolls + EIA-860M permitting/gas pipeline drive the score. Kalshi "
            "moratorium/water laws, USASpending, forums, and EU semiannual foils are chart-only."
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
    return d


def wire_schedule() -> None:
    p = ROOT / "config" / "update_schedule.json"
    d = _load(p)
    packs = d.setdefault("packs", [])
    by_id = {x["id"]: i for i, x in enumerate(packs) if isinstance(x, dict) and "id" in x}
    for rec in (
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Tue"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "DC permitting & environmental compliance — consultancies, Census DC VIP, EIA-860M planned, BLS 54162, FR NEPA/EIS, Kalshi.",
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
            "description": "Weekly DC permitting forums (r/datacenter + r/environmental_science + r/civilengineering).",
        },
    ):
        if rec["id"] in by_id:
            packs[by_id[rec["id"]]] = rec
        else:
            packs.append(rec)
    _save(p, d)


def main():
    themes = wire_themes()
    ds = wire_datasets()
    att = wire_attachments()
    bds = wire_boards()
    wire_scores()
    wire_schedule()
    r2lib.put_json("themedata/themes.json", themes)
    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", bds)
    print(f"Wired {PACK} + {FORUMS_PACK} and synced editorial configs (incl. themes.json) to R2.")


if __name__ == "__main__":
    main()
