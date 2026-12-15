import csv
import unittest
from pathlib import Path

from src.dataset.data_loader import load_attractions
from src.dataset.validator import validate_attractions


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OPERATIONS = DATA / "operations"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


class TestOperationalDataset(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.old = load_attractions(
            DATA / "versions" / "attractions_v2_enriched.csv"
        )

        cls.new = load_attractions(
            DATA / "versions" / "attractions_v3_enriched.csv"
        )

        cls.operations = read_csv(
            OPERATIONS / "attraction_operations.csv"
        )

        cls.schedules = read_csv(
            OPERATIONS / "opening_schedule.csv"
        )

        cls.prices = read_csv(
            OPERATIONS / "admission_prices.csv"
        )

        cls.exceptions = read_csv(
            OPERATIONS / "schedule_exceptions.csv"
        )

        cls.sources = read_csv(
            OPERATIONS / "source_register.csv"
        )

        cls.ids = {int(row["id"]) for row in cls.new}

    def test_attraction_count(self):
        self.assertEqual(len(self.new), 1150)

    def test_unique_attraction_ids(self):
        self.assertEqual(len(self.ids), len(self.new))

    def test_original_ids_preserved(self):
        old_ids = {int(row["id"]) for row in self.old}
        self.assertEqual(old_ids, self.ids)

    def test_attraction_validation(self):
        attractions, total, valid, warnings = (
            validate_attractions(self.new, verbose=False)
        )

        self.assertEqual(total, 1150)
        self.assertEqual(valid, 1150)
        self.assertEqual(warnings, 0)

    def test_operations_coverage(self):
        ids = [int(row["id"]) for row in self.operations]

        self.assertEqual(len(ids), 1150)
        self.assertEqual(set(ids), self.ids)

    def test_schedule_coverage(self):
        ids = {int(row["id"]) for row in self.schedules}
        self.assertEqual(ids, self.ids)

    def test_price_coverage(self):
        ids = {int(row["id"]) for row in self.prices}
        self.assertEqual(ids, self.ids)

    def test_exception_references(self):
        ids = {int(row["id"]) for row in self.exceptions}
        self.assertTrue(ids.issubset(self.ids))

    def test_source_references(self):
        source_ids = {
            row["source_id"].strip()
            for row in self.sources
        }

        for table in [
            self.schedules,
            self.prices,
            self.exceptions
        ]:
            for row in table:
                source_id = row["source_id"].strip()

                if source_id:
                    self.assertIn(source_id, source_ids)

    def test_schedule_weekdays(self):
        for row in self.schedules:
            weekday = row["weekday_iso"].strip()

            if not weekday:
                self.assertEqual(
                    row["schedule_status"],
                    "verified_days_unspecified"
                )
            else:
                self.assertIn(
                    int(weekday),
                    range(1, 8)
                )

    def test_data_basis(self):
        valid_basis = {
            "published",
            "estimated",
            "assumed",
            "osm_tag"
        }

        for row in self.operations:
            self.assertIn(row["hours_basis"], valid_basis)
            self.assertIn(row["price_basis"], valid_basis)


if __name__ == "__main__":
    unittest.main(verbosity=2)
