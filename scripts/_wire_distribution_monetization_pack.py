#!/usr/bin/env python3
"""Wire AI '25: Distribution & Monetization pack + forums sidecar."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "AI '25: Distribution & Monetization"
SLUG = "ai-25-distribution-monetization"
GROUP = "AI"
GROUP_SLUG = "ai"
PACK = "distribution_monetization"
FORUMS = "distribution_monetization_forums"

SEAT = "seat_based_pricing"
ANTHROPIC = "anthropic_ecosystem"
COLLAB = "collaboration_work_mgmt"
OSC = "open_source_commercialization"
AI_RES = "ai_resilient_software"
BI = "data_analytics_bi"
CMP = "commerce_merchant_platforms"
DEVOPS = "devops_observability"

REUSE = [
    ("crm_sales_cloud_revenue", SEAT, "CRM Sales Cloud — SoR distribution"),
    ("crm_service_cloud_revenue", SEAT, "CRM Service Cloud"),
    ("crm_platform_revenue", SEAT, "CRM Platform"),
    ("crm_integration_analytics_revenue", SEAT, "CRM Integration & Analytics"),
    ("crm_marketing_commerce_revenue", SEAT, "CRM Marketing & Commerce"),
    ("crm_revenue", SEAT, "CRM total revenue"),
    ("now_digital_workflow_revenue", ANTHROPIC, "NOW Digital Workflow"),
    ("now_revenue", ANTHROPIC, "NOW total"),
    ("snow_product_revenue", ANTHROPIC, "SNOW Product / Cortex pipe"),
    ("intu_gbs_revenue", ANTHROPIC, "INTU Global Business Solutions"),
    ("msft_m365_commercial_revenue", COLLAB, "M365 Commercial — Copilot rail"),
    ("msft_server_cloud_revenue", OSC, "MSFT Server & cloud"),
    ("googl_cloud_revenue", OSC, "Google Cloud"),
    ("amzn_aws_revenue", OSC, "AWS"),
    ("orcl_cloud_revenue", AI_RES, "Oracle Cloud"),
    ("sap_cloud_revenue", BI, "SAP Cloud"),
    ("pltr_commercial_revenue", BI, "Palantir Commercial"),
    ("adbe_digital_media_revenue", SEAT, "Adobe Digital Media"),
    ("adbe_digital_experience", CMP, "Adobe Digital Experience"),
    ("shop_service_revenue", CMP, "Shopify Service — consumption"),
    ("shop_subscription_revenue", CMP, "Shopify Subscription"),
    ("wday_subscription_revenue", SEAT, "Workday subscription"),
    ("software_ipp_investment", AI_RES, "US software IPP investment"),
    ("box_revenue", COLLAB, "Box revenue"),
    ("net_revenue", DEVOPS, "Cloudflare revenue"),
]

TICKER_ATTS: dict[str, list[tuple[str, str]]] = {
    "CRM": [
        ("crm_sales_cloud_revenue", SEAT),
        ("crm_service_cloud_revenue", SEAT),
        ("crm_platform_revenue", SEAT),
        ("crm_revenue", SEAT),
    ],
    "NOW": [
        ("now_digital_workflow_revenue", ANTHROPIC),
        ("now_license_service_revenue", PACK),
        ("now_revenue", ANTHROPIC),
        ("usaspending_servicenow", PACK),
    ],
    "MSFT": [
        ("msft_m365_commercial_revenue", COLLAB),
        ("msft_server_cloud_revenue", OSC),
    ],
    "GOOGL": [("googl_cloud_revenue", OSC)],
    "AMZN": [("amzn_aws_revenue", OSC)],
    "HUBS": [
        ("hubs_subscription_revenue", PACK),
        ("hubs_service_revenue", PACK),
        ("hubs_subscription_share", PACK),
    ],
    "SHOP": [
        ("shop_service_revenue", CMP),
        ("shop_subscription_revenue", CMP),
    ],
    "SNOW": [("snow_product_revenue", ANTHROPIC)],
    "INTU": [("intu_gbs_revenue", ANTHROPIC)],
    "ORCL": [("orcl_cloud_revenue", AI_RES)],
    "SAP": [("sap_cloud_revenue", BI)],
    "PLTR": [("pltr_commercial_revenue", BI)],
    "ADBE": [
        ("adbe_digital_media_revenue", SEAT),
        ("adbe_digital_experience", CMP),
    ],
    "WDAY": [("wday_subscription_revenue", SEAT)],
    "NET": [
        ("net_total_revenue", PACK),
        ("github_stars_workers_sdk", PACK),
    ],
    "BOX": [("box_revenue", COLLAB)],
}

BOARD_RECIPES = [
    {
        "series_key": "crm_sales_cloud_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Salesforce Sales Cloud — core CRM rail where Agentforce distributes."
        ),
    },
    {
        "series_key": "now_license_service_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "ServiceNow license & service — workflow OS monetization after the "
            "Digital Workflow/ITOM split ended."
        ),
    },
    {
        "series_key": "msft_m365_commercial_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Microsoft 365 Commercial — primary Copilot distribution surface."
        ),
    },
    {
        "series_key": "googl_cloud_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": "Google Cloud — Gemini / agent platform distribution envelope.",
    },
    {
        "series_key": "amzn_aws_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": "AWS — Bedrock / Amazon Q enterprise distribution envelope.",
    },
    {
        "series_key": "shop_service_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Shopify Service — payments/merchant solutions vs seat-like "
            "subscription (consumption tilt)."
        ),
    },
    {
        "series_key": "hubs_subscription_share",
        "metric": "raw",
        "chart_type": "line",
        "section": "primary",
        "why_it_matters": (
            "HubSpot subscription share — seat-heavy vs services mix as agents land."
        ),
    },
    {
        "series_key": "dm_transcript_keywords",
        "metric": "raw",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Agentforce / Copilot / Now Assist / consumption lexicon on theme calls."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Salesforce clouds by name",
        "series_keys": [
            "crm_sales_cloud_revenue",
            "crm_service_cloud_revenue",
            "crm_platform_revenue",
            "crm_marketing_commerce_revenue",
            "crm_integration_analytics_revenue",
        ],
        "section": "more",
        "why_it_matters": "Which CRM cloud is capturing Agentforce-adjacent spend.",
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "HubSpot subscription vs service",
        "series_keys": ["hubs_subscription_revenue", "hubs_service_revenue"],
        "sum_series_key": "hubs_subscription_service_revenue",
        "section": "more",
        "why_it_matters": "Seat vs services mix at a mid-market CRM gatekeeper.",
    },
    {
        "series_key": "snow_product_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Snowflake Product — Cortex / AI credit consumption pipe.",
    },
    {
        "series_key": "intu_gbs_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Intuit GBS — Assist / consumption model on SMB rails.",
    },
    {
        "series_key": "orcl_cloud_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Oracle Cloud — ERP/system-of-record AI distribution.",
    },
    {
        "series_key": "sap_cloud_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "SAP Cloud — Joule / autonomous enterprise migration.",
    },
    {
        "series_key": "pltr_commercial_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Palantir Commercial — AIP enterprise distribution.",
    },
    {
        "series_key": "software_ipp_investment",
        "metric": "yoy_pct",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "US business software investment — enterprise spend envelope.",
    },
    {
        "series_key": "usaspending_servicenow",
        "metric": "m3_avg_yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Federal ServiceNow awards — gov workflow distribution.",
    },
    {
        "series_key": "github_stars_workers_sdk",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Workers SDK stars — developer pull for NET edge AI.",
    },
    {
        "series_key": "dm_agent_monetization_category_posts",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "Agentforce / Copilot / consumption category talk — standalone."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Named AI distribution mentions",
        "series_keys": [
            "dm_agentforce_mentions",
            "dm_now_assist_mentions",
            "dm_copilot_mentions",
            "dm_cortex_mentions",
            "dm_consumption_pricing_mentions",
        ],
        "sum_series_key": "dm_named_product_posts",
        "section": "forum",
        "why_it_matters": "Share of voice across agent products and pricing talk.",
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Community volume by sub",
        "series_keys": [
            "dm_salesforce_posts",
            "dm_servicenow_posts",
            "dm_sysadmin_posts",
        ],
        "sum_series_key": "dm_community_posts",
        "section": "forum",
        "why_it_matters": "r/salesforce + servicenow + sysadmin weekly volume.",
    },
    {
        "series_key": "dm_tools_sentiment",
        "metric": "raw",
        "chart_type": "line",
        "section": "forum",
        "why_it_matters": "Polarity over posts hitting named distribution products.",
    },
]

SCORE = {
    "theme": THEME,
    "theme_slug": SLUG,
    "score_id": "distribution_monetization_backdrop",
    "label": "Distribution & monetization backdrop",
    "pack": PACK,
    "status": "active",
    "signal": {
        "yoy_clip_pct": 25.0,
        "exclude_incomplete_month": True,
        "history_smooth_months": 3,
        "note": (
            "CRM Sales + NOW license/service + M365 Commercial + Google Cloud + "
            "AWS + SHOP Service + HUBS service + software IPP as positives."
        ),
    },
    "components": [
        {
            "series_key": "crm_sales_cloud_revenue",
            "metric": "yoy_pct",
            "weight": 0.16,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": SEAT,
            "rationale": "Salesforce Sales Cloud — Agentforce distribution rail.",
        },
        {
            "series_key": "now_license_service_revenue",
            "metric": "yoy_pct",
            "weight": 0.14,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "ServiceNow license & service — workflow OS monetization.",
        },
        {
            "series_key": "msft_m365_commercial_revenue",
            "metric": "yoy_pct",
            "weight": 0.14,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": COLLAB,
            "rationale": "M365 Commercial — Copilot distribution surface.",
        },
        {
            "series_key": "googl_cloud_revenue",
            "metric": "yoy_pct",
            "weight": 0.12,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": OSC,
            "rationale": "Google Cloud — Gemini/agent platform envelope.",
        },
        {
            "series_key": "amzn_aws_revenue",
            "metric": "yoy_pct",
            "weight": 0.12,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": OSC,
            "rationale": "AWS — Bedrock / Amazon Q distribution envelope.",
        },
        {
            "series_key": "shop_service_revenue",
            "metric": "yoy_pct",
            "weight": 0.1,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": CMP,
            "rationale": "Shopify Service — consumption/merchant monetization.",
        },
        {
            "series_key": "software_ipp_investment",
            "metric": "yoy_pct",
            "weight": 0.08,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": AI_RES,
            "rationale": "US software IPP — enterprise software spend envelope.",
        },
        {
            "series_key": "snow_product_revenue",
            "metric": "yoy_pct",
            "weight": 0.07,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": ANTHROPIC,
            "rationale": "Snowflake Product — Cortex credit consumption.",
        },
        {
            "series_key": "hubs_service_revenue",
            "metric": "yoy_pct",
            "weight": 0.07,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "HubSpot service — onboarding/services attach beside seats.",
        },
    ],
    "notes": (
        "Multi-pack: CRM via seat_based_pricing; M365 via collaboration; "
        "GOOGL/AMZN via open_source_commercialization; SHOP via commerce; "
        "SNOW via anthropic_ecosystem; software IPP via ai_resilient. "
        "Forums/wiki/transcripts/USASpending/GitHub chart-only. Differs from "
        "seat_based (seats), MDP (models), anthropic_ecosystem (Anthropic)."
    ),
    "summary": (
        "Blends Salesforce Sales Cloud, ServiceNow license & service, M365 "
        "Commercial, Google Cloud, AWS, Shopify Service, HubSpot service, "
        "Snowflake Product, and software IPP as positives. Rising score = "
        "gatekeeper distribution monetization accelerating."
    ),
}


def _upsert_datasets(catalog: dict, pack: str) -> int:
    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text())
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
                "status": "pull",
                "license": "free",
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
    return len(new_ds)


def _add_att(
    att: dict,
    existing: set,
    *,
    series_key: str,
    pack: str,
    scope: str = "theme",
    ticker: str | None = None,
) -> bool:
    key = (SLUG, series_key, ticker, scope)
    if key in existing:
        return False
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
    existing.add(key)
    return True


def main() -> None:
    notes = (
        "v1: HUBS sub/service mix + NOW license lump + transcripts + "
        "USASpending ServiceNow + Workers SDK stars + wiki. Attaches CRM "
        "clouds, NOW Digital Workflow, M365 Commercial, GOOGL/AMZN/ORCL/SAP "
        "cloud, SNOW Product, INTU GBS, SHOP service/sub, ADBE, WDAY, PLTR, "
        "software IPP. Forums: r/salesforce+servicenow+sysadmin. Differs from "
        "seat_based, MDP, and anthropic_ecosystem."
    )
    pack_list = [
        PACK,
        FORUMS,
        SEAT,
        ANTHROPIC,
        COLLAB,
        OSC,
        AI_RES,
        BI,
        CMP,
        DEVOPS,
    ]

    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    found = False
    for t in themes["themes"]:
        if t.get("theme_slug") == SLUG:
            found = True
            packs = list(t.get("packs") or [])
            for p in pack_list:
                if p not in packs:
                    packs.append(p)
            t["packs"] = packs
            t["notes"] = notes
            t["theme"] = THEME
            t["group"] = GROUP
            t["group_slug"] = GROUP_SLUG
            t["status"] = "active"
            t["stockthemes"] = True
    if not found:
        themes["themes"].append(
            {
                "theme": THEME,
                "theme_slug": SLUG,
                "group": GROUP,
                "group_slug": GROUP_SLUG,
                "status": "active",
                "stockthemes": True,
                "packs": pack_list,
                "notes": notes,
            }
        )
        print("themes: added")
    else:
        print("themes: exists (packs refreshed)")
    themes_path.write_text(json.dumps(themes, indent=2) + "\n")

    catalog = json.loads((ROOT / "config" / f"{PACK}_catalog.json").read_text())
    fcatalog = json.loads((ROOT / "config" / f"{FORUMS}_catalog.json").read_text())
    print("datasets pack:", _upsert_datasets(catalog, PACK))
    print("datasets forums:", _upsert_datasets(fcatalog, FORUMS))

    att_path = ROOT / "config" / "series_attachments.json"
    att = json.loads(att_path.read_text())
    existing = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in att.get("attachments") or []
    }
    n_att = 0
    for s in catalog.get("series") or []:
        if _add_att(att, existing, series_key=s["key"], pack=PACK):
            n_att += 1
    for s in fcatalog.get("series") or []:
        if _add_att(att, existing, series_key=s["key"], pack=FORUMS):
            n_att += 1
    for series_key, pack, _note in REUSE:
        if _add_att(att, existing, series_key=series_key, pack=pack):
            n_att += 1
    for ticker, keys in TICKER_ATTS.items():
        for series_key, pack in keys:
            if _add_att(
                att,
                existing,
                series_key=series_key,
                pack=pack,
                scope="ticker",
                ticker=ticker,
            ):
                n_att += 1
    att_path.write_text(json.dumps(att, indent=2) + "\n")
    print("attachments added", n_att)

    boards_path = ROOT / "config" / "default_boards.json"
    boards = json.loads(boards_path.read_text())
    board = {
        "scope": "theme",
        "theme": THEME,
        "theme_slug": SLUG,
        "ticker": None,
        "recipes": BOARD_RECIPES,
    }
    replaced = False
    boards_list = list(boards.get("boards") or [])
    for i, b in enumerate(boards_list):
        if b.get("theme_slug") == SLUG and b.get("scope") == "theme":
            boards_list[i] = board
            replaced = True
            break
    if not replaced:
        boards_list.append(board)
    for ticker, keys in (
        ("CRM", ["crm_sales_cloud_revenue", "crm_service_cloud_revenue"]),
        ("NOW", ["now_license_service_revenue", "usaspending_servicenow"]),
        ("MSFT", ["msft_m365_commercial_revenue"]),
        ("HUBS", ["hubs_subscription_share", "hubs_subscription_revenue"]),
        ("SHOP", ["shop_service_revenue", "shop_subscription_revenue"]),
        ("NET", ["net_total_revenue", "github_stars_workers_sdk"]),
    ):
        recipes = [
            {
                "series_key": k,
                "metric": "raw" if "share" in k or "github" in k or "usaspending" in k else "yoy_pct",
                "chart_type": "line" if "share" in k or "github" in k else "bar",
                "section": "primary",
            }
            for k in keys
        ]
        tb = {
            "scope": "ticker",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "recipes": recipes,
        }
        treplaced = False
        for i, b in enumerate(boards_list):
            if (
                b.get("theme_slug") == SLUG
                and b.get("scope") == "ticker"
                and b.get("ticker") == ticker
            ):
                boards_list[i] = tb
                treplaced = True
                break
        if not treplaced:
            boards_list.append(tb)
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards:", "replaced" if replaced else "added", "+ ticker boards")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    themes_scores = scores.setdefault("themes", [])
    s_replaced = False
    for i, t in enumerate(themes_scores):
        if t.get("theme_slug") == SLUG:
            themes_scores[i] = SCORE
            s_replaced = True
            break
    if not s_replaced:
        themes_scores.append(SCORE)
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("scores:", "replaced" if s_replaced else "added")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = sched.get("packs") or []
    for pack_id, weekday, desc in (
        (
            PACK,
            "Tue",
            "Distribution & Monetization — HUBS mix + NOW lump + transcripts + "
            "USASpending + Workers stars. Soft-fail wiki OK.",
        ),
        (
            FORUMS,
            "Sun",
            "Distribution & Monetization forums — salesforce+servicenow+sysadmin "
            "Agentforce/Copilot/consumption lexicon.",
        ),
    ):
        if any(p.get("id") == pack_id for p in packs):
            print("schedule: exists", pack_id)
            continue
        packs.append(
            {
                "id": pack_id,
                "job": f"jobs/{pack_id}.py",
                "enabled": True,
                "hosts": ["vps", "any"],
                "cadence": "weekly",
                "due": {"weekdays": [weekday], "max_age_days": 8},
                "freshness": {
                    "r2_key": f"themedata/{pack_id}/metrics_latest.json",
                    "as_of_field": "as_of",
                    "local_relative": f"data/{pack_id}/latest.json",
                },
                "description": desc,
            }
        )
        print("schedule: added", pack_id)
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")


if __name__ == "__main__":
    main()
