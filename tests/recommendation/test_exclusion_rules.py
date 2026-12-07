
import unittest

from src.recommendation.preference_filter import (
    resolve_preference,
    get_exclusion_reason,
    filter_attractions
)


class TestExclusionRules(unittest.TestCase):

    def test_general_religious_building_exclusion(self):
        attractions = [
            {"name": "Old Church", "primary_type": "church"},
            {"name": "Historic Monastery", "primary_type": "monastery"},
            {"name": "City Mosque", "primary_type": "mosque"},
            {"name": "Ancient Temple", "primary_type": "temple"},
            {"name": "City Museum", "primary_type": "museum"}
        ]

        allowed, excluded = filter_attractions(
            attractions,
            ["religious buildings"]
        )

        self.assertEqual(len(excluded), 4)
        self.assertEqual(len(allowed), 1)
        self.assertEqual(allowed[0]["name"], "City Museum")

    def test_church_rule_priority(self):
        self.assertEqual(resolve_preference("churches"), "churches")
        self.assertEqual(resolve_preference("church"), "churches")
        self.assertEqual(resolve_preference("cathedral"), "churches")

    def test_monastery_rule_priority(self):
        self.assertEqual(
            resolve_preference("monasteries"),
            "monasteries"
        )

        self.assertEqual(
            resolve_preference("monastery"),
            "monasteries"
        )

    def test_mosque_rule_priority(self):
        self.assertEqual(resolve_preference("mosque"), "mosques")

    def test_specific_exclusion_remains_specific(self):
        attraction = {
            "name": "Historic Monastery",
            "primary_type": "monastery"
        }

        self.assertIsNone(
            get_exclusion_reason(attraction, ["churches"])
        )

    def test_hiking_objective_exclusion(self):
        attraction = {
            "name": "Mountain Peak",
            "primary_type": "peak",
            "description": "It is a hiking objective with mountain views."
        }

        self.assertEqual(
            get_exclusion_reason(attraction, ["hiking"]),
            "hiking"
        )

    def test_waterfall_requiring_hiking(self):
        attraction = {
            "name": "Mountain Waterfall",
            "primary_type": "waterfall",
            "description": (
                "The waterfall is reached by a relatively "
                "easy half-hour hike."
            )
        }

        self.assertEqual(
            get_exclusion_reason(attraction, ["hiking"]),
            "hiking"
        )

    def test_optional_hiking_remains_allowed(self):
        attraction = {
            "name": "National Park",
            "primary_type": "park",
            "description": (
                "The park offers hiking, swimming "
                "and relaxing outdoor activities."
            )
        }

        self.assertIsNone(
            get_exclusion_reason(attraction, ["hiking"])
        )

    def test_general_religious_alias(self):
        self.assertEqual(
            resolve_preference("religious sites"),
            "religious buildings"
        )

    def test_original_record_not_modified(self):
        attraction = {
            "name": "Historic Church",
            "primary_type": "church"
        }

        filter_attractions(
            [attraction],
            ["religious buildings"]
        )

        self.assertNotIn("_exclusion_reason", attraction)


if __name__ == "__main__":
    unittest.main()
