import unittest

from evaluation.recommendation.experiment_metrics import (
    evaluate_query,
    failure_rate
)


class TestMetrics(unittest.TestCase):

    def setUp(self):

        # Synthetic judgments for testing metric calculations.
        # Format: relevance, covered interests, exclusion violation.
        self.pool = {
            "1": (2, ["history"], False),
            "2": (1, ["nature"], False),
            "3": (0, [], False),
            "4": (0, [], True)
        }

    def score(self, ids):

        return evaluate_query(
            ids,
            self.pool,
            ["history", "nature"],
            "supported",
            "supported"
        )

    def test_precision_with_short_list(self):

        result = self.score([1, 2])

        self.assertEqual(
            result["precision_at_5"],
            0.4
        )

    def test_ideal_order(self):

        result = self.score([1, 2])

        self.assertAlmostEqual(
            result["ndcg_at_5"],
            1
        )

    def test_shared_ideal(self):

        result = self.score([2])

        self.assertAlmostEqual(
            result["ndcg_at_5"],
            0.27541,
            places=4
        )

    def test_missing_interest(self):

        result = self.score([1, 3])

        self.assertEqual(
            result["interest_coverage"],
            0.5
        )

        self.assertTrue(result["failed"])

    def test_exclusion(self):

        result = self.score([1, 2, 4])

        self.assertEqual(
            result["exclusion_violations"],
            1
        )

        self.assertTrue(result["failed"])

    def test_no_matches(self):

        result = evaluate_query(
            [],
            {},
            [],
            "no_matches",
            "no_matches"
        )

        self.assertFalse(result["failed"])

        self.assertIsNone(
            result["precision_at_5"]
        )

    def test_wrong_recommendation(self):

        result = evaluate_query(
            [3],
            {"3": (0, [], False)},
            [],
            "no_matches",
            "no_matches"
        )

        self.assertTrue(result["failed"])

    def test_partial_matches(self):

        result = evaluate_query(
            [1],
            {"1": self.pool["1"]},
            ["history"],
            "partial_matches",
            "partial_matches"
        )

        self.assertFalse(result["failed"])

    def test_invalid_ids(self):

        for ids in ([1, 1], [99]):

            with self.assertRaises(ValueError):
                self.score(ids)

    def test_failure_rate(self):

        results = [
            self.score([1, 2]),
            self.score([])
        ]

        self.assertEqual(
            failure_rate(results),
            0.5
        )


if __name__ == "__main__":
    unittest.main()