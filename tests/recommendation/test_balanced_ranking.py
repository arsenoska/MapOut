import copy
import subprocess
import sys
import unittest

from src.recommendation.balanced_ranking import (
    build_balanced_ranking
)


class TestBalancedRanking(unittest.TestCase):

    def setUp(self):
        self.attractions = [
            {"id": "1", "name": "Museum"},
            {"id": "2", "name": "Lake"},
            {"id": "3", "name": "Fortress"},
            {"id": "4", "name": "Park"}
        ]

        self.rankings = {
            "history": self.create_ranking(
                [0.95, 0.20, 0.90, 0.30]
            ),
            "nature": self.create_ranking(
                [0.20, 0.95, 0.30, 0.85]
            )
        }

    def create_ranking(self, scores):
        ranked = [
            {
                **attraction,
                "_hybrid_score": score
            }
            for attraction, score in zip(
                self.attractions, scores
            )
        ]

        return sorted(
            ranked,
            key=lambda item: item["_hybrid_score"],
            reverse=True
        )

    def test_single_interest_ranking(self):
        ranked = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history"]
        )

        self.assertEqual(
            [item["id"] for item in ranked],
            ["1", "3", "4", "2"]
        )

    def test_multiple_interest_balance(self):
        ranked = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        self.assertEqual(
            [item["id"] for item in ranked],
            ["1", "2", "3", "4"]
        )

        self.assertEqual(
            [item["_matched_interest"] for item in ranked],
            ["history", "nature", "history", "nature"]
        )

    def test_no_duplicate_attractions(self):
        ranked = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        ids = [item["id"] for item in ranked]

        self.assertEqual(len(ids), len(set(ids)))

    def test_complete_ranking(self):
        ranked = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        self.assertEqual(
            {item["id"] for item in ranked},
            {item["id"] for item in self.attractions}
        )

    def test_sequential_ranking_positions(self):
        ranked = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        self.assertEqual(
            [item["_balanced_rank"] for item in ranked],
            [1, 2, 3, 4]
        )

    def test_relevance_threshold(self):
        ranked = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history"],
            min_relevance=0.65
        )

        self.assertEqual(
            [
                item["_meets_relevance_threshold"]
                for item in ranked
            ],
            [True, True, False, False]
        )

    def test_interest_score_metadata(self):
        ranked = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        first = ranked[0]

        self.assertEqual(
            first["_interest_scores"],
            {"history": 0.95, "nature": 0.20}
        )

        self.assertEqual(
            first["_best_interest"], "history"
        )

        self.assertAlmostEqual(
            first["_best_interest_score"], 0.95
        )

        self.assertAlmostEqual(
            first["_average_interest_score"], 0.575
        )

    def test_empty_attractions(self):
        ranked = build_balanced_ranking(
            [],
            {},
            ["history"]
        )

        self.assertEqual(ranked, [])

    def test_empty_interests(self):
        ranked = build_balanced_ranking(
            self.attractions,
            {},
            []
        )

        self.assertEqual(ranked, [])

    def test_empty_interest_ranking(self):
        ranked = build_balanced_ranking(
            self.attractions,
            {"history": []},
            ["history"]
        )

        self.assertEqual(ranked, [])

    def test_duplicate_interests(self):
        expected = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        actual = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "history", "nature"]
        )

        self.assertEqual(actual, expected)

    def test_invalid_relevance_threshold(self):
        for threshold in [-0.1, 1.1]:
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    build_balanced_ranking(
                        self.attractions,
                        self.rankings,
                        ["history"],
                        min_relevance=threshold
                    )

    def test_deterministic_results(self):
        first = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        second = build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        self.assertEqual(first, second)

    def test_input_data_remains_unchanged(self):
        original_attractions = copy.deepcopy(
            self.attractions
        )

        original_rankings = copy.deepcopy(
            self.rankings
        )

        build_balanced_ranking(
            self.attractions,
            self.rankings,
            ["history", "nature"]
        )

        self.assertEqual(
            self.attractions,
            original_attractions
        )

        self.assertEqual(
            self.rankings,
            original_rankings
        )

    def test_independent_neural_import(self):
        command = (
            "import sys; "
            "from src.recommendation.balanced_ranking "
            "import build_balanced_ranking; "
            "assert "
            "'src.recommendation.neural_recommender' "
            "not in sys.modules; "
            "assert 'sentence_transformers' "
            "not in sys.modules; "
            "assert 'torch' not in sys.modules"
        )

        result = subprocess.run(
            [sys.executable, "-c", command],
            capture_output=True,
            text=True,
            timeout=30
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr
        )


if __name__ == "__main__":
    unittest.main()
