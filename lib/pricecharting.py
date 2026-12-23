"""PriceCharting secondary-market collector price history client.

PriceCharting embeds full monthly historical series (``VGPC.chart_data``) directly
in public item HTML pages (prices stored in US cents). Polite rate limiting
avoids burst 403s.

Used by ``adult_collectibles`` for:
  - Sealed TCG box secondary-market index & flagship bellwethers (Pokemon / One Piece)
  - PSA 10 blue-chip graded Pokemon singles index + PSA 10 / raw grading multiplier
  - Funko Pop! mint-in-box grails index
  - Top-card category baskets (Pokemon, One Piece, MTG, Yu-Gi-Oh, sports): index + median USD
"""

from __future__ import annotations

import json
import math
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from statistics import median
from typing import Any

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

# Sealed TCG hero boxes: PriceCharting stores sealed market price under ``used``
# (the primary ungraded product column for sealed boxes).
SEALED_TCG_BASKET: list[dict[str, str]] = [
    {
        "id": "pkmn_evolving_skies_bb",
        "path": "/game/pokemon-evolving-skies/booster-box",
        "field": "used",
        "label": "Pokemon Evolving Skies Booster Box",
    },
    {
        "id": "pkmn_hidden_fates_etb",
        "path": "/game/pokemon-hidden-fates/elite-trainer-box",
        "field": "used",
        "label": "Pokemon Hidden Fates ETB",
    },
    {
        "id": "pkmn_crown_zenith_etb",
        "path": "/game/pokemon-crown-zenith/elite-trainer-box",
        "field": "used",
        "label": "Pokemon Crown Zenith ETB",
    },
    {
        "id": "pkmn_151_etb",
        "path": "/game/pokemon-scarlet-&-violet-151/elite-trainer-box",
        "field": "used",
        "label": "Pokemon 151 ETB",
    },
    {
        "id": "op_op01_bb",
        "path": "/game/one-piece-romance-dawn/booster-box",
        "field": "used",
        "label": "One Piece OP-01 Romance Dawn Booster Box",
    },
    {
        "id": "op_op05_bb",
        "path": "/game/one-piece-awakening-of-the-new-era/booster-box",
        "field": "used",
        "label": "One Piece OP-05 Awakening Booster Box",
    },
]

# Blue-chip Pokemon singles: ``manualonly`` = PSA 10, ``used`` = ungraded/raw.
GRADED_POKEMON_BASKET: list[dict[str, str]] = [
    {
        "id": "pkmn_charizard_base",
        "path": "/game/pokemon-base-set/charizard-4",
        "label": "Base Set Charizard #4",
    },
    {
        "id": "pkmn_lugia_neo",
        "path": "/game/pokemon-neo-genesis/lugia-9",
        "label": "Neo Genesis Lugia #9",
    },
    {
        "id": "pkmn_umbreon_vmax",
        "path": "/game/pokemon-evolving-skies/umbreon-vmax-215",
        "label": "Evolving Skies Umbreon VMAX #215",
    },
    {
        "id": "pkmn_van_gogh_pikachu",
        "path": "/game/pokemon-promo/pikachu-with-grey-felt-hat-85",
        "label": "Van Gogh Pikachu #85",
    },
]

# Funko Pop! mint-in-box (``new``) secondary-market grails basket.
FUNKO_GRAILS_BASKET: list[dict[str, str]] = [
    {
        "id": "funko_vegeta",
        "path": "/game/funko-pop-animation/planet-arlia-vegeta-10",
        "field": "new",
        "label": "Planet Arlia Vegeta #10",
    },
    {
        "id": "funko_brook",
        "path": "/game/funko-pop-animation/brook-358",
        "field": "new",
        "label": "One Piece Brook #358",
    },
    {
        "id": "funko_luffy_g5",
        "path": "/game/funko-pop-animation/luffy-gear-five-chase-gitd-1607",
        "field": "new",
        "label": "Luffy Gear Five Chase #1607",
    },
    {
        "id": "funko_spiderman_met",
        "path": "/game/funko-pop-marvel/spider-man-metallic-3",
        "field": "new",
        "label": "Spider-Man Metallic #03",
    },
    {
        "id": "funko_luke_jedi",
        "path": "/game/funko-pop-star-wars/luke-skywalker-jedi-11",
        "field": "new",
        "label": "Luke Skywalker Jedi #11",
    },
    {
        "id": "funko_steamboat_willie",
        "path": "/game/funko-pop-disney/steamboat-willie-24",
        "field": "new",
        "label": "Steamboat Willie #24",
    },
]


