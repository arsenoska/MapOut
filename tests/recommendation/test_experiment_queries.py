import csv
import unittest

from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

QUERY_PATH = (
    ROOT
    / "evaluation"
    / "recommendation"
    / "week12"
    / "test_queries.csv"
)


class TestExperimentQueries(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        with open(
            QUERY_PATH,
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            cls.columns = reader.fieldnames
            cls.queries = list(reader)

    def test_required_columns(self):

        self.assertEqual(
            self.columns,
            [
                "scenario_id",
                "scenario_type",
                "destination",
                "query"
            ]
        )

    def test_total_queries(self):

        self.assertEqual(
            len(self.queries),
            60
        )

    def test_unique_identifiers(self):

        identifiers = [
            row["scenario_id"]
            for row in self.queries
        ]

        self.assertEqual(
            len(identifiers),
            len(set(identifiers))
        )

    def test_unique_queries(self):

        queries = [
            row["query"].strip().casefold()
            for row in self.queries
        ]

        self.assertEqual(
            len(queries),
            len(set(queries))
        )

    def test_no_missing_values(self):

        for row in self.queries:

            self.assertNotIn(None, row)

            for value in row.values():

                self.assertIsNotNone(value)
                self.assertTrue(value.strip())

    def test_scenario_distribution(self):

        counts = Counter(
            row["scenario_type"]
            for row in self.queries
        )

        self.assertEqual(
            counts,
            {
                "explicit": 10,
                "natural": 10,
                "indirect": 10,
                "multiple": 10,
                "negative": 10,
                "difficult": 10
            }
        )

    def test_destination_distribution(self):

        counts = Counter(
            row["destination"]
            for row in self.queries
        )

        self.assertEqual(len(counts), 10)

        for count in counts.values():

            self.assertEqual(count, 6)

    def test_each_destination_has_all_scenarios(self):

        destinations = {}

        for row in self.queries:

            destination = row["destination"]

            destinations.setdefault(
                destination,
                set()
            ).add(row["scenario_type"])

        for scenario_types in destinations.values():

            self.assertEqual(
                len(scenario_types),
                6
            )

    def test_identifier_format(self):

        prefixes = {
            "explicit": "E",
            "natural": "N",
            "indirect": "I",
            "multiple": "M",
            "negative": "X",
            "difficult": "D"
        }

        for row in self.queries:

            prefix = prefixes[
                row["scenario_type"]
            ]

            self.assertRegex(
                row["scenario_id"],
                rf"^{prefix}(0[1-9]|10)$"
            )


if __name__ == "__main__":
    unittest.main()