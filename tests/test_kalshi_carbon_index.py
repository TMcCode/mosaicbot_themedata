from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi_carbon_index import (  # noqa: E402
    atm_monthly_key,
    period_end_from_event_subtitle,
)


def test_period_end_from_subtitle():
    assert period_end_from_event_subtitle("December 2026") == "2026-12-31"
    assert period_end_from_event_subtitle("November 2026") == "2026-11-30"


def test_atm_monthly_key():
    assert atm_monthly_key("kalshi_sbuxcc_cc_atm") == "kalshi_sbuxcc_cc_monthly"
    assert atm_monthly_key("kalshi_shakft_ft_atm") == "kalshi_shakft_ft_monthly"