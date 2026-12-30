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