# Top-card baskets across TCG + sports. Fixed membership; prices come from
# PriceCharting's eBay-sold-derived monthly series (``manualonly`` = PSA 10,
# ``used`` = ungraded). Each basket publishes a chain-linked index and a fixed-basket
# median USD price (median is robust to a single grail dominating the level).
# ``min_members`` = minimum cards with a print in a month before the median is shown.
CARD_BASKETS: dict[str, dict[str, Any]] = {
    "pkmn_vintage_psa10": {
        "field": "manualonly",
        "base_date": "2021-02-01",
        "min_members": 5,
        "cards": [
            "/game/pokemon-base-set/charizard-4",
            "/game/pokemon-base-set/pikachu-58",
            "/game/pokemon-base-set/blastoise-2",
            "/game/pokemon-base-set/venusaur-15",
            "/game/pokemon-base-set/mewtwo-10",
            "/game/pokemon-fossil/gengar-5",
            "/game/pokemon-team-rocket/dark-charizard-4",
            "/game/pokemon-neo-genesis/lugia-9",
        ],
    },
    "pkmn_modern_psa10": {
        "field": "manualonly",
        "base_date": "2022-09-01",
        "min_members": 5,
        "cards": [
            "/game/pokemon-evolving-skies/umbreon-vmax-215",
            "/game/pokemon-evolving-skies/rayquaza-vmax-218",
            "/game/pokemon-lost-origin/giratina-v-186",
            "/game/pokemon-promo/pikachu-with-grey-felt-hat-85",
            "/game/pokemon-scarlet-&-violet-151/charizard-ex-199",
            "/game/pokemon-scarlet-&-violet-151/mew-ex-205",
            "/game/pokemon-paldean-fates/charizard-ex-234",
            "/game/pokemon-celebrations/charizard-4",
        ],
    },
    "pkmn_modern_raw": {
        "field": "used",
        "base_date": "2022-09-01",
        "min_members": 5,
        "cards": [
            "/game/pokemon-evolving-skies/umbreon-vmax-215",
            "/game/pokemon-evolving-skies/rayquaza-vmax-218",
            "/game/pokemon-lost-origin/giratina-v-186",
            "/game/pokemon-promo/pikachu-with-grey-felt-hat-85",
            "/game/pokemon-scarlet-&-violet-151/charizard-ex-199",
            "/game/pokemon-scarlet-&-violet-151/mew-ex-205",
            "/game/pokemon-paldean-fates/charizard-ex-234",
            "/game/pokemon-celebrations/charizard-4",
        ],
    },
    "onepiece_psa10": {
        "field": "manualonly",
        "base_date": "2023-12-01",
        "min_members": 4,
        "cards": [
            "/game/one-piece-romance-dawn/roronoa-zoro-op01-025",
            "/game/one-piece-romance-dawn/shanks-op01-120",
            "/game/one-piece-romance-dawn/trafalgar-law-op01-047",
            "/game/one-piece-romance-dawn/yamato-op01-121",
            "/game/one-piece-romance-dawn/nami-op01-016",
            "/game/one-piece-romance-dawn/sanji-op01-013",
        ],
    },
    "mtg_power9_raw": {
        "field": "used",
        "base_date": "2021-05-01",
        "min_members": 4,
        "cards": [
            "/game/magic-alpha/black-lotus",
            "/game/magic-alpha/mox-sapphire",
            "/game/magic-alpha/time-walk",
            "/game/magic-alpha/ancestral-recall",
        ],
    },
    "mtg_modern_raw": {
        "field": "used",
        "base_date": "2022-09-01",
        "min_members": 3,
        "cards": [
            "/game/magic-modern-horizons-2/ragavan-nimble-pilferer-138",
            "/game/magic-dominaria-united/sheoldred-the-apocalypse-107",
            "/game/magic-alliances/force-of-will",
        ],
    },
    "ygo_lob_psa10": {
        "field": "manualonly",
        "base_date": "2022-02-01",
        "min_members": 4,
        "cards": [
            "/game/yugioh-legend-of-blue-eyes-white-dragon/blue-eyes-white-dragon-lob-001",
            "/game/yugioh-legend-of-blue-eyes-white-dragon/dark-magician-lob-005",
            "/game/yugioh-legend-of-blue-eyes-white-dragon/red-eyes-black-dragon-lob-070",
            "/game/yugioh-legend-of-blue-eyes-white-dragon/exodia-the-forbidden-one-lob-124",
        ],
    },
    "sports_psa10": {
        "field": "manualonly",
        "base_date": "2021-02-01",
        "min_members": 6,
        "cards": [
            "/game/basketball-cards-1986-fleer/michael-jordan-57",
            "/game/basketball-cards-2003-topps-chrome/lebron-james-111",
            "/game/baseball-cards-2011-topps-update/mike-trout-us175",
            "/game/basketball-cards-2018-panini-prizm/luka-doncic-280",
            "/game/basketball-cards-2023-panini-prizm/victor-wembanyama-136",
            "/game/football-cards-2017-panini-prizm/patrick-mahomes-ii-269",
            "/game/baseball-cards-2018-topps-update/shohei-ohtani-us285",
            "/game/basketball-cards-1996-topps-chrome/kobe-bryant-138",
        ],
    },
}


