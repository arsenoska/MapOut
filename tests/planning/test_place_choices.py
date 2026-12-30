import unittest
from unittest.mock import patch
from pathlib import Path

from fastapi import HTTPException
from api import create_itinerary, TripRequest
from src.services import trip_service as service
from src.planning.place_choices import select_places, check_availability
from src.planning.csp_planner import generate_csp_itinerary
from tests.planning.test_transport_mode import matrix, places


class PlaceChoices(unittest.TestCase):
    def setUp(self):
        self.rows = places()
        self.args = dict(destination="Ohrid", interests="History", days=1,
                         minutes_per_day=60, start_date="2027-06-15")
        self.rows[0]["categories"] = "History"
        self.rows[1]["categories"] = "History"

    def request(self, **kwargs):
        ranking = dict(recommendations=[self.rows[0]], eligible_interests=["History"],
                       unsupported_interests=[])
        with patch.object(service, "load_validated_dataset",
                          return_value=(Path("sample.csv"), self.rows)), patch.object(
              service, "get_model"), patch.object(service, "load_or_generate_embeddings"), patch.object(
              service, "get_category_embeddings"), patch.object(
              service, "recommend_attractions", return_value=ranking), patch(
              "src.planning.csp_planner.get_route_matrix", side_effect=matrix):
            return create_itinerary(TripRequest(**self.args, **kwargs))

    def test_unranked_required(self):
        self.rows[1].pop("_best_interest_score")
        result = self.request(must_visit_ids=[1, "1"])
        stops = result["itinerary"]["days"][0]["attractions"]
        self.assertEqual([p["id"] for p in stops], ["1"])
        self.assertIn("must-visit", stops[0]["recommendation_reason"])
        self.assertNotIn("must_visit", self.rows[1])

    def test_exclude_before_model(self):
        rows, _ = select_places(self.rows, dict(self.args, excluded_ids=[1]))
        self.assertEqual(rows, [self.rows[0]])

    def test_conflict(self):
        with self.assertRaises(HTTPException) as ctx:
            self.request(excluded_ids=["1"], must_visit_ids=[1])
        self.assertEqual(ctx.exception.status_code, 400)

    def test_invalid_and_wrong_destination(self):
        for ids in ([False], ["abc"], [999]):
            with self.assertRaises(ValueError):
                select_places(self.rows, dict(self.args, must_visit_ids=ids))

    def test_negative_interest(self):
        self.rows[0]["primary_type"] = "museum"
        with self.assertRaises(ValueError):
            select_places(self.rows, dict(interests="History but no museums", must_visit_ids=[0]))

    def test_unavailable(self):
        with self.assertRaisesRegex(ValueError, "hours"):
            check_availability({"1": self.rows[1]}, self.rows[:1])

    def test_too_little_time(self):
        with self.assertRaises(HTTPException) as ctx:
            self.request(must_visit_ids=[0,1])
        self.assertIn("Unscheduled", ctx.exception.detail)

    def test_default(self):
        self.assertEqual(self.request()["itinerary"]["days"][0]["attractions"][0]["id"], "0")
