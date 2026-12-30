"""Provider index folds free aliases and leaves the live registry alone."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.provider_index import build_provider_index, canonical_free_name, is_internal_name


class ProviderIndexTests(unittest.TestCase):
    def test_free_aliases_fold(self):
        self.assertEqual(canonical_free_name("fred"), "FRED")
        self.assertEqual(canonical_free_name("BLS / FRED"), "BLS")
        self.assertEqual(canonical_free_name("US Census Bureau"), "U.S. Census Bureau")
        self.assertEqual(canonical_free_name("Arctic Shift / Reddit"), "Reddit")
        self.assertEqual(canonical_free_name("pricecharting"), "PriceCharting")
        self.assertEqual(canonical_free_name("federal_register_bis"), "Federal Register")
        self.assertEqual(canonical_free_name("Ramp / Census BTOS"), "Ramp")
        self.assertEqual(canonical_free_name("DRAMeXchange / TrendForce (public board)"), "TrendForce")
        self.assertEqual(canonical_free_name("edgar_consulting"), "SEC")

    def test_internal_pulls_are_flagged(self):
        self.assertTrue(is_internal_name("fmp_revenue_ticker"))
        self.assertTrue(is_internal_name("derived_sum"))
        self.assertTrue(is_internal_name("mnso_overseas_geo"))
        self.assertFalse(is_internal_name("FRED"))
        self.assertFalse(is_internal_name("Consumer Edge"))

    def test_paid_names_stay_distinct_and_fred_rows_fold(self):
        doc = build_provider_index(
            datasets_doc={
                "datasets": [
                    {"id": "ce_spend", "license": "paid", "provider": "Consumer Edge", "source": "consumer_edge"},
                    {"id": "sp_panjiva", "license": "paid", "provider": "S&P Global Panjiva", "source": "panjiva"},
                    {"id": "8451_a", "license": "paid", "provider": "84.51°", "source": "8451"},
                    {"id": "8451_b", "license": "paid", "provider": "84.51˚", "source": "8451"},
                    {"id": "unrate", "license": "free", "provider": "FRED", "source": "fred"},
                    {"id": "cpi", "license": "public", "source": "fred"},
                    {"id": "bls_jobs", "license": "free", "provider": "BLS / FRED", "source": "bls"},
                    {"id": "aapl_rev", "license": "free", "provider": "fmp_revenue_ticker", "source": "fmp_revenue_ticker"},
                ]
            },
            logos_doc={"providers": {}, "aliases": {"S&P Global Panjiva": "S&P Global"}},
            domains_doc={"domains": {}},
        )
        names = {p["name"] for p in doc["providers"]}
        self.assertIn("Consumer Edge", names)
        self.assertIn("S&P Global Panjiva", names)
        self.assertNotIn("S&P Global", names)
        self.assertEqual(sum(1 for p in doc["providers"] if p["name"].startswith("84.51")), 1)
        self.assertIn("FRED", names)
        self.assertIn("BLS", names)
        self.assertNotIn("fmp_revenue_ticker", names)
        fred = next(p for p in doc["providers"] if p["name"] == "FRED")
        self.assertEqual(set(fred["dataset_ids"]), {"unrate", "cpi"})
        self.assertGreaterEqual(doc["counts"]["skipped_internal_rows"], 1)


if __name__ == "__main__":
    unittest.main()
