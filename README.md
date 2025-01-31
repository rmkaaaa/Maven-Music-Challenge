# Maven Music Challenge · Spotify listening history

How stable are one listener’s favorite artists from year to year? Python prepares playback events, SQLite ranks artists and a rolling evaluation measures how much of next year's listening a ten-artist list captures.

## Listening patterns

![Annual listening hours and UTC end times](listening.png)

The export covers July 2013 through December 15, 2024. Removing 1,185 identical records leaves 148,675 events and 5,288.73 hours. Repeated tracks at different times remain. The first and last years are partial.

- [Annual totals](annual.csv) peak in 2021 at 891.49 hours. The busiest year by event count was 2017.
- [Platforms](platforms.csv) show Android accounts for 91.8% of hours.
- [Annual top tens](favorites.csv) put John Mayer first in 2024 with 25.32 hours, followed by The Killers with 22.61.
- No skips were flagged during 2018–2021. I use a separate 30-second threshold for sustained plays. An event ending before that threshold need not indicate a deliberate skip.

The source CSV matched two public copies after line-ending normalization ([first](https://github.com/Pruthviraj7/Spotify-Dashboard--January-Challenge), [second](https://github.com/Ruban1504/Spotify_Dashboard_Analysis)). All hours use UTC end times.

## Top ten coverage

For each year, rank artists using earlier plays only. Divide the year's hours spent listening to the selected ten by total hours, including new artists. [Six ranking methods](scores.csv) were compared on 2020–2023 before checking 2024.

| Ranking | 2020–23 mean | 2024 |
|---|---:|---:|
| Event count | 20.55% | 21.02% |
| Total hours | 21.38% | 23.19% |
| 90-day half-life | 22.61% | 23.45% |
| 365-day half-life | **22.91%** | 22.62% |

**Итог.** На четырёх предыдущих годах выиграл вариант с периодом полураспада весов в один год. В 2024 году он уступил обычной сумме часов. Вывод относится к одному слушателю и зависит от периода наблюдения.

## Reproduce

Place spotify_history.csv, spotify_data_dictionary.csv under `data/`. From the repository root, use Python 3.12 in a fresh virtual environment.

```sh
python -m pip install -r requirements.txt
shasum -a 256 -c inputs.sha256
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 python train.py
python -m unittest
```

The local SQLite database and input records stay outside Git.

Git author and committer dates were reconstructed retrospectively to reflect a 2025 study schedule.
