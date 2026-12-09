#!/usr/bin/env python3
"""Wire MegaTech '25: Nvidia GPU Complex pack & forums into repo configs and R2."""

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

THEME = "MegaTech '25: Nvidia GPU Complex"
SLUG = "megatech-25-nvidia-gpu-complex"
PACK = "nvidia_gpu_complex"
FORUMS_PACK = "nvidia_gpu_complex_forums"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p: Path, obj):
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def wire_themes():
    p = ROOT / "config" / "themes.json"
    d = _load(p)
    items = d["themes"] if isinstance(d, dict) and "themes" in d else d
    packs_list = [
        PACK,
        FORUMS_PACK,
        "optical_fiber",
        "gpu_rental",
        "memory_cxl",
        "advanced_packaging",
        "ic_substrates",
        "chinese_ai_compute",
    ]
    entry = {
        "theme": THEME,
        "theme_slug": SLUG,
        "group": "MegaTech",
        "group_slug": "megatech",
        "status": "active",
        "stockthemes": True,
        "packs": packs_list,
        "notes": "v1: NVDA DC + rack-scale AI factory stack (SMCI/VRT/DELL/MRVL/FN) + Taiwan AI-server ODM stack (Hon Hai/Quanta/Wistron/Delta) + SK hynix/Advantest/ALAB + NVDA vs SMCI gross margin squeeze + US info-processing capex + SEC 8-K 1.01 + wiki + transcripts. Reuses hyperscaler_capex, Ornn B200/H100 spot, TW/KR semi exports, TSMC/Ibiden/Unimicron/Innolight.",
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


def wire_datasets():
    p = ROOT / "config" / "datasets.json"
    d = _load(p)
    rows = d["datasets"] if isinstance(d, dict) and "datasets" in d else d
    by_id = {r["id"]: i for i, r in enumerate(rows) if isinstance(r, dict) and "id" in r}

    for cat_path, pack_name in [
        (ROOT / "config" / f"{PACK}_catalog.json", PACK),
        (ROOT / "config" / f"{FORUMS_PACK}_catalog.json", FORUMS_PACK),
    ]:
        cat = _load(cat_path)
        for s in cat.get("series") or []:
            did = s["dataset_id"]
            rec = {
                "id": did,
                "name": s.get("display_name") or s.get("label"),
                "source": s.get("source"),
                "license": "free",
                "status": "active",
                "access": s.get("access", "api"),
                "cadence": s.get("cadence", "monthly"),
                "as_of_semantics": s.get("as_of_semantics", "period_end"),
                "pack": pack_name,
                "series_keys": [s["series_key"]],
            }
            if did in by_id:
                rows[by_id[did]].update(rec)
            else:
                by_id[did] = len(rows)
                rows.append(rec)
    _save(p, d)
    return d


def wire_attachments():
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    rows = d["attachments"] if isinstance(d, dict) and "attachments" in d else d

    # Remove prior attachments for this theme so wiring is idempotent
    rows[:] = [r for r in rows if r.get("theme_slug") != SLUG]

    theme_keys = [
        # Pack native
        "nvidia_rack_ecosystem_revenue",
        "nvda_data_center",
        "smci_server_storage",
        "vrt_product",
        "dell_isg",
        "mrvl_data_center",
        "fn_optical_comms",
        "taiwan_ai_odm_revenue",
        "hon_hai_revenue",
        "quanta_revenue",
        "wistron_revenue",
        "delta_elec_revenue",
        "sk_hynix_revenue",
        "advantest_revenue",
        "alab_revenue",
        "nvda_gross_margin_pct",
        "smci_gross_margin_pct",
        "us_info_processing_investment",
        "edgar_nvda_complex_8k_101",
        "wiki_nvidia_gpu_basket",
        "nvda_complex_transcript_keywords",
        "twse_ai_odm_monthly_rev",
        "twse_hon_hai_monthly_rev",
        "twse_quanta_monthly_rev",
        "twse_wistron_monthly_rev",
        "twse_delta_monthly_rev",
        "github_nvidia_cuda_stars",
        # Reused sibling series
        "hyperscaler_capex",
        "ornn_b200_spot",
        "pm_b200_front_pirp",
        "ornn_h100_spot",
        "taiwan_semiconductor_exports",
        "korea_semiconductor_exports",
        "tsm_revenue",
        # Forums
        "nvda_complex_named_total",
        "nvda_blackwell_rubin_mentions",
        "nvda_odm_server_mentions",
        "nvda_supply_chain_mentions",
        "nvda_rack_infra_category_mentions",
        "nvda_sub_hardware_volume",
        "nvda_sub_datacenter_volume",
        "nvda_sub_nvidia_volume",
        "nvda_complex_sentiment",
        "nvda_rack_infra_sentiment",
    ]
    for sk in theme_keys:
        rows.append(
            {
                "scope": "theme",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": None,
                "series_key": sk,
            }
        )

    ticker_map = [
        ("NVDA", "nvda_data_center"),
        ("NVDA", "nvda_gross_margin_pct"),
        ("SMCI", "smci_server_storage"),
        ("SMCI", "smci_gross_margin_pct"),
        ("VRT", "vrt_product"),
        ("DELL", "dell_isg"),
        ("MRVL", "mrvl_data_center"),
        ("FN", "fn_optical_comms"),
        ("ALAB", "alab_revenue"),
        ("2317.TW", "hon_hai_revenue"),
        ("2382.TW", "quanta_revenue"),
        ("3231.TW", "wistron_revenue"),
        ("2308.TW", "delta_elec_revenue"),
        ("000660.KO", "sk_hynix_revenue"),
        ("6857.T", "advantest_revenue"),
        ("TSM", "tsm_revenue"),
    ]
    for tk, sk in ticker_map:
        rows.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": tk,
                "series_key": sk,
            }
        )

    _save(p, d)
    return d


