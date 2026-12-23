#!/usr/bin/env python3
"""Wire Consumer Behavior '25: Adult Collectibles & Kidulting pack + forums."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from lib import r2 as r2lib  # noqa: E402

THEME = "Consumer Behavior '25: Adult Collectibles & Kidulting"
SLUG = "consumer-behavior-25-adult-collectibles-kidulting"
GROUP = "Consumer Behavior"
GROUP_SLUG = "consumer-behavior"
PACK = "adult_collectibles"
FORUMS_PACK = "adult_collectibles_forums"

# Cross-pack series wired onto this theme (zero duplicate fetching).
CROSS_PACK_THEME = [
    ("kidult_channel_revenue", "trad_toys", "Quarterly revenue across Hasbro Wizards of the Coast, Build-A-Bear Retail, and GameStop Collectibles."),
    ("has_wizards", "trad_toys", "Hasbro Wizards of the Coast & Digital Gaming quarterly revenue."),
    ("gme_collectibles", "trad_toys", "GameStop Collectibles quarterly revenue."),
    ("bbw_retail", "trad_toys", "Build-A-Bear Workshop Retail quarterly revenue."),
    ("toys_cpi", "trad_toys", "US consumer price index for toys, games, and hobbies — tracks retail pricing power."),
    ("hobby_toy_store_sales", "trad_toys", "US hobby, toy, and game store retail sales (NSA)."),
    ("hs9503_import_value", "trad_toys", "Total US imports of toys, dolls, plush, and figures (HS 9503)."),
    ("wiki_labubu_pageviews", "trad_toys", "Monthly Wikipedia pageviews for Labubu."),
    ("wiki_hot_wheels_pageviews", "trad_toys", "Monthly Wikipedia pageviews for Hot Wheels."),
    ("wiki_mtg_pageviews", "board_card_games", "Monthly Wikipedia pageviews for Magic: The Gathering."),
    ("wiki_warhammer_pageviews", "board_card_games", "Monthly Wikipedia pageviews for Warhammer 40,000."),
    ("wiki_lorcana_pageviews", "board_card_games", "Monthly Wikipedia pageviews for Disney Lorcana."),
]

# Ticker-level attachments covering all 15 constituents.
TICKER_WIRING: list[tuple[str, str, str]] = [
    ("8136.T", "sanrio_revenue", "Sanrio quarterly USD revenue."),
    ("8136.T", "sanrio_gross_margin_pct", "Sanrio quarterly gross margin (%)."),
    ("8136.T", "sanrio_inventory", "Sanrio quarterly balance-sheet inventory."),
    ("MNSO", "mnso_revenue", "MINISO Group quarterly USD revenue."),
    ("MNSO", "mnso_gross_margin_pct", "MINISO quarterly gross margin (%)."),
    ("MNSO", "mnso_self_operated_stores", "MINISO annual directly operated flagship store revenue."),
    ("MNSO", "mnso_franchise_sales", "MINISO annual franchisee product sales."),
    ("MNSO", "mnso_distributor_sales", "MINISO annual offline distributor sales."),
    ("MNSO", "mnso_online_sales", "MINISO annual online sales."),
    ("MNSO", "mnso_prc_revenue", "MINISO annual China revenue."),
    ("MNSO", "mnso_overseas_revenue", "MINISO annual overseas revenue."),
    ("MNSO", "mnso_inventory", "MINISO quarterly balance-sheet inventory."),
    ("MNSO", "mnso_inv_to_sales", "MINISO inventory-to-quarterly-sales ratio."),
    ("FNKO", "fnko_revenue", "Funko quarterly revenue."),
    ("FNKO", "fnko_gross_margin_pct", "Funko quarterly gross margin (%)."),
    ("FNKO", "fnko_us_revenue", "Funko quarterly US revenue."),
    ("FNKO", "fnko_europe_revenue", "Funko quarterly Europe revenue."),
    ("FNKO", "fnko_other_intl_revenue", "Funko quarterly other international revenue."),
    ("FNKO", "fnko_inventory", "Funko quarterly balance-sheet inventory."),
    ("FNKO", "fnko_inv_to_sales", "Funko inventory-to-quarterly-sales ratio."),
    ("9992.HK", "pop_mart_semiannual_revenue", "Pop Mart semiannual USD revenue."),
    ("9992.HK", "pop_mart_gross_margin_pct", "Pop Mart semiannual gross margin (%)."),
    ("GAW.L", "gaw_semiannual_revenue", "Games Workshop semiannual USD revenue."),
    ("GAW.L", "gaw_gross_margin_pct", "Games Workshop semiannual gross margin (%)."),
    ("1126.HK", "dream_intl_revenue", "Dream International semiannual plush & vinyl OEM revenue."),
    ("1126.HK", "dream_intl_gross_margin_pct", "Dream International semiannual gross margin (%)."),
    ("DIS", "dis_merch_licensing", "Disney quarterly merchandise licensing revenue."),
    ("DIS", "dis_parks_retail_merch", "Disney quarterly parks retail & merchandise revenue."),
    ("BBW", "bbw_retail", "Build-A-Bear quarterly retail revenue."),
    ("BBW", "bbw_commercial_revenue", "Build-A-Bear quarterly commercial & experiential partnerships revenue."),
    ("BBW", "bbw_gross_margin_pct", "Build-A-Bear quarterly gross margin (%)."),
    ("BBW", "bbw_inventory", "Build-A-Bear quarterly balance-sheet inventory."),
    ("BBW", "bbw_inv_to_sales", "Build-A-Bear inventory-to-quarterly-sales ratio."),
    ("GME", "gme_collectibles", "GameStop quarterly Collectibles segment revenue."),
    ("GME", "gme_collectibles_share_pct", "GameStop Collectibles share of total revenue (%)."),
    ("HAS", "has_wizards", "Hasbro Wizards of the Coast quarterly revenue."),
    ("HAS", "has_wizards_share_pct", "Hasbro Wizards of the Coast share of total revenue (%)."),
    ("MAT", "mat_revenue", "Mattel quarterly revenue."),
    ("7832.T", "ac_bandai_namco_revenue", "Bandai Namco quarterly USD revenue (Gunpla, Tamagotchi, One Piece TCG)."),
    ("7832.T", "bandai_namco_gross_margin_pct", "Bandai Namco quarterly gross margin (%)."),
    ("7803.T", "bushiroad_revenue", "Bushiroad quarterly USD revenue."),
    ("7867.T", "ac_takara_tomy_revenue", "Takara Tomy quarterly USD revenue."),
    ("7809.T", "kotobukiya_revenue", "Kotobukiya quarterly USD revenue (adult anime statues & mecha kits)."),
    ("7809.T", "kotobukiya_gross_margin_pct", "Kotobukiya quarterly gross margin (%)."),
    ("EBAY", "ebay_revenue", "eBay quarterly revenue (collectibles resale marketplace)."),
    ("EBAY", "ebay_gross_margin_pct", "eBay quarterly gross margin (%)."),
    ("TGT", "tgt_hardlines_revenue", "Target quarterly Hardlines segment revenue."),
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
            "Adult Collectibles & Kidulting — pure-play designer/IP/retailtainment "
            "revenues & segments (Sanrio, MINISO, Funko, Pop Mart, Games Workshop, "
            "Dream Intl OEM, Disney Licensing/Parks Merch, Build-A-Bear, GameStop "
            "Collectibles, Hasbro Wizards, Target Hardlines), gross-margin unit "
            "economics, adult mix-shift ratios, balance-sheet inventory overhang "
            "gauges, Census HS 9504.40 trading card imports & HS 9503 China/Vietnam "
            "sourcing share, FRED SA hobby retail & real disposable income, official "
            "HK C&SD & StatCan retail sales, Scryfall MTG release cadence, Wikipedia "
            "collector IP attention, earnings-call keywords, Federal Register "
            "counterfeit notices, and collector Reddit forums."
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
                "cadence": s.get("cadence", "weekly"),
                "as_of_semantics": s.get("as_of_semantics", "period_end"),
                "pack": pack_name,
                "series_keys": [s["key"]],
            }
            if did in by_id:
                rows[by_id[did]].update(rec)
            else:
                rows.append(rec)
                by_id[did] = len(rows) - 1
    _save(p, d)
    return d


def wire_attachments() -> dict:
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    rows = d.get("attachments") if isinstance(d, dict) else d
    # Remove any prior attachments for this theme_slug to stay idempotent
    kept = [r for r in rows if r.get("theme_slug") != SLUG]

    seen: set[tuple[str, str | None, str]] = set()

    def _add(scope: str, ticker: str | None, series_key: str, why: str = "") -> None:
        sig = (scope, ticker, series_key)
        if sig in seen:
            return
        seen.add(sig)
        rec = {
            "scope": scope,
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "series_key": series_key,
        }
        if why:
            rec["why_it_matters"] = why
        kept.append(rec)

    # Theme-scoped series from our two new packs
    for pack_name in (PACK, FORUMS_PACK):
        for s in _catalog_series(pack_name):
            if s.get("scope_default", "theme") == "theme":
                _add("theme", None, s["key"])

    # Cross-pack theme series
    for skey, _, why in CROSS_PACK_THEME:
        _add("theme", None, skey, why)

    # Ticker-scoped attachments for all 15 constituents
    for ticker, skey, why in TICKER_WIRING:
        _add("ticker", ticker, skey, why)

    if isinstance(d, dict):
        d["attachments"] = kept
    else:
        d = kept
    _save(p, d)
    return d


def wire_boards() -> dict:
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    boards = d.get("boards") if isinstance(d, dict) else d

    recipes = [
        # 1. Core Pure-Play Collector Revenues (Quarterly & Semiannual)
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["sanrio_revenue", "mnso_revenue", "fnko_revenue"],
            "sum_series_key": "kidult_pureplay_quarterly_stack",
            "display_name": "Adult collectible pure-play revenue: Sanrio + MINISO + Funko (quarterly, USD)",
            "why_it_matters": "Tracks quarterly USD revenue across three leading character-IP, designer retail, and pop-culture figure operators to gauge global adult self-purchasing demand.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "pop_mart_semiannual_revenue",
                "gaw_semiannual_revenue",
                "dream_intl_revenue",
            ],
            "sum_series_key": "kidult_semiannual_stack",
            "display_name": "Designer toys, hobby miniatures & OEM revenue: Pop Mart + Games Workshop + Dream Intl (H1/H2)",
            "why_it_matters": "Pairs designer blind-box and tabletop miniature leaders with a major upstream plush and molded-vinyl OEM to measure both end-demand and factory order momentum.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["has_wizards", "bbw_retail", "gme_collectibles"],
            "sum_series_key": "kidult_channel_revenue",
            "display_name": "US adult collectible & specialty channel revenue (Wizards + Build-A-Bear + GME Collectibles)",
            "why_it_matters": "Combines tabletop TCG publishing, experiential plush retail, and specialty collectibles distribution to track US kidult channel momentum across distinct formats.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ac_bandai_namco_revenue",
                "ac_takara_tomy_revenue",
                "sanrio_revenue",
                "kotobukiya_revenue",
            ],
            "sum_series_key": "japan_kidult_ip_stack",
            "display_name": "Japanese kidult IP ecosystem revenue: Bandai Namco + Takara Tomy + Sanrio + Kotobukiya (quarterly, USD)",
            "why_it_matters": "Tracks the core Japanese character-IP, Gunpla, Tamagotchi, One Piece TCG, gacha, and adult-statue conglomerates driving global fandom exports.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ebay_revenue",
            "why_it_matters": "Primary US secondary-market resale venue for graded trading cards, vintage toys, and limited-edition collectibles; tracks marketplace take-rate scale.",
        },
        # 2. Adult Mix-Shift Decoupling Inside Legacy Franchises
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "gme_collectibles_share_pct",
                "has_wizards_share_pct",
            ],
            "display_name": "Adult collectibles share of company revenue: GameStop Collectibles vs. Hasbro Wizards (%)",
            "why_it_matters": "Measures the rising share of high-margin collectibles and tabletop gaming within legacy retail and toy franchises, testing structural decoupling from youth and hardware cycles.",
        },
        # 3. Unit-Economics Proof: Gross Margin Trajectory (IP Owners vs. Retail vs. OEM)
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "sanrio_gross_margin_pct",
                "bbw_gross_margin_pct",
                "mnso_gross_margin_pct",
                "fnko_gross_margin_pct",
            ],
            "display_name": "Quarterly gross margins: Sanrio vs. Build-A-Bear vs. MINISO vs. Funko (%)",
            "why_it_matters": "Compares unit economics across character-IP licensing, experiential DTC, and wholesale collectibles; margin compression signals discounting pressure or hype exhaustion.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "gaw_gross_margin_pct",
                "pop_mart_gross_margin_pct",
                "dream_intl_gross_margin_pct",
            ],
            "display_name": "Semiannual gross margins: IP owners (Games Workshop & Pop Mart) vs. upstream OEM (Dream Intl, %)",
            "why_it_matters": "Highlights the wide margin spread captured by proprietary character-IP and hobby ecosystems relative to contract plush and molded-plastic manufacturing.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "ebay_gross_margin_pct",
                "bandai_namco_gross_margin_pct",
                "kotobukiya_gross_margin_pct",
            ],
            "display_name": "Quarterly gross margins: Resale marketplace (eBay) vs. Japanese IP & hobby makers (Bandai Namco, Kotobukiya, %)",
            "why_it_matters": "Contrasts asset-light secondary-market take-rate economics against Japanese IP conglomerates and specialty anime figure manufacturers.",
        },
        # 3b. Secondary-Market Resale Pricing & Card-Grading Throughput (PriceCharting + GemRate)
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "pc_sealed_tcg_index",
                "pc_graded_pokemon_psa10_index",
                "pc_funko_grails_index",
            ],
            "display_name": "Secondary-market collector price indices: Sealed TCG Boxes vs. PSA 10 Pokemon vs. Funko Pop! Grails (rebased=100)",
            "why_it_matters": "Measures actual secondary-market resale appreciation across sealed TCG boxes, PSA 10 blue-chip cards, and Funko Pop! grails to distinguish compounding collector demand from fading hype.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "pc_pokemon_evolving_skies_bb",
                "pc_pokemon_151_etb",
                "pc_onepiece_op01_bb",
            ],
            "display_name": "Flagship sealed TCG box resale prices: Pokemon Evolving Skies BB, 151 ETB & One Piece OP-01 BB (USD)",
            "why_it_matters": "Tracks dollar clearing prices on the most liquid sealed collector boxes across Pokemon and One Piece TCG as a real-time barometer of speculative liquidity.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "pc_psa10_grading_multiplier",
            "why_it_matters": "Median PSA 10 to ungraded raw price multiplier across blue-chip Pokemon singles — tracks financial incentive for collectors to submit cards for grading.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "psa_monthly_grades",
            "why_it_matters": "Monthly PSA total cards graded (GemRate) — direct volume barometer for third-party authentication, collector liquidity, and GameStop's PSA grading partnership.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ebay_pokemon_monthly_gmv",
            "why_it_matters": "Total monthly eBay dollar sales volume across 1,000+ Pokemon characters (GemRate) — actual secondary-market checkout dollars flowing through collectibles resale.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "ebay_pokemon_top5_share_pct",
            "why_it_matters": "Combined share of monthly eBay Pokemon GMV captured by Charizard, Pikachu, Gengar, Mew, and Umbreon — falling share signals healthy broadening into long-tail IP.",
        },
        # 4. Transgenerational IP & Experiential Retailtainment Expansion
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["dis_merch_licensing", "dis_parks_retail_merch"],
            "sum_series_key": "dis_licensing_and_merch_stack",
            "display_name": "Disney IP monetization: Merchandise licensing + Parks retail & merchandise (quarterly)",
            "why_it_matters": "Tracks royalty-backed character licensing and experiential park merchandise sales as a bellwether for transgenerational fandom monetization.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": ["mnso_prc_revenue", "mnso_overseas_revenue"],
            "sum_series_key": "mnso_geo_total",
            "display_name": "MINISO geographic expansion: China vs. Overseas revenue (annual, USD)",
            "why_it_matters": "Measures international adoption of affordable designer collectibles and IP retailtainment beyond mainland China.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "mnso_self_operated_stores",
                "mnso_franchise_sales",
                "mnso_distributor_sales",
                "mnso_online_sales",
            ],
            "sum_series_key": "mnso_channel_total",
            "display_name": "MINISO retail channel shift: Direct flagships vs. Franchisees, Distributors & Online (annual)",
            "why_it_matters": "Tracks rapid scaling of directly operated flagship formats alongside asset-light franchise and online channels.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "fnko_us_revenue",
                "fnko_europe_revenue",
                "fnko_other_intl_revenue",
            ],
            "sum_series_key": "fnko_revenue",
            "display_name": "Funko geographic revenue mix: US vs. Europe vs. Other International (quarterly)",
            "why_it_matters": "Separates North American pop-culture collector demand from European and international sell-through to pinpoint regional slowdowns.",
        },
        # 5. Bear-Case Early Warning: Channel Inventory & Overhang Ratios
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "fnko_inventory",
                "mnso_inventory",
                "bbw_inventory",
                "sanrio_inventory",
            ],
            "sum_series_key": "kidult_inventory_stack",
            "display_name": "Collector operator balance-sheet inventory (Funko + MINISO + Build-A-Bear + Sanrio)",
            "why_it_matters": "Tracks physical merchandise inventory across designer toy and licensed collectible operators to spot supply build-ups ahead of promotional markdowns.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "fnko_inv_to_sales",
                "mnso_inv_to_sales",
                "bbw_inv_to_sales",
            ],
            "display_name": "Channel overhang gauge: Inventory-to-quarterly-sales ratio (Funko, MINISO, Build-A-Bear)",
            "why_it_matters": "Normalizes inventory against quarterly sales velocity; sharp spikes warn of trend obsolescence, over-ordering, and impending margin-diluting liquidations.",
        },
        # 6. Physical Trade & Supply-Chain Diversification
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "hs950440_trading_cards_imports",
            "why_it_matters": "Monthly US customs value of imported playing and trading cards (HS 9504.40) — a direct physical volume barometer for TCG booster and collector card demand.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "hs950440_japan_imports",
                "hs950440_china_imports",
            ],
            "display_name": "US trading-card imports by origin: Japan vs. China (HS 9504.40, monthly USD)",
            "why_it_matters": "Separates Japanese-printed TCG import demand (Pokemon, One Piece, Yu-Gi-Oh!) from Chinese card manufacturing and tariff exposure.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "hs950440_japan_share_pct",
            "why_it_matters": "Japan's monthly share of US playing and trading card imports — tracks US collector appetite for Japanese-origin TCG releases.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "hs9503_import_value",
            "why_it_matters": "Monthly US import value across toys, plush, and molded figures (HS 9503) — tracks upstream wholesale restocking cycles and seasonal ordering.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "hs9503_vietnam_share_pct",
                "hs9503_china_share_pct",
            ],
            "display_name": "US toy & figure import sourcing shift: Vietnam vs. China share (% of HS 9503)",
            "why_it_matters": "Tracks supply-chain migration from China toward Vietnam for plush and vinyl figure manufacturing, signaling tariff resilience and sourcing diversification.",
        },
        # 7. Global Discretionary Retail Demand & Pricing Power
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "us_hobby_sporting_retail_sa",
            "why_it_matters": "Seasonally adjusted US monthly retail sales across hobby, book, and sporting-goods stores — measures discretionary spending velocity in specialty enthusiast channels.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "toys_cpi",
            "why_it_matters": "US consumer price index for toys, games, and hobbies — tracks industry pricing power and ability to sustain premium adult-collector average selling prices.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "us_real_disposable_income_pc",
            "why_it_matters": "Real US disposable personal income per capita — monitors household purchasing-power headroom for non-essential self-gifting and high-ticket hobby spending.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "hk_retail_sales_hkd",
            "why_it_matters": "Official monthly Hong Kong total retail sales value — gauges Asian tourism-driven experiential retail and character-IP foot-traffic conversion.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "canada_retail_sales_cad",
            "why_it_matters": "Seasonally adjusted monthly Canadian retail trade sales — tracks cross-border North American discretionary demand for multi-channel specialty retailers.",
        },
        # 8. Collector Drop Cadence & Cultural Mindshare
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "mtg_major_sets_released",
                "mtg_collector_drops_released",
            ],
            "display_name": "Magic: The Gathering physical release tempo: Major sets vs. Collector & promo drops (quarterly)",
            "why_it_matters": "Tracks quarterly physical release cadence for tabletop expansions and limited collector drops — measures monetization intensity alongside potential collector product fatigue.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "pokemon_tcg_sets_released",
            "why_it_matters": "Quarterly physical Pokemon TCG set releases (TCGdex, ex-mobile TCG Pocket) — tracks release tempo alongside Magic: The Gathering.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "pokemon_tcg_cards_printed",
            "why_it_matters": "Quarterly physical Pokemon TCG cards and secret-rare variants released — captures chase-card bloat and collector wallet strain per set.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "wiki_kidult_ip_basket",
            "why_it_matters": "Combined monthly Wikipedia pageviews across major designer-toy, plush, modeling, and TCG franchises — tracks broad top-of-funnel cultural mindshare.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "wiki_pop_mart_pageviews",
                "wiki_sonny_angel_pageviews",
                "wiki_labubu_pageviews",
            ],
            "display_name": "Designer blind-box & bag-charm mindshare: Pop Mart, Sonny Angel & Labubu (Wikipedia)",
            "why_it_matters": "Tracks monthly search-driven encyclopedia interest in leading blind-box and wearable plush franchises to spot viral surges versus trend cooling.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "wiki_sanrio_hello_kitty_pageviews",
                "wiki_tamagotchi_pageviews",
                "wiki_pokemon_onepiece_tcg_pageviews",
                "wiki_funko_pageviews",
                "wiki_gunpla_pageviews",
            ],
            "display_name": "Evergreen fandom & hobby mindshare: Sanrio, Tamagotchi, Pokemon/One Piece TCG, Funko & Gunpla",
            "why_it_matters": "Compares enduring nostalgic and tabletop franchises across monthly Wikipedia pageviews to distinguish durable IP annuities from short-lived fads.",
        },
        # 9. Management Narrative & Regulatory / Counterfeit Scrutiny
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "kidult_transcript_keywords",
            "why_it_matters": "Quarterly earnings-call mentions of adult collectors, blind boxes, proprietary IP, and experiential retail track management investment focus across public constituents.",
        },
        {
            "chart_type": "bar",
            "metric": "m3_avg",
            "series_key": "fr_counterfeit_enforcement_docs",
            "why_it_matters": "Monthly US Federal Register notices referencing counterfeit goods and intellectual-property enforcement — monitors customs and regulatory scrutiny facing viral collectibles.",
        },
        # 10. Collector Forums: Brand Heat, Resale/Fatigue Chatter, Sentiment & Volume
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ac_popmart_labubu_mentions",
                "ac_sonny_angel_mentions",
                "ac_gunpla_bandai_mentions",
                "ac_funko_loungefly_mentions",
                "ac_sanrio_hellokitty_mentions",
            ],
            "sum_series_key": "ac_named_brands_mentions",
            "display_name": "Adult collectible brand chatter: Pop Mart, Sonny Angel, Gunpla, Funko & Sanrio (weekly)",
            "why_it_matters": "Weekly unique posts across dedicated vinyl-toy, blind-box, and model-kit forums track relative collector heat across major franchises.",
        },
        {
            "chart_type": "bar",
            "metric": "level",
            "series_key": "ac_resale_fatigue_mentions",
            "why_it_matters": "Weekly collector discussions referencing resale prices, scalpers, counterfeits, below-retail markdowns, or drop fatigue — an early barometer for secondary-market stress.",
        },
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "ac_named_brands_sentiment",
                "ac_resale_fatigue_sentiment",
            ],
            "display_name": "Collector community sentiment: Named brands vs. Resale & drop-fatigue threads (weekly)",
            "why_it_matters": "Compares weekly sentiment polarity on brand discussions against secondary-resale threads to flag growing consumer frustration with artificial scarcity or fakes.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "level",
            "series_keys": [
                "ac_sub_vinyltoys_vol",
                "ac_sub_popmart_vol",
                "ac_sub_sonnyangel_vol",
                "ac_sub_gunpla_vol",
                "ac_sub_funkopop_vol",
            ],
            "sum_series_key": "ac_community_volume_total",
            "display_name": "Collector community post volume by subreddit (weekly)",
            "why_it_matters": "Tracks overall enthusiast participation across designer-toy, blind-box, and hobby modeling communities as a high-frequency engagement check.",
        },
        # 10b. High-Frequency Weekly Trackers (DTC Drop Scarcity, Labubu Resale Premiums, PSA TCG Share)
        {
            "chart_type": "multi_line",
            "metric": "level",
            "series_keys": [
                "dtc_collectible_sellout_pct",
                "dtc_sonny_angel_sellout_pct",
                "dtc_goodsmile_sellout_pct",
            ],
            "display_name": "DTC collector drop scarcity: 6-brand mean vs. Sonny Angel & Good Smile sold-out SKU share (weekly, %)",
            "why_it_matters": "Weekly Shopify catalog sell-out rates across Sonny Angel, Good Smile, Kidrobot, Youtooz, Super7, and Mondo — rising sell-out share confirms tight primary supply.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "dtc_collectible_avg_asp",
            "why_it_matters": "Weekly equal-weight average list price across 6 DTC collector storefronts — tracks primary-market ASP discipline and premiumization.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "stockx_labubu_premium_pct",
            "why_it_matters": "Weekly StockX last-sale premium or discount vs. retail across 6 Pop Mart Labubu hero sets — directly detects blind-box hype cooling or below-retail clearance.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "stockx_labubu_last_sale_usd",
            "why_it_matters": "Weekly equal-weight StockX last-sale price across 6 Pop Mart Labubu blind-box sets (USD) — tracks dollar clearing prices for flagship designer-toy drops.",
        },
        {
            "chart_type": "line",
            "metric": "level",
            "series_key": "psa_tcg_share_pct",
            "why_it_matters": "Weekly TCG share of trailing-30-day PSA grading volume (GemRate) — measures how heavily TCGs dominate overall card authentication throughput.",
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
                "series_key": "kidult_pureplay_quarterly_stack",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 30.0,
                "rationale": "Quarterly USD revenue growth across Sanrio, MINISO, and Funko.",
            },
            {
                "series_key": "kidult_semiannual_stack",
                "metric": "yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "Semiannual revenue growth across Pop Mart, Games Workshop, and Dream International OEM.",
            },
            {
                "series_key": "kidult_channel_revenue",
                "source_pack": "trad_toys",
                "metric": "yoy_pct",
                "weight": 0.85,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 30.0,
                "rationale": "US specialty collectibles channel revenue across Wizards of the Coast, Build-A-Bear, and GameStop Collectibles.",
            },
            {
                "series_key": "dis_merch_licensing",
                "metric": "yoy_pct",
                "weight": 0.6,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 20.0,
                "rationale": "Disney merchandise licensing revenue growth — transgenerational IP monetization bellwether.",
            },
            {
                "series_key": "hs950440_trading_cards_imports",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.75,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "US physical playing and trading card imports (HS 9504.40) momentum.",
            },
            {
                "series_key": "us_hobby_sporting_retail_sa",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.6,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 12.0,
                "rationale": "Seasonally adjusted US hobby, book, and sporting-goods retail sales growth.",
            },
            {
                "series_key": "toys_cpi",
                "source_pack": "trad_toys",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.45,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 8.0,
                "rationale": "US toys and hobbies consumer price momentum — gauges premium ASP retention.",
            },
            {
                "series_key": "hk_retail_sales_hkd",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 15.0,
                "rationale": "Hong Kong total retail sales momentum — Asian experiential retail and tourism demand.",
            },
            {
                "series_key": "wiki_kidult_ip_basket",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Top-of-funnel cultural mindshare across adult collectible and designer IP franchises.",
            },
            {
                "series_key": "fnko_inv_to_sales",
                "metric": "yoy_pct",
                "weight": 0.45,
                "polarity": -1.0,
                "enabled": True,
                "yoy_clip_pct": 30.0,
                "rationale": "Bear-case channel overhang risk — rising inventory-to-sales ratios pressure gross margins.",
            },
            {
                "series_key": "psa_monthly_grades",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 40.0,
                "rationale": "PSA monthly card-grading volume momentum — direct authentication and collector liquidity gauge.",
            },
            {
                "series_key": "pc_sealed_tcg_index",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 50.0,
                "rationale": "Secondary-market appreciation across sealed Pokemon and One Piece TCG collector boxes.",
            },
        ],
        "notes": (
            "Blends pure-play collector & OEM revenue growth, US specialty collectibles "
            "channel momentum, Disney licensing, physical trading-card imports, US & HK "
            "discretionary retail, toys CPI pricing power, and collector IP mindshare, "
            "offset by -1.0 polarity on channel inventory-to-sales overhang."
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
    by_id = {x["id"]: i for i, x in enumerate(packs) if isinstance(x, dict) and "id" in x}
    for rec in (
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Fri"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "Adult Collectibles & Kidulting — pure-play revenues/segments, gross margins, mix-shift ratios, inventory overhang, Census HS 9504.40 & HS 9503 sourcing, FRED SA hobby retail/income, HK C&SD, StatCan, Scryfall MTG cadence, Wikipedia collector IPs, transcripts, Federal Register.",
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Mon"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS_PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS_PACK}/latest.json",
            },
            "description": "Weekly Adult Collectibles & Kidulting forums (r/vinyltoys + r/PopMartCollectors + r/SonnyAngel + r/Gunpla + r/funkopop).",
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
    bds = wire_boards()
    wire_scores()
    wire_schedule()
    r2lib.put_json("themedata/themes.json", themes)
    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", bds)
    print(f"Wired {PACK} + {FORUMS_PACK} and synced editorial configs to R2.")


if __name__ == "__main__":
    main()
