
"""Offline tests for optional hotel starting points and geocoding."""

import io
import json
import unittest
from unittest.mock import patch

from src.planning.csp_planner import generate_csp_itinerary
from src.routing.geocoding import find_starting_location


class StartingPointTests(unittest.TestCase):

    def setUp(self):
        self.attractions = [
            {
                "name": "A",
                "city": "Ohrid",
                "categories": ["History"],
                "latitude": 41.1,
                "longitude": 20.8,
                "visit_duration_min": 60,
                "estimated_cost_eur": "",
            },
            {
                "name": "B",
                "city": "Ohrid",
                "categories": ["History"],
                "latitude": 41.11,
                "longitude": 20.81,
                "visit_duration_min": 60,
                "estimated_cost_eur": "0",
            },
        ]

        self.start = {
            "name": "Hotel",
            "latitude": 41.09,
            "longitude": 20.79,
        }

    def fake_matrix(self, attractions, transport_mode, starting_point=None):
        if starting_point is not None:
            return {
                "durations": [
                    [0, 15, 5],
                    [15, 0, 10],
                    [5, 10, 0],
                ],
                "distances": [
                    [0, 1.5, 0.5],
                    [1.5, 0, 1],
                    [0.5, 1, 0],
                ],
            }

        return {
            "durations": [[0, 10], [10, 0]],
            "distances": [[0, 1], [1, 0]],
        }

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_start_is_included_in_daily_travel(self, mock_matrix):
        mock_matrix.side_effect = self.fake_matrix

        result = generate_csp_itinerary(
            attractions=self.attractions,
            destination="Ohrid",
            interests=["History"],
            days=1,
            minutes_per_day=180,
            starting_point=self.start,
        )

        day = result["days"][0]

        self.assertEqual(result["total_attractions"], 2)
        self.assertEqual(day["attractions"][0]["name"], "B")
        self.assertEqual(day["start_travel_minutes"], 5)
        self.assertEqual(day["travel_minutes"], 15)
        self.assertEqual(day["minutes"], 135)
        self.assertEqual(day["distance_km"], 1.5)

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_no_hotel_still_works(self, mock_matrix):
        mock_matrix.side_effect = self.fake_matrix

        result = generate_csp_itinerary(
            attractions=self.attractions,
            destination="Ohrid",
            interests=["History"],
            days=1,
            minutes_per_day=180,
        )

        day = result["days"][0]

        self.assertEqual(result["total_attractions"], 2)
        self.assertEqual(day["start_travel_minutes"], 0)
        self.assertEqual(day["travel_minutes"], 10)

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_far_hotel_does_not_automatically_exclude_first_stop(
        self, mock_matrix
    ):
        mock_matrix.return_value = {
            "durations": [
                [0, 40, 5],
                [40, 0, 10],
                [5, 10, 0],
            ],
            "distances": [
                [0, 4, 0.5],
                [4, 0, 1],
                [0.5, 1, 0],
            ],
        }

        result = generate_csp_itinerary(
            attractions=self.attractions,
            destination="Ohrid",
            interests=["History"],
            days=1,
            minutes_per_day=180,
            starting_point=self.start,
        )

        self.assertEqual(result["total_attractions"], 2)
        self.assertGreater(result["days"][0]["travel_minutes"], 0)

    @patch("src.planning.csp_planner.get_route_matrix")
    def test_hotel_travel_counts_toward_daily_limit(self, mock_matrix):
        mock_matrix.return_value = {
            "durations": [
                [0, 100, 100],
                [100, 0, 10],
                [100, 10, 0],
            ],
            "distances": [
                [0, 8, 8],
                [8, 0, 1],
                [8, 1, 0],
            ],
        }

        result = generate_csp_itinerary(
            attractions=self.attractions,
            destination="Ohrid",
            interests=["History"],
            days=1,
            minutes_per_day=150,
            starting_point=self.start,
        )

        # A 100-minute hotel transfer plus a 60-minute visit
        # exceeds the 150-minute daily limit.
        self.assertEqual(result["total_attractions"], 0)


class GeocodingTests(unittest.TestCase):

    @patch("src.routing.geocoding.urlopen")
    @patch("src.routing.geocoding.os.getenv", return_value="test-key")
    def test_hotel_name_is_converted_to_coordinates(
        self, _key, mock_open
    ):
        response = {
            "features": [
                {
                    "geometry": {
                        "coordinates": [20.8, 41.1]
                    },
                    "properties": {
                        "label": "Hotel Example, Ohrid"
                    },
                }
            ]
        }

        mock_open.return_value.__enter__.return_value = io.BytesIO(
            json.dumps(response).encode()
        )

        found = find_starting_location("Hotel Example", "Ohrid")

        self.assertEqual(found["latitude"], 41.1)
        self.assertEqual(found["longitude"], 20.8)
        self.assertIn("Hotel", found["name"])


if __name__ == "__main__":
    unittest.main()
