import unittest
from unittest.mock import patch

import numpy as np

from src.recommendation.food_matches import supports_food_request as matches
from src.recommendation import recommendation_pipeline as pipeline


class FoodTests(unittest.TestCase):
    def test_cafe(self):
        for interest in ("cafes", "cafés", "Coffee shops"):
            self.assertTrue(matches({"primary_type": "cafe"}, interest))
            for kind in ("natural_feature", "fast_food", "tea"):
                self.assertFalse(matches({"primary_type": kind}, interest))

    def test_cuisine(self):
        query = "Traditional Macedonian food"
        row = dict(primary_type="restaurant", description="Traditional Macedonian cooking.")
        self.assertTrue(matches(row, query))
        self.assertFalse(matches(dict(row, description="Balkan food"), query))
        self.assertFalse(matches(dict(row, primary_type="tea"), query))
        self.assertFalse(matches(dict(primary_type="fast_food", description="Donut"), query))

    def test_balancing(self):
        rows = [dict(id=str(i), name=k, primary_type=k, categories=category)
                for i, (k, category) in enumerate([
                    ("natural_feature", "Nature"), ("cafe", "Food"), ("tea", "Food")])]
        ranking = [dict(row, _hybrid_score=.95) for row in rows]
        scores = {"cafes": ranking, "nature": [ranking[0]],
                  "Traditional Macedonian food": [ranking[2]]}
        with patch.object(pipeline, "calculate_interest_rankings", return_value=scores):
            args = (rows, np.zeros((3, 2)), {}, "cafes, nature and Traditional Macedonian food", None)
            checked = pipeline.recommend_attractions(*args, match_filter=matches)
            original = pipeline.recommend_attractions(*args)
        self.assertEqual(checked["unsupported_interests"], ["Traditional Macedonian food"])
        self.assertEqual(original["unsupported_interests"], [])
        self.assertEqual({r["primary_type"]: r["_matched_interest"]
                          for r in checked["recommendations"]},
                         {"natural_feature": "nature", "cafe": "cafes"})
