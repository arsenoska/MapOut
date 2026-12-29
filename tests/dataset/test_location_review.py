import unittest
from pathlib import Path
from unittest.mock import patch

from src.services import trip_service as service


class TestLocationReview(unittest.TestCase):
    def setUp(self):
        self.peak = dict(id=256, city="Strumica", name="Borislavec Peak",
                         categories="Adventure")
        self.local = dict(id="7", city="Strumica", name="Park", categories="Nature")

    def test_hold_and_order(self):
        rows = [self.local, dict(self.peak, id="256"), dict(self.local, id="8")]
        result = service.destination_candidates(rows, " STRUMICA ")
        self.assertEqual([r["id"] for r in result], ["7", "8"])
        self.assertEqual(len(rows), 3)

    def test_other_destinations_and_excursions(self):
        other = dict(self.peak, city="Bogovinje")
        trip = dict(id="114", name="Treskavec Monastery", city="Bitola")
        rows = [other, trip]
        self.assertEqual(service.destination_candidates(rows, "Bogovinje"), [other])
        self.assertEqual(service.destination_candidates(rows, "Bitola"), [trip])

    def test_category_consistency(self):
        self.assertEqual(service.get_destination_categories(
            [self.peak, self.local], "Strumica"), ["Nature"])

    def test_hold_before_embedding_and_recommendation(self):
        prefs = dict(destination="Strumica", interests="Nature", days=1,
                     minutes_per_day=240, start_date="2027-06-10", daily_start_time="09:00")
        with patch.object(service, "get_model"), patch.object(
            service, "get_category_embeddings"
        ), patch.object(service, "load_or_generate_embeddings") as embed, patch.object(
            service, "recommend_attractions", return_value={"recommendations": []}
        ) as rank:
            service.generate_trip(prefs, Path("example.csv"), [self.peak, self.local])
        self.assertEqual(embed.call_args.args[0], [self.local])
        self.assertEqual(rank.call_args.kwargs["attractions"], [self.local])
