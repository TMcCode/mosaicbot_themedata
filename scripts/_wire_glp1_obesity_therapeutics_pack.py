#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "GLP-1 Long '24: GLP-1 Producers & Obesity Therapeutics"
SLUG = "glp-1-long-24-glp-1-producers-obesity-therapeutics"
GROUP = "GLP-1 Long"
GROUP_SLUG = "glp-1-long"
PACK = "glp1_obesity_therapeutics"
FORUMS = "glp1_obesity_therapeutics_forums"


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
                    "v1: LLY Cardiometabolic + LLY/NVO spine; Innovent; "
                    "ClinicalTrials obesity+incretin; FAERS GLP AEs; wiki "
                    "Ozempic/Wegovy/Mounjaro/Zepbound; forums. Differs from "
                    "Access/Distribution, Peptide CDMO, plant-proteins food."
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
        "LLY": ["lly_cardiometabolic", "lly_revenue"],
        "NVO": ["nvo_revenue"],
        "1801.HK": ["innovent_revenue"],
        "AMGN": ["amgn_revenue"],
        "AZN": ["azn_revenue"],
        "PFE": ["pfe_revenue"],
        "VKTX": ["vktx_revenue"],
        "GPCR": ["gpcr_revenue"],
        "ALT": ["alt_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            if add_att(series_key=k, scope="ticker", ticker=ticker):
                n_att += 1
    for ticker, note in (
        ("ZEAL.CO", "Theme membership — Zealand / petrelintide (FMP DKK FX soft)"),
        ("ROG.SW", "Theme membership — Roche CT-388 / Zealand collab"),
        ("KLRA", "Theme membership — Kailera obesity pipeline"),
        ("3933.HK", "Theme membership — United Labs / UBT251"),
        ("600276.SHG", "Theme membership — Hengrui oral dual agonist"),
        ("688166.SHG", "Theme membership — BrightGene BGM0504"),
    ):
        if add_att(series_key=None, scope="membership", ticker=ticker, note=note):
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
                    "series_key": "lly_cardiometabolic",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Lilly Cardiometabolic Health is the cleanest listed print "
                        "tilted to Mounjaro/Zepbound/Trulicity (FMP brand splits sparse)."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Incretin duopoly revenue",
                    "series_keys": ["lly_revenue", "nvo_revenue"],
                    "sum_series_key": "incretin_duopoly_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Lilly + Novo totals — commercial scale of the two GLP-1 / "
                        "obesity incumbents (conglomerate, not pure obesity)."
                    ),
                },
                {
                    "series_key": "ct_obesity_incretin_trials",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "New ClinicalTrials.gov obesity+incretin postings track "
                        "pipeline competition (oral, dual/triple, amylin)."
                    ),
                },
                {
                    "series_key": "faers_glp1_aes",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "FAERS GLP-1 AE reports — tolerability / utilization pulse "
                        "(awareness bias; not efficacy)."
                    ),
                },
                {
                    "series_key": "innovent_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Innovent (mazdutide China) — geographic competition vs the "
                        "US/EU duopoly."
                    ),
                },
                {
                    "series_key": "wiki_glp1_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Wikipedia interest across Ozempic/Wegovy/Mounjaro/Zepbound/"
                        "semaglutide — cultural demand attention."
                    ),
                },
                {
                    "series_key": "wiki_ozempic_pageviews",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Ozempic pageviews — Novo diabetes/obesity brand heat.",
                },
                {
                    "series_key": "wiki_mounjaro_pageviews",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Mounjaro pageviews — Lilly tirzepatide attention.",
                },
                {
                    "series_key": "wiki_wegovy_pageviews",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Wegovy pageviews — dedicated obesity brand attention.",
                },
                {
                    "series_key": "rx_drugs_cpi",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Medical-care CPI — affordability / coverage pressure backdrop."
                    ),
                },
                {
                    "series_key": "glp_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Earnings-call GLP-1/obesity/coverage/oral hits — narrative "
                        "intensity."
                    ),
                },
                {
                    "series_key": "glp_compounding_mentions",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "display_name": "Forum compounding / shortage talk",
                    "why_it_matters": (
                        "Compounded semaglutide/tirzepatide and shortage talk — "
                        "access/competition risk beside branded scripts."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum named GLP-1 brands",
                    "series_keys": [
                        "glp_ozempic_mentions",
                        "glp_wegovy_mentions",
                        "glp_mounjaro_mentions",
                        "glp_zepbound_mentions",
                    ],
                    "sum_series_key": "glp_named_brand_mentions",
                    "section": "primary",
                    "why_it_matters": (
                        "Named Ozempic/Wegovy/Mounjaro/Zepbound chatter separates "
                        "brand attention."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum community volume",
                    "series_keys": [
                        "glp_ozempic_posts",
                        "glp_mounjaro_posts",
                        "glp_wegovy_posts",
                        "glp_glp1_posts",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Patient-community volume across Ozempic/Mounjaro/Wegovy/GLP1."
                    ),
                },
                {
                    "series_key": "glp_brand_sentiment",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "display_name": "Forum GLP-1 brand sentiment",
                    "why_it_matters": (
                        "Lexicon sentiment on brand-hit posts — tolerability tone."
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
            "score_id": "glp1_obesity_therapeutics_backdrop",
            "label": "GLP-1 obesity therapeutics backdrop",
            "pack": PACK,
            "status": "active",
            "signal": {
                "yoy_clip_pct": 25.0,
                "exclude_incomplete_month": True,
                "history_smooth_months": 3,
                "note": (
                    "LLY cardiometabolic + NVO + trials + wiki basket; soft FAERS "
                    "(utilization, not 'good'); Innovent China."
                ),
            },
            "components": [
                {
                    "series_key": "lly_cardiometabolic",
                    "metric": "yoy_pct",
                    "weight": 0.28,
                    "polarity": 1.0,
                    "rationale": "Lilly cardiometabolic rising → tirzepatide franchise.",
                },
                {
                    "series_key": "nvo_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.22,
                    "polarity": 1.0,
                    "rationale": "Novo total rising → semaglutide commercial scale.",
                },
                {
                    "series_key": "ct_obesity_incretin_trials",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.15,
                    "polarity": 1.0,
                    "rationale": "More obesity/incretin trials → pipeline competition/innovation.",
                },
                {
                    "series_key": "wiki_glp1_basket",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.12,
                    "polarity": 1.0,
                    "rationale": "Wiki attention rising → cultural demand.",
                },
                {
                    "series_key": "innovent_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.10,
                    "polarity": 1.0,
                    "rationale": "Innovent rising → China commercial GLP competition.",
                },
                {
                    "series_key": "faers_glp1_aes",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.08,
                    "polarity": 1.0,
                    "rationale": "FAERS rising with utilization (biased); treated as activity proxy.",
                },
                {
                    "series_key": "incretin_duopoly_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.05,
                    "polarity": 1.0,
                    "rationale": "LLY+NVO stack — broad commercial envelope.",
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
            "Weekly GLP-1 obesity therapeutics — FMP LLY/NVO + ClinicalTrials + FAERS + wiki.",
            "Wed",
        ),
        (
            FORUMS,
            f"jobs/{FORUMS}.py",
            "Weekly GLP-1 forums — Arctic Shift Ozempic/Mounjaro/WegovyWeightLoss/GLP1.",
            "Wed",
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
