#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Gig Economy '24: Freelance & Task Marketplaces"
SLUG = "gig-economy-24-freelance-task-marketplaces"
GROUP = "Gig Economy"
GROUP_SLUG = "gig-economy"
PACK = "freelance_task_marketplaces"
FORUMS = "freelance_task_marketplaces_forums"


def main() -> None:
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    if not any(t.get("theme_slug") == SLUG for t in themes["themes"]):
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "status": "active",
                "stockthemes": True,
                "packs": [PACK, FORUMS],
                "notes": (
                    "v1: UPWK/FVRR digital freelance + UPWK Marketplace; "
                    "AU ART/HPG/FLN half-year; ANGI; RGP/RHI flexible talent; "
                    "FRED temp-help/self-employed/UNRATE/JOLTS; wiki; forums "
                    "(Upwork/fiverr/freelance/TaskRabbit). Differs from "
                    "ride-hailing/delivery and digital-hustle selling."
                ),
            }
        )
        themes_path.write_text(json.dumps(themes, indent=2) + "\n")
        print("themes: added")
    else:
        print("themes: exists")

    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text())
    ids = {d.get("id") for d in ds.get("datasets") or []}
    catalog = json.loads((ROOT / "config" / f"{PACK}_catalog.json").read_text())
    fcatalog = json.loads((ROOT / "config" / f"{FORUMS}_catalog.json").read_text())
    new_ds = []
    for cat, pack in ((catalog, PACK), (fcatalog, FORUMS)):
        for s in cat.get("series") or []:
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
                    "as_of_semantics": s.get("as_of_semantics") or "period_end",
                    "pack": pack,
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
    existing_pairs = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in att.get("attachments") or []
    }
    forum_keys = {s["key"] for s in fcatalog["series"]}
    pack_keys = {s["key"] for s in catalog["series"]}

    def add_att(
        *,
        series_key: str | None,
        scope: str = "theme",
        ticker=None,
        pack: str | None = None,
        note: str | None = None,
    ) -> bool:
        key = (SLUG, series_key, ticker, scope)
        if key in existing_pairs:
            return False
        row = {
            "scope": scope,
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "series_key": series_key,
            "pack": pack
            or (FORUMS if series_key in forum_keys else PACK),
        }
        if note:
            row["note"] = note
        att.setdefault("attachments", []).append(row)
        existing_pairs.add(key)
        return True

    n_att = 0
    for k in pack_keys:
        if add_att(series_key=k):
            n_att += 1
    for k in forum_keys:
        if add_att(series_key=k):
            n_att += 1

    ticker_map = {
        "UPWK": ["upwk_revenue", "upwk_marketplace"],
        "FVRR": ["fvrr_revenue"],
        "ANGI": ["angi_revenue"],
        "ART.AU": ["airtasker_revenue"],
        "HPG.AU": ["hipages_revenue"],
        "FLN.AU": ["freelancer_au_revenue"],
        "NRDY": ["nrdy_revenue"],
        "RGP": ["rgp_on_demand_talent", "rgp_revenue"],
        "RHI": ["rhi_contract_talent", "rhi_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            if add_att(series_key=k, scope="ticker", ticker=ticker):
                n_att += 1

    att_path.write_text(json.dumps(att, indent=2) + "\n")
    print("attachments added", n_att)

    boards_path = ROOT / "config" / "default_boards.json"
    boards = json.loads(boards_path.read_text())
    boards_list = [
        b for b in (boards.get("boards") or []) if b.get("theme_slug") != SLUG
    ]
    boards_list.append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": None,
            "recipes": [
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Digital freelance platform revenue",
                    "series_keys": ["upwk_revenue", "fvrr_revenue"],
                    "sum_series_key": "freelance_platform_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Upwork + Fiverr are the cleanest listed digital freelance "
                        "marketplaces — take-rate platforms, not staffing agencies."
                    ),
                },
                {
                    "series_key": "upwk_marketplace",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Upwork Marketplace segment strips Enterprise noise — core "
                        "matching / take-rate health."
                    ),
                },
                {
                    "series_key": "temp_help_employment",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "US temporary-help employment is the official flexible-labor "
                        "demand print closest to gig staffing."
                    ),
                },
                {
                    "series_key": "self_employed",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Unincorporated self-employment tracks independent-worker "
                        "supply available to marketplaces."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Flexible / contract talent revenue",
                    "series_keys": [
                        "rgp_on_demand_talent",
                        "rhi_contract_talent",
                    ],
                    "sum_series_key": "flexible_talent_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "RGP On-Demand + Robert Half Contract Talent — enterprise "
                        "flexible staffing envelope around the platforms."
                    ),
                },
                {
                    "series_key": "angi_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Angi connects homeowners with local contractors — US "
                        "home-services task matching outside pure digital gigs."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "AU task & freelance marketplace revenue",
                    "series_keys": [
                        "airtasker_revenue",
                        "hipages_revenue",
                        "freelancer_au_revenue",
                    ],
                    "sum_series_key": "au_task_marketplace_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Airtasker / Hipages / Freelancer — half-year aligned AU "
                        "listings spanning local tasks and global crowdsourcing."
                    ),
                },
                {
                    "series_key": "wiki_freelance_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Wikipedia interest across Upwork / Fiverr / TaskRabbit / "
                        "Freelancer / Angi / Airtasker — cultural attention."
                    ),
                },
                {
                    "series_key": "unrate",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Unemployment rate — labor slack backdrop for discretionary "
                        "freelance / renovation demand."
                    ),
                },
                {
                    "series_key": "ftm_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Earnings-call hits on freelance / marketplace / gig / AI "
                        "track narrative intensity."
                    ),
                },
                {
                    "series_key": "ftm_ai_freelance_mentions",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "display_name": "Forum AI freelance talk",
                    "why_it_matters": (
                        "AI-replacing-freelancers chatter is the key disruption "
                        "narrative for this theme — keep separate from brand volume."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum named marketplace brands",
                    "series_keys": [
                        "ftm_upwork_mentions",
                        "ftm_fiverr_mentions",
                        "ftm_taskrabbit_mentions",
                        "ftm_angi_mentions",
                        "ftm_airtasker_mentions",
                        "ftm_freelancer_mentions",
                    ],
                    "sum_series_key": "ftm_named_brand_mentions",
                    "section": "primary",
                    "why_it_matters": (
                        "Named Upwork / Fiverr / TaskRabbit / Angi chatter "
                        "separates platform attention."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum community volume",
                    "series_keys": [
                        "ftm_upwork_posts",
                        "ftm_fiverr_posts",
                        "ftm_freelance_posts",
                        "ftm_taskrabbit_posts",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Community volume across Upwork / Fiverr / freelance / "
                        "TaskRabbit is the practitioner traffic backdrop."
                    ),
                },
                {
                    "series_key": "ftm_brand_sentiment",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "display_name": "Forum marketplace-brand sentiment",
                    "why_it_matters": (
                        "Lexicon sentiment on brand-hit posts — tone beside volume."
                    ),
                },
            ],
        }
    )
    for ticker, keys in ticker_map.items():
        boards_list.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "recipes": [
                    {"series_key": k, "metric": "raw", "chart_type": "bar"} for k in keys
                ],
            }
        )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards: rewritten for theme")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    scores_list = [
        t for t in (scores.get("themes") or []) if t.get("theme_slug") != SLUG
    ]
    scores_list.append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "score_id": "freelance_task_marketplaces_backdrop",
            "label": "Freelance & task marketplaces backdrop",
            "pack": PACK,
            "status": "active",
            "signal": {
                "yoy_clip_pct": 15.0,
                "exclude_incomplete_month": True,
                "history_smooth_months": 3,
                "note": (
                    "UPWK Marketplace + FVRR + temp-help + self-employed + Angi; "
                    "soft AU stack / flexible talent."
                ),
            },
            "components": [
                {
                    "series_key": "upwk_marketplace",
                    "metric": "yoy_pct",
                    "weight": 0.22,
                    "polarity": 1.0,
                    "rationale": "Core Upwork matching take-rate rising → platform health.",
                },
                {
                    "series_key": "fvrr_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.18,
                    "polarity": 1.0,
                    "rationale": "Fiverr revenue rising → digital gig demand.",
                },
                {
                    "series_key": "temp_help_employment",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.18,
                    "polarity": 1.0,
                    "rationale": "Temp-help employment rising → flexible labor demand.",
                },
                {
                    "series_key": "self_employed",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.12,
                    "polarity": 1.0,
                    "rationale": "Self-employed rising → independent worker supply/activity.",
                },
                {
                    "series_key": "angi_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.12,
                    "polarity": 1.0,
                    "rationale": "Angi rising → local home-services task demand.",
                },
                {
                    "series_key": "flexible_talent_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.10,
                    "polarity": 1.0,
                    "rationale": "RGP+RHI contract talent rising → enterprise flex demand.",
                },
                {
                    "series_key": "au_task_marketplace_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.08,
                    "polarity": 1.0,
                    "rationale": "AU marketplace stack rising → intl task/freelance activity.",
                },
            ],
        }
    )
    scores["themes"] = scores_list
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("scores: rewritten for theme")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = sched.setdefault("packs", [])
    existing = {p.get("id") for p in packs}
    for pack, job, desc, weekday in (
        (
            PACK,
            f"jobs/{PACK}.py",
            "Weekly freelance & task marketplaces — FMP UPWK/FVRR/ANGI/AU + FRED labor + wiki.",
            "Fri",
        ),
        (
            FORUMS,
            f"jobs/{FORUMS}.py",
            "Weekly freelance/task forums — Arctic Shift Upwork/fiverr/freelance/TaskRabbit.",
            "Fri",
        ),
    ):
        if pack in existing:
            continue
        packs.append(
            {
                "id": pack,
                "job": job,
                "enabled": True,
                "hosts": ["vps", "any"],
                "cadence": "weekly",
                "due": {"weekdays": [weekday], "max_age_days": 8},
                "freshness": {
                    "r2_key": f"themedata/{pack}/metrics_latest.json",
                    "as_of_field": "as_of",
                    "local_relative": f"data/{pack}/latest.json",
                },
                "description": desc,
            }
        )
        print("schedule: added", pack)
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("done")


if __name__ == "__main__":
    main()
