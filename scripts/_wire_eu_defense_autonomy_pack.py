#!/usr/bin/env python3
"""Wire Geopolitical Realignment '24: EU Defense Autonomy pack + forums."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from lib import r2 as r2lib  # noqa: E402

THEME = "Geopolitical Realignment '24: EU Defense Autonomy"
SLUG = "geopolitical-realignment-24-eu-defense-autonomy"
GROUP = "Geopolitical Realignment"
GROUP_SLUG = "geopolitical-realignment"
PACK = "eu_defense_autonomy"
FORUMS_PACK = "eu_defense_autonomy_forums"

# Soft-attach cross-pack series (zero duplicate fetching).
SOFT_ATTACH = [
    (
        "saab_revenue",
        "eu_canada_strategic_integration",
        "Saab AB quarterly USD revenue — Swedish sovereign combat aircraft, surveillance, and munitions prime.",
    ),
    (
        "thales_revenue",
        "eu_canada_strategic_integration",
        "Thales S.A. semiannual USD revenue — European air defense, radar, and sovereign defense electronics prime.",
    ),
    (
        "gpr_index",
        "dew_defense",
        "Geopolitical Risk Index — tracks security-threat intensity driving European rearmament urgency.",
    ),
    (
        "us_defense_spending",
        "dew_defense",
        "US federal defense outlays — transatlantic benchmark for comparing European defense growth.",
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
        "European defense prime & specialist revenues (RHM.DE, HAG.DE, KOG.OL, "
        "R3NK.DE, BA.L, LDO.MI, SAF.PA, CSG.AS, CHG.L, CHRT.L, FCT.MI, LBW.WA, "
        "ASELS.IS; plus SAAB-B.ST & HO.PA), contractor CapEx / customer-advances / "
        "inventory ramps, Eurostat monthly weapons/ammo (C254) & military vehicles "
        "(C304) output, EU TED Directive 2009/81/EC & CPV 353/354/356/357 procurement "
        "notices, UK MOD Contracts Finder, Eurostat COFOG defense spend & equipment "
        "capex (P51G), nitrocellulose & munitions trade, European manufacturing IP & "
        "sovereign fiscal headroom (Debt/GDP + 10Y yields), USASpending EU prime awards, "
        "Kalshi FY27 defense appropriations, and Reddit forums."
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
        "RHM.DE": ["rhm_revenue", "rhm_capex", "rhm_inventory"],
        "SAAB-B.ST": ["saab_revenue", "saab_capex", "saab_customer_advances", "saab_inventory"],
        "HAG.DE": ["hag_revenue", "hag_capex", "hag_inventory"],
        "KOG.OL": ["kog_revenue", "kog_capex", "kog_inventory"],
        "R3NK.DE": ["r3nk_revenue"],
        "BA.L": ["bae_revenue", "bae_customer_advances"],
        "HO.PA": ["thales_revenue", "thales_customer_advances"],
        "LDO.MI": ["ldo_revenue"],
        "SAF.PA": ["saf_revenue", "safran_customer_advances"],
        "CSG.AS": ["csg_revenue"],
        "CHG.L": ["chg_revenue"],
        "CHRT.L": ["chrt_revenue"],
        "FCT.MI": ["fct_revenue"],
        "LBW.WA": ["lbw_revenue"],
        "ASELS.IS": ["asels_revenue"],
    }
    pack_override = {
        "saab_revenue": "eu_canada_strategic_integration",
        "thales_revenue": "eu_canada_strategic_integration",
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
        # 1. Hero Quarterly European Pure-Play Defense Primes Stack
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "rhm_revenue",
                "saab_revenue",
                "hag_revenue",
                "kog_revenue",
            ],
            "sum_series_key": "eu_defense_quarterly_core_stack",
            "display_name": "European quarterly defense primes revenue (Rheinmetall + Saab + Hensoldt + Kongsberg, USD)",
            "why_it_matters": "Combined quarterly revenue across Europe's core quarterly-reporting defense leaders — measures real delivery throughput across munitions, radars, air defense, and missiles.",
        },
        # 2. Hero Semiannual European Mega-Primes Stack
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "bae_revenue",
                "thales_revenue",
                "ldo_revenue",
                "saf_revenue",
            ],
            "sum_series_key": "eu_defense_semiannual_primes_stack",
            "display_name": "European semiannual defense mega-primes revenue (BAE + Thales + Leonardo + Safran, USD)",
            "why_it_matters": "Combined semiannual revenue across Europe's four largest tier-one defense and propulsion primes — benchmarks sovereign platform and lifecycle support growth.",
        },
        # 3. Eurostat Physical Factory Output: Weapons & Ammunition (EU27 vs Germany vs France)
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "eu_weapons_ammo_ip",
                "de_weapons_ammo_ip",
                "fr_weapons_ammo_ip",
            ],
            "display_name": "European weapons & ammunition industrial production (EU-27 vs. Germany vs. France, 2021=100)",
            "why_it_matters": "Official monthly factory output for weapons and ammunition across Europe — directly measures whether record artillery and munitions order books are converting into physical production.",
        },
        # 4. Eurostat Physical Factory Output: Military Fighting Vehicles (EU27)
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "eu_military_vehicles_ip",
            "why_it_matters": "Monthly EU-27 industrial production of armored and military fighting vehicles — tracks physical manufacturing scale-up for programs like Leopard 2, Boxer, CV90, and Puma.",
        },
        # 5. EU TED Official Defense Procurement Notices (Directive 2009/81/EC)
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "eu_ted_directive_2009_81_notices",
            "why_it_matters": "Monthly European Union defense and sensitive-security procurement notices under Directive 2009/81/EC — serves as a leading indicator of sovereign contract tendering and award flow.",
        },
        # 6. EU TED Military Hardware Tenders by Domain (Weapons + Vehicles + Aircraft/Missiles + Radar/EW)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "eu_ted_weapons_ammo_notices",
                "eu_ted_mil_vehicles_notices",
                "eu_ted_mil_aircraft_missiles_notices",
                "eu_ted_mil_electronics_radar_notices",
            ],
            "sum_series_key": "eu_ted_core_hardware_stack",
            "display_name": "EU TED military hardware tenders by capability domain (Weapons, Vehicles, Missiles, Radar/EW)",
            "why_it_matters": "Splits official EU defense procurement notices by hardware category to show where member-state budgets are concentrating across munitions, armor, missiles, and electronic warfare.",
        },
        # 7. UK Ministry of Defence Procurement Notices
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "uk_mod_defense_notices",
            "why_it_matters": "Monthly UK Ministry of Defence procurement and contract award notices — tracks UK rearmament execution alongside continental EU tender activity.",
        },
        # 7b. EU TED Named Major-Prime Defense Awards: European Primes vs US Primes + EU Share %
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "eu_ted_eu_prime_awards",
                "eu_ted_us_prime_awards",
            ],
            "sum_series_key": "eu_ted_named_prime_awards_total",
            "display_name": "EU TED named defense contract awards: European primes vs. US primes (monthly)",
            "why_it_matters": "Tracks monthly European defense contract awards explicitly won by European primes versus US primes — directly tests sovereign procurement capture against transatlantic competition.",
        },
        {
            "chart_type": "line",
            "metric": "m3_avg",
            "series_key": "eu_ted_eu_prime_share_pct",
            "why_it_matters": "European contractors' share of monthly named major-prime defense awards in EU public tenders — a sustained high share confirms domestic industrial self-reliance.",
        },
        # 7c. US Foreign Military Sales (FMS) Notifications to European NATO Allies
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "us_fms_europe_notifications",
            "why_it_matters": "Monthly US Foreign Military Sales notifications for European NATO allies — tracks continued reliance on American defense platforms versus transition toward sovereign European systems.",
        },
        # 8. European Defense Primes Quarterly CapEx (Capacity Buildout)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "rhm_capex",
                "saab_capex",
                "hag_capex",
                "kog_capex",
            ],
            "sum_series_key": "eu_defense_quarterly_capex_stack",
            "display_name": "European defense primes quarterly CapEx (Rheinmetall + Saab + Hensoldt + Kongsberg, USD)",
            "why_it_matters": "Tracks upfront capital investment in new ammunition plants, radar assembly lines, and missile capacity — confirms long-term industrial buildout while flagging near-term cash demands.",
        },
        # 9. European Defense Primes Customer Advances / Order Prepayments (Backlog Proxy)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "bae_customer_advances",
                "thales_customer_advances",
                "safran_customer_advances",
            ],
            "sum_series_key": "eu_defense_customer_advances_stack",
            "display_name": "European defense primes customer advances & order prepayments (BAE + Thales + Safran, USD)",
            "why_it_matters": "Balance-sheet contract liabilities and customer prepayments across major European primes — rising advances signal strong sovereign order intake and multi-year revenue visibility.",
        },
        # 10. European Defense Primes Quarterly Inventory / WIP Build
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "rhm_inventory",
                "saab_inventory",
                "hag_inventory",
                "kog_inventory",
            ],
            "sum_series_key": "eu_defense_quarterly_inventory_stack",
            "display_name": "European defense primes quarterly inventory & work-in-progress (USD)",
            "why_it_matters": "Tracks raw-material stockpiling and work-in-progress buildup ahead of scheduled deliveries — signals production acceleration as well as working-capital intensity.",
        },
        # 11. Pure-Play Specialists: CSG, RENK, UK Specialists (Chemring + Cohort), Fincantieri
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "csg_revenue",
            "why_it_matters": "Semiannual revenue for Czechoslovak Group (CSG) — benchmarks Central European large-caliber ammunition, energetics, and armored vehicle expansion.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "r3nk_revenue",
            "why_it_matters": "Quarterly revenue for RENK Group — tracks demand for mission-critical armored vehicle transmissions and naval propulsion systems.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "chg_revenue",
                "chrt_revenue",
            ],
            "sum_series_key": "uk_defense_specialists_stack",
            "display_name": "UK defense specialists semiannual revenue (Chemring + Cohort, USD)",
            "why_it_matters": "Combined semiannual revenue for Chemring and Cohort — captures specialized European energetics, military explosives, sonar, and electronic-warfare demand.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "fct_revenue",
            "why_it_matters": "Annual revenue for Fincantieri — gauges multi-year European naval shipbuilding, frigate modernization, and maritime defense outlays.",
        },
        # 12. Eurostat COFOG Defence Equipment Procurement Capex (P51G) & Defence % of GDP
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "de_defense_capex_eur_b",
                "fr_defense_capex_eur_b",
                "pl_defense_capex_eur_b",
                "it_defense_capex_eur_b",
                "se_defense_capex_eur_b",
            ],
            "display_name": "Major EU member-state defense equipment procurement capex (DE + FR + PL + IT + SE, EUR B)",
            "why_it_matters": "Annual government capital formation in defense across Europe's largest spenders — isolates hardware and weapons procurement from personnel payroll.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "eu27_defense_spend_gdp_pct",
                "de_defense_spend_gdp_pct",
                "fr_defense_spend_gdp_pct",
                "pl_defense_spend_gdp_pct",
                "se_defense_spend_gdp_pct",
            ],
            "display_name": "European general government defense spending (% of GDP: EU-27, DE, FR, PL, SE)",
            "why_it_matters": "Annual defense spending as a share of GDP tracks progress toward NATO 2%–3% burden-sharing commitments across key European powers.",
        },
        # 13. Upstream Energetics & Munitions Trade (Nitrocellulose & Artillery/Missiles)
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "us_nitrocellulose_imports",
            "why_it_matters": "Monthly trade value in nitrocellulose (HS 391220), a critical chemical precursor for artillery propellants — monitors supply-chain tightness across energetic materials.",
        },
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "us_artillery_munitions_imports",
            "why_it_matters": "Monthly imports of artillery shells, bombs, missiles, and munitions (HS 930690) — gauges cross-border replenishment velocity across allied defense supply chains.",
        },
        # 14. European Industrial Base: Germany, Norway, Poland, Sweden Manufacturing IP
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "de_mfg_ip",
                "no_mfg_ip",
                "pl_mfg_ip",
                "se_mfg_ip",
            ],
            "display_name": "European defense-hub manufacturing output (Germany, Norway, Poland, Sweden, 2021=100)",
            "why_it_matters": "Monthly manufacturing activity across Europe's primary defense-industrial hubs signals baseline industrial capacity versus broad economic drag.",
        },
        # 14b. Eurostat Industrial Bottlenecks (Labor & Equipment Shortages + Capacity Utilization)
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "eu27_mfg_labor_shortage_pct",
                "de_mfg_labor_shortage_pct",
                "eu27_mfg_equipment_shortage_pct",
                "de_mfg_equipment_shortage_pct",
            ],
            "display_name": "European manufacturing bottlenecks: labor vs. equipment shortages (EU-27 & Germany, %)",
            "why_it_matters": "Quarterly survey share of European manufacturers constrained by skilled-labor or equipment bottlenecks — gauges execution friction and delivery-slippage risk on fixed-price defense contracts.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "eu27_mfg_capacity_util_pct",
                "de_mfg_capacity_util_pct",
            ],
            "display_name": "European manufacturing capacity utilization (EU-27 vs. Germany, %)",
            "why_it_matters": "Quarterly factory utilization across EU-27 and German industry indicates available manufacturing slack for defense prime subcontracting and component scaling.",
        },
        # 14c. Indeed Hiring Lab: Germany, UK & France Defense-Industrial Hiring
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "indeed_de_prod_mfg_postings",
                "indeed_gb_prod_mfg_postings",
                "indeed_fr_prod_mfg_postings",
            ],
            "display_name": "European manufacturing job postings: Germany vs. UK vs. France (Indeed)",
            "why_it_matters": "Weekly manufacturing job postings across Europe's three largest defense-industrial labor markets track shop-floor hiring momentum and labor-market tightness.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "indeed_de_chem_eng_postings",
                "indeed_de_elec_eng_postings",
            ],
            "display_name": "Germany specialist engineering hiring: Chemical (energetics) vs. Electrical (radar/EW)",
            "why_it_matters": "Weekly German job postings in chemical and electrical engineering proxy recruitment demand for energetics, propellants, radar, and electronic-warfare expansion.",
        },
        # 15. Sovereign Fiscal Headroom (Bear Case #1): Debt-to-GDP & 10Y Sovereign Yields
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "eu27_govt_debt_gdp_pct",
                "de_govt_debt_gdp_pct",
                "fr_govt_debt_gdp_pct",
                "it_govt_debt_gdp_pct",
                "pl_govt_debt_gdp_pct",
            ],
            "display_name": "European general government debt-to-GDP (EU-27, DE, FR, IT, PL, %)",
            "why_it_matters": "Quarterly sovereign debt ratios measure fiscal headroom to sustain multi-year defense procurement without triggering budget pushback.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "de_10y_bund_yield",
                "fr_10y_oat_yield",
                "it_10y_btp_yield",
                "uk_10y_gilt_yield",
            ],
            "display_name": "European 10-year sovereign bond yields (Germany Bund, France OAT, Italy BTP, UK Gilt, %)",
            "why_it_matters": "Long-term sovereign borrowing costs track market discipline on European defense-driven fiscal expansion and debt-financed procurement.",
        },
        # 16. Transatlantic Context: USASpending EU Primes, US Defense Spending, GPR Index, Kalshi
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "usaspending_eu_primes_awards",
            "why_it_matters": "Monthly US federal contract obligations awarded to European defense primes — tracks transatlantic revenue exposure alongside domestic European procurement.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "gpr_index",
            "why_it_matters": "Geopolitical Risk Index tracks global conflict and security-threat intensity, providing macro context for sustained European rearmament urgency.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "kalshi_us_defense_approp_fy27",
            "why_it_matters": "Prediction-market odds on timely US FY2027 defense appropriations — gauges transatlantic defense funding certainty and allied burden-sharing pressure.",
        },
        # 17. Earnings Transcript Keywords
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "eu_defense_transcript_keywords",
            "why_it_matters": "Quarterly earnings-call mentions of order intake, 155mm ammunition, energetics, air defense, and bottlenecks track management focus on execution versus supply constraints.",
        },
        # 18. Forums: Sovereign Programs vs EU Autonomy Policy + Sentiment + Community Volume
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "eudef_sovereign_programs_mentions",
                "eudef_autonomy_policy_mentions",
            ],
            "display_name": "European sovereign defense programs vs. EU funding policy chatter (weekly)",
            "why_it_matters": "Weekly community discussion of European weapon platforms versus EU joint-funding frameworks tracks shifts in procurement attention and political momentum.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "eudef_credibledefense_sentiment",
            "why_it_matters": "Weekly sentiment across r/CredibleDefense European-defense threads captures analyst and practitioner views on production ramp-up versus procurement delays.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "eudef_sub_credibledefense_volume",
                "eudef_sub_warcollege_volume",
                "eudef_sub_eufederalists_volume",
            ],
            "display_name": "Defense & EU policy Reddit community volume (r/CredibleDefense + r/WarCollege + r/EuropeanFederalists)",
            "why_it_matters": "Total weekly submission volume across defense-analysis and EU-policy communities tracks baseline attention to European security integration.",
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
        "label": "EU Defense Autonomy backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "yoy_clip_pct": 30.0,
        "history_smooth_months": 3,
        "components": [
            {
                "series_key": "eu_defense_quarterly_core_stack",
                "metric": "yoy_pct",
                "weight": 1.35,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Quarterly revenue growth across European pure-play defense leaders (Rheinmetall, Saab, Hensoldt, Kongsberg).",
            },
            {
                "series_key": "eu_defense_semiannual_primes_stack",
                "metric": "yoy_pct",
                "weight": 0.85,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 25.0,
                "rationale": "Semiannual revenue growth across Europe's four tier-one primes (BAE, Thales, Leonardo, Safran).",
            },
            {
                "series_key": "eu_defense_quarterly_capex_stack",
                "metric": "yoy_pct",
                "weight": 0.6,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 50.0,
                "rationale": "European defense prime CapEx growth signaling physical capacity expansion.",
            },
            {
                "series_key": "eu_defense_customer_advances_stack",
                "metric": "yoy_pct",
                "weight": 0.75,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Balance-sheet customer advances and order prepayments signaling backlog expansion.",
            },
            {
                "series_key": "eu_weapons_ammo_ip",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.85,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Eurostat EU-27 physical weapons and ammunition manufacturing output growth.",
            },
            {
                "series_key": "eu_military_vehicles_ip",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.65,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Eurostat EU-27 physical military fighting vehicle output growth.",
            },
            {
                "series_key": "eu_ted_directive_2009_81_notices",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.65,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "EU TED Directive 2009/81/EC defense procurement notice growth.",
            },
            {
                "series_key": "eu_ted_weapons_ammo_notices",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.45,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 50.0,
                "rationale": "EU TED CPV 353* weapons and ammunition tender volume growth.",
            },
            {
                "series_key": "uk_mod_defense_notices",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 50.0,
                "rationale": "UK Ministry of Defence procurement notice momentum.",
            },
            {
                "series_key": "de_10y_bund_yield",
                "metric": "yoy_pct",
                "weight": 0.35,
                "polarity": -1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Bear-case sovereign financing headwind from rising European benchmark yields.",
            },
        ],
        "notes": (
            "Core quarterly & semiannual EU defense prime revenue + CapEx + customer advances + "
            "Eurostat physical weapons/ammo (C254) & military vehicles (C304) output + "
            "EU TED & UK MOD procurement tenders, balanced by -1.0 polarity on 10Y Bund yield surges."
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
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "EU Defense Autonomy — EU defense prime revenues/CapEx/customer-advances/inventory, Eurostat C254/C304/COFOG/Debt/Mfg, EU TED 2009/81/EC & CPV 353-357, UK MOD, Census nitrocellulose/munitions, USASpending, Kalshi.",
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
            "description": "Weekly EU Defense Autonomy forums (r/CredibleDefense + r/WarCollege + r/EuropeanFederalists).",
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
