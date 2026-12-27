import copy
import subprocess
import sys
import unittest

from src.recommendation.baseline_recommender import (
    calculate_baseline_rankings,
    recommend_attractions_baseline,
    tokenize
)


class TestBaselineRecommender(unittest.TestCase):

    def setUp(self):

        self.attractions = [
            {
                "id": "1",
                "name": "Medieval Castle",
                "categories": "History|Culture",
                "primary_type": "fortress",
                "description": "Medieval stone walls."
            },
            {
                "id": "2",
                "name": "Mountain Lake",
                "categories": "Nature|Relaxation",
                "primary_type": "lake",
                "description": "A peaceful lake with clear water."
            },
            {
                "id": "3",
                "name": "Local Restaurant",
                "categories": "Food",
                "primary_type": "restaurant",
                "description": "Traditional local cuisine."
            },
            {
                "id": "4",
                "name": "History Museum",
                "categories": "History|Museum",
                "primary_type": "museum",
                "description": "Pictures of medieval castles."
            },
            {
                "id": "5",
                "name": "Historic Church",
                "categories": "History|Culture",
                "primary_type": "church",
                "description": "Religious heritage."
            }
        ]

    def recommend(self, query, attractions=None, **kwargs):

        if attractions is None:
            attractions = self.attractions

        return recommend_attractions_baseline(
            attractions,
            query,
            **kwargs
        )

    def ids(self, result):

        return [
            item["id"]
            for item in result["recommendations"]
        ]

    def test_explicit_category(self):

        result = self.recommend("hIsToRy")

        self.assertEqual(
            self.ids(result),
            ["1", "4", "5"]
        )

    def test_natural_language_query(self):

        result = self.recommend(
            "I enjoy traditional cuisine"
        )

        self.assertEqual(
            self.ids(result),
            ["3"]
        )

    def test_category_vocabulary(self):

        result = self.recommend("gastronomy")

        self.assertEqual(
            self.ids(result),
            ["3"]
        )

    def test_phrase_match_ranked_first(self):

        attractions = [
            {
                "id": "6",
                "name": "Restaurant A",
                "categories": "Food",
                "description": (
                    "Cuisine inspired by traditional recipes."
                )
            },
            {
                "id": "7",
                "name": "Restaurant B",
                "categories": "Food",
                "description": "Traditional cuisine."
            }
        ]

        result = self.recommend(
            "traditional cuisine",
            attractions
        )

        self.assertEqual(
            self.ids(result),
            ["7", "6"]
        )

    def test_specific_attraction_requirement(self):

        # A museum mentioning castles is not a castle.
        result = self.recommend("medieval castles")

        self.assertEqual(
            self.ids(result),
            ["1"]
        )

    def test_unsupported_interest(self):

        result = self.recommend(
            "I want to visit an aquarium"
        )

        self.assertEqual(
            result["recommendation_status"],
            "no_matches"
        )

        self.assertEqual(self.ids(result), [])

    def test_partial_matches(self):

        result = self.recommend(
            "Nature and aquarium"
        )

        self.assertEqual(
            result["recommendation_status"],
            "partial_matches"
        )

        self.assertEqual(
            result["unsupported_interests"],
            ["aquarium"]
        )

        self.assertEqual(
            self.ids(result),
            ["2"]
        )

    def test_negative_preferences(self):

        result = self.recommend(
            "History but no churches"
        )

        self.assertEqual(
            self.ids(result),
            ["1", "4"]
        )

        self.assertEqual(
            result["excluded_count"],
            1
        )

    def test_negative_only(self):

        result = self.recommend("No churches")

        self.assertEqual(
            result["recommendation_status"],
            "negative_only"
        )

        self.assertNotIn(
            "5",
            self.ids(result)
        )

    def test_balanced_interests_without_duplicates(self):

        result = self.recommend(
            "History and Nature"
        )

        self.assertEqual(
            self.ids(result),
            ["1", "2", "4", "5"]
        )

        positions = [
            item["_balanced_rank"]
            for item in result["recommendations"]
        ]

        self.assertEqual(
            positions,
            [1, 2, 3, 4]
        )

    def test_empty_candidates(self):

        result = self.recommend("History", [])

        self.assertEqual(
            result["recommendation_status"],
            "no_matches"
        )

        self.assertEqual(self.ids(result), [])

    def test_deterministic_and_non_mutating(self):

        original = copy.deepcopy(self.attractions)

        first = self.recommend("History and Food")
        second = self.recommend("History and Food")

        self.assertEqual(first, second)
        self.assertEqual(self.attractions, original)

    def test_relevance_threshold(self):

        result = self.recommend(
            "gastronomy",
            min_relevance=0.8
        )

        self.assertEqual(self.ids(result), [])

        with self.assertRaises(ValueError):

            self.recommend(
                "History",
                min_relevance=0
            )

    def test_complete_rankings(self):

        rankings = calculate_baseline_rankings(
            self.attractions,
            ["Food", "Food"]
        )

        self.assertEqual(
            list(rankings),
            ["Food"]
        )

        self.assertEqual(
            len(rankings["Food"]),
            len(self.attractions)
        )

        for item in rankings["Food"]:

            self.assertEqual(
                item["_neural_score"],
                0.0
            )

            self.assertTrue(
                0 <= item["_baseline_score"] <= 1
            )

    def test_word_matching_not_substrings(self):

        self.assertEqual(
            tokenize("Castles, churches, galleries"),
            {"castle", "church", "gallery"}
        )

        result = self.recommend("cat")

        self.assertEqual(self.ids(result), [])

    def test_no_neural_dependencies(self):

        # Run without third-party Python packages.
        code = """
import sys

from src.recommendation.baseline_recommender import (
    recommend_attractions_baseline
)

attractions = [
    {
        "id": "1",
        "name": "Lake",
        "categories": "Nature"
    }
]

result = recommend_attractions_baseline(
    attractions,
    "Nature"
)

assert len(result["recommendations"]) == 1

assert "numpy" not in sys.modules
assert "torch" not in sys.modules
assert "sentence_transformers" not in sys.modules
assert "src.recommendation.neural_recommender" not in sys.modules
"""

        subprocess.run(
            [sys.executable, "-S", "-c", code],
            check=True
        )


if __name__ == "__main__":
    unittest.main()