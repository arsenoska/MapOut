
"""Unit tests for shared deterministic attraction rules."""

import subprocess
import sys
import unittest

from src.recommendation.attraction_rules import (
    normalize_type,
    contains_term,
    get_specific_interest_rules,
    matches_specific_interest
)


class TestAttractionRules(unittest.TestCase):

    def test_normalize_structured_type(self):
        self.assertEqual(
            normalize_type("national_park"),
            "national park"
        )

    def test_normalize_type_aliases(self):
        cases = {
            "castle_fortress": "castle fortress",
            "gallery": "art gallery",
            "ruins": "ancient ruins",
            "water_park": "water park",
            "ski_resort": "ski resort"
        }

        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(
                    normalize_type(value),
                    expected
                )

    def test_normalize_missing_type(self):
        for value in [None, "", "unknown"]:
            with self.subTest(value=value):
                self.assertEqual(
                    normalize_type(value), ""
                )

    def test_case_insensitive_matching(self):
        self.assertTrue(
            contains_term("Historical MUSEUM", "museum")
        )

    def test_complete_word_matching(self):
        self.assertFalse(
            contains_term("museumlike", "museum")
        )

        self.assertFalse(
            contains_term("zoology", "zoo")
        )

    def test_complete_phrase_matching(self):
        self.assertTrue(
            contains_term(
                "Visit the traditional market",
                "traditional market"
            )
        )

    def test_specific_interest_detection(self):
        rules = get_specific_interest_rules(
            "visit museums"
        )

        self.assertEqual(len(rules), 1)
        self.assertIn("museum", rules[0])

    def test_general_interest_detection(self):
        self.assertEqual(
            get_specific_interest_rules("nature"),
            []
        )

    def test_general_interest_not_restricted(self):
        attraction = {
            "name": "Mountain Lake",
            "categories": "Nature"
        }

        self.assertTrue(
            matches_specific_interest(
                attraction, "nature"
            )
        )

    def test_specific_interest_matching(self):
        attraction = {
            "name": "City Museum",
            "categories": "History|Museum"
        }

        self.assertTrue(
            matches_specific_interest(
                attraction, "museums"
            )
        )

    def test_incorrect_attraction_type(self):
        attraction = {
            "name": "Mountain Lake",
            "categories": "Nature"
        }

        self.assertFalse(
            matches_specific_interest(
                attraction, "aquarium"
            )
        )

    def test_structured_type_matching(self):
        attraction = {
            "name": "Ancient Landmark",
            "primary_type": "castle_fortress"
        }

        self.assertTrue(
            matches_specific_interest(
                attraction, "fortresses"
            )
        )

    def test_list_based_categories(self):
        attraction = {
            "name": "City Landmark",
            "categories": ["History", "Museum"]
        }

        self.assertTrue(
            matches_specific_interest(
                attraction, "museum"
            )
        )

    def test_description_only_match_rejected(self):
        attraction = {
            "name": "City Park",
            "categories": "Nature",
            "description": (
                "Located near the city museum."
            )
        }

        self.assertFalse(
            matches_specific_interest(
                attraction, "museum"
            )
        )

    def test_traditional_market_alias(self):
        attraction = {
            "name": "Old Bazaar",
            "categories": "Culture|Shopping"
        }

        self.assertTrue(
            matches_specific_interest(
                attraction, "traditional market"
            )
        )

    def test_handicraft_description_evidence(self):
        attraction = {
            "name": "Traditional Workshop",
            "description": (
                "Visitors can discover handmade paper."
            )
        }

        self.assertTrue(
            matches_specific_interest(
                attraction, "handicrafts"
            )
        )

    def test_literary_museum_matching(self):
        attraction = {
            "name": "Literature Museum",
            "categories": "Museum|Literature"
        }

        self.assertTrue(
            matches_specific_interest(
                attraction, "literary museum"
            )
        )

    def test_general_museum_not_literary_museum(self):
        attraction = {
            "name": "History Museum",
            "categories": "Museum|History"
        }

        self.assertFalse(
            matches_specific_interest(
                attraction, "literary museum"
            )
        )

    def test_multiple_specific_requirements(self):
        attraction = {
            "name": "City Museum",
            "categories": "Museum"
        }

        self.assertFalse(
            matches_specific_interest(
                attraction, "museum and aquarium"
            )
        )

    def test_missing_metadata(self):
        self.assertFalse(
            matches_specific_interest(
                {}, "restaurant"
            )
        )

    def test_independent_neural_import(self):
        command = (
            "import sys; "
            "from src.recommendation.attraction_rules "
            "import matches_specific_interest; "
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
