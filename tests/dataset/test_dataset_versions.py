
import unittest
from pathlib import Path

from src.dataset.data_loader import load_attractions
from src.dataset.validator import validate_attractions


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "versions"


class TestDatasetVersions(unittest.TestCase):

    def check_dataset(
        self,
        filename,
        expected_count,
        expected_fields,
        expected_destinations,
        optional=False
    ):
        path = DATA_DIR / filename

        # Expanded datasets may not be available in a fresh clone
        if optional and not path.is_file():
            self.skipTest(
                f"Optional local dataset not available: {filename}"
            )

        self.assertTrue(
            path.is_file(),
            f"Dataset file does not exist: {filename}"
        )

        records = load_attractions(path)

        validated, total, valid, warnings = validate_attractions(
            records,
            verbose=False
        )

        # Check attraction counts
        self.assertEqual(total, expected_count)
        self.assertEqual(valid, expected_count)
        self.assertEqual(len(validated), expected_count)

        # Check validation warnings
        self.assertEqual(warnings, 0)

        # Check field preservation
        for original, attraction in zip(records, validated):
            self.assertEqual(len(original), expected_fields)
            self.assertEqual(len(attraction), expected_fields)
            self.assertEqual(set(original), set(attraction))

            for field in original:
                if field not in {
                    "id",
                    "categories",
                    "latitude",
                    "longitude",
                    "estimated_cost_eur",
                    "visit_duration_min"
                }:
                    self.assertEqual(
                        original[field],
                        attraction[field]
                    )

        # Check unique attraction IDs
        unique_ids = {a["id"] for a in validated}
        self.assertEqual(len(unique_ids), expected_count)

        # Check destination coverage
        destinations = {a["city"] for a in validated}
        self.assertEqual(
            len(destinations),
            expected_destinations
        )

    def test_original_dataset(self):
        self.check_dataset(
            "attractions_v1.csv",
            expected_count=114,
            expected_fields=11,
            expected_destinations=8
        )

    def test_basic_dataset(self):
        self.check_dataset(
            "attractions_v2_basic.csv",
            expected_count=1150,
            expected_fields=11,
            expected_destinations=35,
            optional=True
        )

    def test_enriched_dataset(self):
        self.check_dataset(
            "attractions_v2_enriched.csv",
            expected_count=1150,
            expected_fields=22,
            expected_destinations=35,
            optional=True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
