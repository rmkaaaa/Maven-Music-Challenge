import unittest
import sqlite3

import pandas as pd
import train as t


class MusicTests(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame(dict(ts=pd.to_datetime(["2022-01-01", "2023-01-01"], utc=True),
                                    artist_name=["A", "B"], spotify_track_uri=["a", "b"],
                                    ms_played=[30000, 29000], skipped=[False, True]))

    def test_duplicates(self):
        self.assertEqual(len(t.clean(pd.concat([self.df] * 2))), 2)

    def test_negative(self):
        with self.assertRaises(ValueError):
            t.clean(self.df.assign(ms_played=-1))

    def test_threshold(self):
        self.assertEqual(t.enrich(self.df).sustained.tolist(), [True, False])

    def test_hours(self):
        self.assertAlmostEqual(t.enrich(self.df).hours.sum(), 59 / 3600)

    def test_sql(self):
        with sqlite3.connect(":memory:") as db:
            t.persist(db, t.enrich(self.df))
            self.assertEqual(t.annual(db).events.sum(), 2)

    def test_split(self):
        past, future = t.split(t.enrich(self.df), 2023)
        for name, rank in t.candidates(past, 2023):
            self.assertEqual(t.coverage(rank, future), 0, name)

    def test_selection(self):
        scores = pd.DataFrame({2020: [1, 0], 2023: [1, 0], 2024: [0, 10]})
        self.assertEqual(t.select(scores), 0)
