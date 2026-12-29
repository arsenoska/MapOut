import unittest

from src.dataset.audit_centres import AUDIT_CENTRES, SETTLEMENTS
from src.dataset.coordinate_audit import audit
from src.routing.geocoding import DESTINATION_CENTERS


class TestAuditCentres(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual(len(AUDIT_CENTRES), 35)
        self.assertEqual(len({p[2] for p in SETTLEMENTS.values()}), 27)

    def test_no_routing_change(self):
        self.assertEqual(len(DESTINATION_CENTERS), 8)
        for city, point in DESTINATION_CENTERS.items():
            self.assertEqual(AUDIT_CENTRES[city], point)

    def test_ambiguous_names(self):
        self.assertEqual(SETTLEMENTS["Negotino"][2], 386785913)
        self.assertEqual(SETTLEMENTS["Dojran"][2], 367783095)

    def test_centres(self):
        for city, (lat, lon) in AUDIT_CENTRES.items():
            with self.subTest(city=city):
                row = dict(id="1", city=city, latitude=lat, longitude=lon)
                result = next(audit([row]))
                self.assertEqual(result["centre_km"], 0)
                self.assertTrue(result["reference"])
                self.assertEqual(result["reasons"], "")
