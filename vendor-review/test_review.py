import sqlite3
import unittest
from server import resolve, fixture, sync


class Review(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.assertEqual(sync(self.db,fixture),3)

    def counts(self):
        return self.db.execute('select (select count(*) from orders),count(*) from queue where note is null').fetchone()

    def test_replay(self):
        sync(self.db,fixture)
        self.assertEqual(self.counts(), (12,6))

    def test_repeat_decision(self):
        self.assertTrue(resolve(self.db,102,1,'Invoice reviewed'))
        self.assertFalse(resolve(self.db,102,1,'Overwrite'))
        self.assertEqual(self.counts(), (12,5))

    def test_balanced_order(self):
        self.assertFalse(resolve(self.db,101,1,'Not an exception'))

    def test_blank(self):
        with self.assertRaises(ValueError):
            resolve(self.db,102,1,'    ')

    def test_revised(self):
        resolve(self.db,102,1,'Check supplier')
        row=dict(fixture(1)['items'][1],revision=2,invoiced=7200)
        sync(self.db,lambda p:dict(items=[row],next=None))
        sync(self.db,fixture)
        self.assertEqual(self.counts(),(12,6))
        self.assertFalse(resolve(self.db,102,1,'Stale review'))

    def test_rollback(self):
        def broken(page):
            row=dict(fixture(1)['items'][0],id=500+page,amount=10 if page==1 else -1)
            return dict(items=[row],next=page+1)
        with self.assertRaises(ValueError):
            sync(self.db,broken)
        self.assertEqual(self.counts(),(12,6))

    def test_cycle(self):
        with self.assertRaises(ValueError):
            sync(self.db,lambda p:dict(items=[],next=1))
