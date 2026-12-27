import csv
import json
import math
import unittest

from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

RESULTS_DIR = (
    ROOT
    / "evaluation"
    / "recommendation"
    / "week12"
    / "results"
    / "pilot_v3"
)


def load_csv(filename):

    with open(
        RESULTS_DIR / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def load_json(filename):

    with open(
        RESULTS_DIR / filename,
        encoding="utf-8-sig"
    ) as file:

        return json.load(file)


class TestComparisonResults(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.configuration = load_json(
            "configuration.json"
        )

        cls.queries = load_json(
            "queries.json"
        )

        cls.summaries = load_csv(
            "scenario_results.csv"
        )

        cls.rankings = load_csv(
            "raw_rankings.csv"
        )

        cls.timings = load_csv(
            "execution_times.csv"
        )

        cls.assessments = load_csv(
            "relevance_assessment.csv"
        )

        cls.scenario_ids = {
            query["scenario_id"]
            for query in cls.queries
        }

        cls.methods = {
            "baseline",
            "ai"
        }

    def test_configuration(self):

        self.assertEqual(
            self.configuration["mode"],
            "pilot"
        )

        self.assertEqual(
            self.configuration["dataset"],
            "attractions_v3_enriched.csv"
        )

        self.assertEqual(
            self.configuration["dataset_size"],
            1150
        )

        self.assertEqual(
            self.configuration["scenario_count"],
            6
        )

        self.assertEqual(
            self.configuration["top_k"],
            5
        )

        self.assertEqual(
            self.configuration["repetitions"],
            3
        )

    def test_model_configuration(self):

        self.assertEqual(
            self.configuration["model"],
            "all-MiniLM-L6-v2"
        )

        self.assertAlmostEqual(
            self.configuration["alpha"],
            0.4
        )

        self.assertAlmostEqual(
            self.configuration["category_weight"],
            0.6
        )

        self.assertAlmostEqual(
            self.configuration["minimum_relevance"],
            0.65
        )

    def test_dataset_checksum_format(self):

        checksum = self.configuration[
            "dataset_sha256"
        ]

        self.assertRegex(
            checksum,
            r"^[a-f0-9]{64}$"
        )

    def test_scenario_count(self):

        self.assertEqual(len(self.queries), 6)
        self.assertEqual(len(self.scenario_ids), 6)
        self.assertEqual(len(self.summaries), 12)

    def test_both_methods_per_scenario(self):

        for scenario_id in self.scenario_ids:

            methods = [
                row["method"]
                for row in self.summaries
                if row["scenario_id"] == scenario_id
            ]

            self.assertEqual(
                Counter(methods),
                Counter(["baseline", "ai"])
            )

    def test_identical_queries(self):

        for query in self.queries:

            rows = [
                row
                for row in self.summaries
                if row["scenario_id"]
                == query["scenario_id"]
            ]

            self.assertEqual(len(rows), 2)

            for row in rows:

                self.assertEqual(
                    row["query"],
                    query["query"]
                )

                self.assertEqual(
                    row["destination"],
                    query["destination"]
                )

    def test_identical_candidate_counts(self):

        for scenario_id in self.scenario_ids:

            counts = {
                int(row["candidate_count"])
                for row in self.summaries
                if row["scenario_id"] == scenario_id
            }

            self.assertEqual(len(counts), 1)

            self.assertGreater(
                next(iter(counts)),
                0
            )

    def test_execution_count(self):

        expected = (
            len(self.queries)
            * len(self.methods)
            * self.configuration["repetitions"]
        )

        self.assertEqual(
            len(self.timings),
            expected
        )

    def test_execution_repetitions(self):

        for scenario_id in self.scenario_ids:

            for method in self.methods:

                repetitions = sorted(
                    int(row["repetition"])
                    for row in self.timings
                    if row["scenario_id"] == scenario_id
                    and row["method"] == method
                )

                self.assertEqual(
                    repetitions,
                    [1, 2, 3]
                )

    def test_valid_execution_times(self):

        for row in self.timings:

            elapsed = float(row["execution_ms"])

            self.assertTrue(
                math.isfinite(elapsed)
            )

            self.assertGreater(elapsed, 0)

    def test_average_execution_times(self):

        for summary in self.summaries:

            times = [
                float(row["execution_ms"])
                for row in self.timings
                if row["scenario_id"]
                == summary["scenario_id"]
                and row["method"]
                == summary["method"]
            ]

            self.assertEqual(len(times), 3)

            average = sum(times) / len(times)

            self.assertAlmostEqual(
                average,
                float(summary["average_execution_ms"]),
                places=5
            )

    def test_ranking_counts(self):

        expected_total = sum(
            int(row["recommendation_count"])
            for row in self.summaries
        )

        self.assertEqual(
            len(self.rankings),
            expected_total
        )

        for summary in self.summaries:

            rows = [
                row
                for row in self.rankings
                if row["scenario_id"]
                == summary["scenario_id"]
                and row["method"]
                == summary["method"]
            ]

            self.assertEqual(
                len(rows),
                int(summary["recommendation_count"])
            )

    def test_no_duplicate_attractions(self):

        for scenario_id in self.scenario_ids:

            for method in self.methods:

                ids = [
                    row["attraction_id"]
                    for row in self.rankings
                    if row["scenario_id"] == scenario_id
                    and row["method"] == method
                ]

                self.assertEqual(
                    len(ids),
                    len(set(ids))
                )

    def test_sequential_ranking(self):

        for scenario_id in self.scenario_ids:

            for method in self.methods:

                positions = [
                    int(row["rank"])
                    for row in self.rankings
                    if row["scenario_id"] == scenario_id
                    and row["method"] == method
                ]

                self.assertEqual(
                    positions,
                    list(range(1, len(positions) + 1))
                )

    def test_relevance_score_range(self):

        for row in self.rankings:

            score = float(row["score"])

            self.assertTrue(math.isfinite(score))
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 1.000001)

    def test_assessment_pool(self):

        top_k = self.configuration["top_k"]

        expected = {
            (
                row["scenario_id"],
                row["attraction_id"]
            )
            for row in self.rankings
            if int(row["rank"]) <= top_k
        }

        actual = {
            (
                row["scenario_id"],
                row["attraction_id"]
            )
            for row in self.assessments
        }

        self.assertEqual(expected, actual)

        self.assertEqual(
            len(actual),
            len(self.assessments)
        )

    def test_anonymous_assessment(self):

        self.assertGreater(
            len(self.assessments),
            0
        )

        forbidden_columns = {
            "method",
            "rank",
            "score",
            "neural_score",
            "baseline_score"
        }

        columns = set(
            self.assessments[0].keys()
        )

        self.assertFalse(
            forbidden_columns.intersection(columns)
        )

    def test_empty_assessment_template(self):

        for row in self.assessments:

            self.assertEqual(
                row["relevance_grade"],
                ""
            )

            self.assertEqual(
                row["covered_interests"],
                ""
            )

            self.assertEqual(
                row["exclusion_violation"],
                ""
            )

    def test_no_match_consistency(self):

        for row in self.summaries:

            if row["status"] == "no_matches":

                self.assertEqual(
                    int(row["recommendation_count"]),
                    0
                )


if __name__ == "__main__":
    unittest.main()