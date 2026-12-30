from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi_company_equity import resolve_company_tickers  # noqa: E402


def test_override_subsidiary():
    assert resolve_company_tickers("alani-nu", "Alani Nu", ["ALANI"]) == ["CELH"]


def test_suppress_bad_guess():
    assert resolve_company_tickers("exxonmobil", "ExxonMobil", ["EXXON"]) == ["XOM"]


def test_passthrough_good_guess():
    assert resolve_company_tickers("starbucks", "Starbucks", ["SBUX"]) == ["SBUX"]


def test_parent_equity_for_brand_apps_and_restaurants():
    assert resolve_company_tickers(
        "hulu-stream-shows-movies", "Hulu: Stream shows & movies", ["HULU"]
    ) == ["DIS"]
    assert resolve_company_tickers("kfc", "KFC", ["KFC"]) == ["YUM"]
    assert resolve_company_tickers("uber-eats", "Uber Eats", ["UBERE"]) == ["UBER"]
    assert resolve_company_tickers("ihop", "IHOP", ["IHOP"]) == ["DIN"]
    assert resolve_company_tickers("sprite", "Sprite", []) == ["KO"]
    assert resolve_company_tickers("rockstar-energy", "Rockstar Energy", []) == ["PEP"]