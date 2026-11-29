
"""Tests for the current budget-free MapOut CSP planner."""

import unittest
from unittest.mock import patch

from src.planning.csp_planner import generate_csp_itinerary


class CSPPlannerTests(unittest.TestCase):

    def setUp(self):
        self.attractions = [
            {
                "id": "1",
                "name": "Historic Museum",
                "city": "Ohrid",
                "categories": ["History", "Culture"],
                "latitude": 41.1,
                "longitude": 20.8,
                "visit_duration_min": 60,
                "estimated_cost_eur": "",
            },
            {
                "id": "2",
                "name": "Old Fortress",
                "city": "Ohrid",
                "categories": ["History"],
                "latitude": 41.11,
                "longitude": 20.81,
                "visit_duration_min": 60,
                "estimated_cost_eur": "25",
            },
            {
                "id": "3",
                "name": "Cultural Gallery",
                "city": "Ohrid",
                "categories": ["Culture"],
                "latitude": 41.12,
                "longitude": 20.82,
                "visit_duration_min": 60,
                "estimated_cost_eur": "0",
            },
            {
                "id": "4",
                "name": "Different City Museum",
                "city": "Skopje",
                "categories": ["History"],
                "latitude": 42.0,
                "longitude": 21.4,
                "visit_duration_min": 60,
                "estimated_cost_eur": "",
            },
        ]

    def fake_matrix(self, attractions, transport_mode, starting_point=None):
        n = len(attractions) + (1 if starting_point else 0)

        travel_time = 10 if transport_mode == "walking" else 4
        distance = 0.8 if transport_mode == "walking" else 1.2

        return {
            "durations": [
                [0 if i == j else travel_time for j in range(n)]
                for i in range(n)
            ],
            "distances": [
                [0 if i == j else distance for j in range(n)]
                for i in range(n)
            ],
        }

    def generate(self, days=2, minutes_per_day=180, interests=None):
        if interests is None:
            interests = ["History", "Culture"]

        return generate_csp_itinerary(
            attractions=self.attractions,
            destination="Ohrid",
            interests=interests,
            days=days,
            minutes_per_day=minutes_per_day,
        )

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_destination_and_interests(self, mock_matrix):
        mock_matrix.side_effect = self.fake_matrix

        result = self.generate()

        self.assertGreater(result["total_attractions"], 0)

        for day in result["days"]:
            for attraction in day["attractions"]:
                self.assertEqual(attraction["city"], "Ohrid")

                categories = attraction["categories"]
                self.assertTrue(
                    any(
                        interest in categories
                        for interest in ["History", "Culture"]
                    )
                )

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_daily_time_limit(self, mock_matrix):
        mock_matrix.side_effect = self.fake_matrix

        result = self.generate(days=2, minutes_per_day=130)

        for day in result["days"]:
            self.assertLessEqual(day["minutes"], 130.01)

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_no_duplicate_attractions(self, mock_matrix):
        mock_matrix.side_effect = self.fake_matrix

        result = self.generate()

        selected_ids = [
            attraction["id"]
            for day in result["days"]
            for attraction in day["attractions"]
        ]

        self.assertEqual(len(selected_ids), len(set(selected_ids)))

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_prices_do_not_affect_selection(self, mock_matrix):
        mock_matrix.side_effect = self.fake_matrix

        result = self.generate(days=1, minutes_per_day=200)

        selected_ids = {
            attraction["id"]
            for day in result["days"]
            for attraction in day["attractions"]
        }

        # Unknown, expensive, and free attractions should all be eligible.
        self.assertEqual(selected_ids, {"1", "2", "3"})
        self.assertNotIn("total_cost", result)

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_walking_and_driving_estimates(self, mock_matrix):
        mock_matrix.side_effect = self.fake_matrix

        result = self.generate(days=1, minutes_per_day=200)
        day = result["days"][0]

        self.assertEqual(len(day["attractions"]), 3)
        self.assertEqual(day["travel_minutes"], 20)

        for leg in day["stop_legs"][1:]:
            self.assertEqual(leg["walking_minutes"], 10)
            self.assertEqual(leg["driving_minutes"], 4)

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_transfer_limit(self, mock_matrix):
        def long_transfer_matrix(attractions, transport_mode, starting_point=None):
            n = len(attractions)
            duration = 50 if transport_mode == "walking" else 10

            return {
                "durations": [
                    [0 if i == j else duration for j in range(n)]
                    for i in range(n)
                ],
                "distances": [
                    [0 if i == j else 4 for j in range(n)]
                    for i in range(n)
                ],
            }

        mock_matrix.side_effect = long_transfer_matrix

        result = self.generate(days=1, minutes_per_day=300)

        # No two attractions can be consecutive when every
        # walking transfer exceeds the default 40-minute limit.
        self.assertEqual(result["total_attractions"], 1)

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_empty_result_when_no_interests_match(self, mock_matrix):
        result = self.generate(interests=["Adventure"])

        self.assertEqual(result["total_attractions"], 0)
        self.assertEqual(len(result["days"]), 2)
        mock_matrix.assert_not_called()


if __name__ == "__main__":
    unittest.main()
