#!/usr/bin/env python3
"""Wire Trump Policy Long '26: US-China Technology Decoupling pack."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.env import load_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402

THEME = "Trump Policy Long '26: US-China Technology Decoupling"
SLUG = "trump-policy-long-26-us-china-technology-decoupling"
GROUP = "Trump Policy"
GROUP_SLUG = "trump-policy"
PACK = "us_china_tech_decoupling"
FOUNDARIES = "chinese_foundries"
AI_COMPUTE = "chinese_ai_compute"
FORUMS = "us_china_tech_decoupling_forums"

# Cross-pack series — attach, do not republish.
REUSE = [
    ("smic_revenue", FOUNDARIES),
    ("chinese_pureplay_foundry_revenue", FOUNDARIES),
    ("chinese_foundry_capex", FOUNDARIES),
    ("china_semiconductor_exports", FOUNDARIES),
    ("amat_china_revenue", FOUNDARIES),
    ("lrcx_china_revenue", FOUNDARIES),
    ("klac_china_revenue", FOUNDARIES),
    ("acmr_china_revenue", FOUNDARIES),
    ("wfe_china_tool_revenue", FOUNDARIES),
    ("us_semi_equip_exports_to_china", FOUNDARIES),
    ("china_semi_equip_imports", FOUNDARIES),
    ("china_industrial_production_yoy", FOUNDARIES),
    ("china_fixed_asset_investment_yoy", FOUNDARIES),
    ("asml_nxe_revenue", FOUNDARIES),
    ("asml_arf_immersion_revenue", FOUNDARIES),
    ("us_processors_exports_to_china", AI_COMPUTE),
]

TICKER_WIRING: list[tuple[str, str, str]] = [
    ("002371.SHE", "naura_revenue", PACK),
    ("002371.SHE", "naura_deferred_revenue", PACK),
    ("688012.SHG", "amec_revenue", PACK),
    ("688012.SHG", "amec_deferred_revenue", PACK),
    ("688072.SHG", "piotech_revenue", PACK),
    ("688072.SHG", "piotech_deferred_revenue", PACK),
    ("688120.SHG", "hwatsing_revenue", PACK),
    ("688120.SHG", "hwatsing_deferred_revenue", PACK),
    ("688256.SHG", "cambricon_revenue", PACK),
    ("688041.SHG", "hygon_revenue", PACK),
    ("688047.SHG", "loongson_revenue", PACK),
    ("301269.SHE", "empyrean_revenue", PACK),
    ("0268.HK", "kingdee_revenue", PACK),
    ("0268.HK", "kingdee_deferred_revenue", PACK),
    ("688111.SHG", "kingsoft_office_revenue", PACK),
    ("688111.SHG", "kingsoft_office_deferred_revenue", PACK),
    ("0981.HK", "smic_revenue", FOUNDARIES),
    ("688795.SHG", "ucd_moore_threads_mentions", FORUMS),
]

BOARD_RECIPES = [
    {
        "series_key": "china_wfe_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Domestic etch, deposition, and CMP tool revenue is the localization "
            "book as Chinese fabs qualify local process equipment."
        ),
    },
    {
        "series_key": "china_ai_cpu_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Cambricon, Hygon, and Loongson revenue tracks indigenous AI "
            "accelerators and CPUs filling restricted foreign supply."
        ),
    },
    {
        "series_key": "nvda_china_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "NVIDIA China revenue is the export-control vacuum — softer prints "
            "expand the addressable market for domestic AI accelerators."
        ),
    },
    {
        "series_key": "china_wfe_gross_margin",
        "metric": "raw",
        "chart_type": "line",
        "section": "primary",
        "why_it_matters": (
            "Localization volume with falling gross margin is the domestic "
            "tool price-war risk."
        ),
    },
    {
        "series_key": "xinchuang_software_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Kingdee and Kingsoft Office revenue tracks enterprise software "
            "replacement under state localization mandates."
        ),
    },
    {
        "series_key": "empyrean_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Domestic EDA revenue measures substitution for restricted foreign "
            "design-tool platforms."
        ),
    },
    {
        "series_key": "eda_incumbent_china_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Synopsys and Cadence China revenue shows whether foreign EDA is "
            "still flowing or ceding share to domestic tools."
        ),
    },
    {
        "series_key": "china_wfe_deferred_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "Deferred revenue at domestic toolmakers is a backlog and tender-"
            "visibility gauge for multi-year fab equipment orders."
        ),
    },
    {
        "series_key": "asml_china_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "ASML China revenue tracks lithography still shipping into China, "
            "mostly DUV, even while EUV remains blocked."
        ),
    },
    {
        "series_key": "amd_china_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "AMD China revenue is a second CPU/GPU check on how much foreign "
            "compute is still reaching Chinese customers."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Domestic WFE by name",
        "series_keys": [
            "naura_revenue",
            "amec_revenue",
            "piotech_revenue",
            "hwatsing_revenue",
        ],
        "sum_series_key": "china_wfe_revenue",
        "section": "more",
        "why_it_matters": "Which domestic toolmakers are capturing fab spend.",
    },
    {
        "series_key": "smic_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "SMIC quarterly revenue tracks China's flagship domestic wafer-"
            "fabrication localization progress."
        ),
    },
    {
        "series_key": "wfe_china_tool_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "Combined AMAT, Lam Research, and KLA China revenue measures foreign "
            "semiconductor equipment still shipping into China."
        ),
    },
    {
        "series_key": "china_ic_imports",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "China integrated-circuit imports show whether the country is still "
            "buying foreign chips or substituting domestic supply."
        ),
    },
    {
        "series_key": "china_processor_imports",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "Processor and controller imports into China track remaining foreign "
            "CPU/GPU dependence after export controls."
        ),
    },
    {
        "series_key": "us_processors_exports_to_china",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "US processor and controller exports to China are the outbound "
            "export-control fill rate."
        ),
    },
    {
        "series_key": "china_it_software_gdp_growth",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "IT and software services GDP growth is the broad demand pulse for "
            "domestic enterprise software substitution."
        ),
    },
    {
        "series_key": "kingsoft_office_deferred_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "Kingsoft Office deferred revenue tracks prepaid WPS subscriptions "
            "and switching stickiness after localization."
        ),
    },
    {
        "series_key": "china_industrial_production_yoy",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "Industrial production growth is the factory-activity backdrop for "
            "equipment, chips, and industrial software demand."
        ),
    },
    {
        "series_key": "china_fixed_asset_investment_yoy",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "Fixed-asset investment growth tracks fab and industrial capex that "
            "pulls domestic tools and chips."
        ),
    },
    {
        "series_key": "china_exports_yoy",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "Headline export growth is the cash-flow backdrop for Chinese tech "
            "capex even as the theme is a domestic-substitution story."
        ),
    },
    {
        "series_key": "china_capacity_utilization",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "High utilization with soft profits points to oversupply and price "
            "competition among domestic suppliers."
        ),
    },
    {
        "series_key": "china_industrial_profits",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Industrial profit growth is the margin backdrop for domestic suppliers.",
    },
    {
        "series_key": "china_ppi_yoy",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "Producer prices show factory-gate inflation or deflation that "
            "feeds through to domestic tool and chip pricing power."
        ),
    },
    {
        "series_key": "china_fdi_yoy",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "Inbound FDI growth is the capital-side read on whether foreign "
            "tech investment is still entering China."
        ),
    },
    {
        "chart_type": "multi_line",
        "metric": "raw",
        "display_name": "Polymarket chip-export bill odds",
        "series_keys": [
            "pm_export_control_chip_security",
            "pm_ai_chip_export_licensing",
            "pm_match_act_by_2027",
        ],
        "section": "more",
        "why_it_matters": (
            "Odds on chip-security, AI licensing, and MATCH Act bills lead "
            "the policy path for domestic substitution demand."
        ),
    },
    {
        "series_key": "pm_us_blocks_chinese_ai_model",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "Odds the US restricts a major Chinese AI model capture escalation "
            "that would push domestic accelerator demand."
        ),
    },
    {
        "series_key": "bis_entity_list_rules",
        "metric": "raw",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "Monthly Entity List rule counts measure the intensity of US "
            "export-control enforcement."
        ),
    },
    {
        "series_key": "kalshi_china_euv_2030",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "Odds China obtains EUV mark the advanced-node ceiling for the "
            "self-sufficiency thesis."
        ),
    },
    {
        "series_key": "github_stars_loongarch_ecosystem",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": (
            "LoongArch ecosystem GitHub stars proxy software-stack maturity "
            "around domestic CPUs."
        ),
    },
    {
        "chart_type": "multi_line",
        "metric": "raw",
        "display_name": "Wiki attention (Cambricon / Loongson / WPS)",
        "series_keys": [
            "wiki_cambricon_pageviews",
            "wiki_loongson_pageviews",
            "wiki_wps_office_pageviews",
        ],
        "section": "more",
        "why_it_matters": (
            "Wikipedia attention on domestic accelerators, CPUs, and office "
            "software is a public-interest pulse without search-trend data."
        ),
    },
]

SCORE = {
    "theme": THEME,
    "theme_slug": SLUG,
    "score_id": "us_china_tech_decoupling_backdrop",
    "label": "US-China tech decoupling backdrop",
    "pack": PACK,
    "status": "active",
    "signal": {
        "yoy_clip_pct": 25.0,
        "exclude_incomplete_month": True,
        "history_smooth_months": 3,
        "note": (
            "Domestic WFE + AI/CPU + Xinchuang + Empyrean + inverted NVDA and "
            "EDA China + IT/SW GDP; SMIC via source_pack=chinese_foundries."
        ),
    },
    "components": [
        {
            "series_key": "china_wfe_revenue",
            "metric": "yoy_pct",
            "weight": 0.20,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Domestic WFE localization book.",
        },
        {
            "series_key": "china_ai_cpu_revenue",
            "metric": "yoy_pct",
            "weight": 0.18,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Indigenous AI/CPU revenue.",
        },
        {
            "series_key": "xinchuang_software_revenue",
            "metric": "yoy_pct",
            "weight": 0.14,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Xinchuang software swap.",
        },
        {
            "series_key": "empyrean_revenue",
            "metric": "yoy_pct",
            "weight": 0.08,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Domestic EDA.",
        },
        {
            "series_key": "nvda_china_revenue",
            "metric": "yoy_pct",
            "weight": 0.10,
            "polarity": -1.0,
            "enabled": True,
            "rationale": "Falling NVDA China = larger domestic vacuum (inverted).",
        },
        {
            "series_key": "eda_incumbent_china_revenue",
            "metric": "yoy_pct",
            "weight": 0.07,
            "polarity": -1.0,
            "enabled": True,
            "rationale": "Falling SNPS+CDNS China = EDA substitution vacuum (inverted).",
        },
        {
            "series_key": "china_it_software_gdp_growth",
            "metric": "raw",
            "weight": 0.10,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "TE IT/software GDP growth.",
        },
        {
            "series_key": "smic_revenue",
            "metric": "yoy_pct",
            "weight": 0.13,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": FOUNDARIES,
            "rationale": "Reuse SMIC — foundry localization pulse.",
        },
    ],
    "notes": (
        "Multi-pack: SMIC via chinese_foundries. Forums, GACC imports, "
        "deferred revenue, ASML/AMD China, and macro TE series chart-only."
    ),
}

THEME_NOTES = (
    "v2: Domestic WFE (NAURA/AMEC/Piotech/Hwatsing) + AI/CPU "
    "(Cambricon/Hygon/Loongson) + Xinchuang SW (Kingdee/Kingsoft) + Empyrean "
    "+ WFE/software deferred revenue + WFE gross margin + NVDA/SNPS/CDNS/"
    "ASML/AMD China vacuum + TE IT/SW GDP, capacity util, industrial profits, "
    "FDI, PPI, exports YoY + GACC HS8542/854231 IC imports + wiki + Kalshi EUV. "
    "Reuses chinese_foundries SMIC/US-tool/IP/FAI/equip-import series and "
    "chinese_ai_compute US→CN processor exports. FMP has no product/geo "
    "segments on the Chinese constituents. Moore Threads map_only until FMP. "
    "Forums: r/LocalLLaMA + r/hardware domestic AI/CPU/WFE/SW + CUDA-port/"
    "Xinchuang; semiconductors mentions only."
)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    load_env()
    themes_path = ROOT / "config" / "themes.json"
    themes = _load(themes_path)
    found = False
    for t in themes["themes"]:
        if t.get("theme_slug") == SLUG:
            found = True
            packs = list(t.get("packs") or [])
            for p in (PACK, FOUNDARIES, AI_COMPUTE, FORUMS):
                if p not in packs:
                    packs.append(p)
            t["packs"] = packs
            t["notes"] = THEME_NOTES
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
                "packs": [PACK, FOUNDARIES, AI_COMPUTE, FORUMS],
                "notes": THEME_NOTES,
            }
        )
        print("themes: added")
    else:
        print("themes: exists (packs refreshed)")
    _save(themes_path, themes)

    ds_path = ROOT / "config" / "datasets.json"
    ds = _load(ds_path)
    ids = {d.get("id") for d in ds.get("datasets") or []}
    catalog = _load(ROOT / "config" / f"{PACK}_catalog.json")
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
                "cadence": s.get("cadence") or "weekly",
                "as_of_semantics": s.get("as_of_semantics") or "period_end",
                "pack": PACK,
                "series_keys": [s["key"]],
                "source": s.get("source"),
            }
        )
        ids.add(did)
    if "moore_threads_revenue" not in ids:
        new_ds.append(
            {
                "id": "moore_threads_revenue",
                "label": "Moore Threads revenue (pending FMP)",
                "name": "Moore Threads revenue (pending FMP)",
                "description": "688795.SS — IPO Dec 2025; not yet in FMP income",
                "status": "map_only",
                "license": "free",
                "provider": "fmp",
                "access": "api",
                "cadence": "weekly",
                "pack": PACK,
                "series_keys": [],
                "notes": "Add when FMP lists 688795.SS income statements.",
            }
        )
    ds.setdefault("datasets", []).extend(new_ds)
    _save(ds_path, ds)
    print("datasets added", len(new_ds))

    att_path = ROOT / "config" / "series_attachments.json"
    att = _load(att_path)
    existing = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in att.get("attachments") or []
    }
    n_att = 0
    for s in catalog.get("series") or []:
        key = (SLUG, s["key"], None, "theme")
        if key in existing:
            continue
        att.setdefault("attachments", []).append(
            {
                "scope": "theme",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": None,
                "series_key": s["key"],
                "pack": PACK,
            }
        )
        existing.add(key)
        n_att += 1
    for series_key, pack in REUSE:
        key = (SLUG, series_key, None, "theme")
        if key in existing:
            continue
        att.setdefault("attachments", []).append(
            {
                "scope": "theme",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": None,
                "series_key": series_key,
                "pack": pack,
            }
        )
        existing.add(key)
        n_att += 1
    for ticker, series_key, pack in TICKER_WIRING:
        key = (SLUG, series_key, ticker, "ticker")
        if key in existing:
            continue
        att.setdefault("attachments", []).append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "series_key": series_key,
                "pack": pack,
            }
        )
        existing.add(key)
        n_att += 1
    _save(att_path, att)
    print("attachments added", n_att)

    boards_path = ROOT / "config" / "default_boards.json"
    boards = _load(boards_path)
    board = {
        "scope": "theme",
        "theme": THEME,
        "theme_slug": SLUG,
        "ticker": None,
        "recipes": BOARD_RECIPES,
    }
    replaced = False
    for i, b in enumerate(boards.get("boards") or []):
        if b.get("theme_slug") == SLUG and b.get("scope") == "theme":
            boards["boards"][i] = board
            replaced = True
            break
    if not replaced:
        boards.setdefault("boards", []).append(board)
    _save(boards_path, boards)
    print("boards:", "replaced" if replaced else "added")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = _load(scores_path)
    themes_scores = scores.setdefault("themes", [])
    s_replaced = False
    for i, t in enumerate(themes_scores):
        if t.get("theme_slug") == SLUG:
            themes_scores[i] = SCORE
            s_replaced = True
            break
    if not s_replaced:
        themes_scores.append(SCORE)
    _save(scores_path, scores)
    print("scores:", "replaced" if s_replaced else "added")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = _load(sched_path)
    packs = sched.get("packs") or []
    desc = (
        "US-China tech decoupling — domestic WFE/AI/Xinchuang + EDA/NVDA "
        "China vacuum + GACC IC imports. Soft-fail wiki/Kalshi OK."
    )
    found_sched = False
    for p in packs:
        if p.get("id") == PACK:
            p["description"] = desc
            found_sched = True
            break
    if not found_sched:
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
                "description": desc,
            }
        )
        sched["packs"] = packs
        print("schedule: added", PACK)
    else:
        print("schedule: exists")
    _save(sched_path, sched)

    r2lib.put_json("themedata/themes.json", themes)
    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", boards)
    print("editorial configs published to R2")


if __name__ == "__main__":
    main()
