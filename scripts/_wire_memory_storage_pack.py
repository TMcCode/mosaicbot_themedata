#!/usr/bin/env python3
"""Wire AI '25: Memory & Storage pack + forums into repo configs and R2."""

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

THEME = "AI '25: Memory & Storage"
SLUG = "ai-25-memory-storage"
GROUP = "AI"
GROUP_SLUG = "ai"
PACK = "memory_storage"
FORUMS_PACK = "memory_storage_forums"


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
            "v1 umbrella over Memory '26 specialty packs: MU CDBU/CMBU mix + "
            "SNDK Datacenter + WDC Cloud + STX + Pure/NTAP storage spine + "
            "member CapEx + HBM/HAMR/QLC/CXL transcripts + wiki. Reuses "
            "DDR5/NAND spots, KR/TW exports, semi PPI, hyperscaler CapEx, "
            "Kalshi DDR5 via attachments. Forums: r/homelab + r/datahoarder."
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
    "ms_mu_memory_stack",
    "ms_mu_cdbu",
    "ms_mu_cmbu",
    "ms_mu_mcbu",
    "ms_mu_aebu",
    "ms_mu_cdbu_share_pct",
    "ms_ai_storage_stack",
    "ms_storage_core_stack",
    "ms_sndk_datacenter",
    "ms_wdc_revenue",
    "ms_wdc_cloud",
    "ms_stx_revenue",
    "ms_pstg_product",
    "ms_pstg_service",
    "ms_ntap_product",
    "ms_ntap_public_cloud",
    "ms_member_capex_stack",
    "ms_mu_capex",
    "ms_wdc_capex",
    "ms_stx_capex",
    "ms_sndk_capex",
    "ms_rmbs_product",
    "ms_rmbs_royalty",
    "ms_transcript_hbm",
    "ms_transcript_storage",
    "ms_transcript_keywords",
    "ms_wiki_memory_storage_basket",
    "ms_named_brand_mentions",
    "ms_micron_mentions",
    "ms_sandisk_mentions",
    "ms_wd_mentions",
    "ms_seagate_mentions",
    "ms_pure_mentions",
    "ms_netapp_mentions",
    "ms_category_mentions",
    "ms_sub_homelab_volume",
    "ms_sub_datahoarder_volume",
    "ms_storage_sentiment",
]

REUSE_KEYS = [
    "ddr5_16gb_die_spot",
    "ddr5_rdimm_32gb_spot",
    "nand_512gb_tlc_spot",
    "korea_semiconductor_exports",
    "taiwan_semiconductor_exports",
    "semiconductor_ppi",
    "hyperscaler_capex",
    # Kalshi DDR5 YE2027 not published in specialty packs — Manifold kit market is the PM chart.
    "memory_ic_import_value",
    "solid_state_storage_import_value",
    "pm_manifold_ddr5_kit_still_500_eoy2026",
    "pm_manifold_ram_prices_down_2027",
]

