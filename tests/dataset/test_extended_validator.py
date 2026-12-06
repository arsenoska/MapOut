import unittest
import io

from contextlib import redirect_stdout

from src.dataset.validator import validate_attractions


class TestExtendedValidator(unittest.TestCase):

    def setUp(self):
        # Synthetic attraction used for validation testing
        self.attraction = {
            "id": "1",
            "name": "Test Fortress",
            "city": "Ohrid",
            "region": "Old Town",
            "categories": "History|Culture",
            "latitude": "41.114",
            "longitude": "20.791",
            "estimated_cost_eur": "3.00",
            "visit_duration_min": "60",
            "availability": "Available",
            "source": "Synthetic test data",
            "name_local": "",
            "primary_type": "fortress",
            "locality": "Old Town",
            "municipality": "Ohrid",
            "statistical_region": "Southwestern",
            "geo_status": "polygon_assigned",
            "description": "Synthetic historical attraction.",
            "description_status": "auto_generated",
            "text_quality": "auto_generated",
            "description_source": "",
            "visitor_relevance_tier": "core"
        }

    def run_validation(self, records):
        # Capture validation messages to keep test output clean
        with redirect_stdout(io.StringIO()):
            return validate_attractions(
                records,
                verbose=False
            )

    def check_record(self, changes, expected_valid):
        record = self.attraction.copy()
        record.update(changes)

        validated, total, valid, warnings = self.run_validation(
            [record]
        )

        self.assertEqual(total, 1)

        if expected_valid:
            self.assertEqual(valid, 1)
            self.assertEqual(len(validated), 1)
            self.assertEqual(warnings, 0)
        else:
            self.assertEqual(valid, 0)
            self.assertEqual(len(validated), 0)
            self.assertGreater(warnings, 0)

        return validated

    # Normal cases

    def test_valid_attraction(self):
        validated = self.check_record({}, True)

        self.assertEqual(len(validated[0]), 22)
        self.assertEqual(validated[0]["id"], 1)
        self.assertEqual(
            validated[0]["categories"],
            ["History", "Culture"]
        )
        self.assertEqual(
            validated[0]["description"],
            self.attraction["description"]
        )

    def test_unknown_cost(self):
        validated = self.check_record(
            {"estimated_cost_eur": ""},
            True
        )

        self.assertIsNone(
            validated[0]["estimated_cost_eur"]
        )

    # Core field validation

    def test_invalid_id(self):
        self.check_record({"id": "-1"}, False)

    def test_missing_name(self):
        self.check_record({"name": ""}, False)

    def test_invalid_category(self):
        self.check_record(
            {"categories": "Unknown"},
            False
        )

    def test_invalid_latitude(self):
        self.check_record({"latitude": "95"}, False)

    def test_invalid_longitude(self):
        self.check_record({"longitude": "190"}, False)

    def test_negative_cost(self):
        self.check_record(
            {"estimated_cost_eur": "-5"},
            False
        )

    def test_nan_cost(self):
        self.check_record(
            {"estimated_cost_eur": "NaN"},
            False
        )

    def test_infinite_cost(self):
        self.check_record(
            {"estimated_cost_eur": "inf"},
            False
        )

    def test_zero_duration(self):
        self.check_record(
            {"visit_duration_min": "0"},
            False
        )

    # Extended metadata validation

    def test_missing_primary_type(self):
        self.check_record(
            {"primary_type": ""},
            False
        )

    def test_missing_municipality(self):
        self.check_record(
            {"municipality": ""},
            False
        )

    def test_invalid_statistical_region(self):
        self.check_record(
            {"statistical_region": "Unknown"},
            False
        )

    def test_invalid_geographical_status(self):
        self.check_record(
            {"geo_status": "Unknown"},
            False
        )

    def test_missing_description(self):
        self.check_record(
            {"description": ""},
            False
        )

    def test_invalid_description_status(self):
        self.check_record(
            {"description_status": "Unknown"},
            False
        )

    def test_invalid_text_quality(self):
        self.check_record(
            {"text_quality": "Unknown"},
            False
        )

    def test_missing_description_source(self):
        self.check_record(
            {
                "description_status": "source_verified_secondary",
                "text_quality": "source_verified",
                "description_source": ""
            },
            False
        )

    def test_invalid_relevance_tier(self):
        self.check_record(
            {"visitor_relevance_tier": "Unknown"},
            False
        )

    # Dataset consistency validation

    def test_duplicate_id(self):
        records = [
            self.attraction.copy(),
            self.attraction.copy()
        ]

        validated, total, valid, warnings = self.run_validation(
            records
        )

        self.assertEqual(total, 2)
        self.assertEqual(valid, 1)
        self.assertEqual(len(validated), 1)
        self.assertEqual(warnings, 1)

    def test_missing_extended_column(self):
        record = self.attraction.copy()
        del record["description"]

        validated, total, valid, warnings = self.run_validation(
            [record]
        )

        self.assertEqual(total, 1)
        self.assertEqual(valid, 0)
        self.assertEqual(len(validated), 0)
        self.assertGreater(warnings, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
