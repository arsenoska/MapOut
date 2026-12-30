import unittest
from src.dataset.duplicate_audit import review, unique_places

class DuplicateAuditTests(unittest.TestCase):
    def setUp(self):
        self.a = dict(id='1', city='Ohrid', name='Cafe', latitude='41.1',
                      longitude='20.8', primary_type='cafe', source='OpenStreetMap (ODbL) n27')

    def test_exact_copy(self):
        b = dict(self.a, id='2', source='https://www.openstreetmap.org/node/27')
        self.assertEqual(list(unique_places([self.a,b])), [self.a])

    def test_distinct_objects(self):
        for source in ('OpenStreetMap (ODbL) w27', '', 'guide'):
            b = dict(self.a, id='2', source=source)
            self.assertEqual(list(unique_places([self.a,b])), [self.a,b])

    def test_same_source_different_type(self):
        b = dict(self.a, primary_type='restaurant')
        self.assertEqual(len(list(unique_places([self.a,b]))), 2)

    def test_reversed_words(self):
        a = dict(self.a, name='Lake Kozjak', source='')
        b = dict(a, name='Kozjak Lake', latitude='41.15')
        self.assertEqual(len(list(review([a,b]))), 1)
        self.assertEqual(len(list(unique_places([a,b]))), 2)

    def test_local_name(self):
        a = dict(self.a, name='Old Town', name_local='Чаир', source='')
        b = dict(a, name='Čair', name_local='', latitude='41.11')
        self.assertEqual(len(list(review([a,b]))), 1)

    def test_shared_pin_only(self):
        b = dict(self.a, name='Market', source='')
        self.assertEqual(list(review([self.a,b]))[0][2], 'Shared pin')
        self.assertEqual(len(list(unique_places([self.a,b]))), 2)
