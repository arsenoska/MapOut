import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from evaluation.recommendation.evaluate_comparison import (
    evaluate,
    read
)


class TestEvaluation(unittest.TestCase):

    def setUp(self):

        # Use temporary synthetic experimental data.
        tmp = TemporaryDirectory()

        self.addCleanup(tmp.cleanup)

        self.folder = Path(tmp.name)

        queries = [
            {
                "scenario_id": "A",
                "scenario_type": "explicit",
                "destination": "X",
                "query": "History"
            },
            {
                "scenario_id": "B",
                "scenario_type": "difficult",
                "destination": "X",
                "query": "Zoo"
            }
        ]

        self.save(
            "queries.json",
            json.dumps(queries)
        )

        self.save(
            "expected_outcomes.csv",
            "scenario_id,expected_status,targets\n"
            "A,supported,history\n"
            "B,no_matches,\n"
        )

        self.save(
            "scenario_results.csv",
            "scenario_id,method,destination,query,status,"
            "recommendation_count,average_execution_ms\n"
            "A,baseline,X,History,no_matches,0,2\n"
            "A,ai,X,History,supported,1,6\n"
            "B,baseline,X,Zoo,no_matches,0,4\n"
            "B,ai,X,Zoo,no_matches,0,8\n"
        )

        self.save(
            "raw_rankings.csv",
            "scenario_id,method,rank,attraction_id\n"
            "A,ai,1,7\n"
        )

        self.header = (
            "scenario_id,attraction_id,relevance_grade,"
            "covered_interests,exclusion_violation\n"
        )

        self.save(
            "reviewed_assessment.csv",
            self.header + "A,7,2,history,0\n"
        )

    def save(self, name, text):

        (self.folder / name).write_text(
            text,
            encoding="utf-8"
        )

    def test_comparison(self):

        baseline, ai = evaluate(self.folder)[:2]

        self.assertEqual(
            baseline["failure_rate"],
            0.5
        )

        self.assertEqual(
            ai["precision_at_5"],
            0.2
        )

        self.assertEqual(
            ai["ndcg_at_5"],
            1
        )

        self.assertEqual(
            ai["precision_at_5_count"],
            1
        )

        self.assertEqual(
            len(read(self.folder / "failures.csv")),
            1
        )

    def test_missing_review(self):

        self.save(
            "reviewed_assessment.csv",
            self.header
        )

        with self.assertRaises(ValueError):

            evaluate(self.folder)

    def test_blank_grade(self):

        self.save(
            "reviewed_assessment.csv",
            self.header + "A,7,,,0\n"
        )

        with self.assertRaises(ValueError):

            evaluate(self.folder)

    def test_execution_time_calculation(self):

        baseline, ai = evaluate(self.folder)[:2]

        self.assertEqual(
            baseline["mean_ms"],
            3
        )

        self.assertEqual(
            ai["mean_ms"],
            7
        )

    def test_output_files_created(self):

        evaluate(self.folder)

        expected_files = [
            "query_metrics.csv",
            "comparison.csv",
            "failures.csv"
        ]

        for filename in expected_files:

            self.assertTrue(
                (self.folder / filename).is_file()
            )

    def test_duplicate_review(self):

        self.save(
            "reviewed_assessment.csv",
            self.header
            + "A,7,2,history,0\n"
            + "A,7,2,history,0\n"
        )

        with self.assertRaises(ValueError):

            evaluate(self.folder)

    def test_invalid_grade(self):

        self.save(
            "reviewed_assessment.csv",
            self.header + "A,7,5,history,0\n"
        )

        with self.assertRaises(ValueError):

            evaluate(self.folder)

    def test_missing_expected_outcome(self):

        self.save(
            "expected_outcomes.csv",
            "scenario_id,expected_status,targets\n"
            "A,supported,history\n"
        )

        with self.assertRaises(ValueError):

            evaluate(self.folder)

    def test_group_comparison(self):

        results = evaluate(self.folder)

        groups = {
            row["group"]
            for row in results
        }

        self.assertEqual(
            groups,
            {"overall", "explicit", "difficult"}
        )

        self.assertEqual(len(results), 6)

    def test_unsupported_metrics(self):

        results = evaluate(self.folder)

        for row in results:

            if row["group"] == "difficult":

                self.assertIsNone(
                    row["precision_at_5"]
                )

                self.assertIsNone(
                    row["ndcg_at_5"]
                )

                self.assertEqual(
                    row["failure_rate"],
                    0
                )


if __name__ == "__main__":
    unittest.main()