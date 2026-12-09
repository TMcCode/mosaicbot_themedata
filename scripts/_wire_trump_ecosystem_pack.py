#!/usr/bin/env python3
"""Wire Trump Grift Era '25: Family Business & Self-Dealing pack + forums."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Trump Grift Era '25: Family Business & Self-Dealing"
SLUG = "trump-grift-era-25-family-business-self-dealing"
GROUP = "Trump Grift Era '25"
GROUP_SLUG = "trump-grift-era-25"


def _load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _save(rel: str, obj: dict) -> None:
    (ROOT / rel).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    cat = _load("config/trump_ecosystem_catalog.json")
    fcat = _load("config/trump_ecosystem_forums_catalog.json")

    # 1. themes.json
    themes = _load("config/themes.json")
    if not any(t.get("theme_slug") == SLUG for t in themes.get("themes") or []):
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "notes": "v1: DJT/UMAC/HUT/PSQH/DOMH/ABTC revenues; DefiLlama WLFI USD1 stablecoin mcap; SEC EDGAR S-1/S-3/Form 4 dilution filings; USASpending DoD UAS awards; FRED BTC & Defense; wiki; transcripts. Forums: r/wallstreetbets+CryptoCurrency+FPV.",
            }
        )
        _save("config/themes.json", themes)

    # 2. datasets.json
    ds = _load("config/datasets.json")
    existing_ds = {d.get("id") for d in ds.get("datasets") or []}
    added_ds = 0
    for pack_name, c in (("trump_ecosystem", cat), ("trump_ecosystem_forums", fcat)):
        for s in c.get("series") or []:
            did = s.get("dataset_id") or s["key"]
            if did in existing_ds:
                continue
            ds["datasets"].append(
                {
                    "id": did,
                    "source": s.get("source"),
                    "pack": pack_name,
                    "series_keys": [s["key"]],
                    "description": s.get("official_name") or s.get("label"),
                    "license": "free",
                    "status": "active",
                    "access": s.get("access", "api"),
                    "cadence": s.get("cadence", "monthly"),
                    "as_of_semantics": s.get("as_of_semantics", "period_end"),
                }
            )
            existing_ds.add(did)
            added_ds += 1
    _save("config/datasets.json", ds)

    # 3. series_attachments.json
    att = _load("config/series_attachments.json")
    rows = att.get("attachments") or []
    existing_att = {
        (r.get("scope"), r.get("theme_slug"), r.get("ticker"), r.get("series_key"))
        for r in rows
    }

    def add_att(scope: str, ticker: str | None, key: str) -> None:
        tup = (scope, SLUG, ticker, key)
        if tup not in existing_att:
            rows.append(
                {
                    "scope": scope,
                    "theme": THEME,
                    "theme_slug": SLUG,
                    "ticker": ticker,
                    "series_key": key,
                }
            )
            existing_att.add(tup)

    theme_keys = [
        "djt_revenue",
        "umac_revenue",
        "hut_revenue",
        "hut_hpc_cloud",
        "psqh_revenue",
        "domh_revenue",
        "abtc_revenue",
        "trump_ecosystem_revenue",
        "defillama_usd1_mcap",
        "btc_price_usd",
        "us_defense_spending",
        "usaspending_dod_uas_awards",
        "edgar_trump_dilution_filings",
        "wiki_trump_ecosystem_basket",
        "trump_grift_transcript_keywords",
        "te_djt_mentions",
        "te_umac_mentions",
        "te_wlfi_mentions",
        "te_hut_abtc_mentions",
        "te_named_venture_mentions",
        "te_policy_crypto_mentions",
        "te_wsb_posts",
        "te_crypto_posts",
        "te_fpv_posts",
        "te_venture_sentiment",
    ]
    for k in theme_keys:
        add_att("theme", None, k)

    ticker_map = {
        "DJT": ["djt_revenue"],
        "UMAC": ["umac_revenue"],
        "HUT": ["hut_revenue", "hut_hpc_cloud"],
        "PSQH": ["psqh_revenue"],
        "DOMH": ["domh_revenue"],
        "ABTC": ["abtc_revenue"],
    }
    for tkr, keys in ticker_map.items():
        for k in keys:
            add_att("ticker", tkr, k)
    _save("config/series_attachments.json", att)

    # 4. default_boards.json
    boards = _load("config/default_boards.json")
    boards["boards"] = [
        b
        for b in (boards.get("boards") or [])
        if not (b.get("theme_slug") == SLUG and b.get("scope") == "theme")
    ]
    boards["boards"].append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "recipes": [
                {
                    "series_key": "defillama_usd1_mcap",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "World Liberty Financial USD1 on-chain circulating supply — real-time family crypto monetization.",
                },
                {
                    "series_key": "btc_price_usd",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Bitcoin price — mark-to-market treasury beta for DJT, ABTC, HUT, and AIFC.",
                },
                {
                    "series_key": "umac_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Unusual Machines — tests whether domestic drone/DoD procurement translates into operating revenue.",
                },
                {
                    "series_key": "djt_revenue",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Trump Media (DJT) — operating reality vs. political meme valuation.",
                },
                {
                    "series_key": "usaspending_dod_uas_awards",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "DoD unmanned aerial / drone contract obligations — America First defense procurement tailwind.",
                },
                {
                    "series_key": "edgar_trump_dilution_filings",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Monthly SEC S-1/S-3/424B/Form 4 filings — tracks share dilution and insider/related-party risk.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "djt_revenue",
                        "umac_revenue",
                        "hut_revenue",
                        "psqh_revenue",
                    ],
                    "sum_series_key": "trump_ecosystem_revenue",
                    "display_name": "Trump Ecosystem Operating Revenue",
                    "section": "primary",
                    "why_it_matters": "Combined quarterly operating revenue across DJT, UMAC, Hut 8, and PublicSquare.",
                },
                {
                    "series_key": "hut_hpc_cloud",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Hut 8 HPC, Colocation & Cloud — AI/crypto compute infrastructure pivot.",
                },
                {
                    "series_key": "psqh_revenue",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "PublicSquare — parallel-economy payments & marketplace traction.",
                },
                {
                    "series_key": "us_defense_spending",
                    "metric": "yoy_pct",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "BEA Federal Defense Spending — macro defense budget backdrop.",
                },
                {
                    "series_key": "wiki_trump_ecosystem_basket",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Wikipedia pageviews basket (Truth Social, TMTG, World Liberty Financial, Don Jr., UMAC).",
                },
                {
                    "series_key": "trump_grift_transcript_keywords",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Earnings call mentions of Truth Social, Bitcoin, drones, NDAA, warrants, and dilution.",
                },
                {
                    "series_key": "te_policy_crypto_mentions",
                    "metric": "level",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Weekly Reddit talk on strategic Bitcoin reserve, DJI ban, and Trump crypto.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "te_djt_mentions",
                        "te_umac_mentions",
                        "te_wlfi_mentions",
                        "te_hut_abtc_mentions",
                    ],
                    "sum_series_key": "te_named_venture_mentions",
                    "display_name": "Forum Named Trump Ecosystem Ventures",
                    "section": "primary",
                    "why_it_matters": "Weekly mentions of DJT/Truth Social, UMAC/Rotor Riot, WLFI/USD1, and Hut 8/ABTC.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "level",
                    "series_keys": [
                        "te_wsb_posts",
                        "te_crypto_posts",
                        "te_fpv_posts",
                    ],
                    "display_name": "Forum Community Volume",
                    "section": "primary",
                    "why_it_matters": "Weekly post volume across r/wallstreetbets, r/CryptoCurrency, and r/FPV.",
                },
                {
                    "series_key": "te_venture_sentiment",
                    "metric": "level",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Retail trader sentiment on named Trump-ecosystem ventures.",
                },
            ],
        }
    )
    _save("config/default_boards.json", boards)

    # 5. theme_scores.json
    sc = _load("config/theme_scores.json")
    sc["themes"] = [
        t for t in (sc.get("themes") or []) if t.get("theme_slug") != SLUG
    ]
    sc["themes"].append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "pack": "trump_ecosystem",
            "score_id": "trump_ecosystem_backdrop",
            "history_smooth_months": 3,
            "components": [
                {"series_key": "btc_price_usd", "metric": "yoy_pct", "weight": 0.25, "polarity": 1, "yoy_clip_pct": 60},
                {"series_key": "umac_revenue", "metric": "yoy_pct", "weight": 0.20, "polarity": 1, "yoy_clip_pct": 80},
                {"series_key": "usaspending_dod_uas_awards", "metric": "yoy_pct", "weight": 0.20, "polarity": 1, "yoy_clip_pct": 50},
                {"series_key": "us_defense_spending", "metric": "yoy_pct", "weight": 0.15, "polarity": 1, "yoy_clip_pct": 10},
                {"series_key": "wiki_trump_ecosystem_basket", "metric": "m3_avg_yoy_pct", "weight": 0.20, "polarity": 1, "yoy_clip_pct": 60},
            ],
        }
    )
    _save("config/theme_scores.json", sc)

    # 6. update_schedule.json
    sched = _load("config/update_schedule.json")
    packs = sched.get("packs") or []
    existing_p = {p.get("pack") for p in packs}
    if "trump_ecosystem" not in existing_p:
        packs.append(
            {
                "pack": "trump_ecosystem",
                "cadence": "weekly",
                "due_weekday": 2,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/trump_ecosystem.py", "--publish"],
            }
        )
    if "trump_ecosystem_forums" not in existing_p:
        packs.append(
            {
                "pack": "trump_ecosystem_forums",
                "cadence": "weekly",
                "due_weekday": 2,
                "hosts": ["contabo", "local"],
                "command": ["python3", "jobs/trump_ecosystem_forums.py"],
            }
        )
    _save("config/update_schedule.json", sched)
    print(f"Wired {THEME} ({SLUG}): +{added_ds} datasets, {len(theme_keys)} theme attachments")


if __name__ == "__main__":
    main()