def wire_boards():
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    boards = d.get("theme_boards") if isinstance(d, dict) and "theme_boards" in d else d.get("themes", {})
    if isinstance(boards, dict):
        boards[SLUG] = {
            "theme": THEME,
            "theme_slug": SLUG,
            "recipes": [
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "nvda_data_center",
                        "smci_server_storage",
                        "vrt_product",
                        "mrvl_data_center",
                    ],
                    "sum_series_key": "nvidia_rack_ecosystem_revenue",
                    "display_name": "NVIDIA Rack-Scale AI Factory Ecosystem Revenue",
                    "section": "primary",
                    "why_it_matters": "Tracks combined quarterly BOM capture across silicon, AI servers, 800V power/cooling, and optical interconnects.",
                },
                {
                    "series_key": "nvda_data_center",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Anchor platform growth rate driving Blackwell/Rubin rack-scale pull-through.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "hon_hai_revenue",
                        "quanta_revenue",
                        "wistron_revenue",
                        "delta_elec_revenue",
                    ],
                    "sum_series_key": "taiwan_ai_odm_revenue",
                    "display_name": "Taiwan AI-Server ODM & Power Stack Revenue (USD)",
                    "section": "primary",
                    "why_it_matters": "Captures physical rack assembly and 800V DC power/thermal shipment velocity.",
                },
                {
                    "series_key": "hyperscaler_capex",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Hyperscale cloud capex underwriting multi-year AI factory buildouts.",
                },
                {
                    "series_key": "taiwan_semiconductor_exports",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Monthly foundry & CoWoS export momentum out of Taiwan.",
                },
                {
                    "series_key": "us_info_processing_investment",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "BEA private fixed investment in US information processing equipment.",
                },
                {
                    "series_key": "smci_gross_margin_pct",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Tests the bear-case margin squeeze on AI server builders from HBM/component inflation.",
                },
                {
                    "series_key": "nvda_gross_margin_pct",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Measures NVIDIA's pricing power vs. downstream ODM margin compression.",
                },
                {
                    "series_key": "ornn_b200_spot",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Real-time B200 GPU rental pricing as an end-demand utilization signal.",
                },
                {
                    "series_key": "pm_b200_front_pirp",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Polymarket front-month implied B200 GPU rental rate — forward market pricing for Blackwell compute.",
                },
                {
                    "series_key": "sk_hynix_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Cleanest HBM3E/HBM4 memory leader tied to NVIDIA's roadmap.",
                },
                {
                    "series_key": "alab_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "NVLink Fusion & PCIe/CXL connectivity pure-play scaling with rack density.",
                },
                {
                    "series_key": "advantest_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "AI semiconductor test equipment demand for Blackwell/Rubin complexity.",
                },
                {
                    "series_key": "nvda_complex_transcript_keywords",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Management call mentions of Blackwell, Rubin, NVL72, 800V, liquid cooling, 1.6T, and HBM4.",
                },
                {
                    "series_key": "edgar_nvda_complex_8k_101",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Monthly SEC 8-K Item 1.01 material supply & customer agreement cadence.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "twse_hon_hai_monthly_rev",
                        "twse_quanta_monthly_rev",
                        "twse_wistron_monthly_rev",
                        "twse_delta_monthly_rev",
                    ],
                    "sum_series_key": "twse_ai_odm_monthly_rev",
                    "display_name": "Taiwan AI-Server ODMs Monthly Revenue (TWSE/MOPS, TWD B)",
                    "section": "primary",
                    "why_it_matters": "High-frequency monthly TWSE/MOPS sales pulse for Hon Hai, Quanta, Wistron, and Delta ahead of quarterly earnings.",
                },
                {
                    "series_key": "github_nvidia_cuda_stars",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Developer adoption tracker across NVIDIA's flagship CUDA/AI GitHub repos (cutlass, TensorRT-LLM, Megatron-LM, nccl, cuda-samples).",
                },
                {
                    "series_key": "wiki_nvidia_gpu_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Wikipedia attention across Nvidia, Blackwell, CUDA, HBM, and liquid cooling.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "nvda_blackwell_rubin_mentions",
                        "nvda_odm_server_mentions",
                        "nvda_supply_chain_mentions",
                    ],
                    "sum_series_key": "nvda_complex_named_total",
                    "display_name": "Reddit Named Mentions: NVIDIA GPU Complex",
                    "section": "primary",
                },
                {
                    "series_key": "nvda_rack_infra_category_mentions",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "nvda_sub_hardware_volume",
                        "nvda_sub_datacenter_volume",
                        "nvda_sub_nvidia_volume",
                    ],
                    "display_name": "Reddit Community Volume (hardware / datacenter / nvidia)",
                    "section": "primary",
                },
                {
                    "chart_type": "multi_line",
                    "metric": "level",
                    "series_keys": [
                        "nvda_complex_sentiment",
                        "nvda_rack_infra_sentiment",
                    ],
                    "display_name": "Reddit Sentiment: Complex vs. Rack-Scale Infra",
                    "section": "primary",
                },
            ],
        }
    _save(p, d)
    return d


