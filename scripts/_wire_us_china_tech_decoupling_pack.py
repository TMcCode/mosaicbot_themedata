#!/usr/bin/env python3
"""Wire Trump Policy Long '26: US-China Technology Decoupling pack."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Trump Policy Long '26: US-China Technology Decoupling"
SLUG = "trump-policy-long-26-us-china-technology-decoupling"
GROUP = "Trump Policy"
GROUP_SLUG = "trump-policy"
PACK = "us_china_tech_decoupling"
FOUNDARIES = "chinese_foundries"

# Foundry / US-tool backdrop — attach, do not republish.
REUSE = [
    ("smic_revenue", FOUNDARIES, "Reuse SMIC foundry revenue"),
    ("chinese_pureplay_foundry_revenue", FOUNDARIES, "Reuse SMIC+HH+Nexchip stack"),
    ("chinese_foundry_capex", FOUNDARIES, "Reuse foundry CapEx"),
    ("china_semiconductor_exports", FOUNDARIES, "Reuse CN semi exports"),
    ("amat_china_revenue", FOUNDARIES, "Reuse AMAT China geo"),
    ("lrcx_china_revenue", FOUNDARIES, "Reuse LRCX China geo"),
    ("klac_china_revenue", FOUNDARIES, "Reuse KLAC China geo"),
    ("acmr_china_revenue", FOUNDARIES, "Reuse ACMR China geo"),
    ("wfe_china_tool_revenue", FOUNDARIES, "Reuse AMAT+LRCX+KLAC China stack"),
    ("us_semi_equip_exports_to_china", FOUNDARIES, "Reuse Census HS848620 US→CN"),
]

BOARD_RECIPES = [
    {
        "series_key": "china_wfe_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Domestic etch/dep/CMP tool revenue is the localization book "
            "chinese_foundries only sees via US OEM China sales."
        ),
    },
    {
        "series_key": "china_ai_cpu_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Cambricon + Hygon + Loongson — import-substitution compute filling "
            "the Nvidia / Intel vacuum."
        ),
    },
    {
        "series_key": "nvda_china_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "NVIDIA China geo is the export-control vacuum — soft prints expand "
            "the addressable market for domestic AI accelerators."
        ),
    },
    {
        "series_key": "china_wfe_gross_margin",
        "metric": "raw",
        "chart_type": "line",
        "section": "primary",
        "why_it_matters": (
            "Localization volume with falling gross margin is the domestic "
            "price-war bear case."
        ),
    },
    {
        "series_key": "xinchuang_software_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Kingdee + Kingsoft Office — Document 79 / SOE software swap, not "
            "in the foundries pack."
        ),
    },
    {
        "series_key": "china_it_software_gdp_growth",
        "metric": "raw",
        "chart_type": "line",
        "section": "primary",
        "why_it_matters": (
            "TE IT & software services GDP growth — broad Xinchuang demand pulse."
        ),
    },
    {
        "series_key": "empyrean_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Domestic EDA substituting Synopsys/Cadence under export limits.",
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
        "why_it_matters": "Reuse from chinese_foundries — flagship localization foundry.",
    },
    {
        "series_key": "wfe_china_tool_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "Reuse AMAT+LRCX+KLAC China geo — foreign tool dollars still flowing "
            "vs domestic WFE stack above."
        ),
    },
    {
        "series_key": "china_capacity_utilization",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "High utilization with soft profits = oversupply / price war.",
    },
    {
        "series_key": "china_industrial_profits",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Industrial profit YoY — margin backdrop for domestic suppliers.",
    },
    {
        "series_key": "china_fdi_yoy",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Inbound FDI YoY — capital-side decoupling (sign ambiguous).",
    },
    {
        "series_key": "kalshi_china_euv_2030",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Odds China obtains EUV — advanced-node ceiling for the thesis.",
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
        "why_it_matters": "Public attention without Google Trends.",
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
            "Domestic WFE + AI/CPU + Xinchuang + Empyrean + inverted NVDA China "
            "+ IT/SW GDP; SMIC via source_pack=chinese_foundries."
        ),
    },
    "components": [
        {
            "series_key": "china_wfe_revenue",
            "metric": "yoy_pct",
            "weight": 0.22,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Domestic WFE localization book.",
        },
        {
            "series_key": "china_ai_cpu_revenue",
            "metric": "yoy_pct",
            "weight": 0.2,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Indigenous AI/CPU revenue.",
        },
        {
            "series_key": "xinchuang_software_revenue",
            "metric": "yoy_pct",
            "weight": 0.15,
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
            "weight": 0.12,
            "polarity": -1.0,
            "enabled": True,
            "rationale": "Falling NVDA China = larger domestic vacuum (inverted).",
        },
        {
            "series_key": "china_it_software_gdp_growth",
            "metric": "raw",
            "weight": 0.1,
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
        "Multi-pack: SMIC via chinese_foundries. Forums not in score. "
        "FDI/capacity util/PPI chart-only."
    ),
}


def main() -> None:
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    notes = (
        "v1: Domestic WFE (NAURA/AMEC/Piotech/Hwatsing) + AI/CPU "
        "(Cambricon/Hygon/Loongson) + Xinchuang SW (Kingdee/Kingsoft) + Empyrean "
        "+ WFE gross margin + NVDA China vacuum + TE IT/SW GDP, capacity util, "
        "industrial profits, FDI, PPI + wiki + Kalshi EUV. Reuses "
        "chinese_foundries SMIC/US-tool/export series. No FMP segments on CN "
        "names. Moore Threads map_only until FMP. Forums later."
    )
    found = False
    for t in themes["themes"]:
        if t.get("theme_slug") == SLUG:
            found = True
            packs = list(t.get("packs") or [])
            for p in (PACK, FOUNDARIES):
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
                "packs": [PACK, FOUNDARIES],
                "notes": notes,
            }
        )
        print("themes: added")
    else:
        print("themes: exists (packs refreshed)")
    themes_path.write_text(json.dumps(themes, indent=2) + "\n")

    # map_only Moore Threads dataset stub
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
    ds_path.write_text(json.dumps(ds, indent=2) + "\n")
    print("datasets added", len(new_ds))

    att_path = ROOT / "config" / "series_attachments.json"
    att = json.loads(att_path.read_text())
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
    for series_key, pack, _note in REUSE:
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
    att_path.write_text(json.dumps(att, indent=2) + "\n")
    print("attachments added", n_att)

    boards_path = ROOT / "config" / "default_boards.json"
    boards = json.loads(boards_path.read_text())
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
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards:", "replaced" if replaced else "added")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    themes_scores = scores.setdefault("themes", [])
    s_replaced = False
    for i, t in enumerate(themes_scores):
        if t.get("theme_slug") == SLUG:
            themes_scores[i] = SCORE
            s_replaced = True
            break
    if not s_replaced:
        themes_scores.append(SCORE)
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("scores:", "replaced" if s_replaced else "added")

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
                    "US-China tech decoupling — domestic WFE/AI/Xinchuang + "
                    "NVDA China + TE IT/SW GDP. Soft-fail wiki/Kalshi OK."
                ),
            }
        )
        sched["packs"] = packs
        sched_path.write_text(json.dumps(sched, indent=2) + "\n")
        print("schedule: added", PACK)
    else:
        print("schedule: exists")


if __name__ == "__main__":
    main()
