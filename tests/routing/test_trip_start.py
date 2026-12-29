"""Daily start selection, with no network requests."""
import unittest
from pathlib import Path
from unittest.mock import patch

from api import TripRequest, create_itinerary
from src.services import trip_service as service
from src.dataset.audit_centres import AUDIT_CENTRES


class TripStartTests(unittest.TestCase):
    def test_legacy(self):
        point = dict(latitude=41.1, longitude=20.8)
        self.assertIsNone(service.resolve_trip_start({}, "Ohrid"))
        self.assertEqual(service.resolve_trip_start({"starting_point": point}, "Ohrid"), point)

    def test_centres(self):
        for name, coords in AUDIT_CENTRES.items():
            point = service.resolve_trip_start(dict(start_from="city_centre"), name)
            self.assertEqual((point["latitude"], point["longitude"]), coords)

    def test_blank_or_conflicting(self):
        for prefs in [dict(start_from="address", start_address=" "),
                      dict(start_from="city_centre", start_address="Hotel"),
                      dict(start_from="invalid")]:
            with self.assertRaises(ValueError):
                service.resolve_trip_start(prefs, "Ohrid")

    @patch.object(service, "find_starting_location")
    def test_address(self, lookup):
        prefs = dict(start_from="address", start_address=" Sample Street 15 ")
        self.assertIs(service.resolve_trip_start(prefs, "Prilep"), lookup.return_value)
        lookup.assert_called_once_with("Sample Street 15", "Prilep",
                                       reference=AUDIT_CENTRES["Prilep"])

    @patch.object(service, "find_starting_location", side_effect=RuntimeError)
    def test_no_silent_fallback(self, lookup):
        with self.assertRaises(ValueError):
            service.resolve_trip_start(dict(start_from="address", start_address="Hotel X"), "Ohrid")

    def test_api_counts_first_leg(self):
        row = dict(id="1", name="Museum", city="Ohrid", categories="History",
                   latitude=41.11, longitude=20.81, visit_duration_min=60,
                   _balanced_rank=1, _best_interest_score=.95)
        ranking = dict(recommendations=[row], eligible_interests=["History"],
                       unsupported_interests=[])
        def matrix(rows, transport_mode, starting_point=None):
            self.assertIsNotNone(starting_point)
            minutes = 20 if transport_mode == "walking" else 5
            return dict(durations=[[0, minutes], [minutes, 0]], distances=[[0, 1], [1, 0]])
        with patch.object(service, "load_validated_dataset", return_value=(Path("demo.csv"), [row])), patch.object(
            service, "get_model"), patch.object(service, "get_category_embeddings"), patch.object(
            service, "load_or_generate_embeddings"), patch.object(
            service, "recommend_attractions", return_value=ranking), patch(
            "src.planning.csp_planner.get_route_matrix", side_effect=matrix):
            for mode, minutes in (("walking", 20), ("driving", 5)):
                request = TripRequest(destination="ohrid", interests="History", days=1,
                                      minutes_per_day=90, start_date="2027-06-15",
                                      transport_mode=mode, start_from="city_centre")
                day = create_itinerary(request)["itinerary"]["days"][0]
                self.assertEqual(day["start_travel_minutes"], minutes)
                self.assertEqual(day["minutes"], 60 + minutes)
                request.minutes_per_day = 60
                self.assertEqual(create_itinerary(request)["status"], "no_feasible_itinerary")
