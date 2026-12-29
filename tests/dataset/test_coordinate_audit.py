import unittest

from src.dataset.coordinate_audit import audit


class TestCoordinateAudit(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="1", city="Gostivar", latitude="41.796", longitude="20.9082")

    def check_row(self, **changes):
        return next(audit([dict(self.row, **changes)]))

    def test_invalid(self):
        for value in ("", None, "nan", "inf", "-91", "abc"):
            self.assertEqual(self.check_row(latitude=value)["reasons"], "invalid")

    def test_reversed_axes(self):
        result = self.check_row(latitude="20.9082", longitude="41.796")
        self.assertIn("outside_envelope", result["reasons"])

    def test_shared(self):
        rows = [self.row, dict(self.row, id="2", latitude="41.79600")]
        self.assertEqual([r["shared_with"] for r in audit(rows)], ["2", "1"])

    def test_unknown_centre(self):
        self.assertEqual(self.check_row(city="Unknown")["centre_km"], "")

    def test_centre(self):
        self.assertEqual(self.check_row()["centre_km"], 0)

    def test_excursion_retained(self):
        self.assertEqual(self.check_row(latitude="41.5")["reasons"], "distance_review")

    def test_flag(self):
        result = self.check_row(geo_status="polygon_assigned_flagged")
        self.assertEqual(result["reasons"], "source_flag")
