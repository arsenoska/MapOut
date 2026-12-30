import unittest
from unittest.mock import patch
from pathlib import Path

from fastapi import HTTPException
from api import DayEditRequest, edit_itinerary
from tests.planning.test_transport_mode import matrix, places


class DayEditTests(unittest.TestCase):
    def setUp(self):
        rows = [dict(places()[0], id=str(i), name=f"Museum {i}", _balanced_rank=i)
                for i in range(1, 7)]
        def ranked(attractions, **kwargs):
            return dict(recommendations=attractions, eligible_interests=["History"],
                        unsupported_interests=[])
        for mock in [
            patch("src.services.day_edit.load_validated_dataset",
                  return_value=(Path("offline.csv"), rows)),
            patch("src.services.trip_service.get_model"),
            patch("src.services.trip_service.get_category_embeddings"),
            patch("src.services.trip_service.load_or_generate_embeddings"),
            patch("src.services.trip_service.recommend_attractions", side_effect=ranked),
            patch("src.planning.csp_planner.get_route_matrix", side_effect=matrix),
        ]:
            mock.start()
            self.addCleanup(mock.stop)
        self.args = dict(destination="Ohrid", interests="History", days=2,
                         minutes_per_day=240, transport_mode="driving",
                         start_date="2027-06-30", day_place_ids=[[1], [2, 3, 4]],
                         must_visit_ids=[1, 2], excluded_ids=[6], day_number=2)

    def edit(self, action, **kwargs):
        return edit_itinerary(DayEditRequest(**dict(self.args, action=action, **kwargs)))

    def reject(self, *args, **kwargs):
        with self.assertRaises(HTTPException) as caught:
            self.edit(*args, **kwargs)
        self.assertEqual(caught.exception.status_code, 400)

    def test_remove(self):
        result = self.edit("remove", place_id=3)
        self.assertEqual(result["day_place_ids"][0], ["1"])
        self.assertEqual(set(result["day_place_ids"][1]), {"2", "4"})
        self.assertEqual(result["day"]["schedule"]["date"], "2027-07-01")
        self.assertEqual(result["day"]["schedule"]["day_number"], 2)
        self.assertEqual(result["excluded_ids"], ["6", "3"])
        self.assertEqual(result["day"]["minutes"], 130)

    def test_replace(self):
        result = self.edit("replace", place_id="3", replacement_id=5)
        self.assertEqual(result["added_ids"], ["5"])
        self.assertEqual(result["removed_ids"], ["3"])
        stops = result["day"]["attractions"]
        self.assertEqual([p["id"] for p in stops if p.get("must_visit")], ["2"])

    def test_regenerate(self):
        result = self.edit("regenerate")
        self.assertEqual(set(result["day_place_ids"][1]), {"2", "5"})
        self.assertEqual(result["excluded_ids"], ["6"])

    def test_protected(self):
        self.reject("remove", place_id=2)
        self.reject("remove", place_id=1)
        for key in [1, 3, 6, 90]:
            self.reject("replace", place_id=3, replacement_id=key)

    def test_invalid_days(self):
        self.reject("regenerate", day_number=3)
        self.reject("regenerate", day_place_ids=[[1], [2, "1"]])
        self.reject("regenerate", day_place_ids=[[1], [2, 84]])
        self.reject("regenerate", day_place_ids=[[1]])

    def test_infeasible(self):
        self.reject("remove", place_id=4, minutes_per_day=75)
        self.reject("remove", place_id=3, day_place_ids=[[1, 2], [3]])
        self.reject("regenerate", excluded_ids=[5, 6])

    def test_incomplete_request(self):
        self.reject("replace", place_id=3)
        self.reject("regenerate", place_id=3)
