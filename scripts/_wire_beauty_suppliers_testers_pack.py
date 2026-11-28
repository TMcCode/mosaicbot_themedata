#!/usr/bin/env python3
"""One-shot wire: themes / datasets / attachments / boards / scores / schedule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Beauty '26: Beauty Suppliers & Testers"
SLUG = "beauty-26-beauty-suppliers-testers"
GROUP = "Beauty"
GROUP_SLUG = "beauty"
PACK = "beauty_suppliers_testers"
FORUMS = "beauty_suppliers_testers_forums"

REUSE = [
    (
        "toilet_preparations_ppi",
        "beauty_prestige",
        "Reuse toilet-prep PPI — supplier COGS / pricing pressure",
    ),
    (
        "china_beauty_export_value",
        "beauty_prestige",
        "Reuse China HS 3304 exports — K-beauty / ODM throughput backdrop",
    ),
    (
        "health_personal_care_retail_sales",
        "beauty_prestige",
        "Reuse US personal-care retail — soft finished-goods demand backdrop",
    ),
    (
        "cosmetics_cpi",
        "beauty_prestige",
        "Reuse cosmetics CPI — soft ASP backdrop (low score weight)",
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
                "packs": [PACK, FORUMS, "beauty_prestige"],
                "notes": (
                    "Upstream B2B: ATR Beauty + ASH PC&H + SXT Personal Care, "
                    "fragrance majors (GIVN/SY1/CRDA), Eurofins + Intercos, "
                    "Census HS 330290, openFDA cosmetic AEs, transcripts, wiki. "
                    "Reuses prestige PPI / China exports / soft retail·CPI. "
                    "Differs from prestige (brand/retail/finished HS 3304). "
                    "Kalshi PFAS/animal-testing markets not listed yet."
                ),
            }
        )
        themes_path.write_text(json.dumps(themes, indent=2) + "\n")
        print("themes: added")
    else:
        # ensure packs list includes ours
        for t in themes["themes"]:
            if t.get("theme_slug") == SLUG:
                packs = list(t.get("packs") or [])
                for p in (PACK, FORUMS, "beauty_prestige"):
                    if p not in packs:
                        packs.append(p)
                t["packs"] = packs
        themes_path.write_text(json.dumps(themes, indent=2) + "\n")
        print("themes: exists (packs refreshed)")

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
    for series_key, pack, note in REUSE:
        if add_att(series_key=series_key, pack=pack, note=note):
            n_att += 1

    ticker_map = {
        "ATR": ["atr_beauty_revenue"],
        "ASH": ["ash_personal_care_household_revenue"],
        "SXT": ["sxt_personal_care_revenue"],
        "ERF.PA": ["eurofins_revenue"],
        "GIVN.SW": ["givaudan_revenue_bst"],
        "SY1.DE": ["symrise_revenue"],
        "CRDA.L": ["croda_revenue"],
        "ICOS.MI": ["intercos_revenue"],
        "IFF": ["iff_revenue"],
        "192820.KS": ["cosmax_revenue"],
        "161890.KS": ["kolmar_korea_revenue"],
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
                    "display_name": "Beauty supplier personal-care mix",
                    "series_keys": [
                        "atr_beauty_revenue",
                        "ash_personal_care_household_revenue",
                        "sxt_personal_care_revenue",
                    ],
                    "sum_series_key": "personal_care_supplier_mix",
                    "section": "primary",
                    "why_it_matters": (
                        "Aptar Beauty packaging + Ashland PC&H ingredients + "
                        "Sensient Personal Care — the public FMP segment spine "
                        "for upstream beauty suppliers."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Fragrance & specialty ingredients majors",
                    "series_keys": [
                        "givaudan_revenue_bst",
                        "symrise_revenue",
                        "iff_revenue",
                        "croda_revenue",
                    ],
                    "sum_series_key": "fragrance_majors_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Givaudan + Symrise + IFF + Croda track premium fragrance and "
                        "specialty-actives complexity (no FMP beauty segments)."
                    ),
                },
                {
                    "series_key": "eurofins_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Eurofins is the listed testing/lab umbrella — safety and "
                        "claims substantiation demand (use ERF.PA, not Enerplus)."
                    ),
                },
                {
                    "series_key": "intercos_revenue",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Intercos is a pure color-cosmetics ODM — outsourcing "
                        "intensity without brand-equity noise."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "K-beauty ODM revenue",
                    "series_keys": [
                        "cosmax_revenue",
                        "kolmar_korea_revenue",
                    ],
                    "sum_series_key": "korea_beauty_odm_revenue",
                    "section": "primary",
                    "why_it_matters": (
                        "Cosmax and Kolmar Korea are the contract manufacturers "
                        "behind K-beauty export volume."
                    ),
                },
                {
                    "series_key": "fragrance_compound_import_value",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Census HS 330290 odoriferous mixtures — upstream fragrance "
                        "inputs (vs prestige finished HS 3304)."
                    ),
                },
                {
                    "series_key": "fragrance_compound_import_kg",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Kilograms of HS 330290, so a dollar move can be split "
                        "into volume versus price."
                    ),
                },
                {
                    "series_key": "essential_oil_import_value",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Census HS 3301 essential oils — feedstock under the "
                        "330290 compound step."
                    ),
                },
                {
                    "series_key": "essential_oil_import_kg",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Essential-oil kilograms, paired with the dollar series."
                    ),
                },
                {
                    "series_key": "openfda_cosmetic_ae_monthly",
                    "metric": "m3_avg",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Rising FDA cosmetic adverse-event reports signal safety "
                        "scrutiny that feeds independent testing demand."
                    ),
                },
                {
                    "series_key": "toilet_preparations_ppi",
                    "metric": "yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Toilet-prep PPI (reused) — supplier COGS / margin pressure."
                    ),
                },
                {
                    "series_key": "china_beauty_export_value",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "China beauty exports (reused) — K-beauty / ODM throughput "
                        "backdrop for contract manufacturing."
                    ),
                },
                {
                    "series_key": "bst_transcript_keywords",
                    "metric": "raw",
                    "chart_type": "bar",
                    "section": "primary",
                    "why_it_matters": (
                        "Earnings-call hits on MoCRA / PFAS / ODM / clean beauty / "
                        "testing track regulatory and outsourcing narrative."
                    ),
                },
                {
                    "series_key": "bst_ingredient_safety_mentions",
                    "metric": "wma4",
                    "chart_type": "bar",
                    "section": "forum",
                    "why_it_matters": (
                        "Forum ingredient/safety/testing talk — consumer scrutiny "
                        "that pulls through to labs and reformulation."
                    ),
                },
                {
                    "chart_type": "stacked_bar",
                    "metric": "raw",
                    "display_name": "Beauty forum community volume",
                    "series_keys": [
                        "bst_skincareaddiction_posts",
                        "bst_asianbeauty_posts",
                        "bst_indiemakeup_posts",
                    ],
                    "sum_series_key": "bst_community_volume",
                    "section": "forum",
                    "why_it_matters": (
                        "SkincareAddiction + AsianBeauty + IndieMakeup volume — "
                        "community intensity (not prestige brand stack)."
                    ),
                },
                {
                    "series_key": "health_personal_care_retail_sales",
                    "metric": "m3_avg_yoy_pct",
                    "chart_type": "bar",
                    "section": "other",
                    "why_it_matters": (
                        "US personal-care retail (reused, soft) — finished-goods "
                        "demand backdrop for supplier order books."
                    ),
                },
            ],
        }
    )
    boards["boards"] = boards_list
    boards_path.write_text(json.dumps(boards, indent=2) + "\n")
    print("boards: theme board written")

    scores_path = ROOT / "config" / "theme_scores.json"
    scores = json.loads(scores_path.read_text())
    recipes = [
        r
        for r in (scores.get("themes") or [])
        if r.get("theme_slug") != SLUG
    ]
    recipes.append(
        {
            "theme": THEME,
            "theme_slug": SLUG,
            "pack": PACK,
            "status": "active",
            "signal": {"yoy_clip_pct": 10, "exclude_incomplete_month": True},
            "components": [
                {
                    "series_key": "personal_care_supplier_mix",
                    "metric": "yoy_pct",
                    "weight": 1.5,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "fragrance_majors_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.2,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "eurofins_revenue",
                    "metric": "yoy_pct",
                    "weight": 1.0,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "intercos_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.8,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "korea_beauty_odm_revenue",
                    "metric": "yoy_pct",
                    "weight": 0.8,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "essential_oil_import_value",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.45,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "fragrance_compound_import_value",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.7,
                    "polarity": 1,
                    "enabled": True,
                },
                {
                    "series_key": "openfda_cosmetic_ae_monthly",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.5,
                    "polarity": 1,
                    "enabled": True,
                    "notes": "AE heat → testing demand (not brand quality).",
                },
                {
                    "series_key": "toilet_preparations_ppi",
                    "metric": "yoy_pct",
                    "weight": 0.4,
                    "polarity": -1,
                    "enabled": True,
                    "source_pack": "beauty_prestige",
                },
                {
                    "series_key": "china_beauty_export_value",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.45,
                    "polarity": 1,
                    "enabled": True,
                    "source_pack": "beauty_prestige",
                },
                {
                    "series_key": "health_personal_care_retail_sales",
                    "metric": "m3_avg_yoy_pct",
                    "weight": 0.25,
                    "polarity": 1,
                    "enabled": True,
                    "source_pack": "beauty_prestige",
                },
            ],
        }
    )
    scores["themes"] = recipes
    scores_path.write_text(json.dumps(scores, indent=2) + "\n")
    print("theme_scores: recipe written")

    sched_path = ROOT / "config" / "update_schedule.json"
    sched = json.loads(sched_path.read_text())
    packs = sched.get("packs") or []
    ids_sched = {p.get("id") for p in packs}
    for pid, job, weekdays, desc in (
        (
            PACK,
            f"jobs/{PACK}.py",
            ["Wed"],
            "Beauty suppliers/testers — FMP segments + HS 330290 + openFDA + wiki.",
        ),
        (
            FORUMS,
            f"jobs/{FORUMS}.py",
            ["Sun"],
            "Weekly Arctic Shift suppliers/testers forums. Soft-fail OK.",
        ),
    ):
        if pid in ids_sched:
            continue
        packs.append(
            {
                "id": pid,
                "job": job,
                "enabled": True,
                "hosts": ["vps", "any"],
                "cadence": "weekly",
                "due": {"weekdays": weekdays, "max_age_days": 8},
                "freshness": {
                    "r2_key": f"themedata/{pid}/metrics_latest.json",
                    "as_of_field": "as_of",
                    "local_relative": f"data/{pid}/latest.json",
                },
                "description": desc,
            }
        )
        print("schedule: added", pid)
    sched["packs"] = packs
    sched_path.write_text(json.dumps(sched, indent=2) + "\n")
    print("done")


if __name__ == "__main__":
    main()
