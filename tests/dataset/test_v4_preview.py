import os
import unittest
from unittest.mock import patch

from src.dataset import data_loader, v4_preview as preview
from src.dataset.validator import validate_attractions
from src.planning.admission_costs import get_admission_cost
from src.planning.travel_schedule import build_travel_days


class PreviewTests(unittest.TestCase):
    def test_unknown_mode(self):
        with patch.dict(os.environ, MAPOUT_DATASET="typo"):
            with self.assertRaises(ValueError):
                data_loader.get_active_dataset_path()

    def test_missing_hours(self):
        days = build_travel_days("2027-06-15", 1, "09:00", 360)
        rows = [dict(id="1", visit_duration_min="30")]
        self.assertEqual(preview.available_candidates(
            rows, dict(schedules={}, exceptions={}), days), [])

    def test_wrong_mapping(self):
        with patch.object(preview, "load_operational_data",
                          return_value={"operations": {1: {"name": "B"}}}):
            with self.assertRaises(ValueError):
                preview.checked_operations([dict(id="1", name="A")])

    @unittest.skipUnless(preview.CATALOG.exists() and preview.OPERATIONS.exists(),
                         "Local V4 research files required")
    def test_local_bundle(self):
        with patch.dict(os.environ, MAPOUT_DATASET="v4"):
            path = data_loader.get_active_dataset_path()
            self.assertEqual(path, preview.CATALOG)
            rows = data_loader.load_attractions(path)
            _, total, valid, warnings = validate_attractions(rows, verbose=False)
            self.assertEqual((total, valid, warnings), (2515, 2515, 0))
            data = preview.checked_operations(rows)
            self.assertEqual(len(data["schedules"]), 1414)
            self.assertEqual(len(data["prices"]), 1150)
            days = build_travel_days("2027-06-15", 1, "09:00", 360)
            available = preview.available_candidates(rows, data, days)
            self.assertTrue(available)
            self.assertTrue(all(int(r["id"]) in data["schedules"] for r in available))
            self.assertTrue(any(int(r["id"]) not in data["prices"] for r in available))
            for row in rows:
                if int(row["id"]) not in data["prices"]:
                    self.assertIsNone(get_admission_cost(data, row["id"])["admission_eur"])
