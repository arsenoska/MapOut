import unittest

from src.recommendation.neural_recommender import (
    build_attraction_text
)

from src.recommendation.preference_filter import (
    filter_attractions,
    get_exclusion_reason,
    normalize_text
)


class TestMetadataSupport(unittest.TestCase):

    def setUp(self):
        self.attraction = {
            "id": "1",
            "name": "Test Attraction",
            "city": "Ohrid",
            "region": "Southwestern",
            "categories": "Culture",
            "primary_type": "",
            "name_local": "",
            "description": ""
        }

    def make_attraction(self, **changes):
        attraction = self.attraction.copy()
        attraction.update(changes)
        return attraction

    # Semantic representation tests

    def test_primary_type_in_embedding_text(self):
        attraction = self.make_attraction(
            primary_type="archaeological_site"
        )

        text = build_attraction_text(attraction).lower()

        self.assertIn("archaeological site", text)

    def test_description_in_embedding_text(self):
        attraction = self.make_attraction(
            description="A peaceful historical location."
        )

        text = build_attraction_text(attraction).lower()

        self.assertIn(
            "a peaceful historical location",
            text
        )

    def test_original_dataset_compatibility(self):
        attraction = {
            "id": "2",
            "name": "Test Fortress",
            "city": "Ohrid",
            "region": "Southwestern",
            "categories": "History"
        }

        text = build_attraction_text(attraction).lower()

        self.assertIn("test fortress", text)
        self.assertIn("history", text)

    # Metadata normalization tests

    def test_underscore_normalization(self):
        self.assertEqual(
            normalize_text("hiking_trail"),
            "hiking trail"
        )

    def test_hyphen_normalization(self):
        self.assertEqual(
            normalize_text("water-park"),
            "water park"
        )

    def test_empty_metadata(self):
        self.assertEqual(normalize_text(None), "")

    # Primary type exclusion tests

    def test_church_exclusion(self):
        attraction = self.make_attraction(
            primary_type="church"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["churches"]),
            "churches"
        )

    def test_monastery_exclusion(self):
        attraction = self.make_attraction(
            primary_type="monastery"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["monasteries"]),
            "monasteries"
        )

    def test_museum_exclusion(self):
        attraction = self.make_attraction(
            primary_type="museum"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["museums"]),
            "museums"
        )

    def test_amusement_park_exclusion(self):
        attraction = self.make_attraction(
            primary_type="amusement_or_theme_park"
        )

        self.assertEqual(
            get_exclusion_reason(
                attraction,
                ["amusement parks"]
            ),
            "amusement parks"
        )

    def test_water_park_exclusion(self):
        attraction = self.make_attraction(
            primary_type="water_park"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["water parks"]),
            "water parks"
        )

    def test_library_exclusion(self):
        attraction = self.make_attraction(
            primary_type="library"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["libraries"]),
            "libraries"
        )

    def test_gallery_exclusion(self):
        attraction = self.make_attraction(
            primary_type="art_gallery"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["galleries"]),
            "galleries"
        )

    def test_restaurant_exclusion(self):
        attraction = self.make_attraction(
            primary_type="restaurant"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["restaurants"]),
            "restaurants"
        )

    def test_hiking_trail_exclusion(self):
        attraction = self.make_attraction(
            primary_type="hiking_trail"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["hiking"]),
            "hiking"
        )

    def test_ski_resort_exclusion(self):
        attraction = self.make_attraction(
            primary_type="ski_resort"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["skiing"]),
            "skiing"
        )

    def test_local_name_exclusion(self):
        attraction = self.make_attraction(
            name_local="Saint Nicholas Church"
        )

        self.assertEqual(
            get_exclusion_reason(attraction, ["churches"]),
            "churches"
        )

    # False positive prevention

    def test_description_does_not_trigger_exclusion(self):
        attraction = self.make_attraction(
            primary_type="park",
            description="Located near a church and museum."
        )

        self.assertIsNone(
            get_exclusion_reason(
                attraction,
                ["churches", "museums"]
            )
        )

    def test_unrelated_attraction_remains_allowed(self):
        attraction = self.make_attraction(
            primary_type="waterfall"
        )

        self.assertIsNone(
            get_exclusion_reason(attraction, ["museums"])
        )

    def test_no_negative_preferences(self):
        attraction = self.make_attraction(
            primary_type="church"
        )

        self.assertIsNone(
            get_exclusion_reason(attraction, [])
        )

    def test_complete_word_matching(self):
        attraction = self.make_attraction(
            name="Museumville Park",
            primary_type="park"
        )

        self.assertIsNone(
            get_exclusion_reason(attraction, ["museums"])
        )

    # Combined filtering tests

    def test_multiple_exclusions(self):
        attractions = [
            self.make_attraction(
                id="1",
                primary_type="church"
            ),
            self.make_attraction(
                id="2",
                primary_type="museum"
            ),
            self.make_attraction(
                id="3",
                primary_type="waterfall"
            )
        ]

        allowed, excluded = filter_attractions(
            attractions,
            ["churches", "museums"]
        )

        self.assertEqual(len(allowed), 1)
        self.assertEqual(len(excluded), 2)
        self.assertEqual(allowed[0]["id"], "3")

    def test_exclusion_reason_preserved(self):
        attraction = self.make_attraction(
            primary_type="museum"
        )

        allowed, excluded = filter_attractions(
            [attraction],
            ["museums"]
        )

        self.assertEqual(len(allowed), 0)
        self.assertEqual(len(excluded), 1)

        self.assertEqual(
            excluded[0]["_exclusion_reason"],
            "museums"
        )

    def test_original_record_not_modified(self):
        attraction = self.make_attraction(
            primary_type="museum"
        )

        filter_attractions(
            [attraction],
            ["museums"]
        )

        self.assertNotIn(
            "_exclusion_reason",
            attraction
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
