"""Test actual slot allocation with local calendars and simulated travel times."""
import unittest
from unittest.mock import patch

from src.planning.csp_planner import generate_csp_itinerary
from src.planning.meal_breaks import break_query, missing_breaks, valid_order
from src.planning.travel_schedule import build_travel_days


def plan(kinds, start="11:30", minutes=240, closed=False, requested=("lunch", "coffee")):
    rows = [dict(id=str(i), name=k, city="Ohrid", primary_type=k, categories="Food",
                 latitude=41.1, longitude=20.8, visit_duration_min=30,
                 _balanced_rank=i, _best_interest_score=.91)
            for i, k in enumerate(kinds)]
    grid = [[0 if i == j else 5 for j in range(len(rows))] for i in range(len(rows))]
    window = dict(open_time="08:00", close_time="11:30" if closed else "19:00",
                  is_closed_day="0", season_start_mmdd="", season_end_mmdd="",
                  weekday_iso="", crosses_midnight="0", last_admission_time="",
                  schedule_status="reported_unverified", data_basis="test",
                  season_label="", source_id="test")
    ops = dict(schedules={i: [window] for i in range(len(rows))}, exceptions={})
    days = build_travel_days("2027-06-15", 1, start, minutes)
    with patch("src.planning.csp_planner.get_route_matrix",
               return_value=dict(durations=grid, distances=grid)):
        return generate_csp_itinerary(
            rows, "Ohrid", ["Food"], 1, minutes, use_neural=True, travel_days=days,
            operational_data=ops, requested_breaks=requested, space_food_stops=True
        )["days"][0]


class MealTests(unittest.TestCase):
    def test_lunch_wait_counts(self):
        day = plan(["restaurant"])
        self.assertEqual(day["visit_slots"][0]["visit_start_minute"], 720)
        self.assertEqual(day["waiting_minutes"], 30)
        self.assertEqual(day["minutes"], 60)

    def test_lunch_must_finish_by_three(self):
        self.assertFalse(plan(["restaurant"], start="14:45")["attractions"])

    def test_closed_for_lunch(self):
        day = plan(["restaurant"], start="10:00", closed=True)
        self.assertEqual(missing_breaks(day, ["lunch"]), ["lunch"])

    def test_day_limit(self):
        self.assertFalse(plan(["restaurant"], minutes=55)["attractions"])

    def test_two_breaks_separated(self):
        day = plan(["restaurant", "cafe", "museum", "cafe", "restaurant"])
        roles = [r.get("break_type") for r in day["attractions"]]
        self.assertEqual(len(roles), 3)
        self.assertIsNone(roles[1])
        self.assertEqual(set(roles), {"coffee", None, "lunch"})
        self.assertEqual(day["travel_minutes"], 10)
        self.assertLessEqual(day["minutes"], 240)

    def test_food_tour_preserved(self):
        day = plan(["cafe", "cafe"], requested=())
        self.assertEqual(len(day["attractions"]), 2)

    def test_mixed_trip_without_flags(self):
        day = plan(["cafe", "cafe", "museum"], requested=())
        self.assertEqual(len(day["attractions"]), 2)
        self.assertTrue(valid_order(day["attractions"], True))

    def test_cuisine_not_relaxed(self):
        query, allow = break_query("Traditional Macedonian food and history", ["lunch"])
        self.assertNotIn("restaurants", query)
        self.assertFalse(allow(dict(primary_type="restaurant"), "history"))

    def test_negative_preferences(self):
        _, allow = break_query("History, no cafes", ["coffee"])
        self.assertFalse(allow(dict(primary_type="cafe"), "cafes"))
