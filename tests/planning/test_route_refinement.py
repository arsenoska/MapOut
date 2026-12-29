"""Offline daily route regression tests."""
import unittest
from unittest.mock import patch

from src.planning.route_refinement import refine_day
from src.planning.csp_planner import generate_csp_itinerary


def metrics(travel, distance=10, wait=0):
    return 90, travel, distance, wait, ()


class RouteTests(unittest.TestCase):
    def test_infeasible_shortcut(self):
        original = (0, 1, 2)
        scores = {original: metrics(30), (1, 0, 2): metrics(20)}
        def evaluate(order, day):
            self.assertEqual(day, 2)
            return scores.get(order)
        self.assertEqual(refine_day(original, 2, evaluate), (1, 0, 2))

    def test_no_tradeoff(self):
        for other in [metrics(5, 11), metrics(5, wait=1), metrics(11, 1), metrics(10)]:
            def evaluate(order, day):
                return metrics(10) if order == (1, 2) else other
            self.assertEqual(refine_day((1, 2), 0, evaluate), (1, 2))

    def test_tied_time_shorter_distance(self):
        def evaluate(order, day):
            return metrics(10, order[0])
        self.assertEqual(refine_day((2, 1), 0, evaluate), (1, 2))

    def test_larger_day_budget(self):
        original = tuple(range(9))
        calls = []
        def evaluate(order, day):
            calls.append(order)
            return metrics(10 if order[:2] == (1, 0) else 20)
        result = refine_day(original, 0, evaluate, limit=30)
        self.assertLessEqual(len(calls), 31)
        self.assertEqual(len(calls), len(set(calls)))
        self.assertCountEqual(original, result)
        self.assertEqual(result[:2], (1, 0))

    def test_trivial_days(self):
        for order in [(), (1,)]:
            self.assertEqual(refine_day(order, 0, None), order)

    def test_planner_with_directional_times_and_origin(self):
        # A narrow initial beam keeps A before B. Reordering allows C-B-A.
        rows = [dict(id=str(i), name=name, city="Ohrid", categories="History",
                     latitude=41.1, longitude=20.8, visit_duration_min=20,
                     _balanced_rank=i, _best_interest_score=.95)
                for i, name in enumerate("ABC")]
        times = [[0, 1, 5, 3], [1, 0, 2, 9], [1, 3, 0, 10], [1, 10, 1, 0]]
        with patch("src.planning.csp_planner.BEAM_WIDTH", 1), patch(
            "src.planning.csp_planner.get_route_matrix",
            return_value=dict(durations=times, distances=times)
        ) as route:
            result = generate_csp_itinerary(
                rows, "Ohrid", ["History"], 1, 120, use_neural=True,
                starting_point=dict(latitude=41.11, longitude=20.81),
                transport_mode="driving")
        day = result["days"][0]
        self.assertEqual(route.call_count, 2)
        self.assertEqual([r["name"] for r in day["attractions"]], list("CBA"))
        self.assertEqual(day["start_travel_minutes"], 3)
        self.assertEqual(day["travel_minutes"], 7)
        self.assertEqual(day["minutes"], 67)
        self.assertGreater(day["route_before"]["travel_minutes"], 7)
        self.assertEqual([x["driving_minutes"] for x in day["stop_legs"]], [3, 1, 3])