TICKER_MAP = [
    ("MU", "ms_mu_cdbu"),
    ("MU", "ms_mu_cmbu"),
    ("MU", "ms_mu_cdbu_share_pct"),
    ("MU", "ms_mu_capex"),
    ("SNDK", "ms_sndk_datacenter"),
    ("SNDK", "ms_sndk_capex"),
    ("WDC", "ms_wdc_revenue"),
    ("WDC", "ms_wdc_cloud"),
    ("WDC", "ms_wdc_capex"),
    ("STX", "ms_stx_revenue"),
    ("STX", "ms_stx_capex"),
    ("PSTG", "ms_pstg_product"),
    ("PSTG", "ms_pstg_service"),
    ("NTAP", "ms_ntap_product"),
    ("NTAP", "ms_ntap_public_cloud"),
    ("RMBS", "ms_rmbs_product"),
    ("RMBS", "ms_rmbs_royalty"),
    ("SIMO", "ms_simo_revenue"),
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
                "ms_mu_cdbu",
                "ms_mu_cmbu",
                "ms_mu_mcbu",
                "ms_mu_aebu",
            ],
            "sum_series_key": "ms_mu_memory_stack",
            "display_name": "Micron memory BUs (CDBU+CMBU+MCBU+AEBU)",
            "section": "primary",
            "why_it_matters": "Cloud Memory (CDBU) vs core/mobile/auto — wafer-displacement spine.",
        },
        {
            "series_key": "ms_mu_cdbu_share_pct",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Rising CDBU share = AI/HBM mix winning wafer allocation.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ms_wdc_revenue",
                "ms_stx_revenue",
                "ms_pstg_product",
            ],
            "sum_series_key": "ms_storage_core_stack",
            "display_name": "Core storage revenue (WDC + STX + Pure Product)",
            "section": "primary",
            "why_it_matters": "Umbrella differentiator — continuous WDC total (Cloud segment has a spin-gap in FMP) + Seagate + Pure Product.",
        },
        {
            "series_key": "ms_sndk_datacenter",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Sandisk Datacenter post-spin only — eSSD/datacenter flash ramp (not stacked into core).",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ms_mu_capex",
                "ms_wdc_capex",
                "ms_stx_capex",
                "ms_sndk_capex",
            ],
            "sum_series_key": "ms_member_capex_stack",
            "display_name": "Memory & storage member CapEx",
            "section": "primary",
            "why_it_matters": "Supply-side capacity adds across memory + storage names.",
        },
        {
            "series_key": "ddr5_16gb_die_spot",
            "metric": "wma4",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "DRAM pricing pulse (reused) — tightness / cycle temper.",
        },
        {
            "series_key": "nand_512gb_tlc_spot",
            "metric": "wma4",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "NAND TLC spot (reused) — flash cycle / eSSD cost backdrop.",
        },
        {
            "series_key": "hyperscaler_capex",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Hyperscaler CapEx demand (reused) — memory + storage pull.",
        },
        {
            "series_key": "pm_manifold_ddr5_kit_still_500_eoy2026",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Manifold retail DDR5 kit floor (reused) — consumer tightness proxy.",
        },
        {
            "series_key": "memory_ic_import_value",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "US memory IC imports HS 854232 (reused) — DRAM content into systems.",
        },
        {
            "series_key": "solid_state_storage_import_value",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "US SSD/flash imports HS 852351 (reused) — solid-state storage content.",
        },
        {
            "series_key": "ms_ntap_public_cloud",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Soft AI storage software / public-cloud data services leg.",
        },
        {
            "series_key": "ms_pstg_service",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Pure subscription/service mix — recurring all-flash attach.",
        },
        {
            "series_key": "ms_transcript_hbm",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Earnings-call HBM/DDR5/CXL intensity — memory wafer-displacement narrative.",
        },
        {
            "series_key": "ms_transcript_storage",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Earnings-call HAMR/nearline/eSSD intensity — capacity storage narrative.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ms_micron_mentions",
                "ms_sandisk_mentions",
                "ms_wd_mentions",
                "ms_seagate_mentions",
                "ms_pure_mentions",
                "ms_netapp_mentions",
            ],
            "sum_series_key": "ms_named_brand_mentions",
            "display_name": "Forum named memory/storage brand mentions",
            "section": "primary",
            "why_it_matters": "Homelab/DataHoarder discourse share across memory+storage brands.",
        },
        {
            "series_key": "ms_storage_sentiment",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Sentiment on posts naming memory/storage brands.",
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
        "score_id": "memory_storage_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "label": "Memory & Storage backdrop",
        "status": "active",
        "signal": {
            "yoy_clip_pct": 80.0,
            "exclude_incomplete_month": True,
            "history_smooth_months": 3,
            "note": (
                "Wider clip so storage ~47% YoY is not pegged at +1 with CapEx/exports. "
                "CDBU share + member CapEx chart-only (BU-birth / double-count)."
            ),
        },
        "components": [
            {
                "series_key": "ms_storage_core_stack",
                "metric": "yoy_pct",
                "weight": 1.2,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "WDC+STX+Pure Product — umbrella storage monetization spine.",
            },
            {
                "series_key": "ms_mu_cdbu",
                "metric": "yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 80.0,
                "rationale": "Micron Cloud Memory (HBM/AI) — soft weight; short BU history YoY is extreme.",
            },
            {
                "series_key": "ms_sndk_datacenter",
                "metric": "yoy_pct",
                "weight": 0.45,
                "polarity": 1.0,
                "enabled": True,
                "min_history_points": 6,
                "rationale": "Sandisk Datacenter flash — joins once YoY history exists.",
            },
            {
                "series_key": "ms_mu_cdbu_share_pct",
                "metric": "yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": False,
                "rationale": "Chart-only — CDBU share YoY dominated by BU rename / short history.",
            },
            {
                "series_key": "ddr5_16gb_die_spot",
                "metric": "wma4_yoy_pct",
                "weight": 0.55,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "memory_dram",
                "min_history_points": 60,
                "exclude_incomplete_month": False,
                "yoy_clip_pct": 40.0,
                "rationale": "DDR5 die spot rising → DRAM pricing power.",
            },
            {
                "series_key": "nand_512gb_tlc_spot",
                "metric": "wma4_yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "memory_nand",
                "min_history_points": 60,
                "exclude_incomplete_month": False,
                "yoy_clip_pct": 40.0,
                "rationale": "NAND TLC spot rising → flash cycle / eSSD backdrop.",
            },
            {
                "series_key": "hyperscaler_capex",
                "metric": "yoy_pct",
                "weight": 0.55,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "memory_dram",
                "rationale": "Hyperscaler CapEx → memory + storage demand pull.",
            },
            {
                "series_key": "korea_semiconductor_exports",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.45,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "memory_dram",
                "yoy_clip_pct": 100.0,
                "rationale": "Korea semi exports → Samsung/Hynix DRAM+HBM cycle.",
            },
            {
                "series_key": "ms_member_capex_stack",
                "metric": "yoy_pct",
                "weight": 0.25,
                "polarity": 1.0,
                "enabled": False,
                "rationale": "Chart-only — doubles bull with hyperscaler CapEx while cycle is hot.",
            },
        ],
        "notes": (
            "Umbrella ≠ blend of Memory '26 specialty scores. Own recipe: storage "
            "stack + soft MU CDBU + CapEx/exports/spots. Clip 80 so mid storage "
            "growth is not maxed with CapEx. Forums chart-only."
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
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "Memory & Storage — MU segments + storage spine + CapEx + wiki.",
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
            "description": "Weekly Memory & Storage forums (r/homelab + r/datahoarder).",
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
