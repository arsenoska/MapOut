import unittest
from unittest.mock import Mock

import numpy as np

from src.recommendation.neural_recommender import (
    CATEGORY_DESCRIPTIONS,
    rank_attractions_hybrid
)


class ExplicitCategoryTests(unittest.TestCase):

    def setUp(self):

        self.attractions = [
            {
                "id": "1",
                "name": "Historical Fortress",
                "categories": "History|Culture"
            },
            {
                "id": "2",
                "name": "City Park",
                "categories": "Nature|Relaxation"
            },
            {
                "id": "3",
                "name": "Historical Museum",
                "categories": "History|Museum"
            }
        ]

        self.embeddings = np.array([
            [0.0, 1.0],
            [1.0, 0.0],
            [0.6, 0.8]
        ])

        self.category_embeddings = np.zeros(
            (len(CATEGORY_DESCRIPTIONS), 2)
        )

        self.model = Mock()
        self.model.encode.return_value = np.array(
            [1.0, 0.0]
        )

    def rank(self, interest):

        return rank_attractions_hybrid(
            self.attractions,
            self.embeddings,
            self.category_embeddings,
            interest,
            self.model,
            alpha=0.4
        )

    def test_explicit_category_remains_eligible(self):

        results = self.rank("History")

        matching = [
            item for item in results
            if "History" in item["categories"].split("|")
        ]

        self.assertEqual(len(matching), 2)

        for item in matching:
            self.assertGreaterEqual(
                item["_hybrid_score"], 0.65
            )

    def test_nonmatching_category_receives_zero(self):

        results = self.rank("History")

        park = next(
            item for item in results
            if item["id"] == "2"
        )

        self.assertEqual(park["_hybrid_score"], 0.0)

    def test_case_insensitive_category_matching(self):

        uppercase = self.rank("History")
        lowercase = self.rank("history")

        self.assertEqual(
            [a["_hybrid_score"] for a in uppercase],
            [a["_hybrid_score"] for a in lowercase]
        )

    def test_neural_ranking_within_category(self):

        results = self.rank("History")

        self.assertEqual(results[0]["id"], "3")
        self.assertEqual(results[1]["id"], "1")

    def test_natural_language_specific_matching(self):

        results = self.rank("historical fortresses")

        museum = next(
            item for item in results
            if item["id"] == "3"
        )

        self.assertEqual(
            museum["_hybrid_score"], 0.0
        )

    def test_original_attractions_not_modified(self):

        self.rank("History")

        for attraction in self.attractions:
            self.assertNotIn(
                "_hybrid_score", attraction
            )


if __name__ == "__main__":
    unittest.main()