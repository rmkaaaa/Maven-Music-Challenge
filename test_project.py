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
