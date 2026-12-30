"""Provider index folds free aliases and leaves the live registry alone."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.provider_index import (
    build_provider_index,
    canonical_free_name,
    dataset_in_themedata,
    is_internal_name,
    map_alias_parts,
)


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

    def test_themedata_pulls_are_flagged_and_paid_map_rows_are_not(self):
        self.assertTrue(dataset_in_themedata({"status": "pull", "pack": "aisi_weekly", "series_keys": ["aisi"]}))
        self.assertTrue(dataset_in_themedata({"status": "active", "pack": "crypto_brokerages"}))
        self.assertFalse(dataset_in_themedata({"status": "map_only", "pack": None, "series_keys": []}))
        doc = build_provider_index(
            datasets_doc={
                "datasets": [
                    {
                        "id": "ce_spend",
                        "license": "paid",
                        "status": "map_only",
                        "provider": "Consumer Edge",
                        "source": "consumer_edge",
                    },
                    {
                        "id": "unrate",
                        "license": "free",
                        "status": "pull",
                        "provider": "FRED",
                        "source": "fred",
                        "pack": "dew_defense",
                        "series_keys": ["unrate"],
                    },
                    {
                        "id": "sipri_map",
                        "license": "free",
                        "status": "map_only",
                        "provider": "SIPRI",
                        "source": "sipri",
                    },
                ]
            },
            logos_doc={"providers": {}, "aliases": {}},
            domains_doc={"domains": {}},
        )
        by_name = {p["name"]: p for p in doc["providers"]}
        self.assertFalse(by_name["Consumer Edge"]["in_themedata"])
        self.assertTrue(by_name["FRED"]["in_themedata"])
        self.assertFalse(by_name["SIPRI"]["in_themedata"])
        self.assertEqual(doc["counts"]["in_themedata"], 1)

    def test_map_qualifiers_are_copied_onto_the_provider(self):
        self.assertEqual(map_alias_parts("Semrush"), ["Semrush"])
        doc = build_provider_index(
            datasets_doc={
                "datasets": [
                    {
                        "id": "datos_clickstream_browsing_behavior",
                        "license": "paid",
                        "status": "map_only",
                        "provider": "Datos",
                        "source": "datos",
                        "aliases": "Semrush",
                        "sector": "Consumer & Retail",
                        "canonical_data_type": "Web / App / Clickstream",
                        "data_type": "Clickstream / browsing behavior",
                        "region": "Global",
                        "description": "Anonymized browsing paths.",
                        "provider_description": "Clickstream provider.",
                        "panel": "No reliable public panel-size figure located in the sources reviewed.",
                    }
                ]
            },
            logos_doc={"providers": {}, "aliases": {}},
            domains_doc={"domains": {}},
        )
        datos = doc["providers"][0]
        self.assertEqual(datos["aliases"], ["Semrush"])
        self.assertEqual(datos["provider_description"], "Clickstream provider.")
        self.assertEqual(datos["sectors"], ["Consumer & Retail"])
        self.assertEqual(datos["canonical_data_types"], ["Web / App / Clickstream"])
        self.assertEqual(datos["data_types"], ["Clickstream / browsing behavior"])
        self.assertEqual(datos["datasets"][0]["data_type"], "Clickstream / browsing behavior")
        self.assertEqual(datos["datasets"][0]["description"], "Anonymized browsing paths.")
        self.assertNotIn("panel", datos["datasets"][0])


if __name__ == "__main__":
    unittest.main()
