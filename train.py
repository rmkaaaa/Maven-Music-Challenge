from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

DATA = Path("data")


def read():
    df = pd.read_csv(DATA / "spotify_history.csv")
    df["ts"] = pd.to_datetime(df.ts, utc=True)
    return df


def clean(df):
    if df[["spotify_track_uri", "ts", "artist_name", "ms_played"]].isna().any().any():
        raise ValueError("Missing playback fields")
    if df.ms_played.min() < 0:
        raise ValueError("Negative playback time")
    return df.drop_duplicates().sort_values("ts").reset_index(drop=True)


def enrich(df):
    return df.assign(year=df.ts.dt.year, hour=df.ts.dt.hour,
                     hours=df.ms_played / 3_600_000, sustained=df.ms_played >= 30_000)


def persist(db, df):
    df.to_sql("plays", db, if_exists="replace", index=False)
    db.execute("CREATE INDEX artist_year ON plays(year, artist_name)")
    db.commit()


def annual(db):
    return pd.read_sql_query("""
        SELECT year, count(*) AS events, round(sum(hours), 2) AS hours,
               count(DISTINCT artist_name) AS artists,
               count(DISTINCT spotify_track_uri) AS tracks,
               round(avg(sustained), 4) AS sustained_share,
               round(avg(skipped), 4) AS skip_share
        FROM plays GROUP BY year ORDER BY year
    """, db)


def platforms(db):
    return pd.read_sql_query("""
        SELECT platform, count(*) AS events, round(sum(hours), 2) AS hours,
               round(avg(sustained), 4) AS sustained_share
        FROM plays GROUP BY platform ORDER BY hours DESC
    """, db)


def favorites(db):
    return pd.read_sql_query("""
        WITH totals AS (
            SELECT year, artist_name, sum(hours) AS duration
            FROM plays GROUP BY year, artist_name
        ), ranked AS (
            SELECT *, row_number() OVER (
                PARTITION BY year ORDER BY duration DESC, artist_name
            ) AS position FROM totals
        )
        SELECT year, position, artist_name, round(duration, 2) AS hours
        FROM ranked WHERE position <= 10 ORDER BY year, position
    """, db)


def clock(df):
    return df.groupby("hour").hours.sum().reindex(range(24), fill_value=0)


def split(df, year):
    past = df[df.year < year]
    future = df[df.year == year]
    if past.empty or future.hours.sum() <= 0:
        raise ValueError("Unscorable year")
    return past, future


def candidates(past, year):
    artists = past.groupby("artist_name")
    yield "events", artists.size()
    yield "hours", artists.hours.sum()
    yield "sustained", artists.sustained.sum()
    last = past[past.year == year - 1]
    yield "last_year", last.groupby("artist_name").hours.sum()
    cutoff = pd.Timestamp(year=year, month=1, day=1, tz="UTC")
    age = (cutoff - past.ts).dt.total_seconds() / 86400
    for days in [90, 365]:
        weighted = past.hours * np.exp2(-age / days)
        yield f"decay_{days}", weighted.groupby(past.artist_name).sum()


def coverage(ranking, future, k=10):
    top = ranking.sort_values(ascending=False, kind="stable").head(k).index
    return future.loc[future.artist_name.isin(top), "hours"].sum() / future.hours.sum()


def benchmark(df):
    rows = {}
    for year in range(2020, 2025):
        past, future = split(df, year)
        rows[year] = {name: coverage(r, future) for name, r in candidates(past, year)}
    return pd.DataFrame(rows)


def select(scores):
    return scores.loc[:, 2020:2023].mean(axis=1).idxmax()


def plot(years, hourly):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for ax, x, y, title, color in [
        (axes[0], years.year, years.hours, "Hours by year", "#087966"),
        (axes[1], hourly.index, hourly.values, "Hours by end time (UTC)", "#42569e"),
    ]:
        ax.bar(x, y, color=color)
        ax.set_title(title, loc="left", fontweight="bold")
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", alpha=.18)
        ax.set_axisbelow(True)
    axes[0].set_xticks(years.year[::2])
    axes[1].set_xticks(range(0, 24, 3))
    fig.suptitle("Spotify listening history   /   Jul 2013 – Dec 2024", fontsize=15)
    fig.savefig("listening.png", dpi=135)
    plt.close(fig)


def main():
    df = enrich(clean(read()))
    with sqlite3.connect("listening.db") as db:
        persist(db, df)
        years = annual(db)
        years.to_csv("annual.csv", index=False)
        favorites(db).to_csv("favorites.csv", index=False)
        platforms(db).to_csv("platforms.csv", index=False)
    plot(years, clock(df))
    scores = benchmark(df)
    scores.to_csv("scores.csv", float_format="%.6f")
    print(len(df), df.hours.sum(), select(scores), scores)


if __name__ == "__main__":
    main()
