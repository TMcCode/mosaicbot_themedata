#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Geopolitical Realignment '26: EU–Canada Strategic Integration"
SLUG = "geopolitical-realignment-26-eucanada-strategic-integration"
GROUP = "Geopolitical Realignment"
GROUP_SLUG = "geopolitical-realignment"
PACK = "eu_canada_strategic_integration"
FORUMS = "eu_canada_strategic_integration_forums"

REUSE = [
    (
        "us_defense_spending",
        "dew_defense",
        "Reuse US defense spend — soft NATO/transatlantic demand envelope",
    ),
    (
        "gpr_index",
        "dew_defense",
        "Reuse GPR — geopolitical urgency backdrop (soft)",
    ),
    (
        "usaspending_mda_awards",
        "space_surveillance",
        "Reuse MDA federal awards — IRIS² / sovereign space adjacency",
    ),
    (
        "pm_kalshi_tariff_critical_minerals",
        "optical_fiber",
        "Reuse Kalshi critical-minerals tariff — Neo/NMG supply-chain risk",
    ),
]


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
                "packs": [
                    PACK,
                    FORUMS,
                    "dew_defense",
                    "space_surveillance",
                    "optical_fiber",
                ],
                "notes": (
                    "v1: Saab/Thales/Airbus + Bombardier/MDA/Neo/Magellan totals + "
                    "CAE Products/Europe annual + Canada real GDP/IP + USASpending "
                    "GlobalEye/IRIS2/minerals + Kalshi CA aircraft tariff + Canada "
                    "Strong Fund + CETA/CRMA wiki + transcripts. Reuses US defense/"
                    "GPR, MDA awards, minerals tariff. Forums: canadianforces+"
                    "EuropeanDefense+CriticalMinerals. Differs from dew_defense "
                    "(US DEW) and space_surveillance (US GEOINT). Note: Magellan "
                    "FMP is MAL.TO; theme feed MG.TO is Magna — Magellan attached "
                    "as MAL.TO."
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
            row = {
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
            new_ds.append(row)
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
    for series_key, pack, note in REUSE:
        if add_att(series_key=series_key, pack=pack, note=note):
            n_att += 1

    ticker_map = {
        "SAABY": ["saab_revenue"],
        "SAAB-B.ST": ["saab_revenue"],
        "HO.PA": ["thales_revenue"],
        "AIR.PA": ["airbus_revenue"],
        "BBD-B.TO": ["bombardier_revenue"],
        "MDA.TO": ["mda_revenue"],
        "MDA": ["mda_revenue"],
        "NEO.TO": ["neo_revenue"],
        "CAE": ["cae_products_revenue", "cae_europe_revenue", "cae_revenue"],
        "MAL.TO": ["magellan_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            if add_att(series_key=k, scope="ticker", ticker=ticker):
                n_att += 1
    for ticker, note in (
        ("ENI.MI", "Theme membership — Eni equity backing NMG adjacency"),
        ("E", "Theme membership — Eni ADR"),
        ("NMG", "Theme membership — pre-revenue Matawinie graphite (no FMP leaf)"),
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
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "EU primes (Saab + Thales + Airbus)",
                    "series_keys": [
                        "saab_revenue",
                        "thales_revenue",
                        "airbus_revenue",
                    ],
                    "sum_series_key": "eu_defense_primes_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Saab + Thales + Airbus totals are the EU industrial "
                        "capacity envelope for defense/aerospace workshare."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Canadian bridge (Bombardier + MDA + Neo)",
                    "series_keys": [
                        "bombardier_revenue",
                        "mda_revenue",
                        "neo_revenue",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Bombardier airframes + MDA space + Neo magnets are the "
                        "Canadian nodes on the EU–Canada industrial bridge."
                    ),
                },
                {
                    "series_key": "cae_products_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "CAE Products (annual) tracks sim/mission hardware sold "
                        "into EU and Canadian fleets."
                    ),
                },
                {
                    "series_key": "cae_europe_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "CAE Europe geo is the EU demand node for Canadian "
                        "training/sim industrial ties."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Kalshi: CA aircraft tariff + Canada Strong Fund",
                    "series_keys": [
                        "kalshi_canadian_aircraft_tariff",
                        "kalshi_canada_strong_fund",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Canadian aircraft tariff odds and Canada Strong Fund "
                        "law odds are liquid policy path proxies."
                    ),
                },
                {
                    "series_key": "pm_kalshi_tariff_critical_minerals",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Critical-minerals tariff odds (reuse) — Neo/NMG "
                        "friend-shoring risk pulse."
                    ),
                },
                {
                    "series_key": "usaspending_eucanada_defense_minerals",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "US awards mentioning GlobalEye / IRIS² / critical "
                        "minerals are a soft contract pulse for the bridge."
                    ),
                },
                {
                    "series_key": "usaspending_mda_awards",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "MDA federal awards (reuse) — sovereign space / IRIS² "
                        "adjacency."
                    ),
                },
                {
                    "series_key": "canada_real_gdp",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Canada real GDP YoY — European capital access for "
                        "resources and industry (soft)."
                    ),
                },
                {
                    "series_key": "us_defense_spending",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "US defense spend YoY (reuse) — soft NATO demand "
                        "envelope."
                    ),
                },
                {
                    "series_key": "canada_industrial_production",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Canada industrial production — execution capacity "
                        "backdrop."
                    ),
                },
                {
                    "series_key": "gpr_index",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "more",
                    "why_it_matters": (
                        "GPR (reuse) — geopolitical urgency soft backdrop."
                    ),
                },
                {
                    "series_key": "eucan_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Earnings-call hits on GlobalEye / IRIS² / SAFE / "
                        "minerals track narrative intensity."
                    ),
                },
                {
                    "series_key": "magellan_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Magellan Aerospace (MAL.TO) — Canadian Tier-1 aero "
                        "supplier."
                    ),
                },
                {
                    "series_key": "eucan_integration_talk_mentions",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "display_name": "Forum EU–Canada integration talk",
                    "why_it_matters": (
                        "Practitioner GlobalEye / IRIS² / SAFE / CRMA talk."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum named / topic mentions",
                    "series_keys": [
                        "eucan_globaleye_mentions",
                        "eucan_iris2_mentions",
                        "eucan_minerals_mentions",
                        "eucan_saab_mentions",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "GlobalEye / IRIS² / minerals / Saab chatter separates "
                        "pillar attention."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum community volume",
                    "series_keys": [
                        "eucan_canadianforces_posts",
                        "eucan_europeandefense_posts",
                        "eucan_criticalminerals_posts",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Community volume across canadianforces / "
                        "EuropeanDefense / CriticalMinerals."
                    ),
                },
                {
                    "series_key": "wiki_ceta_pageviews",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": "Wikipedia CETA interest — soft awareness.",
                },
                {
                    "series_key": "wiki_crma_pageviews",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Wikipedia Critical Raw Materials Act interest — soft."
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
                    {"series_key": k, "metric": "raw", "chart_type": "bar"}
                    for k in keys
                ],
            }
        )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards: rewritten for theme")

    score_recipe = {
        "theme": THEME,
        "theme_slug": SLUG,
        "score_id": "eu_canada_strategic_integration_backdrop",
        "label": "EU–Canada strategic integration backdrop",
        "pack": PACK,
        "status": "active",
        "signal": {
            "yoy_clip_pct": 20.0,
            "exclude_incomplete_month": True,
            "history_smooth_months": 3,
            "note": (
                "EU primes + Bombardier + MDA + Neo + CAE Products; soft Canada "
                "FDI + USASpending. Kalshi/forums/wiki/transcripts/GPR chart-only."
            ),
        },
        "components": [
            {
                "series_key": "eu_defense_primes_revenue",
                "metric": "yoy_pct",
                "weight": 1.2,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Saab+Thales+Airbus rising → EU industrial capacity.",
            },
            {
                "series_key": "bombardier_revenue",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Bombardier rising → GlobalEye airframe bridge.",
            },
            {
                "series_key": "mda_revenue",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "MDA rising → IRIS² / sovereign space node.",
            },
            {
                "series_key": "neo_revenue",
                "metric": "yoy_pct",
                "weight": 0.9,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Neo rising → EU magnet / rare-earth platform.",
            },
            {
                "series_key": "cae_products_revenue",
                "metric": "yoy_pct",
                "weight": 0.8,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "CAE Products rising → sim/mission workshare.",
            },
            {
                "series_key": "canada_real_gdp",
                "metric": "yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Canada real GDP rising → European capital access (soft).",
            },
            {
                "series_key": "usaspending_eucanada_defense_minerals",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Federal GlobalEye/IRIS2/minerals awards rising (soft).",
            },
            {
                "series_key": "us_defense_spending",
                "metric": "yoy_pct",
                "weight": 0.3,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "dew_defense",
                "rationale": "US defense spend rising → soft NATO envelope.",
            },
        ],
        "notes": (
            "Kalshi + forums + wiki + transcripts + GPR chart-only. Differs from "
            "dew_defense DEW and space_surveillance GEOINT scores."
        ),
    }

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    for arr_key in ("themes", "scores"):
        if not isinstance(scores.get(arr_key), list):
            continue
        arr = [t for t in scores[arr_key] if t.get("theme_slug") != SLUG]
        arr.append(score_recipe)
        scores[arr_key] = arr
        print(f"theme_scores.{arr_key}: upserted")
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = [p for p in sched.get("packs") or [] if p.get("id") not in (PACK, FORUMS)]
    packs.append(
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": (
                "Weekly EU–Canada strategic integration — FMP primes/bridge + "
                "CAE annual + FRED Canada real GDP/IP + USASpending + Kalshi."
            ),
        }
    )
    packs.append(
        {
            "id": FORUMS,
            "job": f"jobs/{FORUMS}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS}/latest.json",
            },
            "description": (
                "Weekly EU–Canada forums (Arctic Shift canadianforces+"
                "EuropeanDefense+CriticalMinerals)."
            ),
        }
    )
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("schedule: upserted")
    print("done")


if __name__ == "__main__":
    main()
