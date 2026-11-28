#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "AI '26: Data Sovereignty"
SLUG = "ai-26-data-sovereignty"
GROUP = "AI"
GROUP_SLUG = "ai"
PACK = "data_sovereignty"
FORUMS = "data_sovereignty_forums"

REUSE = [
    (
        "pltr_government_revenue",
        "data_analytics_bi",
        "Reuse PLTR Government — federal / classified AI platform demand",
    ),
    (
        "pltr_commercial_revenue",
        "data_analytics_bi",
        "Reuse PLTR Commercial — enterprise AIP / sovereignty adjacency",
    ),
    (
        "ibm_software_revenue",
        "open_source_commercialization",
        "Reuse IBM Software — watsonx / Red Hat OpenShift sovereign stack",
    ),
    (
        "cyber_resilience_saas",
        "agent_governance_zt",
        "Reuse RBRK+CVLT+VRNS cyber-resilience SaaS — DSPM / data-control soft",
    ),
    (
        "vrns_saas_revenue",
        "agent_governance_zt",
        "Reuse Varonis SaaS — DSPM / data security posture",
    ),
    (
        "pstg_product_revenue",
        "data_security_recovery",
        "Reuse Pure Product — on-prem flash for private AI estates",
    ),
    (
        "hyperscaler_capex",
        "optical_fiber",
        "Reuse hyperscaler CapEx — contrast public-cloud build vs on-prem sovereignty",
    ),
    (
        "software_ipp_investment",
        "ai_resilient_software",
        "Reuse software IPP — enterprise software budget envelope",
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
                    "data_analytics_bi",
                    "open_source_commercialization",
                    "agent_governance_zt",
                    "data_security_recovery",
                    "optical_fiber",
                    "ai_resilient_software",
                ],
                "notes": (
                    "v1: HPE Server+Networking+Storage + EMEA share + "
                    "NTAP Hybrid Cloud / NTNX subscription / FFIV Product + CSCO Security + FedRAMP Authorized "
                    "+ sovereign-AI USASpending + Kalshi DC/PLTR/nuclear-mil-DC "
                    "+ open-weight GitHub stars + transcripts + wiki. Reuses "
                    "PLTR gov/commercial, IBM Software, cyber_resilience/VRNS, "
                    "P (ex-PSTG) Product, hyperscaler CapEx, software IPP. Forums: "
                    "sysadmin+cybersecurity+LocalLLaMA repatriation lexicon. "
                    "Differs from neoclouds (GPU rental) and data_security "
                    "(ransomware/MSP recovery)."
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
        "HPE": ["hpe_infra_revenue", "hpe_server_revenue", "hpe_emea_share"],
        "NTAP": ["ntap_hybrid_cloud_revenue"],
        "NTNX": ["ntnx_subscription_revenue"],
        "FFIV": ["ffiv_product_revenue"],
        "CSCO": ["csco_security_revenue"],
        "P": ["pstg_product_revenue"],
        "PLTR": ["pltr_government_revenue", "pltr_commercial_revenue"],
        "IBM": ["ibm_software_revenue"],
    }
    reuse_keys = {k for k, _, _ in REUSE}
    for ticker, keys in ticker_map.items():
        for k in keys:
            pack = None
            for sk, pk, _ in REUSE:
                if sk == k:
                    pack = pk
                    break
            if add_att(series_key=k, scope="ticker", ticker=ticker, pack=pack):
                n_att += 1
    for ticker, note in (
        ("DELL", "Theme membership — soft (ISG taxonomy dead on FMP)"),
        ("MSFT", "Theme membership — Azure Government / Purview adjacency"),
        ("ORCL", "Theme membership — OCI sovereign / government cloud"),
        ("SNOW", "Theme membership — data cloud residency adjacency"),
        ("VRNS", "Theme membership — DSPM via agent_gov reuse"),
        ("RBRK", "Theme membership — cyber resilience soft"),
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
                    "display_name": "HPE on-prem infra (Server + Networking + Storage)",
                    "series_keys": [
                        "hpe_server_revenue",
                        "hpe_networking_revenue",
                        "hpe_storage_revenue",
                    ],
                    "sum_series_key": "hpe_infra_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "HPE Server + Networking + Storage is the public on-prem "
                        "/ private-AI infra hero for data sovereignty estates."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "On-prem storage / HCI (NTAP Hybrid + P + NTNX sub)",
                    "series_keys": [
                        "ntap_hybrid_cloud_revenue",
                        "pstg_product_revenue",
                        "ntnx_subscription_revenue",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "NetApp Product + Pure Product + Nutanix Product track "
                        "private storage and HCI control planes for sovereign AI."
                    ),
                },
                {
                    "series_key": "fedramp_authorized_count",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "FedRAMP Authorized offering stock is the free US "
                        "sovereign-cloud compliance trajectory."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Kalshi: PLTR customers + nuclear mil DC",
                    "series_keys": [
                        "kalshi_pltr_customers_2026",
                        "kalshi_nuclear_military_dc",
                    ],
                    "section": "primary",
                    "why_it_matters": (
                        "Palantir customer expansion and US nuclear military DC "
                        "odds are liquid sovereignty / gov-AI path proxies."
                    ),
                },
                {
                    "series_key": "pltr_government_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Palantir Government (reuse) is the federal / classified "
                        "AI platform demand leaf."
                    ),
                },
                {
                    "series_key": "ibm_software_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "IBM Software (reuse) captures watsonx / OpenShift "
                        "sovereign-stack commercial pull."
                    ),
                },
                {
                    "series_key": "usaspending_sovereign_ai",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Federal FedRAMP / IL5 / air-gap / GovCloud / AIP awards "
                        "are the compliance-driven demand pulse."
                    ),
                },
                {
                    "series_key": "kalshi_americas_dc_capacity_60gw",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Americas DC capacity >60 GW odds (higher strike than "
                        "photonics T57.5) — soft domestic capacity backdrop."
                    ),
                },
                {
                    "series_key": "hpe_emea_share",
                    "metric": "raw",
                    "chart_type": "line",
                    "section": "primary",
                    "why_it_matters": (
                        "Rising HPE EMEA mix soft-signals EU jurisdictional / "
                        "sovereignty tilt."
                    ),
                },
                {
                    "series_key": "github_stars_openweight_selfhost",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "vLLM + llama.cpp + Open WebUI + TensorRT-LLM stars "
                        "track self-host / air-gapped LLM runtime demand."
                    ),
                },
                {
                    "series_key": "dsov_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Earnings-call hits on sovereignty / FedRAMP / air-gap / "
                        "on-prem AI track narrative intensity."
                    ),
                },
                {
                    "series_key": "ffiv_product_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "F5 Product — app delivery / API security at the private "
                        "AI edge."
                    ),
                },
                {
                    "series_key": "csco_security_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Cisco Security (soft) — secure networking envelope around "
                        "sovereign estates."
                    ),
                },
                {
                    "series_key": "cyber_resilience_saas",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "RBRK+CVLT+VRNS SaaS (reuse) — DSPM / data-control soft "
                        "adjacency."
                    ),
                },
                {
                    "series_key": "hyperscaler_capex",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Hyperscaler CapEx YoY (reuse) — contrast public-cloud "
                        "build vs on-prem sovereignty."
                    ),
                },
                {
                    "series_key": "dsov_sovereignty_talk_mentions",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "more",
                    "display_name": "Forum sovereignty / on-prem AI talk",
                    "why_it_matters": (
                        "Practitioner repatriation / FedRAMP / air-gap talk on "
                        "sysadmin / cyber / LocalLLaMA."
                    ),
                },
                {
                    "chart_type": "multi_line",
                    "metric": "raw",
                    "display_name": "Forum sovereignty vs named-infra sentiment",
                    "series_keys": [
                        "dsov_sovereignty_talk_sentiment",
                        "dsov_named_sentiment",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Sentiment on sovereignty talk vs named HPE/Nutanix/"
                        "NetApp/Palantir (same unit)."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum named sovereignty-infra mentions",
                    "series_keys": [
                        "dsov_hpe_mentions",
                        "dsov_nutanix_mentions",
                        "dsov_netapp_mentions",
                        "dsov_palantir_mentions",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Named HPE / Nutanix / NetApp / Palantir chatter "
                        "separates franchise attention."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Forum community volume",
                    "series_keys": [
                        "dsov_sysadmin_posts",
                        "dsov_cybersecurity_posts",
                        "dsov_localllama_posts",
                    ],
                    "section": "more",
                    "why_it_matters": (
                        "Community volume across sysadmin / cybersecurity / "
                        "LocalLLaMA is the practitioner traffic backdrop."
                    ),
                },
                {
                    "series_key": "wiki_data_sovereignty_pageviews",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "more",
                    "why_it_matters": (
                        "Wikipedia Data sovereignty interest is a soft awareness "
                        "pulse."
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
        "score_id": "data_sovereignty_backdrop",
        "label": "Data sovereignty backdrop",
        "pack": PACK,
        "status": "active",
        "signal": {
            "yoy_clip_pct": 20.0,
            "exclude_incomplete_month": True,
            "history_smooth_months": 3,
            "note": (
                "HPE infra + NTAP Product + NTNX + FedRAMP Authorized + PLTR "
                "Government (reuse) + IBM Software (reuse); soft USASpending + "
                "cyber_resilience. Forums/Kalshi/GitHub/wiki/transcripts "
                "chart-only."
            ),
        },
        "components": [
            {
                "series_key": "hpe_infra_revenue",
                "metric": "yoy_pct",
                "weight": 1.5,
                "polarity": 1.0,
                "enabled": True,
                "rationale": (
                    "HPE Server+Networking+Storage rising → on-prem / private AI "
                    "infra demand."
                ),
            },
            {
                "series_key": "ntap_hybrid_cloud_revenue",
                "metric": "yoy_pct",
                "weight": 0.9,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "NetApp Product rising → on-prem storage for sovereign estates.",
            },
            {
                "series_key": "ntnx_subscription_revenue",
                "metric": "yoy_pct",
                "weight": 0.8,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Nutanix Product rising → HCI / private-cloud control plane.",
            },
            {
                "series_key": "fedramp_authorized_count",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "rationale": (
                    "FedRAMP Authorized stock rising → US sovereign-cloud "
                    "compliance runway."
                ),
            },
            {
                "series_key": "pltr_government_revenue",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "data_analytics_bi",
                "rationale": "PLTR Government rising → federal / classified AI demand.",
            },
            {
                "series_key": "ibm_software_revenue",
                "metric": "yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "open_source_commercialization",
                "rationale": "IBM Software rising → OpenShift / watsonx sovereign stack.",
            },
            {
                "series_key": "cyber_resilience_saas",
                "metric": "yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "source_pack": "agent_governance_zt",
                "rationale": "Cyber-resilience SaaS rising → DSPM / data-control soft.",
            },
            {
                "series_key": "usaspending_sovereign_ai",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "rationale": (
                    "Federal sovereign-AI awards rising → compliance demand (soft)."
                ),
            },
        ],
        "notes": (
            "Forums + Kalshi + GitHub + wiki + transcripts chart-only. Differs "
            "from neoclouds GPU-rental and data_security ransomware scores."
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
            "due": {"weekdays": ["Wed"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": (
                "Weekly data sovereignty — FMP HPE/NTAP/NTNX + FedRAMP + "
                "USASpending + Kalshi + GitHub stars."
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
            "due": {"weekdays": ["Wed"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS}/latest.json",
            },
            "description": (
                "Weekly data-sovereignty forums (Arctic Shift sysadmin+"
                "cybersecurity+LocalLLaMA)."
            ),
        }
    )
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("schedule: upserted")
    print("done")


if __name__ == "__main__":
    main()
