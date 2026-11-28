#!/usr/bin/env python3
"""Wire professional_services_consulting_forums onto the consulting theme."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Business Services '24: Professional Services Consulting"
SLUG = "business-services-24-professional-services-consulting"
PACK = "professional_services_consulting"
FORUMS = "professional_services_consulting_forums"

FORUM_RECIPES = [
    {
        "series_key": "psc_utilization_bench_mentions",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "Utilization and bench talk is the thesis early-warning signal "
            "practitioners actually post about."
        ),
    },
    {
        "series_key": "psc_layoff_pip_mentions",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "Layoff / PIP / RIF chatter is the denser stress signal next to "
            "utilization — when the pyramid is cutting, it shows up here first."
        ),
    },
    {
        "series_key": "psc_outcome_ai_mentions",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "Managed services, fixed-fee, and genAI delivery chatter — the "
            "second-order bull/bear the thesis tracks."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Restructuring peer mentions",
        "series_keys": [
            "psc_fti_mentions",
            "psc_alvarez_marsal_mentions",
            "psc_ankura_mentions",
        ],
        "sum_series_key": "psc_restructuring_peer_mentions",
        "section": "forum",
        "why_it_matters": (
            "FTI plus restructuring peers Alvarez & Marsal and Ankura — "
            "distress share of voice. Still sparse; not IT-pyramid brands."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Consulting forum volume",
        "series_keys": [
            "psc_consulting_posts",
            "psc_management_consulting_posts",
        ],
        "sum_series_key": "psc_community_volume",
        "section": "forum",
        "why_it_matters": (
            "Community volume on r/consulting and r/ManagementConsulting. "
            "Category talk is not stacked into this."
        ),
    },
    {
        "chart_type": "multi_line",
        "metric": "raw",
        "display_name": "Forum sentiment (utilization vs layoff)",
        "series_keys": [
            "psc_utilization_sentiment",
            "psc_layoff_sentiment",
        ],
        "section": "forum",
        "why_it_matters": (
            "Utilization/bench polarity versus layoff/PIP polarity — denser "
            "than brand-level sentiment."
        ),
    },
    {
        "series_key": "psc_healthcare_advisory_mentions",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "r/HealthIT RCM / Huron / hospital-advisory talk — kept off the "
            "consulting volume stack."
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
        if "forums" not in notes.lower():
            t["notes"] = (
                notes.rstrip(".")
                + ". Forums: r/consulting + r/ManagementConsulting specialist "
                "firms / utilization / AI-delivery; r/HealthIT healthcare "
                "advisory separate."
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
                    "Weekly Arctic Shift consulting forums — specialist firms, "
                    "utilization/bench, outcome/AI, HealthIT advisory. Soft-fail OK."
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
