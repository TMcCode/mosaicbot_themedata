#!/usr/bin/env python3
"""Wire us_china_tech_decoupling_forums onto the decoupling theme."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Trump Policy Long '26: US-China Technology Decoupling"
SLUG = "trump-policy-long-26-us-china-technology-decoupling"
PACK = "us_china_tech_decoupling"
FORUMS = "us_china_tech_decoupling_forums"

FORUM_RECIPES = [
    {
        "series_key": "ucd_cuda_port_mentions",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "CUDA-to-MUSA/NeuWare / domestic-GPU talk is the software-stack "
            "substitution signal practitioners actually post about."
        ),
    },
    {
        "series_key": "ucd_xinchuang_mentions",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "Xinchuang / Document 79 / SOE software-swap chatter — the policy "
            "pull for Kingdee/WPS and domestic OS."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Domestic AI/CPU/WFE/SW mentions",
        "series_keys": [
            "ucd_cambricon_mentions",
            "ucd_moore_threads_mentions",
            "ucd_loongson_mentions",
            "ucd_hygon_mentions",
            "ucd_naura_mentions",
            "ucd_amec_mentions",
            "ucd_wps_mentions",
            "ucd_kingdee_mentions",
        ],
        "sum_series_key": "ucd_named_product_mentions",
        "section": "forum",
        "why_it_matters": (
            "Share of voice across domestic accelerators, CPUs, wafer tools, "
            "and enterprise software replacing foreign platforms."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Decoupling forum volume",
        "series_keys": [
            "ucd_localllama_posts",
            "ucd_hardware_posts",
        ],
        "sum_series_key": "ucd_community_volume",
        "section": "forum",
        "why_it_matters": (
            "Community volume on r/LocalLLaMA and r/hardware around domestic "
            "AI chips, CPUs, tools, and software substitution."
        ),
    },
    {
        "chart_type": "multi_line",
        "metric": "raw",
        "display_name": "Forum sentiment (products vs CUDA-port)",
        "series_keys": [
            "ucd_named_sentiment",
            "ucd_cuda_port_sentiment",
            "ucd_xinchuang_sentiment",
        ],
        "section": "forum",
        "why_it_matters": (
            "Named domestic-product polarity versus CUDA-port and Xinchuang "
            "category tone — denser than one line per brand."
        ),
    },
]


def main() -> None:
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    for t in themes["themes"]:
        if t.get("theme_slug") != SLUG:
            continue
        packs = list(t.get("packs") or [])
        if FORUMS not in packs:
            packs.append(FORUMS)
        t["packs"] = packs
        notes = t.get("notes") or ""
        if "forums" not in notes.lower() or "LocalLLaMA" not in notes:
            base = notes.rstrip(".")
            # Drop stale "Forums later."
            if base.endswith("Forums later"):
                base = base[: -len("Forums later")].rstrip(". ")
            t["notes"] = (
                base
                + ". Forums: r/LocalLLaMA + r/hardware domestic AI/CPU/WFE/SW "
                "+ CUDA-port/Xinchuang; semiconductors mentions only "
                "(volume stack stays on foundries)."
            )
    themes_path.write_text(json.dumps(themes, indent=2) + "\n")
    print("themes: forums pack attached")

    fcatalog = json.loads((ROOT / "config" / f"{FORUMS}_catalog.json").read_text())
    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text())
    ids = {d.get("id") for d in ds.get("datasets") or []}
    new_ds = []
    for s in fcatalog.get("series") or []:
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
                "access": s.get("access") or "scrape",
                "cadence": s.get("cadence") or "weekly",
                "as_of_semantics": s.get("as_of_semantics") or "scrape_as_of",
                "pack": FORUMS,
                "series_keys": [s["key"]],
                "source": s.get("source"),
            }
        )
        ids.add(did)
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
    for s in fcatalog.get("series") or []:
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
                "pack": FORUMS,
            }
        )
        existing.add(key)
        n_att += 1
    att_path.write_text(json.dumps(att, indent=2) + "\n")
    print("attachments added", n_att)

    boards_path = ROOT / "config" / "default_boards.json"
    boards = json.loads(boards_path.read_text())
    for b in boards.get("boards") or []:
        if b.get("theme_slug") != SLUG or b.get("scope") != "theme":
            continue
        recipes = [
            r for r in (b.get("recipes") or []) if r.get("section") != "forum"
        ]
        recipes.extend(FORUM_RECIPES)
        b["recipes"] = recipes
        print("boards: forum recipes replaced")
        break
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = sched.get("packs") or []
    if not any(p.get("id") == FORUMS for p in packs):
        packs.append(
            {
                "id": FORUMS,
                "job": f"jobs/{FORUMS}.py",
                "enabled": True,
                "hosts": ["vps", "any"],
                "cadence": "weekly",
                "due": {"weekdays": ["Sun"], "max_age_days": 8},
                "freshness": {
                    "r2_key": f"themedata/{FORUMS}/metrics_latest.json",
                    "as_of_field": "as_of",
                    "local_relative": f"data/{FORUMS}/latest.json",
                },
                "description": (
                    "Weekly Arctic Shift decoupling forums — Cambricon/Moore/"
                    "Loongson/WPS + CUDA-port/Xinchuang on LocalLLaMA+hardware. "
                    "Soft-fail OK."
                ),
            }
        )
        sched["packs"] = packs
        sched_path.write_text(json.dumps(sched, indent=2) + "\n")
        print("schedule: added", FORUMS)
    else:
        print("schedule: exists")


if __name__ == "__main__":
    main()
