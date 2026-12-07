import unittest
from unittest.mock import patch

from src.planning.csp_planner import generate_csp_itinerary


class NeuralPlannerTests(unittest.TestCase):

    def create_attractions(self, count, duration=30):

        return [
            {
                "id": str(i + 1),
                "name": f"Attraction {i + 1}",
                "city": "Test City",
                "categories": "History",
                "latitude": 41.0 + i * 0.001,
                "longitude": 21.0,
                "visit_duration_min": duration,
                "estimated_cost_eur": "",
                "_balanced_rank": i + 1,
                "_best_interest_score": 0.9,
                "_interest_scores": {"History": 0.9}
            }
            for i in range(count)
        ]

    def mock_route_matrix(
        self,
        attractions,
        transport_mode,
        starting_point=None
    ):

        size = len(attractions)

        if starting_point is not None:
            size += 1

        return {
            "durations": [
                [
                    0.0 if i == j else 5.0
                    for j in range(size)
                ]
                for i in range(size)
            ],
            "distances": [
                [
                    0.0 if i == j else 0.4
                    for j in range(size)
                ]
                for i in range(size)
            ]
        }

    def generate(self, attractions, days, minutes):

        with patch(
            "src.planning.csp_planner.get_route_matrix",
            side_effect=self.mock_route_matrix
        ):

            return generate_csp_itinerary(
                attractions=attractions,
                destination="Test City",
                interests=["History"],
                days=days,
                minutes_per_day=minutes,
                use_neural=True,
                min_relevance=0.65
            )

    def test_adaptive_candidate_limits(self):

        attractions = self.create_attractions(45)

        for days, expected in [
            (1, 20),
            (2, 20),
            (3, 30),
            (4, 40),
            (5, 40)
        ]:

            with self.subTest(days=days):

                result = self.generate(
                    attractions, days, 30
                )

                self.assertEqual(
                    result["csp_candidates_considered"],
                    expected
                )

                self.assertTrue(
                    result["candidate_limit_applied"]
                )

    def test_daily_time_constraints(self):

        result = self.generate(
            self.create_attractions(12),
            days=3,
            minutes=120
        )

        for day in result["days"]:

            self.assertLessEqual(
                day["minutes"], 120
            )

    def test_no_duplicate_attractions(self):

        result = self.generate(
            self.create_attractions(12),
            days=3,
            minutes=120
        )

        ids = [
            attraction["id"]
            for day in result["days"]
            for attraction in day["attractions"]
        ]

        self.assertGreater(len(ids), 0)

        self.assertEqual(
            len(ids), len(set(ids))
        )

    def test_low_relevance_attraction_excluded(self):

        attractions = self.create_attractions(3)

        attractions[0]["_best_interest_score"] = 0.40
        attractions[0]["_interest_scores"] = {
            "History": 0.40
        }

        result = self.generate(
            attractions,
            days=1,
            minutes=180
        )

        ids = [
            attraction["id"]
            for day in result["days"]
            for attraction in day["attractions"]
        ]

        self.assertNotIn("1", ids)
        self.assertGreater(len(ids), 0)

    def test_relevance_threshold_boundary(self):

        attractions = self.create_attractions(1)

        attractions[0]["_best_interest_score"] = 0.65
        attractions[0]["_interest_scores"] = {
            "History": 0.65
        }

        result = self.generate(
            attractions,
            days=1,
            minutes=30
        )

        self.assertEqual(
            result["total_attractions"], 1
        )

    def test_isolated_attraction_can_be_visited(self):

        attractions = self.create_attractions(3)

        matrix = {
            "durations": [
                [0.0, 5.0, 60.0],
                [5.0, 0.0, 60.0],
                [60.0, 60.0, 0.0]
            ],
            "distances": [
                [0.0, 0.4, 5.0],
                [0.4, 0.0, 5.0],
                [5.0, 5.0, 0.0]
            ]
        }

        with patch(
            "src.planning.csp_planner.get_route_matrix",
            return_value=matrix
        ):

            result = generate_csp_itinerary(
                attractions=attractions,
                destination="Test City",
                interests=["History"],
                days=2,
                minutes_per_day=90,
                use_neural=True
            )

        ids = [
            attraction["id"]
            for day in result["days"]
            for attraction in day["attractions"]
        ]

        self.assertIn("3", ids)

    def test_exact_daily_duration(self):

        result = self.generate(
            self.create_attractions(1, duration=120),
            days=1,
            minutes=120
        )

        self.assertEqual(
            result["total_attractions"], 1
        )

        self.assertEqual(
            result["days"][0]["minutes"], 120
        )

    def test_attraction_exceeding_daily_duration(self):

        result = self.generate(
            self.create_attractions(1, duration=121),
            days=1,
            minutes=120
        )

        self.assertEqual(
            result["total_attractions"], 0
        )


if __name__ == "__main__":
    unittest.main()