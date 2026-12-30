"""Kalshi annual / strike auto-roll fingerprints and market resolution."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.kalshi import resolve_series_market  # noqa: E402
from lib.kalshi_pack import (  # noqa: E402
    infer_roll_match,
    ladder_family,
    maybe_ladder_retarget,
    pick_atm_ladder_market,
    resolve_match,
)


class InferRollMatchTests(unittest.TestCase):
    def test_annual_yy_letter_stripped(self):
        self.assertIsNone(
            infer_roll_match(
                "KXPRICEINCREASESPOTIFY", "KXPRICEINCREASESPOTIFY-26B"
            )
        )
        self.assertIsNone(
            infer_roll_match(
                "KXPRICEINCREASESPOTIFY", "KXPRICEINCREASESPOTIFY-27B"
            )
        )
        self.assertIsNone(
            infer_roll_match("KXCRUDEEXPORTBAN", "KXCRUDEEXPORTBAN-27")
        )

    def test_strike_fingerprint_kept(self):
        self.assertEqual(
            infer_roll_match("KXSPOTA", "KXSPOTA-28JANMAU-820000000"),
            "MAU-820000000",
        )

    def test_credit_card_period_event_stripped(self):
        self.assertEqual(
            infer_roll_match("KXSBUXCC", "KXSBUXCC-05JAN27B-T100"),
            "T100",
        )
        self.assertEqual(
            infer_roll_match("KXSBUXCC", "KXSBUXCC-26DEC07-T100"),
            "T100",
        )
        self.assertEqual(
            infer_roll_match("KXFOO", "KXFOO-26NOV-COMP-6"),
            "COMP-6",
        )


class ResolveMatchTests(unittest.TestCase):
    def test_star_means_any_open(self):
        self.assertIsNone(
            resolve_match(
                {
                    "kalshi_series": "KXPRICEINCREASESPOTIFY",
                    "kalshi_ticker": "KXPRICEINCREASESPOTIFY-26B",
                    "kalshi_match": "*",
                }
            )
        )

    def test_infer_annual_when_no_explicit_match(self):
        self.assertIsNone(
            resolve_match(
                {
                    "kalshi_series": "KXPRICEINCREASESPOTIFY",
                    "kalshi_ticker": "KXPRICEINCREASESPOTIFY-26B",
                }
            )
        )

    def test_explicit_strike_match_wins(self):
        self.assertEqual(
            resolve_match(
                {
                    "kalshi_series": "KXSPOTA",
                    "kalshi_ticker": "KXSPOTA-28JANMAU-820000000",
                    "kalshi_match": "MAU-820000000",
                }
            ),
            "MAU-820000000",
        )


class ResolveSeriesMarketAnnualTests(unittest.TestCase):
    def test_stays_on_preferred_while_live(self):
        mkts = [
            {
                "ticker": "KXPRICEINCREASESPOTIFY-26B",
                "status": "active",
                "close_time": "2026-12-31T15:00:00Z",
            },
            {
                "ticker": "KXPRICEINCREASESPOTIFY-27B",
                "status": "active",
                "close_time": "2027-12-31T15:00:00Z",
            },
        ]
        now = datetime(2026, 6, 15, tzinfo=timezone.utc)
        with patch("lib.kalshi.list_series_markets", return_value=mkts):
            m = resolve_series_market(
                "KXPRICEINCREASESPOTIFY",
                match=None,
                preferred_ticker="KXPRICEINCREASESPOTIFY-26B",
                now=now,
            )
        self.assertEqual(m["ticker"], "KXPRICEINCREASESPOTIFY-26B")

    def test_rolls_to_next_year_after_preferred_close(self):
        mkts = [
            {
                "ticker": "KXPRICEINCREASESPOTIFY-26B",
                "status": "active",
                "close_time": "2026-12-31T15:00:00Z",
            },
            {
                "ticker": "KXPRICEINCREASESPOTIFY-27B",
                "status": "active",
                "close_time": "2027-12-31T15:00:00Z",
            },
        ]
        now = datetime(2027, 1, 2, tzinfo=timezone.utc)
        with patch("lib.kalshi.list_series_markets", return_value=mkts):
            m = resolve_series_market(
                "KXPRICEINCREASESPOTIFY",
                match=None,
                preferred_ticker="KXPRICEINCREASESPOTIFY-26B",
                now=now,
            )
        self.assertEqual(m["ticker"], "KXPRICEINCREASESPOTIFY-27B")

    def test_rolls_when_preferred_missing_picks_farthest_close(self):
        mkts = [
            {
                "ticker": "KXPRICEINCREASESPOTIFY-27",
                "status": "active",
                "close_time": "2027-12-31T15:00:00Z",
            },
            {
                "ticker": "KXPRICEINCREASESPOTIFY-27B",
                "status": "active",
                "close_time": "2027-12-31T18:00:00Z",
            },
        ]
        now = datetime(2027, 1, 2, tzinfo=timezone.utc)
        with patch("lib.kalshi.list_series_markets", return_value=mkts):
            m = resolve_series_market(
                "KXPRICEINCREASESPOTIFY",
                match=None,
                preferred_ticker="KXPRICEINCREASESPOTIFY-26B",
                now=now,
            )
        self.assertEqual(m["ticker"], "KXPRICEINCREASESPOTIFY-27B")


def _mau(ticker_suffix: str, mid: float, *, oi: float = 100.0) -> dict:
    return {
        "ticker": f"KXSPOTA-28JANMAU-{ticker_suffix}",
        "status": "active",
        "close_time": "2028-03-31T05:00:00Z",
        "yes_bid_dollars": f"{mid - 0.01:.4f}",
        "yes_ask_dollars": f"{mid + 0.01:.4f}",
        "open_interest_fp": oi,
        "volume_fp": oi,
    }


class LadderAtmTests(unittest.TestCase):
    def test_ladder_family(self):
        self.assertEqual(ladder_family("MAU-820000000"), "MAU")
        self.assertEqual(ladder_family("COMP-6"), "COMP")
        self.assertEqual(ladder_family("T100P5"), "T")
        self.assertEqual(ladder_family("T98"), "T")
        self.assertIsNone(ladder_family("*"))

    def test_pick_atm_closest_to_half(self):
        mkts = [
            _mau("810000000", 0.95, oi=500),
            _mau("820000000", 0.49, oi=200),
            _mau("830000000", 0.08, oi=800),
        ]
        picked = pick_atm_ladder_market(
            mkts, series_ticker="KXSPOTA", family="MAU"
        )
        self.assertEqual(picked["ticker"], "KXSPOTA-28JANMAU-820000000")

    def test_stays_in_band_resets_streak(self):
        mkts = [_mau("820000000", 0.50), _mau("830000000", 0.08)]
        meta = {
            "kalshi_ladder": True,
            "kalshi_ladder_family": "MAU",
            "kalshi_atm_band": [0.15, 0.85],
            "kalshi_atm_patience": 2,
        }
        with patch("lib.kalshi.list_series_markets", return_value=mkts):
            match, pref, state = maybe_ladder_retarget(
                meta,
                series_ticker="KXSPOTA",
                match="MAU-820000000",
                preferred_ticker="KXSPOTA-28JANMAU-820000000",
                prior_meta={"atm_outside_streak": 1},
            )
        self.assertEqual(match, "MAU-820000000")
        self.assertEqual(pref, "KXSPOTA-28JANMAU-820000000")
        self.assertEqual(state["atm_outside_streak"], 0)
        self.assertFalse(state["ladder_retarget"])

    def test_patience_before_retarget(self):
        mkts = [_mau("820000000", 0.98), _mau("830000000", 0.45, oi=300)]
        meta = {
            "kalshi_ladder": True,
            "kalshi_ladder_family": "MAU",
            "kalshi_atm_band": [0.15, 0.85],
            "kalshi_atm_patience": 2,
        }
        with patch("lib.kalshi.list_series_markets", return_value=mkts):
            match, pref, state = maybe_ladder_retarget(
                meta,
                series_ticker="KXSPOTA",
                match="MAU-820000000",
                preferred_ticker="KXSPOTA-28JANMAU-820000000",
                prior_meta={"atm_outside_streak": 0},
            )
        self.assertEqual(match, "MAU-820000000")
        self.assertEqual(state["atm_outside_streak"], 1)
        self.assertFalse(state["ladder_retarget"])

        with patch("lib.kalshi.list_series_markets", return_value=mkts):
            match, pref, state = maybe_ladder_retarget(
                meta,
                series_ticker="KXSPOTA",
                match="MAU-820000000",
                preferred_ticker="KXSPOTA-28JANMAU-820000000",
                prior_meta={"atm_outside_streak": 1},
            )
        self.assertEqual(match, "MAU-830000000")
        self.assertEqual(pref, "KXSPOTA-28JANMAU-830000000")
        self.assertTrue(state["ladder_retarget"])
        self.assertEqual(state["atm_outside_streak"], 0)

    def test_missing_strike_retargets_immediately(self):
        mkts = [_mau("830000000", 0.48), _mau("840000000", 0.20)]
        meta = {
            "kalshi_ladder": True,
            "kalshi_ladder_family": "MAU",
            "kalshi_atm_patience": 2,
        }
        with patch("lib.kalshi.list_series_markets", return_value=mkts):
            match, pref, state = maybe_ladder_retarget(
                meta,
                series_ticker="KXSPOTA",
                match="MAU-820000000",
                preferred_ticker="KXSPOTA-28JANMAU-820000000",
                prior_meta={},
            )
        self.assertEqual(match, "MAU-830000000")
        self.assertEqual(pref, "KXSPOTA-28JANMAU-830000000")
        self.assertTrue(state["ladder_retarget"])


if __name__ == "__main__":
    unittest.main()
