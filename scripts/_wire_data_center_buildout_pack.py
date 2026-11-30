#!/usr/bin/env python3
"""Wire AI '25: Data Center Buildout pack + forums sidecar."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "AI '25: Data Center Buildout"
SLUG = "ai-25-data-center-buildout"
GROUP = "AI"
GROUP_SLUG = "ai"
PACK = "data_center_buildout"
FORUMS = "data_center_buildout_forums"
AEC = "aec_software"
OPTICAL = "optical_fiber"
LDES = "ldes"
CAC = "chinese_ai_compute"
NEOCLOUDS = "neoclouds"

# Attach, do not republish.
REUSE = [
    ("hyperscaler_capex", OPTICAL, "Reuse hyperscaler CapEx demand backdrop"),
    ("vip_manufacturing", AEC, "Reuse Census VIP manufacturing construction"),
    ("vip_power", AEC, "Reuse Census VIP power construction"),
    ("construction_jolts_openings", AEC, "Reuse JOLTS construction openings"),
    ("kalshi_datacenter_construction_90b", AEC, "Reuse Kalshi US DC spend ≥$90B"),
    ("fred_transformer_ppi", LDES, "Reuse transformer PPI bottleneck"),
    ("kalshi_dc_ratepayer_power_cost", LDES, "Reuse Kalshi DC ratepayer power cost"),
    ("gds_revenue", CAC, "Reuse GDS wholesale IDC (CN AIDC adjacency)"),
    ("vnet_revenue", CAC, "Reuse VNET wholesale IDC"),
    ("apld_revenue", NEOCLOUDS, "Reuse Applied Digital revenue (US DC host)"),
    ("apld_capex", NEOCLOUDS, "Reuse Applied Digital CapEx"),
    ("kalshi_dc_ratepayer_jul2027", NEOCLOUDS, "Reuse Kalshi DC ratepayer Jul 2027"),
    ("kalshi_ercot_peak_demand", NEOCLOUDS, "Reuse Kalshi ERCOT peak demand"),
]

TICKER_ATTS: dict[str, list[tuple[str, str]]] = {
    "STRL": [("strl_einfrastructure_revenue", PACK)],
    "FIX": [
        ("fix_mechanical_revenue", PACK),
        ("fix_electrical_revenue", PACK),
        ("fix_mech_elec_revenue", PACK),
    ],
    "EME": [
        ("eme_mechanical_revenue", PACK),
        ("eme_electrical_revenue", PACK),
        ("eme_trade_revenue", PACK),
    ],
    "MTZ": [("mtz_cei_revenue", PACK)],
    "J": [("j_advanced_facilities_revenue", PACK)],
    "IESC": [("iesc_infrastructure_revenue", PACK)],
    "PWR": [("pwr_electric_power_revenue", PACK)],
    "EQIX": [
        ("eqix_recurring_revenue", PACK),
        ("eqix_americas_revenue", PACK),
        ("eqix_capex", PACK),
    ],
    "DLR": [("dlr_revenue", PACK), ("dlr_capex", PACK)],
    "ACM": [("acm_revenue", PACK)],
    "FLR": [("flr_urban_solutions_revenue", PACK)],
    "PRIM": [("prim_energy_revenue", PACK)],
    "TSSI": [("tssi_systems_integration_revenue", PACK)],
    "APLD": [("apld_revenue", NEOCLOUDS), ("apld_capex", NEOCLOUDS)],
    "GDS": [("gds_revenue", CAC)],
    "VNET": [("vnet_revenue", CAC)],
}

BOARD_RECIPES = [
    {
        "series_key": "fix_mech_elec_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "FIX mech+elec — cooling + power dollar content is the densification print."
        ),
    },
    {
        "series_key": "eme_trade_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": "EME US mech+elec trades — parallel specialty content.",
    },
    {
        "series_key": "us_dc_einfrastructure_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "STRL E-Infra + MTZ CE&I + Jacobs I&AF — specialty campus / advanced "
            "facilities stack."
        ),
    },
    {
        "series_key": "hyperscaler_capex",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Hyperscaler CapEx — primary demand driver for US physical build."
        ),
    },
    {
        "series_key": "us_colo_capex",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": "EQIX+DLR CapEx — colo capacity build intensity.",
    },
    {
        "series_key": "strl_einfrastructure_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Sterling E-Infrastructure — clearest pure DC/campus specialty print."
        ),
    },
    {
        "series_key": "pwr_electric_power_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Quanta Electric Power Infrastructure — grid / interconnect adjacency."
        ),
    },
    {
        "series_key": "vip_manufacturing",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Census VIP manufacturing — factory/campus put-in-place pulse."
        ),
    },
    {
        "series_key": "fred_transformer_ppi",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "primary",
        "why_it_matters": (
            "Transformer PPI — equipment bottleneck cost / lead-time proxy."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Specialty trades by name (FIX+EME)",
        "series_keys": [
            "fix_mechanical_revenue",
            "fix_electrical_revenue",
            "eme_mechanical_revenue",
            "eme_electrical_revenue",
        ],
        "sum_series_key": "us_dc_specialty_trade_revenue",
        "section": "more",
        "why_it_matters": "Which trade is capturing densification spend.",
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "E-infra / advanced facilities by name",
        "series_keys": [
            "strl_einfrastructure_revenue",
            "mtz_cei_revenue",
            "j_advanced_facilities_revenue",
        ],
        "sum_series_key": "us_dc_einfrastructure_revenue",
        "section": "more",
        "why_it_matters": "Campus specialty share of voice.",
    },
    {
        "series_key": "eqix_recurring_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Equinix recurring — colo utilization / pricing power.",
    },
    {
        "series_key": "construction_jolts_openings",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "JOLTS construction openings — craft labor demand tightness.",
    },
    {
        "series_key": "construction_employment",
        "metric": "m3_avg_yoy_pct",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Construction payrolls — labor capacity for campus builds.",
    },
    {
        "series_key": "construction_avg_hourly_earnings",
        "metric": "m3_avg_yoy_pct",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Construction AHE — wage inflation → GMP margin squeeze.",
    },
    {
        "series_key": "vip_power",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Census VIP power construction — grid / generation put-in-place.",
    },
    {
        "series_key": "kalshi_datacenter_construction_90b",
        "metric": "raw",
        "chart_type": "line",
        "section": "more",
        "why_it_matters": "Odds US DC construction ≥$90B — narrative confidence.",
    },
    {
        "series_key": "apld_revenue",
        "metric": "yoy_pct",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": "Applied Digital revenue — US powered-shell / HPC host monetization.",
    },
    {
        "series_key": "dcb_transcript_keywords",
        "metric": "raw",
        "chart_type": "bar",
        "section": "more",
        "why_it_matters": (
            "E&C / colo call lexicon (hyperscale, CDU, transformer, backlog)."
        ),
    },
    {
        "series_key": "dcb_bottleneck_category_posts",
        "metric": "wma4",
        "chart_type": "bar",
        "section": "forum",
        "why_it_matters": (
            "Interconnect / transformer / labor bottleneck talk — standalone, "
            "not stacked into community volume."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Named DC buildout mentions",
        "series_keys": [
            "dcb_equinix_mentions",
            "dcb_quanta_mentions",
            "dcb_cdu_mentions",
            "dcb_transformer_mentions",
            "dcb_ibew_mentions",
        ],
        "sum_series_key": "dcb_named_product_posts",
        "section": "forum",
        "why_it_matters": (
            "Share of voice across colo, grid EPC, cooling, transformers, labor."
        ),
    },
    {
        "chart_type": "stacked_bar",
        "metric": "raw",
        "display_name": "Community volume by sub",
        "series_keys": [
            "dcb_datacenter_posts",
            "dcb_ibew_posts",
            "dcb_electricians_posts",
        ],
        "sum_series_key": "dcb_community_posts",
        "section": "forum",
        "why_it_matters": "r/datacenter + ibew + electricians weekly volume.",
    },
    {
        "series_key": "dcb_tools_sentiment",
        "metric": "raw",
        "chart_type": "line",
        "section": "forum",
        "why_it_matters": (
            "Combined polarity over unique posts hitting named buildout products/labor."
        ),
    },
]

SCORE = {
    "theme": THEME,
    "theme_slug": SLUG,
    "score_id": "data_center_buildout_backdrop",
    "label": "Data center buildout backdrop",
    "pack": PACK,
    "status": "active",
    "signal": {
        "yoy_clip_pct": 25.0,
        "exclude_incomplete_month": True,
        "history_smooth_months": 3,
        "note": (
            "Specialty trades + e-infra + colo CapEx + hyperscaler CapEx + VIP "
            "mfg + transformer PPI as positives; construction AHE as wage drag; "
            "Kalshi $90B as narrative confirmation."
        ),
    },
    "components": [
        {
            "series_key": "fix_mech_elec_revenue",
            "metric": "yoy_pct",
            "weight": 0.12,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "FIX mech+elec — cooling/power trade densification.",
        },
        {
            "series_key": "eme_trade_revenue",
            "metric": "yoy_pct",
            "weight": 0.08,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "EME US mech+elec trades — parallel densification print.",
        },
        {
            "series_key": "us_dc_einfrastructure_revenue",
            "metric": "yoy_pct",
            "weight": 0.18,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "STRL+MTZ+J advanced facilities / e-infra stack.",
        },
        {
            "series_key": "hyperscaler_capex",
            "metric": "yoy_pct",
            "weight": 0.15,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": OPTICAL,
            "rationale": "Hyperscaler CapEx — primary demand driver.",
        },
        {
            "series_key": "us_colo_capex",
            "metric": "yoy_pct",
            "weight": 0.12,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "EQIX+DLR CapEx — colo build intensity.",
        },
        {
            "series_key": "vip_manufacturing",
            "metric": "yoy_pct",
            "weight": 0.1,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": AEC,
            "rationale": "VIP manufacturing put-in-place.",
        },
        {
            "series_key": "pwr_electric_power_revenue",
            "metric": "yoy_pct",
            "weight": 0.08,
            "polarity": 1.0,
            "enabled": True,
            "rationale": "Quanta electric power — grid/interconnect adjacency.",
        },
        {
            "series_key": "fred_transformer_ppi",
            "metric": "yoy_pct",
            "weight": 0.07,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": LDES,
            "rationale": "Transformer PPI — bottleneck cost/lead-time (tightness).",
        },
        {
            "series_key": "construction_jolts_openings",
            "metric": "yoy_pct",
            "weight": 0.05,
            "polarity": 1.0,
            "enabled": True,
            "source_pack": AEC,
            "rationale": "JOLTS openings — craft demand tightness.",
        },
        {
            "series_key": "construction_avg_hourly_earnings",
            "metric": "m3_avg_yoy_pct",
            "weight": 0.05,
            "polarity": -1.0,
            "enabled": True,
            "rationale": "Wage inflation → GMP margin squeeze (bear).",
        },
    ],
    "notes": (
        "Multi-pack: hyperscaler CapEx via optical_fiber; VIP/JOLTS via "
        "aec_software; transformer PPI via ldes. Forums/wiki/transcripts/"
        "Kalshi chart-only. Differs from neoclouds (GPU rental) and Chinese "
        "AI Compute (CN IDC/optics) — this is US physical build."
    ),
    "summary": (
        "Blends specialty E&C trades, e-infra stack, colo CapEx, hyperscaler CapEx + VIP manufacturing + transformer PPI + JOLTS as positives; construction AHE as wage drag. Rising score = physical build activity outrunning labor-cost pressure."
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
        "v1: Specialty E&C (STRL/FIX/EME/MTZ/J/IESC/PWR) + EQIX recurring/geo + "
        "colo CapEx (EQIX+DLR) + construction emp/AHE + wiki + transcripts. "
        "Reuses hyperscaler CapEx, VIP mfg/power, JOLTS, Kalshi DC $90B, "
        "transformer PPI, GDS/VNET, APLD, ratepayer/ERCOT Kalshi. Forums: "
        "r/datacenter+ibew+electricians CDU/transformer/IBEW lexicon. Differs "
        "from neoclouds (GPU rental) and Chinese AI Compute (CN stack)."
    )

    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    pack_list = [PACK, FORUMS, AEC, OPTICAL, LDES, CAC, NEOCLOUDS]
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
        ("STRL", ["strl_einfrastructure_revenue"]),
        ("FIX", ["fix_mechanical_revenue", "fix_electrical_revenue"]),
        ("EME", ["eme_mechanical_revenue", "eme_electrical_revenue"]),
        ("EQIX", ["eqix_recurring_revenue", "eqix_capex"]),
        ("PWR", ["pwr_electric_power_revenue"]),
        ("APLD", ["apld_revenue", "apld_capex"]),
    ):
        recipes = [
            {
                "series_key": k,
                "metric": "yoy_pct",
                "chart_type": "bar",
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
            "Wed",
            "Data Center Buildout — specialty E&C + colo CapEx + emp/AHE + "
            "transcripts. Soft-fail wiki OK.",
        ),
        (
            FORUMS,
            "Sun",
            "Data Center Buildout forums — datacenter+ibew+electricians "
            "CDU/transformer/IBEW lexicon.",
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
