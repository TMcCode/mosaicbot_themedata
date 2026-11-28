#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "US Political Regimes '26: GOP President / Dem Congress"
SLUG = "us-political-regimes-26-gop-president-dem-congress"
GROUP = "US Political Regimes"
GROUP_SLUG = "us-political-regimes"
PACK = "political_regimes"
FORUMS = "political_regimes_forums"

# Reuse from other packs (attach only; do not re-fetch).
REUSE = [
    ("hca_medicaid_revenue", "ambulatory_outpatient"),
    ("hca_managed_medicaid_revenue", "ambulatory_outpatient"),
    ("flnc_product_revenue", "ldes"),
    ("kalshi_dc_ratepayer_power_cost", "ldes"),
    ("kalshi_house_control_d", "political_spend"),
    ("kalshi_senate_control_d", "political_spend"),
    ("fec_independent_expenditures", "political_spend"),
    ("google_political_ads_weekly_spend", "political_spend"),
    ("advertising_agency_ppi", "political_spend"),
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
                    "ambulatory_outpatient",
                    "ldes",
                    "political_spend",
                ],
                "notes": (
                    "v1: CNC/MOH Medicaid + MOH Marketplace + CMS Medicaid/CHIP "
                    "enrollment + FSLR/ENPH/NXT/RUN/CWEN + PPHC/STGW + USASpending "
                    "public-affairs + DGS10/UNRATE + transcripts + Kalshi FSLR GW / "
                    "US solar / 2028 Dem House+Senate. Reuses HCA Medicaid, FLNC "
                    "Product, DC ratepayer, political_spend House/Senate 2026 + "
                    "FEC/Google ads. Forums: healthinsurance+solar+energy. Differs "
                    "from Political Spend (ad cycle) and Ambulatory (ASC migration)."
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
    catalog = json.loads((ROOT / "config" / "political_regimes_catalog.json").read_text())
    fcatalog = json.loads(
        (ROOT / "config" / "political_regimes_forums_catalog.json").read_text()
    )
    new_ds = []
    for cat, pack in ((catalog, PACK), (fcatalog, FORUMS)):
        for s in cat.get("series") or []:
            did = s.get("dataset_id") or s.get("key")
            if did in ids:
                continue
            row = {
                "id": did,
                "label": s.get("display_name") or s.get("short_name") or did,
                "description": s.get("official_name") or s.get("label") or did,
                "status": "active",
                "license": "public",
                "access": s.get("access") or "api",
                "cadence": s.get("cadence") or "weekly",
                "as_of_semantics": s.get("as_of_semantics") or "period_end",
                "pack": pack,
                "series_keys": [s["key"]],
                "source": s.get("source"),
            }
            if s.get("fred_id"):
                row["fred_id"] = s["fred_id"]
                row["provider"] = "FRED"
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
        *, series_key: str, scope: str = "theme", ticker=None, pack: str | None = None
    ) -> bool:
        key = (SLUG, series_key, ticker, scope)
        if key in existing_pairs:
            return False
        if pack is None:
            pack = FORUMS if series_key in forum_keys else PACK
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
        existing_pairs.add(key)
        return True

    n_att = 0
    for k in pack_keys:
        if add_att(series_key=k):
            n_att += 1
    for k in forum_keys:
        if add_att(series_key=k):
            n_att += 1
    for series_key, pack in REUSE:
        if add_att(series_key=series_key, pack=pack):
            n_att += 1

    ticker_keys = {
        "CNC": ["cnc_medicaid_revenue", "pr_medicaid_mco_revenue"],
        "MOH": [
            "moh_medicaid_revenue",
            "moh_marketplace_revenue",
            "pr_medicaid_mco_revenue",
        ],
        "OSCR": ["oscr_revenue"],
        "HCA": ["hca_medicaid_revenue", "hca_managed_medicaid_revenue"],
        "UHS": ["uhs_behavioral_revenue"],
        "FSLR": ["fslr_revenue", "kalshi_fslr_gw_sold"],
        "ENPH": ["enph_revenue"],
        "NXT": ["nxt_revenue"],
        "RUN": ["run_revenue"],
        "CWEN": ["cwen_revenue"],
        "FLNC": ["flnc_product_revenue"],
        "PPHC": ["pphc_revenue"],
        "STGW": ["stgw_revenue"],
    }
    for ticker, keys in ticker_keys.items():
        for k in keys:
            pack = None
            for sk, pk in REUSE:
                if sk == k:
                    pack = pk
                    break
            if add_att(series_key=k, scope="ticker", ticker=ticker, pack=pack):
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
                    "display_name": "Medicaid MCO revenue (CNC + MOH)",
                    "series_keys": ["cnc_medicaid_revenue", "moh_medicaid_revenue"],
                    "sum_series_key": "pr_medicaid_mco_revenue",
                    "section": "primary",
                    "why_it_matters": "Centene and Molina Medicaid segment dollars — the coverage-protection core of a Dem Congress under a GOP president. Rising prints mean membership and rates held up despite enacted cuts.",
                },
                {
                    "series_key": "moh_marketplace_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Molina ACA Marketplace revenue — exchange exposure to enhanced-subsidy cliffs and eligibility fights that divided government can blunt or prolong.",
                },
                {
                    "series_key": "cms_medicaid_chip_enrollment",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "CMS national Medicaid+CHIP enrollment — the volume check behind MCO membership. Falling rolls are the redetermination/cut headwind Dems can try to slow.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "HCA Medicaid payer mix",
                    "series_keys": [
                        "hca_medicaid_revenue",
                        "hca_managed_medicaid_revenue",
                    ],
                    "section": "primary",
                    "why_it_matters": "HCA Medicaid and managed-Medicaid revenue — hospital payer-mix protection when Congress blocks further coverage cuts (reuse from ambulatory pack).",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Clean-energy OEM revenue (FSLR+ENPH+NXT)",
                    "series_keys": ["fslr_revenue", "enph_revenue", "nxt_revenue"],
                    "sum_series_key": "pr_clean_energy_revenue",
                    "section": "primary",
                    "why_it_matters": "First Solar, Enphase, and Nextpower totals — IRA/credit survivors that benefit if Dems block further legislative rollbacks.",
                },
                {
                    "series_key": "flnc_product_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Fluence Product (systems) revenue — storage OEM exposure to remaining clean-energy support and data-center offtake (reuse from LDES).",
                },
                {
                    "series_key": "pphc_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Public Policy Holding Co. revenue — pure-play bipartisan advocacy demand when gridlock and rider fights intensify.",
                },
                {
                    "series_key": "stgw_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Stagwell total revenue — communications/public-affairs adjacency when political spend and advocacy retainers rise.",
                },
                {
                    "series_key": "pr_public_affairs_obligations",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "USASpending obligations matching public-affairs / advertising / lobbying keywords — federal demand for advocacy services.",
                },
                {
                    "series_key": "pr_treasury_10y",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "10-year Treasury yield — financing cost for clean-energy projects and hospital balance sheets.",
                },
                {
                    "series_key": "pr_unemployment_rate",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Unemployment rate — higher UE shifts coverage toward Medicaid/Marketplace versus employer-sponsored insurance.",
                },
                {
                    "series_key": "pr_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": "Earnings-call hits on Medicaid, ACA, IRA/45X/FEOC, debt ceiling, and lobbying — management narrative intensity on the regime axes.",
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Kalshi: Dems hold Congress 2028",
                    "series_keys": [
                        "kalshi_house_dem_2028",
                        "kalshi_senate_dem_2028",
                    ],
                    "section": "primary",
                    "why_it_matters": "Odds Democrats retain House and Senate control in 2028 — regime-retention pulse after the 2026 midterm win (chart-only).",
                },
                {
                    "series_key": "kalshi_fslr_gw_sold",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Kalshi odds First Solar sells >17.6 GW in FY2026 — credit-sensitive module volume (chart-only).",
                },
                {
                    "series_key": "kalshi_us_solar_capacity",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Kalshi odds of ≥45 GWdc US solar installed in 2026 — industry capacity pulse under remaining incentives (chart-only).",
                },
                {
                    "series_key": "kalshi_dc_ratepayer_power_cost",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Kalshi odds of DC ratepayer power-cost standards by Jan 2027 — congressional energy-policy friction for solar/storage offtake (reuse from LDES).",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Named product forum mentions (weekly)",
                    "series_keys": [
                        "pr_ambetter_mentions",
                        "pr_centene_mentions",
                        "pr_molina_mentions",
                        "pr_oscar_mentions",
                        "pr_enphase_mentions",
                        "pr_firstsolar_mentions",
                        "pr_fluence_mentions",
                        "pr_sunrun_mentions",
                    ],
                    "sum_series_key": "pr_named_product_mentions",
                    "section": "primary",
                    "why_it_matters": "Reddit (r/healthinsurance + r/solar + r/energy): weekly unique-post hits for MCO and solar brands — grassroots mindshare.",
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Forum category talk (Medicaid/ACA vs solar/IRA)",
                    "series_keys": [
                        "pr_medicaid_aca_mentions",
                        "pr_solar_ira_mentions",
                    ],
                    "section": "primary",
                    "why_it_matters": "Reddit (r/healthinsurance + r/solar + r/energy): share of posts on Medicaid/ACA versus solar tax-credit/IRA talk — which thesis lane is heating up.",
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum talk by community (weekly)",
                    "series_keys": [
                        "healthinsurance_community_posts",
                        "solar_community_posts",
                        "energy_community_posts",
                    ],
                    "section": "primary",
                    "why_it_matters": "Weekly post volume in r/healthinsurance vs r/solar vs r/energy — where coverage and clean-energy chatter concentrates.",
                },
                {
                    "series_key": "pr_brand_sentiment",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": "Reddit (r/healthinsurance + r/solar + r/energy): sentiment on posts mentioning theme brands — tone toward MCOs and solar names.",
                },
            ],
        }
    )
    for ticker, recipes in {
        "CNC": [
            {
                "series_key": "cnc_medicaid_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "cms_medicaid_chip_enrollment",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
        ],
        "MOH": [
            {
                "series_key": "moh_medicaid_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "moh_marketplace_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
        "OSCR": [
            {"series_key": "oscr_revenue", "metric": "yoy_pct", "chart_type": "bar"},
        ],
        "HCA": [
            {
                "series_key": "hca_medicaid_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "hca_managed_medicaid_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
        "FSLR": [
            {"series_key": "fslr_revenue", "metric": "yoy_pct", "chart_type": "bar"},
            {
                "series_key": "kalshi_fslr_gw_sold",
                "metric": "raw",
                "chart_type": "line",
            },
        ],
        "ENPH": [
            {"series_key": "enph_revenue", "metric": "yoy_pct", "chart_type": "bar"},
        ],
        "NXT": [
            {"series_key": "nxt_revenue", "metric": "yoy_pct", "chart_type": "bar"},
        ],
        "FLNC": [
            {
                "series_key": "flnc_product_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
        "PPHC": [
            {"series_key": "pphc_revenue", "metric": "yoy_pct", "chart_type": "bar"},
            {
                "series_key": "pr_public_affairs_obligations",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
        ],
        "STGW": [
            {"series_key": "stgw_revenue", "metric": "yoy_pct", "chart_type": "bar"},
        ],
        "RUN": [
            {"series_key": "run_revenue", "metric": "yoy_pct", "chart_type": "bar"},
        ],
        "CWEN": [
            {"series_key": "cwen_revenue", "metric": "yoy_pct", "chart_type": "bar"},
        ],
        "UHS": [
            {
                "series_key": "uhs_behavioral_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
    }.items():
        boards_list.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "recipes": recipes,
            }
        )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards ok")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    scores["themes"] = [
        t for t in scores.get("themes") or [] if t.get("theme_slug") != SLUG
    ]
    if "scores" in scores:
        scores["scores"] = [
            t for t in scores.get("scores") or [] if t.get("theme_slug") != SLUG
        ]
    scores.setdefault("themes", []).append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "score_id": "political_regimes_backdrop",
            "label": "Divided-government backdrop",
            "pack": PACK,
            "status": "active",
            "signal": {
                "yoy_clip_pct": 15.0,
                "exclude_incomplete_month": True,
            },
            "components": [
                {
                    "series_key": "pr_medicaid_mco_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.4,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "CNC+MOH Medicaid revenue — coverage-protection core.",
                },
                {
                    "series_key": "moh_marketplace_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.0,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "ACA Marketplace print — subsidy/eligibility defense.",
                },
                {
                    "series_key": "cms_medicaid_chip_enrollment",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 1.0,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "National Medicaid+CHIP rolls — enrollment volume.",
                },
                {
                    "series_key": "hca_medicaid_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.7,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": "ambulatory_outpatient",
                    "rationale": "Hospital Medicaid payer mix.",
                },
                {
                    "series_key": "pr_clean_energy_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.1,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "FSLR+ENPH+NXT — IRA/credit protection spine.",
                },
                {
                    "series_key": "flnc_product_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.6,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": "ldes",
                    "rationale": "Fluence Product — storage OEM under remaining incentives.",
                },
                {
                    "series_key": "pphc_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.7,
                    "polarity": 1.0,
                    "enabled": True,
                    "rationale": "Advocacy pure-play — gridlock monetization.",
                },
                {
                    "series_key": "pr_treasury_10y",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.5,
                    "polarity": -1.0,
                    "enabled": True,
                    "rationale": "Rising rates pressure clean-energy project finance (bear).",
                },
            ],
            "notes": (
                "Positive: Medicaid/Marketplace/enrollment + clean-energy OEM + "
                "advocacy. Negative: 10Y rates. Kalshi/forums chart-only."
            ),
            "summary": (
                "The chip blends Centene/Molina Medicaid and Marketplace revenue, "
                "CMS Medicaid+CHIP enrollment, HCA Medicaid payer mix, clean-energy "
                "OEM totals (First Solar + Enphase + Nextpower) plus Fluence Product, "
                "and PPHC advocacy revenue as positives — with the 10-year Treasury "
                "yield flipped negative so financing pressure shows when rates rise. "
                "Rising score means coverage protection and clean-energy prints are "
                "outpacing rate headwinds; falling score means the opposite."
            ),
        }
    )
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("scores ok")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = sched.get("packs") or []
    packs = [
        p
        for p in packs
        if p.get("id") not in (PACK, FORUMS)
    ]
    packs.append(
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Wed"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": (
                "Weekly political regimes — Medicaid/Marketplace/CMS + "
                "clean-energy OEM + advocacy + Kalshi."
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
                "Weekly Arctic Shift political-regimes forums "
                "(healthinsurance+solar+energy)."
            ),
        }
    )
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("schedule ok")


if __name__ == "__main__":
    main()
