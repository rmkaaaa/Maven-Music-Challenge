from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

DATA = Path("data")


def read():
    df = pd.read_csv(DATA / "spotify_history.csv")
    df["ts"] = pd.to_datetime(df.ts, utc=True)
    return df