def _fetch_chart_data(path: str, *, retries: int = 2, pause_s: float = 0.85) -> dict[str, list[list[float]]]:
    url = "https://www.pricecharting.com" + path
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": UA,
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                html = resp.read().decode("utf-8", "ignore")
            m = re.search(r"VGPC\.chart_data\s*=\s*(\{.*?\});", html, re.S)
            if not m:
                return {}
            return json.loads(m.group(1))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (403, 429, 503) and attempt < retries:
                time.sleep(pause_s * (attempt + 2) * 2.0)
                continue
            return {}
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(pause_s * 2.0)
                continue
            return {}
    return {}


def _extract_monthly_usd(
    chart_data: dict[str, Any], field: str, *, min_date: str = "2020-01-01"
) -> dict[str, float]:
    """Convert VGPC.chart_data[field] ([ms, cents]) into {YYYY-MM-01: usd}."""
    raw = chart_data.get(field) or []
    out: dict[str, float] = {}
    for row in raw:
        if not isinstance(row, list) or len(row) < 2:
            continue
        ts_ms, cents = row[0], row[1]
        if not cents or float(cents) <= 0:
            continue
        dt = datetime.fromtimestamp(float(ts_ms) / 1000.0, tz=timezone.utc)
        d = f"{dt.year:04d}-{dt.month:02d}-01"
        if d < min_date:
            continue
        out[d] = round(float(cents) / 100.0, 2)
    return out


def _chain_linked_index(
    series_list: list[dict[str, float]],
    *,
    base_date: str | None = None,
    min_active: int = 2,
    geometric: bool = False,
) -> list[dict[str, float]]:
    """Build an equal-weight chain-linked monthly index (100.0 at start) with no composition jumps.

    ``geometric=True`` links the mean *log* return (geometric mean of price relatives),
    which removes the upward drift arithmetic linking adds on noisy / sparse-sale cards.
    """
    all_dates = sorted({d for s in series_list for d in s})
    if not all_dates:
        return []
    eligible = [
        d for d in all_dates if sum(1 for s in series_list if d in s and s[d] > 0) >= min_active
    ]
    if base_date:
        eligible = [d for d in eligible if d >= base_date]
    if not eligible:
        return []

    pts: list[dict[str, float]] = [{"date": eligible[0], "value": 100.0}]
    lvl = 100.0
    for i in range(1, len(eligible)):
        d_prev, d_cur = eligible[i - 1], eligible[i]
        rets: list[float] = []
        for s in series_list:
            p0, p1 = s.get(d_prev), s.get(d_cur)
            if p0 and p1 and p0 > 0 and p1 > 0:
                r = (p1 / p0) - 1.0
                # Clip single-month data artifacts to [-60%, +150%]
                rets.append(max(-0.60, min(1.50, r)))
        if rets:
            if geometric:
                lvl *= math.exp(sum(math.log(1.0 + r) for r in rets) / len(rets))
            else:
                lvl *= 1.0 + (sum(rets) / len(rets))
        pts.append({"date": d_cur, "value": round(lvl, 2)})
    return pts


def _basket_median(
    series_list: list[dict[str, float]], *, base_date: str, min_members: int
) -> list[dict[str, float]]:
    """Median USD across a fixed basket per month (needs ``min_members`` prints)."""
    by_month: dict[str, list[float]] = defaultdict(list)
    for s in series_list:
        for d, v in s.items():
            if d >= base_date and v > 0:
                by_month[d].append(v)
    return [
        {"date": d, "value": round(median(vs), 2)}
        for d, vs in sorted(by_month.items())
        if len(vs) >= min_members
    ]


