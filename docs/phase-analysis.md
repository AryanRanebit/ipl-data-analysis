# Phase analysis: powerplay, middle overs and death overs

Source: the committed Cricsheet snapshot (1,243 matches, 2008-2026, through
31 May 2026). Contains information from [Cricsheet](https://cricsheet.org/),
under the [ODC Attribution License](https://opendatacommons.org/licenses/by/1-0/).

Reproduce: `python src/analyze_phases.py` (three tables in `results/`).

## Method

- Phases by over number: powerplay 1-6, middle 7-15, death 16-20.
- Only innings 1 and 2 of the 1,195 full-length decided matches. Dropped:
  23 D/L matches (shortened innings), 16 ties, 9 no-results, all Super Overs.
- Runs include extras. Wides and no-balls are not legal balls, so they add
  runs but not balls. Same rule as `analyze_scoring.py`.
- Wickets are all dismissals in `is_wicket`, run-outs included.
- Descriptive only. Nothing here shows a phase caused a result.

## Finding 1: the powerplay is now scored faster than the middle overs

Runs per over, all matches in the period:

| Period | Powerplay | Middle | Death |
|---|---|---|---|
| 2008-2016 | 7.41 | 7.52 | 9.70 |
| 2017-2022 | 7.99 | 7.85 | 9.99 |
| 2023-2026 | 9.51 | 8.91 | 10.84 |

The powerplay rate rose by 2.10 runs per over between 2008-2016 and
2023-2026, the largest rise of the three phases (middle +1.39, death +1.14).
Season by season it went from 7.65 (2008) to 10.19 (2026). The powerplay
was ahead of the middle overs in 2017-2019, 2021 and every season from 2023.
Wickets per 10 overs barely moved: powerplay 2.40 to 2.55, middle 2.50 to
2.79, death 5.11 to 4.99. So teams score faster without losing wickets faster.

## Finding 2: the batting-first powerplay score lines up with winning

Share of matches won by the team batting first, by its powerplay score:

| Powerplay score | Matches | Batting-first wins | Win % |
|---|---|---|---|
| under 45 | 493 | 179 | 36.31 |
| 45-54 | 382 | 174 | 45.55 |
| 55-64 | 206 | 109 | 52.91 |
| 65+ | 114 | 83 | 72.81 |

Caveats: the bands are fixed by me, not fitted. A high powerplay also feeds
into the final total, and strong teams score more everywhere, so this is an
association, not proof that the powerplay decides matches. Seasons are not
adjusted for the rising scoring rate: 72 of the 114 matches with a 65+ score are from 2023-2026.

## Files

- `results/phase_rates_by_season.csv`: season x phase runs, balls, wickets.
- `results/phase_rates_by_period.csv`: the era table in Finding 1. Runs, legal
  balls and wickets are summed over 2008-2016, 2017-2022 and 2023-2026 and
  then divided, so each era is weighted by the cricket played in it.
- `results/powerplay_score_vs_win.csv`: the table in Finding 2.
