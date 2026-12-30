import unittest
from src.recommendation.stop_reasons import cuisine_embedding_rows, explain_day, explain_stop


class StopReasons(unittest.TestCase):
    def test_order_and_no_mutation(self):
        rows = [dict(id=1, primary_type="restaurant", description="Listed for macedonian."),
                dict(id=2, primary_type="restaurant", description="Listed for balkan.")]
        output = cuisine_embedding_rows(rows)
        self.assertEqual([r["id"] for r in output], [1, 2])
        self.assertIn("Macedonian cuisine", output[0]["description"])
        self.assertEqual(rows[0]["description"], "Listed for macedonian.")
        self.assertEqual(rows[1], output[1])

    def test_reviewed_restaurant(self):
        row = dict(id="7581", city="Ohrid", name="St. Sofija",
                   primary_type="restaurant", description="Listed for regional.")
        self.assertIn("Macedonian cuisine", cuisine_embedding_rows([row])[0]["description"])

    def test_no_duplicate_evidence(self):
        row = dict(primary_type="tavern", description="Traditional Macedonian cooking.")
        self.assertEqual(cuisine_embedding_rows([row]), [row])

    def test_balanced_match(self):
        stop = dict(_matched_interest="History", _best_interest="Culture",
                    primary_type="fortress", categories="History|Culture")
        day = dict(attractions=[stop])
        explain_day(day)
        self.assertIn("history", stop["recommendation_reason"])
        self.assertNotIn("culture", stop["recommendation_reason"])

    def test_no_positive_evidence(self):
        self.assertIsNone(explain_stop(dict(_best_interest="Nature")))

    def test_breaks(self):
        for role in ("coffee", "lunch"):
            self.assertIn(role, explain_stop(dict(break_type=role)))