def wire_scores():
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d["themes"] if isinstance(d, dict) and "themes" in d else d
    recipe = {
        "score_id": "nvidia_gpu_complex_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "components": [
            {
                "series_key": "nvda_data_center",
                "metric": "yoy_pct",
                "weight": 0.25,
                "polarity": 1,
                "yoy_clip_pct": 40,
            },
            {
                "series_key": "nvidia_rack_ecosystem_revenue",
                "metric": "yoy_pct",
                "weight": 0.20,
                "polarity": 1,
                "yoy_clip_pct": 30,
            },
            {
                "series_key": "hyperscaler_capex",
                "source_pack": "optical_fiber",
                "metric": "yoy_pct",
                "weight": 0.15,
                "polarity": 1,
                "yoy_clip_pct": 30,
            },
            {
                "series_key": "taiwan_semiconductor_exports",
                "source_pack": "memory_cxl",
                "metric": "yoy_pct",
                "weight": 0.15,
                "polarity": 1,
                "yoy_clip_pct": 25,
            },
            {
                "series_key": "us_info_processing_investment",
                "metric": "yoy_pct",
                "weight": 0.15,
                "polarity": 1,
                "yoy_clip_pct": 20,
            },
            {
                "series_key": "smci_gross_margin_pct",
                "metric": "yoy_pct",
                "weight": 0.10,
                "polarity": 1,
                "yoy_clip_pct": 20,
            },
        ],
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
    by_name = {r["id"]: i for i, r in enumerate(packs) if isinstance(r, dict) and "id" in r}
    for rec in [
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "cadence": "monthly",
            "day_of_month": 11,
            "hosts": ["mac_mini", "contabo"],
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "cadence": "weekly",
            "weekday": "sun",
            "hosts": ["mac_mini", "contabo"],
        },
    ]:
        if rec["id"] in by_name:
            packs[by_name[rec["id"]]].update(rec)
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
