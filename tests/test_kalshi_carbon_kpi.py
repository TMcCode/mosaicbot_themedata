"""Kalshi Carbon Arc series classification."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi_carbon_kpi import (  # noqa: E402
    classify_series,
    company_name_from_title,
    guess_equity_ticker,
    series_key_for,
)


def test_classify_credit_card():
    assert classify_series("KXSBUXCC", "Starbucks Credit Card Spend") == "credit_card_spend"
    assert (
        classify_series("KXWMTCCD", "Walmart Daily Credit Card Spend")
        == "credit_card_spend_daily"
    )


def test_classify_foot_traffic():
    assert classify_series("KXSHAKFT", "Shake Shack Foot Traffic") == "foot_traffic"


def test_classify_arrays():
    assert classify_series("KXFASTARRAY", "Fast food credit card spend array") == "sector_array"


def test_guess_ticker():
    assert guess_equity_ticker("KXSBUXCC") == "SBUX"
    assert guess_equity_ticker("KXSHAKFT") == "SHAK"


def test_company_name():
    assert company_name_from_title(
        "McDonald's credit card spend growth in December 2026", "credit_card_spend"
    ).startswith("McDonald")


def test_series_key():
    assert series_key_for("KXSBUXCC", "credit_card_spend") == "kalshi_sbuxcc_cc_atm"