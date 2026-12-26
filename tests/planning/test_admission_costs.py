import unittest

from src.planning.admission_costs import (
    get_admission_cost,
    calculate_daily_admission,
)


class TestAdmissionCosts(unittest.TestCase):

    def test_unknown_admission_price(self):
        data = {"prices": {}}

        result = get_admission_cost(data, 1)

        self.assertIsNone(result["admission_eur"])
        self.assertEqual(
            result["admission_label"],
            "Admission price unknown"
        )

    def test_verified_free_admission(self):
        data = {
            "prices": {
                1: [{
                    "ticket_type": "free_admission",
                    "eur_equivalent": "0",
                    "price_status": "verified",
                    "data_basis": "published",
                    "is_mandatory": "0",
                }]
            }
        }

        result = get_admission_cost(data, 1)

        self.assertEqual(result["admission_eur"], 0.0)
        self.assertEqual(
            result["admission_label"],
            "Free admission (published)"
        )

    def test_optional_spending_excluded(self):
        data = {
            "prices": {
                1: [{
                    "ticket_type": "adult_single",
                    "eur_equivalent": "5.00",
                    "is_mandatory": "1",
                }, {
                    "ticket_type": "boat_trip",
                    "eur_equivalent": "10.00",
                    "is_mandatory": "0",
                }]
            }
        }

        result = get_admission_cost(data, 1)

        self.assertEqual(result["admission_eur"], 5.0)
        self.assertEqual(len(result["optional_prices"]), 1)
        self.assertEqual(
            result["optional_prices"][0]["amount_eur"],
            10.0
        )

    def test_daily_admission_summary(self):
        data = {
            "prices": {
                1: [{
                    "ticket_type": "adult_single",
                    "eur_equivalent": "2.50",
                    "price_status": "estimated",
                    "data_basis": "estimated",
                    "is_mandatory": "1",
                }]
            }
        }

        attractions = [
            {"id": 1, "name": "Museum"},
            {"id": 2, "name": "Unknown attraction"},
        ]

        result = calculate_daily_admission(
            data, attractions
        )

        self.assertEqual(result["admission_total_eur"], 2.50)
        self.assertEqual(result["unknown_price_count"], 1)
        self.assertEqual(result["uncertain_price_count"], 1)
        self.assertFalse(result["optional_spending_included"])


if __name__ == "__main__":
    unittest.main()