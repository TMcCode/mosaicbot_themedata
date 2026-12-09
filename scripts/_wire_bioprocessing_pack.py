#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Life Sciences '24: Bioprocessing"
SLUG = 'life-sciences-24-bioprocessing'
GROUP = 'Life Sciences'
GROUP_SLUG = 'life-sciences'
PACK = 'bioprocessing'
FORUMS = 'bioprocessing_forums'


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
                    "v1: AVTR proprietary + DHR Recurring + TMO Consumables + RGEN + "
                    "GLW LS + DIM.PA; FRED pharma IP/shipments; CT biologics+CGT; wiki; "
                    "forums. Differs from lab_economics, vaccine_makers, sequencing/"
                    "diagnostics, future peptide CDMO."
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

    def add_att(*, series_key=None, scope="theme", ticker=None, pack=None, note=None):
        key = (SLUG, series_key, ticker, scope)
        if key in existing_pairs:
            return False
        row = {
            "scope": scope,
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "series_key": series_key,
            "pack": pack or (FORUMS if series_key in forum_keys else PACK),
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
        "AVTR": ["avtr_proprietary_consumables", "avtr_revenue"],
        "DHR": ["dhr_recurring", "dhr_revenue"],
        "TMO": ["tmo_consumables", "tmo_revenue"],
        "RGEN": ["rgen_revenue"],
        "GLW": ["glw_life_sciences"],
        "DIM.PA": ["dim_revenue"],
        "LONN.SW": ["lonn_revenue"],
        "MRK.DE": ["mrk_de_revenue"],
        "GETI-B.ST": ["geti_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            if add_att(series_key=k, scope="ticker", ticker=ticker):
                n_att += 1
    for ticker, note in (
        ("4901.T", "Theme membership — FUJIFILM Bio CDMO / bioprocess adjacency"),
        ("3407.T", "Theme membership — Asahi Kasei Planova virus filters"),
        ("MRK.XETRA", "Alias membership — use MRK.DE series"),
    ):
        if add_att(series_key=None, scope="membership", ticker=ticker, note=note):
            n_att += 1

    att_path.write_text(json.dumps(att, indent=2) + "\n")
    print("attachments added", n_att)

    boards_path = ROOT / "config" / "default_boards.json"
    boards = json.loads(boards_path.read_text())
    boards_list = [b for b in (boards.get("boards") or []) if b.get("theme_slug") != SLUG]
    boards_list.append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": None,
            "recipes": [
                {
                    "series_key": "avtr_proprietary_consumables",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Avantor proprietary materials — cleanest consumables print into biopharma plants/labs.",
                },
                {
                    "series_key": "dhr_recurring",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Danaher Recurring — durable consumables proxy (Cytiva/Pall adjacency); Life Sciences segment ended 2017.",
                },
                {
                    "series_key": "tmo_consumables",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Thermo Consumables — broad life-science consumables recovery pulse.",
                },
                {
                    "series_key": "rgen_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Repligen — pure-play filtration/chromatography/fluid handling.",
                },
                {
                    "series_key": "dim_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Sartorius Stedim — single-use bioprocess pure-ish EU name.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Bioprocess-tilted revenue",
                    "series_keys": ["rgen_revenue", "dim_revenue", "glw_life_sciences"],
                    "sum_series_key": "bioprocess_tilted_revenue",
                    "section": "primary",
                    "why_it_matters": "RGEN + Sartorius Stedim + Corning Life Sciences — tilted envelope (not full TMO/DHR).",
                },
                {
                    "series_key": "pharma_industrial_production",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "US pharma industrial production — end-market output driving consumables pull-through.",
                },
                {
                    "series_key": "pharma_shipments",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "US pharma manufacturers’ shipments — utilization/demand proxy (no NAICS-3254 capacity util on FRED).",
                },
                {
                    "series_key": "ct_biologics_manufacturing_trials",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "New biologics/mAb manufacturing-adjacent trial postings — pipeline demand for tools.",
                },
                {
                    "series_key": "ct_cgt_manufacturing_trials",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "CGT / viral-vector manufacturing-adjacent trials — closed-system and biopreservation demand.",
                },
                {
                    "series_key": "wiki_bioprocess_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Wikipedia interest across single-use, chromatography, TFF, Repligen, Sartorius.",
                },
                {
                    "series_key": "bp_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Earnings-call single-use / consumables / backlog / BIOSECURE hits — narrative intensity.",
                },
                {
                    "series_key": "bp_single_use_mentions",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "display_name": "Forum single-use / CDMO talk",
                    "why_it_matters": "r/biotech + r/labrats single-use, resin, util, BIOSECURE chatter.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum named bioprocess vendors",
                    "series_keys": [
                        "bp_repligen_mentions",
                        "bp_sartorius_mentions",
                        "bp_cytiva_mentions",
                        "bp_thermo_mentions",
                        "bp_danaher_mentions",
                    ],
                    "sum_series_key": "bp_named_vendor_mentions",
                    "section": "primary",
                    "why_it_matters": "Named vendor chatter separates attention across the tools stack.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum community volume",
                    "series_keys": ["bp_biotech_posts", "bp_labrats_posts"],
                    "section": "primary",
                    "why_it_matters": "r/biotech + r/labrats volume — industry vs bench chatter.",
                },
                {
                    "series_key": "bp_vendor_sentiment",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "display_name": "Forum bioprocess vendor sentiment",
                    "why_it_matters": "Lexicon sentiment on vendor-hit posts.",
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
    scores_list = [t for t in (scores.get("themes") or []) if t.get("theme_slug") != SLUG]
    scores_list.append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "score_id": "bioprocessing_backdrop",
            "label": "Bioprocessing backdrop",
            "pack": PACK,
            "status": "active",
            "signal": {
                "yoy_clip_pct": 20.0,
                "exclude_incomplete_month": True,
                "history_smooth_months": 3,
                "note": "Consumables recovery + pharma end-market + CGT/biologics trials + wiki.",
            },
            "components": [
                {"series_key": "avtr_proprietary_consumables", "metric": "yoy_pct", "weight": 0.18, "polarity": 1.0, "rationale": "AVTR proprietary consumables rising → materials pull-through."},
                {"series_key": "dhr_recurring", "metric": "yoy_pct", "weight": 0.18, "polarity": 1.0, "rationale": "DHR Recurring rising → Cytiva/Pall-like consumables."},
                {"series_key": "rgen_revenue", "metric": "yoy_pct", "weight": 0.14, "polarity": 1.0, "rationale": "Repligen pure-play rising → filtration/chromatography demand."},
                {"series_key": "tmo_consumables", "metric": "yoy_pct", "weight": 0.12, "polarity": 1.0, "rationale": "TMO Consumables rising → broad LS consumables."},
                {"series_key": "dim_revenue", "metric": "yoy_pct", "weight": 0.10, "polarity": 1.0, "rationale": "Sartorius Stedim rising → single-use equipment/consumables."},
                {"series_key": "pharma_industrial_production", "metric": "m3_avg_yoy_pct", "weight": 0.12, "polarity": 1.0, "rationale": "Pharma IP rising → end-market batch intensity."},
                {"series_key": "ct_cgt_manufacturing_trials", "metric": "m3_avg_yoy_pct", "weight": 0.08, "polarity": 1.0, "rationale": "More CGT mfg-adjacent trials → closed-system demand."},
                {"series_key": "wiki_bioprocess_basket", "metric": "m3_avg_yoy_pct", "weight": 0.08, "polarity": 1.0, "rationale": "Wiki attention rising → industry interest."},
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
        (PACK, f"jobs/{PACK}.py", "Weekly bioprocessing — FMP consumables + FRED pharma + ClinicalTrials.", "Thu"),
        (FORUMS, f"jobs/{FORUMS}.py", "Weekly bioprocessing forums — Arctic Shift biotech/labrats.", "Thu"),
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
