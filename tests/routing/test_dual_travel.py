"""New Week 8 dual-mode output tests (offline)."""
import unittest
from unittest.mock import patch
from src.planning.csp_planner import generate_csp_itinerary


class DualTravelTests(unittest.TestCase):
    @patch('src.planning.csp_planner.get_route_matrix')
    def test_both_times_shown_and_walking_used_for_daily_limit(self, matrix):
        def fake(attractions, transport_mode, starting_point=None):
            if transport_mode == 'walking':
                return {'durations': [[0, 12], [12, 0]], 'distances': [[0, 1], [1, 0]]}
            return {'durations': [[0, 4], [4, 0]], 'distances': [[0, 1.4], [1.4, 0]]}
        matrix.side_effect = fake
        attractions = [
            {'name': name, 'city': 'Ohrid', 'categories': ['History'],
             'latitude': 41.1 + i / 100, 'longitude': 20.8 + i / 100,
             'visit_duration_min': 60, 'estimated_cost_eur': 0}
            for i, name in enumerate(('A', 'B'))
        ]
        result = generate_csp_itinerary(attractions, 'Ohrid', ['History'], 1, 132)
        day = result['days'][0]
        self.assertEqual(result['total_attractions'], 2)
        self.assertEqual(day['travel_minutes'], 12)
        self.assertEqual(day['stop_legs'][1]['walking_minutes'], 12)
        self.assertEqual(day['stop_legs'][1]['driving_minutes'], 4)

    @patch('src.planning.csp_planner.get_route_matrix')
    def test_no_hotel_works_and_no_driving_route_is_graceful(self, matrix):
        def fake(attractions, transport_mode, starting_point=None):
            return {'durations': [[0, 9], [9, 0]] if transport_mode == 'walking' else [[0, None], [None, 0]],
                    'distances': [[0, .7], [.7, 0]] if transport_mode == 'walking' else [[0, None], [None, 0]]}
        matrix.side_effect = fake
        a = [{'name': x, 'city': 'Ohrid', 'categories': ['History'],
              'latitude': 41.1 + i/100, 'longitude': 20.8 + i/100,
              'visit_duration_min': 20, 'estimated_cost_eur': 0} for i,x in enumerate(('A','B'))]
        result = generate_csp_itinerary(a, 'Ohrid', ['History'], 1, 100)
        self.assertEqual(result['total_attractions'], 2)
        self.assertIsNone(result['days'][0]['stop_legs'][1]['driving_minutes'])

if __name__ == '__main__':
    unittest.main()
