#!/usr/bin/env python3
"""Wire China '26: Chinese AI Compute pack + forums sidecar."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "China '26: Chinese AI Compute"
SLUG = "china-26-chinese-ai-compute"
GROUP = "China"
GROUP_SLUG = "china"
PACK = "chinese_ai_compute"
FORUMS = "chinese_ai_compute_forums"
FOUNDARIES = "chinese_foundries"
DECOUPLE = "us_china_tech_decoupling"

# Silicon / export / EUV backdrop — attach, do not republish.
REUSE = [
    ("smic_revenue", FOUNDARIES, "Reuse SMIC foundry revenue"),
    ("chinese_pureplay_foundry_revenue", FOUNDARIES, "Reuse SMIC+HH+Nexchip stack"),
    ("us_semi_equip_exports_to_china", FOUNDARIES, "Reuse Census HS848620 US→CN"),
    ("wfe_china_tool_revenue", FOUNDARIES, "Reuse AMAT+LRCX+KLAC China stack"),
    ("kalshi_china_euv_2030", FOUNDARIES, "Reuse Kalshi China EUV odds"),
    ("cambricon_revenue", DECOUPLE, "Reuse Cambricon AI accelerator revenue"),
    ("hygon_revenue", DECOUPLE, "Reuse Hygon DCU revenue"),
    ("china_ai_cpu_revenue", DECOUPLE, "Reuse Cambricon+Hygon+Loongson stack"),
    ("nvda_china_revenue", DECOUPLE, "Reuse NVDA China vacuum"),
    ("china_wfe_revenue", DECOUPLE, "Reuse domestic WFE stack"),
]

TICKER_ATTS: dict[str, list[str]] = {
    "ACMR": [
        "acmr_advanced_packaging_revenue",
        "acmr_ecp_packaging_revenue",
        "acmr_packaging_transcript_hits",
    ],
    "BABA": [
        "baba_ai_cloud_revenue",
        "baba_ai_labs_revenue",
        "baba_capex",
        "baba_thead_transcript_hits",
    ],
    "BIDU": [
        "bidu_revenue",
        "bidu_capex",
        "bidu_kunlun_transcript_hits",
    ],
    "GDS": ["gds_revenue", "gds_capex"],
    "VNET": ["vnet_revenue", "vnet_capex"],
    "0700.HK": ["tencent_capex", "tencent_fintech_business_revenue"],
    "300308.SHE": ["zhongji_innolight_revenue"],
    "300502.SHE": ["eoptolink_revenue"],
    "600584.SHG": ["jcet_revenue"],
    "688008.SHG": ["montage_revenue"],
    "000977.SHE": ["ieit_revenue"],
    "603019.SHG": ["sugon_revenue"],
    "000938.SHE": ["unisplendour_revenue"],
    "601138.SHG": ["fii_revenue"],
    "0763.HK": ["zte_revenue"],
}

BOARD_RECIPES = [
    {
        "series_key": "china_ai_optics_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Zhongji + Eoptolink — 800G/1.6T optics are the cluster interconnect "
            "bottleneck as domestic AI racks scale."
        ),
    },
    {
        "series_key": "china_wholesale_idc_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "GDS + VNET wholesale IDC — multi-GW AI leasing is the physical "
            "compute demand print."
        ),
    },
    {
        "series_key": "baba_ai_cloud_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Alibaba AI Cloud / MaaS — commercial monetization of domestic "
            "compute (not just CapEx)."
        ),
    },
    {
        "series_key": "china_ai_server_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "IEIT + Sugon + FII — AI server / ODM rack shipments into domestic "
            "clusters."
        ),
    },
    {
        "series_key": "openrouter_china_tokens",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "OpenRouter China-lab token volume — live share of open inference "
            "traffic (DeepSeek/Qwen/etc)."
        ),
    },
    {
        "series_key": "montage_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Montage memory-interface silicon — DDR/HBM adjacency for AI servers."
        ),
    },
    {
        "series_key": "acmr_advanced_packaging_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "ACM Research advanced packaging — panel-level / 2.5D bridge around "
            "lithography caps."
        ),
    },
    {
        "series_key": "china_ai_cpu_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Reuse Cambricon+Hygon+Loongson — domestic accelerators filling the "
            "NVDA vacuum."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "AI optics by name",
        "series_keys": ["zhongji_innolight_revenue", "eoptolink_revenue"],
        "sum_series_key": "china_ai_optics_revenue",
        "section": "more",
        "why_it_matters": "Which optics vendor is capturing AI transceiver spend.",
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "AI servers / ODM by name",
        "series_keys": ["ieit_revenue", "sugon_revenue", "fii_revenue"],
        "sum_series_key": "china_ai_server_revenue",
        "section": "more",
        "why_it_matters": "Server/ODM share of voice in the domestic rack build.",
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Wholesale IDC revenue",
        "series_keys": ["gds_revenue", "vnet_revenue"],
        "sum_series_key": "china_wholesale_idc_revenue",
        "section": "more",
        "why_it_matters": "GDS vs VNET — wholesale AIDC capacity monetization.",
    },
    {
        "series_key": "china_wholesale_idc_capex",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "IDC CapEx intensity — FCF drag if monetization lags.",
    },
    {
        "series_key": "jcet_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "JCET OSAT — advanced packaging capacity for AI dies.",
    },
    {
        "series_key": "nvda_china_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "Reuse NVDA China geo — soft prints expand addressable market for "
            "domestic silicon."
        ),
    },
    {
        "series_key": "smic_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Reuse SMIC — foundry localization pulse for AI nodes.",
    },
    {
        "series_key": "us_processors_exports_to_china",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Census HS854231 US→CN processors — export-control tightness.",
    },
    {
        "series_key": "china_optical_transceiver_imports",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Chinadata HS851762 imports — optical gear still flowing in.",
    },
    {
        "chart_type": "multi_line",
        "metric": "raw",
        "display_name": "OpenRouter China labs (DeepSeek / Qwen / all CN)",
        "series_keys": [
            "openrouter_china_tokens",
            "openrouter_deepseek_tokens",
            "openrouter_qwen_tokens",
        ],
        "section": "more",
        "why_it_matters": "Which China labs are winning open inference share.",
    },
    {
        "chart_type": "multi_line",
        "metric": "raw",
        "display_name": "Wiki attention (DeepSeek / Qwen / Ascend / Cambricon)",
        "series_keys": [
            "wiki_deepseek_pageviews",
            "wiki_qwen_pageviews",
            "wiki_huawei_ascend_pageviews",
            "wiki_cambricon_pageviews",
        ],
        "section": "more",
        "why_it_matters": "Public attention without Google Trends.",
    },
    {
        "series_key": "github_stars_china_ai_frameworks",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "MindSpore + Paddle + vLLM stars — software ecosystem depth.",
    },
    {
        "series_key": "kalshi_best_llm_china",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Odds a Chinese model ranks #1 — narrative confidence.",
    },
    {
        "series_key": "kalshi_chip_export_law",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Odds chip export restrictions become law — policy drag.",
    },
    {
        "series_key": "kalshi_china_euv_2030",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Reuse — advanced-node ceiling for domestic AI silicon.",
    },
    {
        "series_key": "china_fixed_asset_investment_yoy",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "TE FAI YoY — EDWC / infra underwrite backdrop.",
    },
    # Forum section
    {
        "series_key": "cac_china_ai_category_posts",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "China AI / domestic GPU / CUDA-port category talk — standalone, "
            "not stacked into community volume."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Named China AI compute mentions",
        "series_keys": [
            "cac_deepseek_mentions",
            "cac_qwen_mentions",
            "cac_ascend_mentions",
            "cac_cambricon_mentions",
            "cac_moore_threads_mentions",
            "cac_hygon_mentions",
            "cac_optics_mentions",
            "cac_idc_mentions",
        ],
        "sum_series_key": "cac_named_product_posts",
        "section": "forum",
        "why_it_matters": (
            "Share of voice across accelerators, models, optics, and AIDC — "
            "not WFE/Xinchuang (those stay on decoupling)."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Community volume by sub",
        "series_keys": [
            "cac_localllama_posts",
            "cac_semiconductors_posts",
            "cac_hardware_posts",
        ],
        "sum_series_key": "cac_community_posts",
        "section": "forum",
        "why_it_matters": "r/LocalLLaMA + semiconductors + hardware weekly volume.",
    },
    {
        "series_key": "cac_ai_tools_sentiment",
        "metric": "raw",
        "chart_type": "line",
        "section": "forum",
        "why_it_matters": (
            "Combined polarity over unique posts hitting named China AI compute "
            "products."
        ),
    },
]

SCORE = {
    "theme": THEME,
    "theme_slug": SLUG,
    "score_id": "chinese_ai_compute_backdrop",
    "label": "Chinese AI compute backdrop",
    "pack": PACK,
    "status": "active",
    "signal": {
        "yoy_clip_pct": 25.0,
        "exclude_incomplete_month": True,
        "history_smooth_months": 3,
        "note": (
            "Optics + IDC + BABA AI Cloud + servers + packaging + Montage; "
            "domestic AI/CPU + SMIC via source_pack; CapEx + chip-export Kalshi "
            "as drag; OpenRouter China tokens as demand pulse."
        ),
    },
    "components": [
        {
            "series_key": "china_ai_optics_revenue",
            "metric": "yoy_pct",
            "weight": 0.18,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "800G/1.6T optics — cluster interconnect demand.",
        },
        {
            "series_key": "china_wholesale_idc_revenue",
            "metric": "yoy_pct",
            "weight": 0.15,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "GDS+VNET wholesale AIDC leasing.",
        },
        {
            "series_key": "baba_ai_cloud_revenue",
            "metric": "yoy_pct",
            "weight": 0.14,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Alibaba AI Cloud / MaaS monetization.",
        },
        {
            "series_key": "china_ai_server_revenue",
            "metric": "yoy_pct",
            "weight": 0.12,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "IEIT+Sugon+FII AI server / ODM revenue.",
        },
        {
            "series_key": "china_ai_cpu_revenue",
            "metric": "yoy_pct",
            "weight": 0.1,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": DECOUPLE,
            "rationale": "Reuse Cambricon+Hygon+Loongson — domestic silicon.",
        },
        {
            "series_key": "acmr_advanced_packaging_revenue",
            "metric": "yoy_pct",
            "weight": 0.08,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Advanced packaging bridge around lithography caps.",
        },
        {
            "series_key": "montage_revenue",
            "metric": "yoy_pct",
            "weight": 0.06,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Memory-interface silicon for AI servers.",
        },
        {
            "series_key": "smic_revenue",
            "metric": "yoy_pct",
            "weight": 0.07,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": FOUNDARIES,
            "rationale": "Reuse SMIC — foundry localization pulse.",
        },
        {
            "series_key": "openrouter_china_tokens",
            "metric": "wma4_yoy_pct",
            "weight": 0.05,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "OpenRouter China-lab token YoY — inference demand.",
        },
        {
            "series_key": "china_wholesale_idc_capex",
            "metric": "yoy_pct",
            "weight": 0.05,
            "polarity": -1.0,
            "enabled": True,
            "rationale": "IDC CapEx intensity — FCF drag (bear).",
        },
        {
            "series_key": "kalshi_chip_export_law",
            "metric": "raw",
            "weight": 0.05,
            "polarity": -1.0,
            "enabled": True,
            "signal_map": "probability_centered",
            "rationale": "Higher odds of chip-export law = policy drag.",
        },
        {
            "series_key": "kalshi_best_llm_china",
            "metric": "raw",
            "weight": 0.05,
            "polarity": 1.0,
            "enabled": True,
            "signal_map": "probability_centered",
            "rationale": "Odds CN model #1 — narrative / software confidence.",
        },
    ],
    "notes": (
        "Multi-pack: SMIC via chinese_foundries; Cambricon/Hygon stack via "
        "us_china_tech_decoupling. Forums/wiki/transcripts chart-only. "
        "Differs from foundries (wafer) and decoupling (WFE/Xinchuang) — this "
        "is the compute demand stack (optics→servers→IDC→cloud)."
    ),
    "summary": (
        "Blends domestic AI optics, wholesale IDC, Alibaba AI Cloud, AI servers, "
        "packaging, Montage, and reused domestic AI/CPU + SMIC as positives; "
        "IDC CapEx intensity and chip-export-law odds as negatives; OpenRouter "
        "China tokens and Kalshi CN-LLM#1 as soft demand/narrative confirmation. "
        "Rising score = compute stack monetization outrunning CapEx/policy drag."
    ),
}


def _upsert_datasets(catalog: dict, pack: str) -> int:
    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text())
    ids = {d.get("id") for d in ds.get("datasets") or []}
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
                "pack": pack,
                "series_keys": [s["key"]],
                "source": s.get("source"),
            }
        )
        ids.add(did)
    ds.setdefault("datasets", []).extend(new_ds)
    ds_path.write_text(json.dumps(ds, indent=2) + "\n")
    return len(new_ds)


def _add_att(
    att: dict,
    existing: set,
    *,
    series_key: str,
    pack: str,
    scope: str = "theme",
    ticker: str | None = None,
) -> bool:
    key = (SLUG, series_key, ticker, scope)
    if key in existing:
        return False
    att.setdefault("attachments", []).append(
        {
            "scope": scope,
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "series_key": series_key,
            "pack": pack,
        }
    )
    existing.add(key)
    return True


def main() -> None:
    notes = (
        "v1: Optics (Zhongji+Eoptolink) + Montage + AI servers (IEIT+Sugon+FII) "
        "+ JCET + ACMR packaging segments + GDS/VNET IDC rev/CapEx + BABA AI "
        "Cloud/Labs + Tencent CapEx + Baidu + chinadata HS851762 + Census "
        "HS854231 + TE FAI/IP + wiki DeepSeek/Qwen/Ascend + GitHub "
        "MindSpore/Paddle/vLLM + OpenRouter China tokens + Kalshi CN LLM#1 / "
        "chip export + transcripts. Reuses chinese_foundries (SMIC/WFE/EUV) + "
        "us_china_tech_decoupling (Cambricon/Hygon/NVDA China). Forums: "
        "r/LocalLLaMA+semiconductors+hardware Ascend/DeepSeek/Qwen/optics/AIDC."
    )

    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    found = False
    for t in themes["themes"]:
        if t.get("theme_slug") == SLUG:
            found = True
            packs = list(t.get("packs") or [])
            for p in (PACK, FORUMS, FOUNDARIES, DECOUPLE):
                if p not in packs:
                    packs.append(p)
            t["packs"] = packs
            t["notes"] = notes
            t["theme"] = THEME
            t["group"] = GROUP
            t["group_slug"] = GROUP_SLUG
            t["status"] = "active"
            t["stockthemes"] = True
    if not found:
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "status": "active",
                "stockthemes": True,
                "packs": [PACK, FORUMS, FOUNDARIES, DECOUPLE],
                "notes": notes,
            }
        )
        print("themes: added")
    else:
        print("themes: exists (packs refreshed)")
    themes_path.write_text(json.dumps(themes, indent=2) + "\n")

    catalog = json.loads((ROOT / "config" / f"{PACK}_catalog.json").read_text())
    fcatalog = json.loads((ROOT / "config" / f"{FORUMS}_catalog.json").read_text())
    print("datasets pack:", _upsert_datasets(catalog, PACK))
    print("datasets forums:", _upsert_datasets(fcatalog, FORUMS))

    att_path = ROOT / "config" / "series_attachments.json"
    att = json.loads(att_path.read_text())
    existing = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in att.get("attachments") or []
    }
    n_att = 0
    for s in catalog.get("series") or []:
        if _add_att(att, existing, series_key=s["key"], pack=PACK):
            n_att += 1
    for s in fcatalog.get("series") or []:
        if _add_att(att, existing, series_key=s["key"], pack=FORUMS):
            n_att += 1
    for series_key, pack, _note in REUSE:
        if _add_att(att, existing, series_key=series_key, pack=pack):
            n_att += 1
    for ticker, keys in TICKER_ATTS.items():
        for series_key in keys:
            if _add_att(
                att,
                existing,
                series_key=series_key,
                pack=PACK,
                scope="ticker",
                ticker=ticker,
            ):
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
    boards_list = list(boards.get("boards") or [])
    for i, b in enumerate(boards_list):
        if b.get("theme_slug") == SLUG and b.get("scope") == "theme":
            boards_list[i] = board
            replaced = True
            break
    if not replaced:
        boards_list.append(board)
    # Light ticker boards for key names
    for ticker, keys in (
        ("ACMR", ["acmr_advanced_packaging_revenue", "acmr_ecp_packaging_revenue"]),
        ("BABA", ["baba_ai_cloud_revenue", "baba_ai_labs_revenue", "baba_capex"]),
        ("GDS", ["gds_revenue", "gds_capex"]),
        ("VNET", ["vnet_revenue", "vnet_capex"]),
        ("BIDU", ["bidu_revenue", "bidu_capex"]),
    ):
        recipes = [
            {
                "series_key": k,
                "metric": "yoy_pct" if "capex" not in k or True else "yoy_pct",
                "chart_type": "bar",
                "section": "primary",
            }
            for k in keys
        ]
        tb = {
            "scope": "ticker",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "recipes": recipes,
        }
        treplaced = False
        for i, b in enumerate(boards_list):
            if (
                b.get("theme_slug") == SLUG
                and b.get("scope") == "ticker"
                and b.get("ticker") == ticker
            ):
                boards_list[i] = tb
                treplaced = True
                break
        if not treplaced:
            boards_list.append(tb)
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards:", "replaced" if replaced else "added", "+ ticker boards")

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
    for pack_id, weekday, desc in (
        (
            PACK,
            "Thu",
            "Chinese AI Compute — optics/servers/IDC/packaging/cloud + "
            "OpenRouter/Kalshi. Soft-fail wiki/chinadata/GH OK.",
        ),
        (
            FORUMS,
            "Sun",
            "Chinese AI Compute forums — LocalLLaMA+semiconductors+hardware "
            "Ascend/DeepSeek/Qwen/optics/AIDC lexicon.",
        ),
    ):
        if any(p.get("id") == pack_id for p in packs):
            print("schedule: exists", pack_id)
            continue
        packs.append(
            {
                "id": pack_id,
                "job": f"jobs/{pack_id}.py",
                "enabled": True,
                "hosts": ["vps", "any"],
                "cadence": "weekly",
                "due": {"weekdays": [weekday], "max_age_days": 8},
                "freshness": {
                    "r2_key": f"themedata/{pack_id}/metrics_latest.json",
                    "as_of_field": "as_of",
                    "local_relative": f"data/{pack_id}/latest.json",
                },
                "description": desc,
            }
        )
        print("schedule: added", pack_id)
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")


if __name__ == "__main__":
    main()
