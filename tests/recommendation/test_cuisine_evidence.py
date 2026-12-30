import unittest

from src.recommendation.food_matches import supports_food_request, unscheduled_cuisine_places


class CuisineEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="7527", name="Cun", primary_type="restaurant",
                        description="Listed for mediterranean, bulgarian, macedonian.")
        self.data = {"operations": {7527: {"hours_status": "unknown"}}, "schedules": {}}
        self.result = {"unsupported_interests": ["Traditional Macedonian food"]}

    def leads(self):
        return unscheduled_cuisine_places([self.row], self.data, self.result)

    def test_cuisine_tag(self):
        self.assertEqual(self.leads(), ["Cun"])

    def test_generic_label(self):
        self.row["description"] = "Listed for regional, balkan. Macedonian music."
        self.assertEqual(self.leads(), [])

    def test_opening_hours(self):
        self.data["schedules"][7527] = [{"is_closed_day": "1"}]
        self.assertEqual(self.leads(), [])

    def test_avoid_restaurants(self):
        self.result["negative_preferences"] = ["restaurants"]
        self.assertEqual(self.leads(), [])

    def test_other_interest(self):
        self.result["unsupported_interests"] = ["cafes"]
        self.assertEqual(self.leads(), [])

    def test_reviewed_venue(self):
        row = dict(id=7581, city="Ohrid", name="St. Sofija", primary_type="restaurant")
        self.assertTrue(supports_food_request(row, "Macedonian food"))
        self.assertFalse(supports_food_request(dict(row, city="Bitola"), "Macedonian food"))
