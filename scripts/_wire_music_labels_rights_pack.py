#!/usr/bin/env python3
"""Wire Music '26: Record Labels, Management & Rights pack + forums into repo configs and R2."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from lib import r2 as r2lib

THEME = "Music '26: Record Labels, Management & Rights"
SLUG = "music-26-record-labels-management-rights"
GROUP = "Music"
GROUP_SLUG = "music"
PACK = "music_labels_rights"
FORUMS_PACK = "music_labels_rights_forums"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p: Path, obj):
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def wire_themes():
    p = ROOT / "config" / "themes.json"
    d = _load(p)
    items = d["themes"] if isinstance(d, dict) and "themes" in d else d
    entry = {
        "theme": THEME,
        "theme_slug": SLUG,
        "group": GROUP,
        "group_slug": GROUP_SLUG,
        "status": "active",
        "stockthemes": True,
        "packs": [PACK, FORUMS_PACK],
        "notes": (
            "v1: WMG Recorded+Publishing spine; UMG/RSVR totals; K-pop stack "
            "(HYBE/JYP/SM/YG); India catalog (Saregama/Tips); Avex; Spotify DSP "
            "proxy; Kalshi Spotify MAU>820M + Premium price hike; wiki rights/AI/"
            "Weverse basket; transcript keywords. Forums: r/musicindustry, "
            "r/WeAreTheMusicMakers, r/kpop. Excluded: SONY (no music segment), "
            "LYV (Experience Economy / Concerts), Cube/RBW (no FMP)."
        ),
    }
    found = False
    for i, row in enumerate(items):
        if row.get("theme_slug") == SLUG:
            items[i] = entry
            found = True
            break
    if not found:
        items.append(entry)
    _save(p, d)


def _catalog_series(name: str) -> list[dict]:
    return _load(ROOT / "config" / f"{name}_catalog.json").get("series") or []


def wire_datasets():
    p = ROOT / "config" / "datasets.json"
    d = _load(p)
    rows = d["datasets"] if isinstance(d, dict) and "datasets" in d else d
    by_id = {r["id"]: i for i, r in enumerate(rows) if isinstance(r, dict) and "id" in r}

    for pack_name in (PACK, FORUMS_PACK):
        for s in _catalog_series(pack_name):
            did = s["dataset_id"]
            rec = {
                "id": did,
                "name": s.get("display_name") or s.get("label"),
                "source": s.get("source"),
                "license": "free",
                "status": "active",
                "access": s.get("access", "api"),
                "cadence": s.get("cadence", "monthly"),
                "as_of_semantics": s.get("as_of_semantics", "period_end"),
                "pack": pack_name,
                "series_keys": [s["series_key"]],
            }
            if did in by_id:
                rows[by_id[did]].update(rec)
            else:
                by_id[did] = len(rows)
                rows.append(rec)
    _save(p, d)
    return d


THEME_KEYS = [
    "wmg_rights_stack",
    "wmg_recorded_music",
    "wmg_music_publishing",
    "umg_revenue",
    "rsvr_revenue",
    "kpop_label_stack",
    "hybe_revenue",
    "jyp_revenue",
    "sm_revenue",
    "yg_revenue",
    "india_catalog_stack",
    "saregama_revenue",
    "tips_revenue",
    "avex_revenue",
    "spot_revenue",
    "real_dpi",
    "wiki_music_rights_basket",
    "kalshi_spotify_mau",
    "kalshi_spotify_price_increase",
    "music_rights_transcript_keywords",
    "mlr_named_brand_mentions",
    "mlr_royalty_ai_mentions",
    "mlr_sub_musicindustry_volume",
    "mlr_sub_kpop_volume",
    "mlr_sentiment",
]

TICKER_MAP = [
    ("WMG", "wmg_recorded_music"),
    ("WMG", "wmg_music_publishing"),
    ("UMG.AS", "umg_revenue"),
    ("RSVR", "rsvr_revenue"),
    ("352820.KS", "hybe_revenue"),
    ("035900.KQ", "jyp_revenue"),
    ("041510.KQ", "sm_revenue"),
    ("122870.KQ", "yg_revenue"),
    ("SAREGAMA.NS", "saregama_revenue"),
    ("TIPSMUSIC.NS", "tips_revenue"),
    ("7860.T", "avex_revenue"),
]


def wire_attachments():
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    atts = d["attachments"] if isinstance(d, dict) and "attachments" in d else d

    def keep(a: dict) -> bool:
        if a.get("theme_slug") == SLUG:
            return False
        return True

    atts[:] = [a for a in atts if keep(a)]

    def add_theme(series_key: str):
        atts.append(
            {
                "scope": "theme",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": None,
                "series_key": series_key,
            }
        )

    def add_ticker(ticker: str, series_key: str):
        atts.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "series_key": series_key,
            }
        )

    for k in THEME_KEYS:
        add_theme(k)
    for tkr, k in TICKER_MAP:
        add_ticker(tkr, k)

    _save(p, d)
    return d


def wire_boards():
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    recipes = [
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["wmg_recorded_music", "wmg_music_publishing"],
            "sum_series_key": "wmg_rights_stack",
            "display_name": "Warner Music Recorded + Publishing (Stack)",
            "section": "primary",
            "why_it_matters": "Cleanest major-label rights split: recorded masters vs publishing — the theme spine.",
        },
        {
            "series_key": "wmg_recorded_music",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Trailing 4Q avg of WMG Recorded Music: streaming + physical run-rate without quarterly noise.",
        },
        {
            "series_key": "wmg_music_publishing",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Trailing 4Q avg of WMG Publishing: composition rights / sync-adjacent royalty stream.",
        },
        {
            "series_key": "umg_revenue",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Universal Music total revenue run-rate (no FMP segments) — the other global major.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["hybe_revenue", "jyp_revenue", "sm_revenue", "yg_revenue"],
            "sum_series_key": "kpop_label_stack",
            "display_name": "K-pop Label Revenue (HYBE + JYP + SM + YG)",
            "section": "primary",
            "why_it_matters": "Glocalization / superfan thesis: Korean majors monetizing IP beyond Anglo catalogs.",
        },
        {
            "series_key": "rsvr_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Independent rights consolidator growth — catalog acquisition economics in miniature.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["saregama_revenue", "tips_revenue"],
            "sum_series_key": "india_catalog_stack",
            "display_name": "India Catalog Revenue (Saregama + Tips)",
            "section": "primary",
            "why_it_matters": "Emerging-market catalog monetization as streaming penetrates India.",
        },
        {
            "series_key": "spot_revenue",
            "metric": "m4_avg",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "DSP royalty-pool size proxy: Spotify revenue growth feeds label/publisher payouts.",
        },
        {
            "series_key": "kalshi_spotify_price_increase",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Market-implied odds of another Spotify Premium Individual price hike — PSM / ARPU bull case.",
        },
        {
            "series_key": "kalshi_spotify_mau",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Market-implied odds Spotify 2026 MAU clears 820M — consumption footprint for rights owners.",
        },
        {
            "series_key": "wiki_music_rights_basket",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Public attention to labels, Spotify, Suno, and Weverse — rights/AI/fan-platform narrative.",
        },
        {
            "series_key": "real_dpi",
            "metric": "yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Real income capacity for streaming subscriptions and physical/superfan spend.",
        },
        {
            "series_key": "music_rights_transcript_keywords",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Management talk of streaming, catalog, PSM, AI licensing, and sync.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["mlr_sub_musicindustry_volume", "mlr_sub_kpop_volume"],
            "display_name": "Reddit Community Volume (musicindustry / kpop)",
            "section": "primary",
        },
        {
            "series_key": "mlr_royalty_ai_mentions",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Weekly Reddit talk on royalties, PSM, and AI music copyright — thesis bear/bull surface.",
        },
        {
            "series_key": "mlr_sentiment",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Mean sentiment over posts naming labels, Spotify, Suno, or Weverse.",
        },
    ]
    d["boards"] = [
        b
        for b in (d.get("boards") or [])
        if not (b.get("theme_slug") == SLUG and b.get("scope") == "theme")
    ]
    d["boards"].append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": None,
            "recipes": recipes,
        }
    )
    _save(p, d)
    return d


def wire_scores():
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d["themes"] if isinstance(d, dict) and "themes" in d else d
    recipe = {
        "score_id": "music_labels_rights_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "components": [
            {"series_key": "wmg_recorded_music", "metric": "yoy_pct", "weight": 0.22, "polarity": 1, "yoy_clip_pct": 25},
            {"series_key": "wmg_music_publishing", "metric": "yoy_pct", "weight": 0.15, "polarity": 1, "yoy_clip_pct": 20},
            {"series_key": "umg_revenue", "metric": "yoy_pct", "weight": 0.15, "polarity": 1, "yoy_clip_pct": 25},
            {"series_key": "kpop_label_stack", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 40},
            {"series_key": "spot_revenue", "metric": "yoy_pct", "weight": 0.12, "polarity": 1, "yoy_clip_pct": 20},
            {"series_key": "real_dpi", "metric": "yoy_pct", "weight": 0.10, "polarity": 1, "yoy_clip_pct": 10},
            {"series_key": "wiki_music_rights_basket", "metric": "m3_avg_yoy_pct", "weight": 0.08, "polarity": 1, "yoy_clip_pct": 30},
            {"series_key": "rsvr_revenue", "metric": "yoy_pct", "weight": 0.06, "polarity": 1, "yoy_clip_pct": 40},
        ],
    }
    assert abs(sum(c["weight"] for c in recipe["components"]) - 1.0) < 1e-9
    if isinstance(themes, dict):
        themes[SLUG] = recipe
    else:
        found = False
        for i, row in enumerate(themes):
            if row.get("theme_slug") == SLUG:
                themes[i] = recipe
                found = True
                break
        if not found:
            themes.append(recipe)
    _save(p, d)


def wire_schedule():
    p = ROOT / "config" / "update_schedule.json"
    d = _load(p)
    packs = d.get("packs") or []
    by_id = {r["id"]: i for i, r in enumerate(packs) if isinstance(r, dict) and "id" in r}
    for rec in [
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "cadence": "monthly",
            "day_of_month": 14,
            "hosts": ["mac_mini", "contabo"],
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "cadence": "weekly",
            "weekday": "sun",
            "hosts": ["mac_mini", "contabo"],
        },
    ]:
        if rec["id"] in by_id:
            packs[by_id[rec["id"]]].update(rec)
        else:
            packs.append(rec)
    _save(p, d)


def main():
    wire_themes()
    ds = wire_datasets()
    att = wire_attachments()
    bds = wire_boards()
    wire_scores()
    wire_schedule()

    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", bds)
    print(f"Wired {PACK} + {FORUMS_PACK} and synced editorial configs to R2.")


if __name__ == "__main__":
    main()
