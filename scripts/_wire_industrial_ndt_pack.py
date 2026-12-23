#!/usr/bin/env python3
"""Wire Regulatory Testing '26: Industrial Asset Integrity & NDT pack + forums."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from lib import r2 as r2lib  # noqa: E402

THEME = "Regulatory Testing '26: Industrial Asset Integrity & Nondestructive Testing"
SLUG = "regulatory-testing-26-industrial-asset-integrity-nondestructive-testing"
GROUP = "Regulatory Testing"
GROUP_SLUG = "regulatory-testing"
PACK = "industrial_ndt"
FORUMS_PACK = "industrial_ndt_forums"

# Soft-attach related cross-pack series (zero duplicate fetching).
SOFT_ATTACH = [
    (
        "industrial_production",
        "regulatory_testing",
        "US Industrial Production index — broad manufacturing and industrial activity backdrop.",
    ),
    (
        "canada_industrial_production",
        "eu_canada_strategic_integration",
        "Canada industrial production — oil sands, pipelines, and Canadian inspection demand.",
    ),
    (
        "eia_refinery_util",
        "energy_bottleneck_us_refiners",
        "Weekly US refinery utilization — tracks refining operating rates and turnaround timing.",
    ),
    (
        "henry_hub_ng",
        "land_contract_drillers",
        "Henry Hub natural gas spot — LNG and midstream infrastructure maintenance backdrop.",
    ),
    (
        "intertek_revenue",
        "dc_permitting",
        "Intertek (ITRK.L) semiannual USD revenue — global testing and certification peer.",
    ),
    (
        "census_private_dc_construction",
        "dc_permitting",
        "US private data center construction spending (SAAR) — commissioning and electrical inspection demand.",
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
        "Pure-play US NDT/asset-integrity stack (MG + TISI + TRNS + OII IMDS) + "
        "TIC Solutions (Acuren + NV5) + Mistras O&G vs non-O&G mix + Transcat "
        "ISO 17025 calibration mix + OII Subsea Robotics/IMDS/ADTech + FTV IOS "
        "(Fluke/Intelex) + EU TIC/metrology (BVI.PA, SGSN.SW, HEXA-B.ST; ITRK.L reused) "
        "+ BLS NAICS 541380 Testing Labs payrolls/wages/hours + FRED refining/chem/mfg "
        "cap util & test-instrument/process-sensor PPIs + Census HS 902219/902229 "
        "non-medical X-ray/CT & HS 903180 metrology imports + EIA US LNG exports + "
        "USASpending NAICS 541380 + FR PHMSA/API/ASME notices + Kalshi Americas DC "
        "capacity + r/nondestructivetesting & r/Welding forums."
    )
    entry = {
        "theme": THEME,
        "theme_slug": SLUG,
        "group": GROUP,
        "group_slug": GROUP_SLUG,
        "status": "active",
        "stockthemes": True,
        "packs": [PACK, FORUMS_PACK],
        "notes": notes,
    }
    found = False
    for i, row in enumerate(items):
        if row.get("theme_slug") == SLUG or row.get("theme") == THEME:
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
    rows = d.get("datasets") if isinstance(d, dict) else d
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
        "TIC": ["tic_revenue"],
        "MG": [
            "mg_revenue",
            "mg_oil_gas_revenue",
            "mg_non_og_stack",
            "mg_non_og_share_pct",
            "mg_aerospace_defense_revenue",
            "mg_power_gen_revenue",
        ],
        "OII": [
            "oii_inspection_core_stack",
            "oii_subsea_robotics_revenue",
            "oii_imds_revenue",
            "oii_adtech_revenue",
        ],
        "TISI": ["tisi_revenue"],
        "TRNS": [
            "trns_revenue",
            "trns_service_revenue",
            "trns_distribution_revenue",
            "trns_service_share_pct",
        ],
        "FTV": ["ftv_ios_revenue"],
        "BVI.PA": ["bvi_revenue"],
        "SGSN.SW": ["sgsn_revenue"],
        "ITRK.L": ["intertek_revenue"],
        "HEXA-B.ST": ["hexa_revenue"],
    }
    pack_override = {
        "intertek_revenue": "dc_permitting",
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            add(
                series_key=k,
                scope="ticker",
                ticker=ticker,
                pack=pack_override.get(k, PACK),
            )

    _save(p, d)
    return d


def wire_boards() -> dict:
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    boards = d.setdefault("boards", [])
    recipes = [
        # 1. Hero US Pure-Play NDT & Asset Integrity Stack
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "mg_revenue",
                "tisi_revenue",
                "trns_revenue",
                "oii_imds_revenue",
            ],
            "sum_series_key": "ndt_us_core_stack",
            "display_name": "US pure-play NDT & asset integrity revenue (MG + TISI + TRNS + OII IMDS)",
            "why_it_matters": "Combined quarterly revenue across pure-play US inspection, calibration, and asset-integrity operators — tracks core fee-pool growth.",
        },
        # 2. TIC Solutions (Acuren + NV5)
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "tic_revenue",
            "why_it_matters": "Quarterly revenue for TIC Solutions (Acuren + NV5) — gauges post-merger scale across industrial NDT, geospatial integrity, and data-center commissioning.",
        },
        # 3. Mistras End-Market Diversification Stack (O&G vs Secular Non-O&G)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "mg_oil_gas_revenue",
                "mg_aerospace_defense_revenue",
                "mg_power_gen_revenue",
                "mg_industrials_revenue",
                "mg_infra_eng_revenue",
            ],
            "sum_series_key": "mg_end_market_total",
            "display_name": "Mistras Group end-market mix (O&G vs Aero, Power, Infra & Industrials)",
            "why_it_matters": "Breaks down Mistras revenue by vertical to show whether expansion in aerospace, power, and civil infrastructure is offsetting cyclical refining exposure.",
        },
        # 4. Mistras Non-O&G Share %
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "mg_non_og_share_pct",
            "why_it_matters": "Non-oil-and-gas share of Mistras core revenue — a higher mix signals structural diversification away from refinery turnaround volatility.",
        },
        # 5. Transcat Calibration Service vs Distribution Stack
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "trns_service_revenue",
                "trns_distribution_revenue",
            ],
            "sum_series_key": "trns_segment_total",
            "display_name": "Transcat Calibration Service vs. Distribution revenue",
            "why_it_matters": "Splits Transcat's recurring accredited ISO 17025 lab calibration services from equipment distribution — service growth anchors defensive margin expansion.",
        },
        # 6. Transcat Calibration Service Share %
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "trns_service_share_pct",
            "why_it_matters": "Calibration service share of Transcat total revenue — rising service mix supports structurally higher gross margins across regulated life sciences and aerospace.",
        },
        # 7. Oceaneering Subsea Robotics + IMDS + ADTech Stack
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "oii_subsea_robotics_revenue",
                "oii_imds_revenue",
                "oii_adtech_revenue",
            ],
            "sum_series_key": "oii_inspection_core_stack",
            "display_name": "Oceaneering Subsea Robotics (ROV), IMDS & ADTech revenue",
            "why_it_matters": "Tracks Oceaneering's core inspection and robotics segments — signals offshore ROV fleet utilization, subsea integrity work, and defense-tech demand.",
        },
        # 8. Fortive Intelligent Operating Solutions (Fluke + Intelex)
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ftv_ios_revenue",
            "why_it_matters": "Quarterly revenue from Fortive's industrial reliability and EHS software portfolio (Fluke, Intelex, Industrial Scientific) — gauges demand for field diagnostic tools.",
        },
        # 9. Global TIC Big-3 Semiannual Stack (BVI + SGSN + ITRK)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "bvi_revenue",
                "sgsn_revenue",
                "intertek_revenue",
            ],
            "display_name": "Global TIC Big-3 semiannual revenue (Bureau Veritas + SGS + Intertek, USD)",
            "why_it_matters": "Semiannual USD revenue across the three global testing, inspection, and certification leaders — benchmarks broad cross-border compliance demand.",
        },
        # 10. Hexagon AB Quarterly Metrology Revenue
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "hexa_revenue",
            "why_it_matters": "Quarterly USD revenue for Hexagon AB — tracks enterprise spending on industrial metrology, 3D laser scanning, and digital-twin asset management.",
        },
        # 11. BLS NAICS 541380 Testing Labs Employment
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "testing_labs_employment",
            "why_it_matters": "US Testing Laboratories headcount (NAICS 541380) — tracks industry capacity expansion and hiring momentum across accredited inspection providers.",
        },
        # 12. BLS NAICS 541380 Technician Wage Inflation
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "testing_labs_hourly_wage",
            "why_it_matters": "Average hourly earnings in US Testing Laboratories — accelerating wage inflation signals certified technician shortages and potential service-margin pressure.",
        },
        # 13. Test Instruments vs Process Sensors PPI
        {
            "chart_type": "line",
            "metric": "yoy_pct",
            "series_key": "test_instruments_ppi",
            "why_it_matters": "Producer price inflation for electrical and diagnostic testing instruments — reflects equipment pricing power and ability to pass through cost inflation.",
        },
        {
            "chart_type": "line",
            "metric": "yoy_pct",
            "series_key": "process_sensors_ppi",
            "why_it_matters": "Producer price inflation for industrial process-variable sensors — tracks pricing and adoption momentum for permanently installed continuous monitoring hardware.",
        },
        # 14. Pure Non-Medical Industrial X-Ray / CT / Gamma NDT Equipment Imports
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ndt_xray_ct_imports",
            "why_it_matters": "Monthly US imports of non-medical industrial X-ray, CT, and gamma-ray apparatus (HS 902219/902229) — gauges capital investment in digital radiography and industrial CT.",
        },
        # 15. Non-Optical Ultrasonic / Metrology Imports (HS 903180)
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ndt_measuring_instr_imports",
            "why_it_matters": "Monthly US imports of non-optical measuring and checking instruments (HS 903180) — proxies capital spending on ultrasonic, eddy-current, and metrology hardware.",
        },
        # 16. EIA US vs Gulf Coast (PADD 3) Weekly Refinery Utilization
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "eia_refinery_util",
                "eia_padd3_refinery_util",
            ],
            "display_name": "US vs. Gulf Coast (PADD 3) weekly refinery utilization (%)",
            "why_it_matters": "Weekly refinery operating rates nationally and across the Gulf Coast (TX/LA) — sustained highs defer major maintenance, while regional dips mark active turnaround and inspection windows.",
        },
        # 17. US Nuclear Reactor Outage Fleet Share (ASME XI Refueling Waves)
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "nrc_nuclear_outage_pct",
            "why_it_matters": "Monthly share of US nuclear reactors offline for refueling or forced outages — spring and fall peaks mark mandatory ASME Section XI in-service inspection and calibration waves.",
        },
        # 18. FRED Refining, Chemical, Manufacturing & Aerospace Capacity Utilization
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "refining_capacity_util",
                "chemical_capacity_util",
                "mfg_capacity_util",
                "aerospace_capacity_util",
            ],
            "display_name": "US Refining, Chemical, Manufacturing & Aerospace capacity utilization (%)",
            "why_it_matters": "Factory and plant operating rates across key end markets govern baseline compliance testing versus scheduled turnaround outages and in-lab aerospace inspection volume.",
        },
        # 19. US Aerospace & Defense Equipment Industrial Production
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "aerospace_industrial_production",
            "why_it_matters": "Monthly US aerospace and defense equipment output tracks OEM build rates for castings, turbine blades, and composite airframes that require ultrasonic and radiographic testing before delivery.",
        },
        # 20. FAA Airworthiness Directives — Cracking & NDT Inspection Mandates
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "faa_ndt_airworthiness_directives",
            "why_it_matters": "Monthly FAA Airworthiness Directives mandating structural cracking, ultrasonic, or eddy-current inspections — tracks regulatory workload driving high-margin aerospace lab NDT.",
        },
        # 18. EIA US LNG Exports (Cryogenic NDT Secular Driver)
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "eia_us_lng_exports",
            "why_it_matters": "Monthly US LNG export volume tracks liquefaction buildout and throughput — a structural driver of high-spec cryogenic weld, tank, and pipeline inspection.",
        },
        # 19. Census Private Data Center Construction + Kalshi Americas DC Capacity
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "census_private_dc_construction",
            "why_it_matters": "US private data center construction spending (seasonally adjusted annual rate) gauges hyperscale buildout driving electrical, thermal, and commissioning inspection demand.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "kalshi_americas_dc_60gw",
                "kalshi_americas_dc_57_5gw",
            ],
            "display_name": "Kalshi: Americas 2026 operational data center capacity (>57.5 GW vs >60.0 GW)",
            "why_it_matters": "Prediction-market odds on year-end 2026 Americas energized data center capacity — a real-time sentiment check on commissioning and substation inspection volume.",
        },
        # 20. USASpending NAICS 541380 Federal Testing Lab Awards
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "usaspending_testing_labs_awards",
            "why_it_matters": "Monthly US federal contract awards to Testing Laboratories (NAICS 541380) measure direct public-sector demand across defense, energy, and infrastructure inspection.",
        },
        # 21. Federal Register PHMSA / API / ASME / PSM Safety Notices
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "ndt_fr_safety_docs",
            "why_it_matters": "Monthly Federal Register rulemakings covering PHMSA pipeline safety, OSHA Process Safety Management, and ASME/API inspection codes — tracks mandatory compliance intensity.",
        },
        # 22. Indeed Field Technician & Industrial Engineering Postings
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "indeed_maint_postings",
                "indeed_ind_eng_postings",
            ],
            "display_name": "Indeed US Installation & Maintenance vs. Industrial Engineering postings",
            "why_it_matters": "Weekly job-posting indexes for maintenance and industrial engineering roles signal field technician demand and turnaround recruiting tightness.",
        },
        # 23. Earnings Transcript Keywords & Customer-Side SEC 10-K/10-Q Filings
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ndt_transcript_keywords",
            "why_it_matters": "Quarterly earnings-call mentions of turnarounds, phased-array testing, data-center commissioning, calibration, and robotics track management focus on secular versus cyclical drivers.",
        },
        {
            "chart_type": "multi_line",
            "metric": "m3_avg",
            "series_keys": [
                "sec_turnaround_filing_mentions",
                "sec_ndt_integrity_filing_mentions",
            ],
            "display_name": "Corporate 10-K/10-Q filings citing turnarounds vs. NDT & asset integrity (3M avg)",
            "why_it_matters": "Monthly SEC filing mentions across public industrial and energy asset owners track demand-side turnaround scheduling and mechanical-integrity compliance activity.",
        },
        # 24. Forums: NDT Methods vs Turnaround/Staffing + Sentiment + Community Volume
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "ndt_methods_tech_mentions",
                "ndt_turnaround_staffing_mentions",
            ],
            "display_name": "NDT methods/tech vs. turnaround & certification chatter (weekly)",
            "why_it_matters": "Weekly practitioner posts on advanced testing tools versus turnaround staffing, ASNT certifications, and pay rates offer an early read on field workload.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "ndt_field_sentiment",
            "why_it_matters": "Weekly sentiment across r/nondestructivetesting technician threads captures ground-level shifts in turnaround activity, overtime, and contractor morale.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ndt_sub_nondestructive_volume",
                "ndt_sub_welding_volume",
            ],
            "display_name": "NDT & Welding Reddit community volume (r/nondestructivetesting + r/Welding)",
            "why_it_matters": "Total weekly submission volume across core NDT and welding communities tracks baseline practitioner engagement around inspections and field work.",
        },
    ]

    board = {
        "board_id": f"{SLUG}-theme",
        "scope": "theme",
        "theme": THEME,
        "theme_slug": SLUG,
        "ticker": None,
        "pack": PACK,
        "recipes": recipes,
    }
    found = False
    for i, b in enumerate(boards):
        if b.get("theme_slug") == SLUG and b.get("scope") == "theme":
            boards[i] = board
            found = True
            break
    if not found:
        boards.append(board)
    _save(p, d)
    return d


def wire_scores() -> dict:
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d.get("themes")
    recipe = {
        "score_id": f"{PACK}_backdrop",
        "label": "Industrial Asset Integrity & NDT backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "yoy_clip_pct": 25.0,
        "history_smooth_months": 3,
        "components": [
            {
                "series_key": "ndt_us_core_stack",
                "metric": "yoy_pct",
                "weight": 1.3,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 20.0,
                "rationale": "US pure-play NDT & asset integrity fee pool (MG + TISI + TRNS + OII IMDS).",
            },
            {
                "series_key": "mg_non_og_stack",
                "metric": "yoy_pct",
                "weight": 0.65,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 25.0,
                "rationale": "Mistras secular non-O&G end-market growth (Aero + Power/Grid + Infra + Industrials).",
            },
            {
                "series_key": "trns_service_revenue",
                "metric": "yoy_pct",
                "weight": 0.65,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 25.0,
                "rationale": "Transcat recurring ISO 17025 calibration service expansion.",
            },
            {
                "series_key": "testing_labs_employment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 10.0,
                "rationale": "BLS NAICS 541380 Testing Laboratories payroll growth.",
            },
            {
                "series_key": "testing_labs_hourly_wage",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.45,
                "polarity": -1.0,
                "enabled": True,
                "yoy_clip_pct": 10.0,
                "rationale": "Bear-case Level II/III NDT technician wage inflation (margin headwind).",
            },
            {
                "series_key": "test_instruments_ppi",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 12.0,
                "rationale": "Pricing power on electrical/diagnostic test & calibration instruments.",
            },
            {
                "series_key": "ndt_xray_ct_imports",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.45,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "Non-medical industrial X-ray/CT/gamma NDT hardware capex pulse.",
            },
            {
                "series_key": "eia_us_lng_exports",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "US LNG export growth driving cryogenic weld & pipeline NDT demand.",
            },
            {
                "series_key": "usaspending_testing_labs_awards",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 50.0,
                "rationale": "Federal NAICS 541380 Testing Laboratories contract obligations.",
            },
            {
                "series_key": "aerospace_industrial_production",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.45,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 15.0,
                "rationale": "US aerospace & defense OEM production driving high-margin in-lab NDT.",
            },
            {
                "series_key": "industrial_production",
                "source_pack": "regulatory_testing",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 10.0,
                "rationale": "US industrial production activity backdrop.",
            },
            {
                "series_key": "census_private_dc_construction",
                "source_pack": "dc_permitting",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.45,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 60.0,
                "rationale": "Private data center construction driving commissioning and electrical NDT.",
            },
        ],
        "notes": (
            "US NDT core stack + MG non-O&G + TRNS calibration + BLS 541380 payrolls "
            "(offset by -1.0 polarity on NAICS 541380 technician wage inflation) + "
            "test-instrument PPI + Census non-medical X-ray/CT imports + EIA LNG + "
            "USASpending 541380 + reused INDPRO & Census DC construction. Kalshi, "
            "utilization gauges, forums & EU semiannuals are chart-only."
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
            "due": {"weekdays": ["Wed"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "Industrial Asset Integrity & NDT — US/EU NDT operators & segments, BLS 541380, FRED CapUtil/PPI, Census non-med X-ray/CT, EIA LNG, USASpending 541380, FR PHMSA, Kalshi.",
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Sat"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS_PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS_PACK}/latest.json",
            },
            "description": "Weekly Industrial NDT forums (r/nondestructivetesting + r/Welding).",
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
