"""Offline regression tests for the mode used to schedule a day."""
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from api import TripRequest, create_itinerary
from src.planning.csp_planner import generate_csp_itinerary
from src.services import trip_service


def places():
    return [
        dict(id=str(i), name=name, city="Ohrid", categories=["History"],
             latitude=41.1 + i / 100, longitude=20.8, visit_duration_min=60,
             _best_interest_score=0.95, _balanced_rank=i + 1)
        for i, name in enumerate(("Museum", "Fortress"))
    ]


def matrix(rows, transport_mode, starting_point=None):
    size = len(rows) + int(starting_point is not None)
    minutes, km = (55, 4) if transport_mode == "walking" else (10, 6)

    def grid(value):
        return [[0 if i == j else value for j in range(size)] for i in range(size)]

    return {"durations": grid(minutes), "distances": grid(km)}


class TransportTests(unittest.TestCase):
    def setUp(self):
        stub = patch("src.planning.csp_planner.get_route_matrix", side_effect=matrix)
        self.matrix = stub.start()
        self.addCleanup(stub.stop)
        self.request = dict(destination="Ohrid", interests="History", days=1,
                            minutes_per_day=130, start_date="2027-06-10")

    def plan(self, **kwargs):
        return generate_csp_itinerary(places(), "Ohrid", ["History"], 1, 130, **kwargs)

    def test_default_walking(self):
        result = self.plan()
        self.assertEqual(result["transport_mode"], "walking")
        self.assertEqual(result["total_attractions"], 1)
        self.assertEqual(TripRequest(**self.request).transport_mode, "walking")

    def test_drive_and_keep_both_estimates(self):
        result = self.plan(transport_mode="driving")
        day = result["days"][0]
        self.assertEqual(result["total_attractions"], 2)
        self.assertEqual(day["minutes"], 130)
        self.assertEqual(result["total_distance_km"], 6)
        leg = day["stop_legs"][1]
        self.assertEqual((leg["walking_minutes"], leg["driving_minutes"]), (55, 10))

    def test_start_leg(self):
        result = self.plan(transport_mode="driving",
                           starting_point=dict(latitude=41.1, longitude=20.8))
        day = result["days"][0]
        self.assertEqual(day["start_travel_minutes"], 10)
        self.assertEqual(day["start_distance_km"], 6)
        self.assertEqual(day["stop_legs"][0]["walking_minutes"], 55)

    def test_custom_transfer_limit(self):
        result = self.plan(transport_mode="driving", max_transfer_minutes=9)
        self.assertEqual(result["total_attractions"], 1)

    def test_no_car_route(self):
        def missing(rows, transport_mode, starting_point=None):
            data = matrix(rows, "driving", starting_point)
            if transport_mode == "driving":
                data["durations"] = [[0, None], [None, 0]]
            return data
        self.matrix.side_effect = missing
        self.assertEqual(self.plan(transport_mode="driving")["total_attractions"], 1)

    @patch("src.planning.csp_planner.find_visit_slot")
    def test_arrival_for_opening_hours(self, slot):
        def visit(data, place_id, date, arrival, duration, end):
            return dict(waiting_minutes=0, visit_end_minute=arrival + duration,
                        arrival=arrival)
        slot.side_effect = visit
        calendar = [dict(date="2027-06-10", start_minute=540, end_minute=670)]
        result = self.plan(transport_mode="driving", travel_days=calendar,
                           operational_data={})
        slots = result["days"][0]["visit_slots"]
        self.assertEqual([item["arrival"] for item in slots], [540, 610])

    def test_invalid_mode(self):
        with self.assertRaises(ValidationError):
            TripRequest(**self.request, transport_mode="cycling")
        with self.assertRaises(ValueError):
            self.plan(transport_mode="cycling")
        self.matrix.assert_not_called()

    def test_empty_result(self):
        result = generate_csp_itinerary([], "Ohrid", ["History"], 1, 130,
                                        transport_mode="driving")
        self.assertEqual(result["transport_mode"], "driving")
        self.assertEqual(result["total_attractions"], 0)

    def test_api_to_schedule(self):
        rows = places()
        ranking = dict(recommendations=rows, eligible_interests=["History"],
                       unsupported_interests=[])
        with patch.object(trip_service, "load_validated_dataset",
                          return_value=(Path("sample.csv"), rows)), patch.object(
                trip_service, "get_model"), patch.object(
                trip_service, "load_or_generate_embeddings"), patch.object(
                trip_service, "get_category_embeddings"), patch.object(
                trip_service, "recommend_attractions", return_value=ranking):
            response = create_itinerary(TripRequest(**self.request, transport_mode="driving"))
        self.assertEqual(response["itinerary"]["transport_mode"], "driving")
        self.assertEqual(response["itinerary"]["total_travel_minutes"], 10)
        self.assertIn("Daily scheduling uses driving estimates.", response["warnings"])
