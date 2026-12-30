"""Manual TimBot rows survive a paid map rebuild."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_ROOT / "scripts"))

from import_alt_data_map import import_map  # noqa: E402


class ImportAltDataMapTests(unittest.TestCase):
    def test_manual_paid_row_survives_csv_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path = root / "map.csv"
            datasets_path = root / "datasets.json"
            manual_path = root / "datasets_manual.json"
            csv_path.write_text(
                "Provider,Included brands / aliases,Sector,Canonical data type,Data type,"
                "Source region,Panel / tracked universe,Provider description,Dataset description\n"
                "FactSet,,Financial Services,Company / Financial,Estimates,Global,,Market data,Consensus estimates\n",
                encoding="utf-8",
            )
            datasets_path.write_text(
                json.dumps(
                    {
                        "datasets": [
                            {"id": "unrate", "license": "free", "status": "pull", "source": "fred"},
                            {
                                "id": "old_paid",
                                "license": "paid",
                                "status": "map_only",
                                "provider": "Old Paid",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            manual_path.write_text(
                json.dumps(
                    {
                        "datasets": [
                            {
                                "id": "north_data_web_traffic",
                                "license": "paid",
                                "status": "map_only",
                                "provider": "North Data",
                                "data_type": "Web traffic",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            stats = import_map(csv_path, datasets_path, manual_path)
            doc = json.loads(datasets_path.read_text(encoding="utf-8"))
            ids = {row["id"] for row in doc["datasets"]}
            self.assertIn("unrate", ids)
            self.assertIn("factset_estimates", ids)
            self.assertIn("north_data_web_traffic", ids)
            self.assertNotIn("old_paid", ids)
            self.assertEqual(stats["manual"], 1)


if __name__ == "__main__":
    unittest.main()
