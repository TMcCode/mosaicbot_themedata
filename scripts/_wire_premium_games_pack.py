#!/usr/bin/env python3
"""Wire Video Games '25: Premium PC & Console Publishers pack + forums."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from lib import r2 as r2lib  # noqa: E402

THEME = "Video Games '25: Premium PC & Console Publishers"
SLUG = "video-games-25-premium-pc-console-publishers"
GROUP = "Video Games"
GROUP_SLUG = "video-games"
PACK = "premium_games"
FORUMS_PACK = "premium_games_forums"

# Cross-pack series wired onto this theme (zero duplicate fetching).
CROSS_PACK_THEME = [
    (
        "ac_bandai_namco_revenue",
        "adult_collectibles",
        "Bandai Namco quarterly USD revenue — publisher of Elden Ring / FromSoftware premium titles alongside character IP.",
    ),
    (
        "hobby_toy_store_sales",
        "trad_toys",
        "US hobby, toy, and game store retail sales (NSA) — physical retail entertainment demand check.",
    ),
    (
        "us_real_disposable_income_pc",
        "adult_collectibles",
        "US real disposable personal income per capita — discretionary consumer spending capacity for $70-$80 games & console hardware.",
    ),
]

# Ticker-level attachments covering ALL 25 StockThemes constituents.
TICKER_WIRING: list[tuple[str, str, str]] = [
    ("MSFT", "msft_gaming_revenue", "Microsoft Gaming / Xbox quarterly segment revenue."),
    ("MSFT", "kalshi_new_xbox_odds", "Kalshi implied odds of next-gen Xbox console release."),
    ("SONY", "sony_total_revenue", "Sony Group consolidated quarterly revenue (USD)."),
    ("SONY", "wiki_ps5", "PlayStation 5 monthly Wikipedia pageviews."),
    ("TTWO", "ttwo_console_revenue", "Take-Two Interactive Console quarterly segment revenue."),
    ("TTWO", "ttwo_pc_revenue", "Take-Two Interactive PC & Other quarterly segment revenue."),
    ("TTWO", "ttwo_mobile_revenue", "Take-Two Interactive Mobile (Zynga) quarterly segment revenue."),
    ("TTWO", "ttwo_platform_total", "Take-Two Interactive total platform revenue."),
    ("TTWO", "ttwo_console_pc_share_pct", "Take-Two Console + PC share of total revenue (%)."),
    ("TTWO", "ttwo_operating_margin", "Take-Two Interactive quarterly operating margin (%)."),
    ("TTWO", "ttwo_rd_pct_rev", "Take-Two R&D intensity (% of revenue) — pre-GTA VI budget ramp."),
    ("TTWO", "ttwo_deferred_revenue", "Take-Two deferred revenue / RCS live-service backlog."),
    ("TTWO", "steam_gtav_ccu", "GTA V Steam monthly peak concurrent players."),
    ("TTWO", "steam_rdr2_ccu", "Red Dead Redemption 2 Steam monthly peak concurrent players."),
    ("TTWO", "steam_civ7_ccu", "Civilization VII Steam monthly peak concurrent players."),
    ("TTWO", "wiki_gta6", "Grand Theft Auto VI monthly Wikipedia pageviews."),
    ("UBI.PA", "ubisoft_revenue", "Ubisoft semiannual USD revenue."),
    ("UBI.PA", "ubisoft_operating_margin", "Ubisoft semiannual operating margin (%)."),
    ("UBI.PA", "ubisoft_rd_pct_rev", "Ubisoft semiannual R&D intensity (% of revenue)."),
    ("UBI.PA", "ubisoft_deferred_revenue", "Ubisoft semiannual deferred revenue backlog."),
    ("UBI.PA", "steam_r6siege_ccu", "Rainbow Six Siege Steam monthly peak concurrent players."),
    ("UBI.PA", "wiki_ac_shadows", "Assassin's Creed Shadows monthly Wikipedia pageviews."),
    ("CDR.WAR", "cdprojekt_revenue", "CD Projekt quarterly USD revenue."),
    ("CDR.WAR", "cdprojekt_operating_margin", "CD Projekt quarterly operating margin (%)."),
    ("CDR.WAR", "cdprojekt_rd_pct_rev", "CD Projekt R&D intensity (% of revenue)."),
    ("CDR.WAR", "cdprojekt_deferred_revenue", "CD Projekt deferred revenue backlog."),
    ("CDR.WAR", "steam_cyberpunk_ccu", "Cyberpunk 2077 Steam monthly peak concurrent players."),
    ("CDR.WAR", "steam_witcher3_ccu", "The Witcher 3 Steam monthly peak concurrent players."),
    ("CDR.WAR", "wiki_witcher4", "The Witcher IV monthly Wikipedia pageviews."),
    ("CDR.WAR", "wiki_cyberpunk2077", "Cyberpunk 2077 monthly Wikipedia pageviews."),
    ("EMBRAC-B.ST", "embracer_revenue", "Embracer Group quarterly USD revenue."),
    ("COFFEE-B.ST", "coffee_stain_revenue", "Coffee Stain Group quarterly USD revenue."),
    ("7974.T", "nintendo_revenue", "Nintendo quarterly USD revenue."),
    ("7974.T", "nintendo_operating_margin", "Nintendo quarterly operating margin (%)."),
    ("7974.T", "nintendo_rd_pct_rev", "Nintendo R&D intensity (% of revenue)."),
    ("7974.T", "wiki_switch2", "Nintendo Switch 2 monthly Wikipedia pageviews."),
    ("7974.T", "us_console_imports_vietnam", "US console imports from Vietnam — Nintendo Switch 2 manufacturing shift proxy."),
    ("9697.T", "capcom_revenue", "Capcom quarterly USD revenue."),
    ("9697.T", "capcom_operating_margin", "Capcom quarterly operating margin (%)."),
    ("9697.T", "capcom_deferred_revenue", "Capcom deferred revenue / digital backlog."),
    ("9697.T", "steam_mhwilds_ccu", "Monster Hunter Wilds Steam monthly peak concurrent players."),
    ("9697.T", "wiki_mhwilds", "Monster Hunter Wilds monthly Wikipedia pageviews."),
    ("9684.T", "square_enix_revenue", "Square Enix Holdings quarterly USD revenue."),
    ("9766.T", "konami_revenue", "Konami Group quarterly USD revenue."),
    ("9766.T", "konami_operating_margin", "Konami Group quarterly operating margin (%)."),
    ("6460.T", "sega_sammy_revenue", "Sega Sammy Holdings quarterly USD revenue."),
    ("3635.T", "koei_tecmo_revenue", "Koei Tecmo Holdings quarterly USD revenue."),
    ("7832.T", "ac_bandai_namco_revenue", "Bandai Namco quarterly USD revenue (FromSoftware / Elden Ring)."),
    ("PDX.ST", "paradox_revenue", "Paradox Interactive quarterly USD revenue."),
    ("PDX.ST", "paradox_operating_margin", "Paradox Interactive quarterly operating margin (%)."),
    ("PDX.ST", "steam_hoi4_ccu", "Hearts of Iron IV Steam monthly peak concurrent players."),
    ("PDX.ST", "steam_stellaris_ccu", "Stellaris Steam monthly peak concurrent players."),
    ("PDX.ST", "steam_cities2_ccu", "Cities: Skylines II Steam monthly peak concurrent players."),
    ("PLW.WAR", "playway_revenue", "PlayWay quarterly USD revenue."),
    ("PLW.WAR", "playway_operating_margin", "PlayWay quarterly operating margin (%)."),
    ("11B.WAR", "eleven_bit_revenue", "11 bit studios quarterly USD revenue."),
    ("11B.WAR", "steam_frostpunk2_ccu", "Frostpunk 2 Steam monthly peak concurrent players."),
    ("CRJ.WAR", "creepy_jar_revenue", "Creepy Jar quarterly USD revenue."),
    ("CRJ.WAR", "steam_greenhell_ccu", "Green Hell Steam monthly peak concurrent players."),
    ("CIG.WAR", "ci_games_revenue", "CI Games quarterly USD revenue."),
    ("ALPUL.PA", "pullup_revenue", "Pullup Entertainment (Focus) quarterly USD revenue."),
    ("FDEV.LSE", "frontier_dev_revenue", "Frontier Developments semiannual USD revenue."),
    ("FDEV.LSE", "steam_planetzoo_ccu", "Planet Zoo Steam monthly peak concurrent players."),
    ("EVPL.LSE", "everplay_revenue", "Everplay Group (Team17) semiannual USD revenue."),
    ("REMEDY.HE", "remedy_revenue", "Remedy Entertainment semiannual USD revenue."),
    ("095660.KQ", "neowiz_revenue", "Neowiz quarterly USD revenue (Lies of P)."),
    ("095660.KQ", "neowiz_rd_pct_rev", "Neowiz R&D intensity (% of revenue)."),
    ("095660.KQ", "steam_liesofp_ccu", "Lies of P Steam monthly peak concurrent players."),
    ("462870.KO", "shift_up_revenue", "Shift Up quarterly USD revenue (Stellar Blade)."),
    ("462870.KO", "shift_up_operating_margin", "Shift Up quarterly operating margin (%)."),
]


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _catalog_series(name: str) -> list[dict]:
    return _load(ROOT / "config" / f"{name}_catalog.json").get("series") or []


def wire_themes() -> dict:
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
            "Premium PC & Console Publishers — SteamCharts monthly peak CCU across 14 "
            "AAA & mid-tier PC flagships, Valve Steam Top-100 weekly Premium vs. F2P "
            "CCU share & pricing tracker, quarterly/semiannual USD revenues across "
            "Western AAA, Japan Big-6, European mid-tier PC, and Korea publishers, "
            "operating margins, R&D intensity, deferred-revenue RCS backlogs, US "
            "Census HS 9504.50 console imports & Vietnam/China sourcing shift, FRED "
            "software PPI & recreation PCE, Eurostat Poland/EU27 retail, Kalshi "
            "next-gen Xbox odds, Wikipedia tentpole hype, publisher earnings-call "
            "keywords, and gaming Reddit forums."
        ),
    }
    found = False
    for i, row in enumerate(items):
        if row.get("theme_slug") == SLUG or row.get("theme") == THEME:
            items[i] = entry
            found = True
            break
    if not found:
        items.append(entry)
    _save(p, d)
    return d


def wire_datasets() -> dict:
    p = ROOT / "config" / "datasets.json"
    d = _load(p)
    rows = d.get("datasets") if isinstance(d, dict) else d
    by_id = {
        r["id"]: i for i, r in enumerate(rows) if isinstance(r, dict) and "id" in r
    }
    grouped: dict[str, dict] = {}
    for pack_name in (PACK, FORUMS_PACK):
        for s in _catalog_series(pack_name):
            did = s["dataset_id"]
            if did not in grouped:
                grouped[did] = {
                    "id": did,
                    "name": s.get("display_name") or s.get("label"),
                    "source": s.get("source"),
                    "license": "free",
                    "status": "active",
                    "access": s.get("access", "api"),
                    "cadence": s.get("cadence", "weekly"),
                    "as_of_semantics": s.get("as_of_semantics", "period_end"),
                    "pack": pack_name,
                    "series_keys": [],
                }
            if s["key"] not in grouped[did]["series_keys"]:
                grouped[did]["series_keys"].append(s["key"])
    for did, rec in grouped.items():
        if did in by_id:
            existing = rows[by_id[did]]
            merged = dict(existing)
            merged.update(rec)
            rows[by_id[did]] = merged
        else:
            by_id[did] = len(rows)
            rows.append(rec)
    _save(p, d)
    return d


def wire_attachments() -> dict:
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    atts = d.get("attachments", [])
    # Remove any prior rows for this theme slug so re-running is idempotent
    atts = [a for a in atts if a.get("theme_slug") != SLUG]

    seen_theme: set[str] = set()
    for pack_name in (PACK, FORUMS_PACK):
        for s in _catalog_series(pack_name):
            sk = s["key"]
            if sk in seen_theme:
                continue
            seen_theme.add(sk)
            atts.append(
                {
                    "scope": "theme",
                    "theme": THEME,
                    "theme_slug": SLUG,
                    "ticker": None,
                    "series_key": sk,
                    "pack": pack_name,
                    "notes": s.get("display_name") or s.get("label"),
                }
            )

    for sk, src_pack, note in CROSS_PACK_THEME:
        if sk in seen_theme:
            continue
        seen_theme.add(sk)
        atts.append(
            {
                "scope": "theme",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": None,
                "series_key": sk,
                "pack": src_pack,
                "notes": note,
            }
        )

    for ticker, sk, note in TICKER_WIRING:
        src_pack = (
            "adult_collectibles" if sk == "ac_bandai_namco_revenue" else PACK
        )
        atts.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "series_key": sk,
                "pack": src_pack,
                "notes": note,
            }
        )

    d["attachments"] = atts
    _save(p, d)
    return d


def wire_boards() -> dict:
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    boards = d.get("boards", [])

    recipes = [
        # 1. Global Publisher Revenue Stacks (Quarterly & Semiannual)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "msft_gaming_revenue",
                "ttwo_console_revenue",
                "ttwo_pc_revenue",
                "cdprojekt_revenue",
                "embracer_revenue",
            ],
            "sum_series_key": "western_aaa_console_pc_stack",
            "display_name": "Western AAA & platform console/PC revenue: MSFT Gaming + Take-Two + CD Projekt + Embracer (quarterly, USD B)",
            "why_it_matters": "Tracks combined Western AAA console and PC software/platform scale across tentpole cycles, Xbox Game Pass integration, and post-restructuring studio portfolios.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "nintendo_revenue",
                "capcom_revenue",
                "square_enix_revenue",
                "konami_revenue",
                "sega_sammy_revenue",
                "koei_tecmo_revenue",
            ],
            "sum_series_key": "japan_premium_publishers_stack",
            "display_name": "Japan Big-6 premium game publishers: Nintendo, Capcom, Square Enix, Konami, Sega Sammy & Koei Tecmo (quarterly, USD B)",
            "why_it_matters": "Captures the global center of gravity for evergreen console IP, Switch 2 hardware/software inflection, and high-margin PC simultaneous releases.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "paradox_revenue",
                "playway_revenue",
                "eleven_bit_revenue",
                "creepy_jar_revenue",
                "ci_games_revenue",
            ],
            "sum_series_key": "euro_midtier_pc_stack",
            "display_name": "European lean mid-tier PC publishers: Paradox, PlayWay, 11 bit, Creepy Jar & CI Games (quarterly, USD B)",
            "why_it_matters": "Tests the bull thesis that lean mid-tier strategy, simulation, and survival PC studios compound recurring DLC revenue without $200M+ AAA development overhead.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ubisoft_revenue",
            "why_it_matters": "Ubisoft reports on a March/September half-year calendar, so its revenue is shown on its own fiscal period ends rather than forced into a mixed-date stack.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "frontier_dev_revenue",
            "why_it_matters": "Frontier Developments semiannual USD revenue — UK simulation publisher (Planet Zoo / Planet Coaster) on a May/November reporting calendar.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "everplay_revenue",
            "why_it_matters": "Everplay Group (Team17) semiannual USD revenue — UK indie/AA publisher on a June/December reporting calendar.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "remedy_revenue",
            "why_it_matters": "Remedy Entertainment half-year USD revenue (June/December). The 2026 Q3 quarterly print is excluded so the series stays comparable to prior halves.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "neowiz_revenue",
                "shift_up_revenue",
            ],
            "sum_series_key": "korea_premium_publishers_stack",
            "display_name": "Korea premium PC/console breakout publishers: Neowiz & Shift Up (quarterly, USD B)",
            "why_it_matters": "Tracks Korean publishers pivoting from domestic mobile gacha into global single-player premium console/PC franchises (Lies of P, Stellar Blade).",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ac_bandai_namco_revenue",
            "why_it_matters": "Bandai Namco consolidated revenue — publishes FromSoftware's Elden Ring premium console/PC franchise alongside global anime IP.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ttwo_console_revenue",
                "ttwo_pc_revenue",
                "ttwo_mobile_revenue",
            ],
            "sum_series_key": "ttwo_platform_total",
            "display_name": "Take-Two Interactive revenue by platform: Console vs. PC & Other vs. Mobile/Zynga (quarterly, USD B)",
            "why_it_matters": "Disaggregates Take-Two's premium console/PC software engine ahead of GTA VI from Zynga's mobile F2P baseline.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "ttwo_console_pc_share_pct",
            "why_it_matters": "Monitors Take-Two's premium Console + PC revenue mix (%) as a structural gauge of tentpole cycle weighting vs. mobile.",
        },
        # 2. AAA Cost Pressure vs. Lean Mid-Tier PC / Japan ROIC
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "capcom_operating_margin",
                "konami_operating_margin",
                "nintendo_operating_margin",
                "ttwo_operating_margin",
            ],
            "display_name": "AAA & Japan publisher operating margins: Capcom, Konami, Nintendo vs. Take-Two (%)",
            "why_it_matters": "Contrasts disciplined Japanese digital back-catalog margins (30-45%) against Western AAA pre-launch investment compression.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "playway_operating_margin",
                "cdprojekt_operating_margin",
                "shift_up_operating_margin",
                "paradox_operating_margin",
            ],
            "display_name": "High-ROIC PC & AA publisher operating margins: PlayWay, CD Projekt, Shift Up & Paradox (%)",
            "why_it_matters": "Direct proof of Bull Point #3 — lean PC/AA studios and Polish/Korean IP owners regularly sustain 30-50% operating margins without AAA bloat.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "ubisoft_operating_margin",
            "why_it_matters": "Tracks Ubisoft's semiannual operating margin as a bellwether for Western AAA restructuring, write-downs, and studio rationalization.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "ttwo_rd_pct_rev",
                "nintendo_rd_pct_rev",
                "cdprojekt_rd_pct_rev",
                "neowiz_rd_pct_rev",
            ],
            "display_name": "Development budget intensity (R&D % of revenue): Take-Two, Nintendo, CD Projekt & Neowiz",
            "why_it_matters": "Direct proxy for Key Metric #3 (development expenditure growth vs. revenue) — tracks AAA budget escalation vs. revenue leverage.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "ubisoft_rd_pct_rev",
            "why_it_matters": "Ubisoft semiannual R&D expense as a percentage of revenue — highlights high fixed development overhead during soft release windows.",
        },
        # 3. Recurrent Consumer Spending (RCS) & Deferred Revenue Backlogs
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "ttwo_deferred_revenue",
                "capcom_deferred_revenue",
                "cdprojekt_deferred_revenue",
            ],
            "display_name": "Deferred revenue / RCS & pre-order backlogs: Take-Two, Capcom & CD Projekt (quarterly, USD B)",
            "why_it_matters": "Balance-sheet proxy for Key Metric #2 (RCS & live-service deferred recognition) — rising deferred revenue signals strong virtual currency, DLC, and pre-order inflow.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ubisoft_deferred_revenue",
            "why_it_matters": "Ubisoft semiannual deferred revenue balance (USD B) — tracks live-service and season-pass recognition pipeline.",
        },
        # 4. Steam Live Player Engagement & Back-Catalog Longevity (SteamCharts 2017-2026)
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "steam_aaa_ccu_basket",
                "steam_midtier_pc_ccu_basket",
            ],
            "display_name": "Steam monthly peak concurrent players: AAA Flagship Basket (7 titles) vs. Mid-Tier Strategy/Sim Basket (7 titles)",
            "why_it_matters": "Measures secular PC engagement growth since 2017 across both AAA blockbusters and evergreen mid-tier simulation/strategy franchises.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "steam_gtav_ccu",
                "steam_rdr2_ccu",
                "steam_cyberpunk_ccu",
                "steam_witcher3_ccu",
            ],
            "display_name": "Evergreen AAA back-catalog engagement: GTA V, RDR2, Cyberpunk 2077 & Witcher 3 (Steam peak CCU)",
            "why_it_matters": "Demonstrates multi-year back-catalog durability and transmedia / DLC revival spikes that turn premium titles into compounding cash cows.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "steam_mhwilds_ccu",
                "steam_r6siege_ccu",
                "steam_civ7_ccu",
            ],
            "display_name": "AAA PC engagement: Monster Hunter Wilds, Rainbow Six Siege & Civilization VII (Steam peak CCU)",
            "why_it_matters": "Compares launch-peak conversion and post-launch retention across recent tentpoles against Ubisoft's evergreen live-service PC catalog.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "steam_hoi4_ccu",
                "steam_stellaris_ccu",
                "steam_cities2_ccu",
                "steam_planetzoo_ccu",
            ],
            "display_name": "Mid-tier PC strategy & sim players: HoI IV, Stellaris, Cities: Skylines II & Planet Zoo (Steam peak CCU)",
            "why_it_matters": "Shows why Paradox and Frontier achieve predictable high-margin DLC attach rates: strategy and simulation titles retain durable player bases.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "steam_frostpunk2_ccu",
                "steam_greenhell_ccu",
                "steam_liesofp_ccu",
            ],
            "display_name": "AA PC engagement: Frostpunk 2 (11 bit), Green Hell (Creepy Jar) & Lies of P (Neowiz) Steam peak CCU",
            "why_it_matters": "Tracks real-time player retention for lean AA studios (11 bit, Creepy Jar, Neowiz) without AAA development overhead.",
        },
        # 5. Console Hardware Imports, Tariff Supply-Chain Shift & Macro Spending
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "us_console_imports_world",
            "why_it_matters": "Official US Census HS 9504.50 monthly video game console imports — tracks hardware generation cycles, Switch 2 launch shipments, and holiday channel stocking.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "us_console_imports_vietnam",
                "us_console_imports_china",
                "us_console_imports_japan",
            ],
            "display_name": "US console hardware imports by origin: Vietnam vs. China vs. Japan (HS 9504.50, USD M)",
            "why_it_matters": "Captures the historic tariff-driven relocation of Nintendo Switch 2 and console hardware assembly from China into Vietnam.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "us_console_vietnam_share_pct",
            "why_it_matters": "Vietnam share (%) of total US video game console imports — quantifies tariff-mitigation progress for console install-base economics.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "us_software_publishers_ppi",
            "why_it_matters": "US Software Publishers PPI (NAICS 511210) — official pricing-power backdrop as publishers test $70-$80 tentpole software baselines.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "us_recreation_services_pce",
            "why_it_matters": "US personal consumption expenditures on recreation services — tracks macro wallet share for discretionary digital entertainment.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "us_video_audio_cpi",
            "why_it_matters": "US Video & Audio CPI — monitors consumer hardware and media price inflation impacting discretionary gaming budgets.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "hobby_toy_store_sales",
            "why_it_matters": "US hobby, toy, and game store retail sales — cross-checks physical software, collector editions, and console accessory demand.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "us_real_disposable_income_pc",
            "why_it_matters": "Real disposable personal income per capita — governs consumer elasticity toward $80 games and $500+ console hardware.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "poland_retail_volume_index",
                "eu27_retail_volume_index",
            ],
            "display_name": "European consumer retail volume: Poland vs. EU-27 (Eurostat sts_trtu_m, 2021=100)",
            "why_it_matters": "Tracks European consumer spending backdrop across the EU-27 and Poland — home to 5 theme constituents (CD Projekt, PlayWay, 11 bit, Creepy Jar, CI Games).",
        },
        # 6. Tentpole Attention, Prediction Markets & Earnings-Call Narrative
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "wiki_tentpole_basket",
            "why_it_matters": "Combined monthly Wikipedia pageviews across flagship tentpole games and consoles — top-of-funnel consumer awareness barometer.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "wiki_gta6",
                "wiki_switch2",
                "wiki_ps5",
            ],
            "display_name": "Mega-tentpole cultural hype: GTA VI vs. Nintendo Switch 2 vs. PlayStation 5 (Wikipedia monthly views)",
            "why_it_matters": "Tracks pre-launch and launch-window consumer mindshare around the two biggest industry catalysts: Switch 2 and GTA VI.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "wiki_witcher4",
                "wiki_cyberpunk2077",
                "wiki_mhwilds",
                "wiki_ac_shadows",
            ],
            "display_name": "AAA franchise mindshare: Witcher IV, Cyberpunk 2077, Monster Hunter Wilds & AC Shadows (Wikipedia monthly views)",
            "why_it_matters": "Monitors franchise reveal spikes and post-launch tail attention across Capcom, CD Projekt, and Ubisoft flagship IPs.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "kalshi_new_xbox_odds",
            "why_it_matters": "Kalshi prediction-market odds for next-gen Xbox console release — real-money gauge of hardware cycle timing.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "tx_gaming_rcs_live_service",
                "tx_gaming_pricing_power",
                "tx_gaming_dev_budget_delays",
            ],
            "display_name": "Publisher earnings-call mentions (TTWO/MSFT/SONY/CDR): RCS/Live-Service vs. Pricing Power vs. Dev Costs & Delays",
            "why_it_matters": "Quantifies C-suite focus across the three core theme debates: live-service monetization, $70-$80 pricing power, and AAA budget/delay risk.",
        },
        # 7. Additional Standalone Publishers
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "pullup_revenue",
            "why_it_matters": "Pullup Entertainment (Focus Entertainment) quarterly USD revenue — European AA publisher behind Warhammer 40,000: Space Marine 2.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "coffee_stain_revenue",
            "why_it_matters": "Coffee Stain Group quarterly USD revenue post-Embracer spinoff — high-ROIC indie/AA PC publishing arm (Satisfactory, Deep Rock Galactic, Valheim).",
        },
        # 8. Gaming Reddit Forums (Sidecar Pack)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "pg_gta_rockstar_mentions",
                "pg_nintendo_switch2_mentions",
                "pg_sony_xbox_mentions",
                "pg_japan_aaa_mentions",
                "pg_euro_pc_mentions",
            ],
            "sum_series_key": "pg_brands_total_mentions",
            "display_name": "Premium publisher & tentpole Reddit chatter: GTA VI, Switch 2, PS/Xbox, Japan AAA & EU PC (weekly)",
            "why_it_matters": "Weekly unique posts across r/Games, r/pcgaming, r/GTA6, r/NintendoSwitch2, and r/patientgamers measure relative enthusiast mindshare.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "pg_pricing_pushback_mentions",
            "why_it_matters": "Weekly threads referencing $70/$80 pricing hikes, microtransactions, Denuvo/DRM, unoptimized PC ports, or studio layoffs — early warning for consumer pushback.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "pg_publishers_sentiment",
                "pg_pricing_pushback_sentiment",
            ],
            "display_name": "Gaming community sentiment: Named publishers & tentpoles vs. $80 pricing & AAA pushback threads (weekly)",
            "why_it_matters": "Contrasts overall enthusiast sentiment on flagship franchises against negative backlash on pricing, optimization, and monetization.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "pg_sub_games_posts",
                "pg_sub_pcgaming_posts",
                "pg_sub_gta6_posts",
                "pg_sub_switch2_posts",
                "pg_sub_patientgamers_posts",
            ],
            "sum_series_key": "pg_community_total_posts",
            "display_name": "Premium gaming Reddit community volume by subreddit (weekly)",
            "why_it_matters": "Tracks weekly enthusiast activity across core PC, multi-platform, GTA VI, Switch 2, and patient-gamer discount communities.",
        },
        # 9. High-Frequency Weekly Valve Steam Top-100 Premium vs. F2P Trackers (Append-Forward)
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "steam_top100_premium_ccu_share_pct",
            "why_it_matters": "Weekly paid-premium share of Valve Steam Top-100 peak concurrent players — direct real-time test of Bear Point #2 (F2P attention saturation).",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "steam_top100_avg_price_usd",
            "why_it_matters": "Weekly mean US base list price of paid premium titles inside Steam's Top 100 — tracks industry pricing realization toward $60-$80 tiers.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "steam_top100_total_ccu",
            "why_it_matters": "Weekly combined peak concurrent player count across Steam's Top 100 games — live PC ecosystem engagement barometer.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "steam_top100_premium_title_count",
            "why_it_matters": "Weekly count of paid premium titles holding slots inside Steam's Top 100 most-played games vs. F2P incumbents.",
        },
    ]

    board = {
        "scope": "theme",
        "theme": THEME,
        "theme_slug": SLUG,
        "ticker": None,
        "recipes": recipes,
    }
    found = False
    for i, b in enumerate(boards):
        if b.get("scope") == "theme" and b.get("theme_slug") == SLUG:
            boards[i] = board
            found = True
            break
    if not found:
        boards.append(board)
    _save(p, d)
    return d


def wire_scores() -> dict:
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d.get("themes") if isinstance(d, dict) else d
    recipe = {
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "enabled": True,
        "history_smooth_months": 3,
        "components": [
            {
                "series_key": "western_aaa_console_pc_stack",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 25.0,
                "rationale": "Quarterly USD revenue growth across Western AAA & platform console/PC publishers (MSFT Gaming, TTWO, CDPR, Embracer).",
            },
            {
                "series_key": "japan_premium_publishers_stack",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 25.0,
                "rationale": "Quarterly USD revenue growth across Japan Big-6 premium publishers (Nintendo, Capcom, Square Enix, Konami, Sega Sammy, Koei Tecmo).",
            },
            {
                "series_key": "euro_midtier_pc_stack",
                "metric": "yoy_pct",
                "weight": 0.8,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 30.0,
                "rationale": "Quarterly revenue growth across European lean mid-tier PC strategy/sim/AA studios (Paradox, PlayWay, 11 bit, Creepy Jar, CI Games).",
            },
            {
                "series_key": "steam_aaa_ccu_basket",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.9,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "Steam monthly peak concurrent player momentum across 7 flagship premium AAA PC/console titles.",
            },
            {
                "series_key": "steam_midtier_pc_ccu_basket",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Steam monthly peak concurrent player momentum across 7 lean mid-tier strategy/sim/survival PC flagships.",
            },
            {
                "series_key": "ttwo_deferred_revenue",
                "metric": "yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 30.0,
                "rationale": "Take-Two deferred revenue backlog growth — proxy for recurrent consumer spending (RCS) and live-service bookings.",
            },
            {
                "series_key": "us_console_imports_world",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.75,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "US Census HS 9504.50 video game console import volume — hardware install-base expansion cycle.",
            },
            {
                "series_key": "us_software_publishers_ppi",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 10.0,
                "rationale": "US Software Publishers Producer Price Index — measures industry software pricing power.",
            },
            {
                "series_key": "wiki_tentpole_basket",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.55,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "Top-of-funnel consumer awareness across GTA VI, Switch 2, Witcher IV, and flagship AAA releases.",
            },
            {
                "series_key": "ttwo_rd_pct_rev",
                "metric": "yoy_pct",
                "weight": 0.5,
                "polarity": -1.0,
                "enabled": True,
                "yoy_clip_pct": 30.0,
                "rationale": "Bear-case AAA development-budget escalation risk — rising R&D as % of revenue pressures pre-launch ROIC.",
            },
        ],
        "notes": (
            "Blends Western AAA, Japan Big-6, and European mid-tier PC publisher revenue "
            "growth, SteamCharts AAA & mid-tier PC concurrent player momentum, Take-Two "
            "deferred-revenue RCS backlog, US Census console hardware imports, Software "
            "Publishers PPI pricing power, and tentpole Wikipedia mindshare, offset by "
            "-1.0 polarity on AAA R&D intensity inflation."
        ),
    }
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
    return d


def wire_schedule() -> None:
    p = ROOT / "config" / "update_schedule.json"
    d = _load(p)
    packs = d.setdefault("packs", [])
    by_id = {
        x["id"]: i for i, x in enumerate(packs) if isinstance(x, dict) and "id" in x
    }
    for rec in (
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Tue"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "Premium PC & Console Publishers — SteamCharts 14-game CCU, Valve Steam Top-100 Premium vs F2P weekly tracker, Western/Japan/EU/Korea publisher revenues/margins/R&D/deferred-rev, Census HS 9504.50 consoles, FRED PPI/PCE/CPI, Eurostat PL/EU27 retail, Kalshi Xbox, Wikipedia tentpoles, earnings-call keywords.",
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS_PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS_PACK}/latest.json",
            },
            "description": "Weekly Premium PC & Console Publishers forums (r/Games + r/pcgaming + r/GTA6 + r/NintendoSwitch2 + r/patientgamers).",
        },
    ):
        if rec["id"] in by_id:
            packs[by_id[rec["id"]]] = rec
        else:
            packs.append(rec)
    _save(p, d)


def main() -> None:
    themes = wire_themes()
    ds = wire_datasets()
    att = wire_attachments()
    boards = wire_boards()
    sc = wire_scores()
    wire_schedule()
    print(f"Wired {THEME} ({SLUG}) across all 6 config files.")

    # Publish updated editorial configs to R2
    r2lib.put_json("themedata/themes.json", themes)
    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", boards)
    r2lib.put_json("themedata/scores/recipe.json", sc)
    print("Published updated editorial configs to R2.")


if __name__ == "__main__":
    main()
