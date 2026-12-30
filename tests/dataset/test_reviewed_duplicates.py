import unittest

from src.dataset.duplicate_audit import REVIEWED_PAIRS, unique_places
from src.services.trip_service import destination_candidates


class TestReviewedDuplicates(unittest.TestCase):
    def test_both_orders_and_fallback(self):
        for city, kind, first, name, second, alias in REVIEWED_PAIRS:
            with self.subTest(city=city):
                a = dict(city=city, primary_type=kind, id=int(first), name=name)
                b = dict(a, id=second, name=alias)
                for rows in ([a, b], [b, a]):
                    self.assertEqual(destination_candidates(rows, city), [a])
                self.assertEqual(destination_candidates([b], city), [b])
                other = dict(b, name="Other place")
                self.assertEqual(list(unique_places([a, other])), [a, other])

    def test_distinct_parks_remain(self):
        a = dict(city="Delčevo", primary_type="park", id="3262", name="City Park")
        b = dict(a, id="3263", name="Gradski Park")
        self.assertEqual(destination_candidates([a, b], "Delčevo"), [a, b])