def fetch_card_basket_bundle(
    cache: dict[str, dict[str, Any]] | None = None, *, pause_s: float = 0.85
) -> tuple[dict[str, list[dict[str, float]]], list[str]]:
    """Per-category top-card indices + fixed-basket median prices.

    Emits ``pc_<basket>_index`` and ``pc_<basket>_median_usd`` for each entry in
    ``CARD_BASKETS``. ``cache`` (path -> chart_data) avoids refetching item pages.
    """
    cache = cache if cache is not None else {}
    out: dict[str, list[dict[str, float]]] = {}
    notes: list[str] = []

    def _cd(path: str) -> dict[str, Any]:
        if path not in cache:
            cache[path] = _fetch_chart_data(path, pause_s=pause_s)
            time.sleep(pause_s)
        return cache[path]

    for bid, spec in CARD_BASKETS.items():
        maps: list[dict[str, float]] = []
        for path in spec["cards"]:
            m = _extract_monthly_usd(_cd(path), spec["field"], min_date=spec["base_date"])
            if m:
                maps.append(m)
        n, total = len(maps), len(spec["cards"])
        notes.append(f"pricecharting: cards {bid} ok={n}/{total}")
        if n < max(2, int(spec["min_members"]) - 1):
            continue  # too thin to publish honestly; keep prior history
        out[f"pc_{bid}_index"] = _chain_linked_index(
            maps, base_date=spec["base_date"], min_active=2, geometric=True
        )
        out[f"pc_{bid}_median_usd"] = _basket_median(
            maps, base_date=spec["base_date"], min_members=int(spec["min_members"])
        )
    return out, notes


def fetch_collector_market_bundle(*, pause_s: float = 0.85) -> tuple[dict[str, list[dict[str, float]]], list[str]]:
    """Fetch PriceCharting monthly secondary-market indices & flagship bellwethers.

    Returns ``(series_by_key, notes)``.
    """
    out: dict[str, list[dict[str, float]]] = {}
    notes: list[str] = []
    cache: dict[str, dict[str, Any]] = {}

    def _cd(path: str) -> dict[str, Any]:
        if path not in cache:
            cache[path] = _fetch_chart_data(path, pause_s=pause_s)
        return cache[path]

    # 1. Sealed TCG basket + individual bellwethers
    sealed_maps: list[dict[str, float]] = []
    sealed_by_id: dict[str, dict[str, float]] = {}
    for spec in SEALED_TCG_BASKET:
        cd = _cd(spec["path"])
        m = _extract_monthly_usd(cd, spec["field"])
        if m:
            sealed_maps.append(m)
            sealed_by_id[spec["id"]] = m
        time.sleep(pause_s)

    out["pc_sealed_tcg_index"] = _chain_linked_index(sealed_maps, base_date="2022-03-01", min_active=2)
    for sid, key in (
        ("pkmn_evolving_skies_bb", "pc_pokemon_evolving_skies_bb"),
        ("pkmn_151_etb", "pc_pokemon_151_etb"),
        ("op_op01_bb", "pc_onepiece_op01_bb"),
    ):
        m = sealed_by_id.get(sid) or {}
        out[key] = [{"date": d, "value": v} for d, v in sorted(m.items())]
    notes.append(f"pricecharting: sealed_tcg ok={len(sealed_maps)}/{len(SEALED_TCG_BASKET)}")

    # 2. Blue-chip Pokemon singles: PSA 10 index + PSA 10 / raw multiplier
    psa10_maps: list[dict[str, float]] = []
    mult_by_month: dict[str, list[float]] = defaultdict(list)
    for spec in GRADED_POKEMON_BASKET:
        cd = _cd(spec["path"])
        m_psa10 = _extract_monthly_usd(cd, "manualonly")
        m_raw = _extract_monthly_usd(cd, "used")
        if m_psa10:
            psa10_maps.append(m_psa10)
        for d in set(m_psa10) & set(m_raw):
            if m_raw[d] > 0 and m_psa10[d] > m_raw[d]:
                mult_by_month[d].append(m_psa10[d] / m_raw[d])
        time.sleep(pause_s)

    out["pc_graded_pokemon_psa10_index"] = _chain_linked_index(
        psa10_maps, base_date="2021-02-01", min_active=2
    )
    out["pc_psa10_grading_multiplier"] = [
        {"date": d, "value": round(median(vs), 2)}
        for d, vs in sorted(mult_by_month.items())
        if len(vs) >= 2
    ]
    notes.append(f"pricecharting: graded_pokemon ok={len(psa10_maps)}/{len(GRADED_POKEMON_BASKET)}")

    # 3. Funko Pop! mint-in-box grails index
    funko_maps: list[dict[str, float]] = []
    for spec in FUNKO_GRAILS_BASKET:
        cd = _cd(spec["path"])
        m = _extract_monthly_usd(cd, spec["field"])
        if m:
            funko_maps.append(m)
        time.sleep(pause_s)

    out["pc_funko_grails_index"] = _chain_linked_index(
        funko_maps, base_date="2024-07-01", min_active=3
    )
    notes.append(f"pricecharting: funko_grails ok={len(funko_maps)}/{len(FUNKO_GRAILS_BASKET)}")

    # 4. Top-card category baskets (Pokemon / One Piece / MTG / Yu-Gi-Oh / sports)
    card_out, card_notes = fetch_card_basket_bundle(cache, pause_s=pause_s)
    out.update(card_out)
    notes.extend(card_notes)

    return out, notes
