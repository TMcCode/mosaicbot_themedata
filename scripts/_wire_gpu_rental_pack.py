#!/usr/bin/env python3
"""Wire gpu_rental pack into datasets / themes / attachments / boards / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = "gpu_rental"
SERIES_KEYS = [
    "ornn_h100_spot",
    "ornn_b200_spot",
    "pm_h100_front_pirp",
    "pm_b200_front_pirp",
]

# Core + strong attach targets from product plan.
THEMES = [
    {
        "theme": "AI '26: Neoclouds",
        "theme_slug": "ai-26-neoclouds",
        "priority": "core",
        "why": {
            "ornn_h100_spot": "Ornn H100 spot is the cash rental rate neoclouds sell against — direct fleet ASP backdrop.",
            "ornn_b200_spot": "Ornn B200 spot tracks Blackwell rental ASPs that drive CRWV/NBIS take-or-pay economics.",
            "pm_h100_front_pirp": "Polymarket front-month H100 PIRP is the market-implied forward rental curve — survives contract month rolls.",
            "pm_b200_front_pirp": "Polymarket front-month B200 PIRP is the forward Blackwell rental read for fleet utilization/pricing.",
        },
    },
    {
        "theme": "AI '25: Model Developers & Platforms",
        "theme_slug": "ai-25-model-developers-platforms",
        "priority": "core",
        "why": {
            "ornn_h100_spot": "H100 rental spot is the marginal training/inference cost backdrop for hyperscaler + model platforms.",
            "ornn_b200_spot": "B200 rental spot tracks next-gen training cost for frontier labs and cloud AI stacks.",
            "pm_h100_front_pirp": "Front-month H100 PIRP is a forward cost-of-compute signal for model-developer margins.",
            "pm_b200_front_pirp": "Front-month B200 PIRP is the market-implied Blackwell training-cost path.",
        },
    },
    {
        "theme": "Data Centers '25: Optical, Copper & Fiber Interconnects",
        "theme_slug": "data-centers-25-optical-copper-fiber-interconnects",
        "priority": "strong",
        "why": {
            "ornn_h100_spot": "Tight/expensive H100 rentals often coincide with GPU deploy cycles that pull optical interconnect demand.",
            "ornn_b200_spot": "B200 rental strength is a Blackwell rack-build pulse for transceiver/fiber attach rates.",
            "pm_h100_front_pirp": "Forward H100 rental odds preview compute-build intensity that feeds optics orders.",
            "pm_b200_front_pirp": "Forward B200 rental odds preview Blackwell densification — optics demand lead.",
        },
    },
    {
        "theme": "AI '25: Advanced Packaging",
        "theme_slug": "ai-25-advanced-packaging",
        "priority": "strong",
        "why": {
            "ornn_h100_spot": "Elevated H100 rentals signal scarce AI silicon — CoWoS/advanced packaging pull-through.",
            "ornn_b200_spot": "B200 rental strength tracks Blackwell packaging demand at TSMC and OSATs.",
            "pm_h100_front_pirp": "Forward H100 PIRP is a demand envelope for packaging capacity utilization.",
            "pm_b200_front_pirp": "Forward B200 PIRP previews Blackwell packaging intensity.",
        },
    },
    {
        "theme": "Memory '26: HBM Testing",
        "theme_slug": "memory-26-hbm-testing",
        "priority": "strong",
        "why": {
            "ornn_h100_spot": "H100 rental levels proxy AI GPU demand that pulls HBM test capacity.",
            "ornn_b200_spot": "B200 rental strength is a Blackwell/HBM attach-rate backdrop for tester utilization.",
            "pm_h100_front_pirp": "Forward H100 PIRP is a soft lead on HBM test demand.",
            "pm_b200_front_pirp": "Forward B200 PIRP previews Blackwell HBM test intensity.",
        },
    },
    {
        "theme": "Memory '26: HBM Inspection, Packaging & Bonding",
        "theme_slug": "memory-26-hbm-inspection-packaging-bonding",
        "priority": "strong",
        "why": {
            "ornn_h100_spot": "H100 rental spot proxies AI GPU builds that drive HBM hybrid-bonding / inspection demand.",
            "ornn_b200_spot": "B200 rental spot tracks Blackwell HBM stack intensity for bonding/inspection tools.",
            "pm_h100_front_pirp": "Forward H100 PIRP is a soft demand lead for HBM packaging tool utilization.",
            "pm_b200_front_pirp": "Forward B200 PIRP previews Blackwell HBM packaging intensity.",
        },
    },
]


def _recipes_for(theme: dict) -> list[dict]:
    why = theme["why"]
    return [
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": "H100 rental: Ornn spot vs Polymarket front PIRP",
            "series_keys": ["ornn_h100_spot", "pm_h100_front_pirp"],
            "section": "primary",
            "why_it_matters": (
                "Ornn spot is the cash H100 rental index; Polymarket front-month PIRP is "
                "the rolling implied forward — together they show level vs expected path "
                f"({theme['priority']} GPU-cost backdrop)."
            ),
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": "B200 rental: Ornn spot vs Polymarket front PIRP",
            "series_keys": ["ornn_b200_spot", "pm_b200_front_pirp"],
            "section": "primary",
            "why_it_matters": (
                "Ornn B200 spot vs Polymarket front-month PIRP — Blackwell rental cash "
                "vs forward for this theme's compute-cost / deploy pulse."
            ),
        },
        {
            "series_key": "ornn_h100_spot",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": why["ornn_h100_spot"],
        },
        {
            "series_key": "ornn_b200_spot",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": why["ornn_b200_spot"],
        },
        {
            "series_key": "pm_h100_front_pirp",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": why["pm_h100_front_pirp"],
        },
        {
            "series_key": "pm_b200_front_pirp",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": why["pm_b200_front_pirp"],
        },
    ]


def main() -> None:
    catalog = json.loads(
        (ROOT / "config" / "gpu_rental_catalog.json").read_text(encoding="utf-8")
    )

    # --- themes: add pack to packs[] ---
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text(encoding="utf-8"))
    slug_to_theme = {t.get("theme_slug"): t for t in themes.get("themes") or []}
    n_theme = 0
    for tspec in THEMES:
        row = slug_to_theme.get(tspec["theme_slug"])
        if not row:
            print("WARN missing theme", tspec["theme_slug"])
            continue
        packs = list(row.get("packs") or [])
        if PACK not in packs:
            packs.append(PACK)
            row["packs"] = packs
            n_theme += 1
            notes = str(row.get("notes") or "")
            tag = " Reuses gpu_rental Ornn spot + Polymarket front PIRP."
            if "gpu_rental" not in notes:
                row["notes"] = (notes + tag).strip()
    themes_path.write_text(json.dumps(themes, indent=2) + "\n", encoding="utf-8")
    print("themes packs updated", n_theme)

    # --- datasets ---
    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text(encoding="utf-8"))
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
                "status": "active",
                "license": "public",
                "provider": s.get("source"),
                "access": s.get("access") or "api",
                "cadence": s.get("cadence") or "weekly",
                "as_of_semantics": s.get("as_of_semantics") or "vendor_as_of",
                "pack": PACK,
                "series_keys": [s["key"]],
                "source": s.get("source"),
                "data_type": "gpu_rental_price",
                "sector": "ai_infra",
            }
        )
        ids.add(did)
    ds.setdefault("datasets", []).extend(new_ds)
    ds_path.write_text(json.dumps(ds, indent=2) + "\n", encoding="utf-8")
    print("datasets added", len(new_ds))

    # --- attachments ---
    att_path = ROOT / "config" / "series_attachments.json"
    att = json.loads(att_path.read_text(encoding="utf-8"))
    existing = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in att.get("attachments") or []
    }
    n_att = 0
    for tspec in THEMES:
        for key in SERIES_KEYS:
            tup = (tspec["theme_slug"], key, None, "theme")
            if tup in existing:
                continue
            att.setdefault("attachments", []).append(
                {
                    "scope": "theme",
                    "theme": tspec["theme"],
                    "theme_slug": tspec["theme_slug"],
                    "ticker": None,
                    "series_key": key,
                    "pack": PACK,
                    "note": f"Reuse {PACK} — GPU rental {'spot' if key.startswith('ornn_') else 'front PIRP'}",
                }
            )
            existing.add(tup)
            n_att += 1
    att_path.write_text(json.dumps(att, indent=2) + "\n", encoding="utf-8")
    print("attachments added", n_att)

    # --- boards: prepend GPU recipes on each theme board ---
    boards_path = ROOT / "config" / "default_boards.json"
    boards = json.loads(boards_path.read_text(encoding="utf-8"))
    n_board = 0
    for board in boards.get("boards") or []:
        if board.get("scope") != "theme" or board.get("ticker"):
            continue
        slug = board.get("theme_slug")
        tspec = next((t for t in THEMES if t["theme_slug"] == slug), None)
        if not tspec:
            continue
        recipes = list(board.get("recipes") or [])
        # Skip if already wired.
        if any(
            (r.get("series_key") in SERIES_KEYS)
            or (
                isinstance(r.get("series_keys"), list)
                and any(k in SERIES_KEYS for k in r["series_keys"])
            )
            for r in recipes
        ):
            continue
        # Insert after first recipe (keep hero chart first) when board non-empty.
        insert_at = 1 if recipes else 0
        for i, rec in enumerate(_recipes_for(tspec)):
            recipes.insert(insert_at + i, rec)
        board["recipes"] = recipes
        n_board += 1
    boards_path.write_text(json.dumps(boards, indent=2) + "\n", encoding="utf-8")
    print("boards updated", n_board)

    # --- schedule ---
    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text(encoding="utf-8"))
    packs = sched.get("packs") or []
    if not any(p.get("id") == PACK for p in packs):
        # Place near neoclouds if present.
        entry = {
            "id": PACK,
            "job": "jobs/gpu_rental.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Mon"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": (
                "Weekly Ornn H100/B200 spot + Polymarket front-month PIRP "
                "(shared GPU rental pack)."
            ),
        }
        idx = next(
            (i for i, p in enumerate(packs) if p.get("id") == "neoclouds"),
            len(packs),
        )
        packs.insert(idx, entry)
        sched["packs"] = packs
        sched_path.write_text(json.dumps(sched, indent=2) + "\n", encoding="utf-8")
        print("schedule: added", PACK)
    else:
        print("schedule: exists")


if __name__ == "__main__":
    main()
