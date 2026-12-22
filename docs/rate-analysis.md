# Rate analysis: strike rate and economy, adjusted for era

Source: the committed Cricsheet snapshot (1,243 matches, 2008-2026, through
31 May 2026). Nothing is downloaded or refreshed here. Regular innings only
(1 and 2), matching the other analyses in this repo.

Reproduce: `python src/analyze_rates.py` writes
`results/batter_strike_rates.csv` and `results/bowler_economy.csv`.

## Why this table exists

`top_10_batters` and `top_10_bowlers` rank by volume: runs and wickets. Volume
rewards a long career, and it says nothing about how fast a batter scored or
how cheaply a bowler bowled. It also cannot compare players across eras,
because scoring rose sharply inside this snapshot:

| Season | League strike rate | League economy |
| --- | --- | --- |
| 2008 | 128.98 | 8.10 |
| 2009 | 116.61 | 7.31 |
| 2013 | 121.23 | 7.52 |
| 2020 | 131.64 | 8.17 |
| 2026 | 156.34 | 9.77 |

League strike rate runs from 116.61 in 2009 to 156.34 in 2026, a 34% rise, and
league economy from 7.31 to 9.77. A strike rate of 140 is a good season in
2009 and an ordinary one in 2026.

## Method

- **Strike rate** = 100 × runs off the bat ÷ balls faced. A wide is not a ball
  faced; a no-ball is.
- **Economy** = 6 × runs conceded ÷ legal balls. A bowler is charged wides and
  no-balls, is not charged byes, leg-byes or penalty runs, and gets no credit
  for a wide or a no-ball as a legal ball.
- **Minimum workload:** 1,000 balls faced for batters, 1,000 legal balls for
  bowlers. In this snapshot that is about three seasons of top-order batting
  or front-line bowling. Below it a single hot streak dominates the table. 88
  batters and 85 bowlers qualify.
- **Era adjustment:** each player's expected rate is the league rate in the
  seasons they actually batted or bowled, weighted by their own workload.
  `sr_vs_era` is their strike rate minus that expectation; `econ_vs_era` is
  their economy minus it, so negative is good for a bowler.

## Batting

Highest strike rate (1,000+ balls faced):

| Batter | Runs | Balls faced | Strike rate | Expected for their seasons | vs era |
| --- | --- | --- | --- | --- | --- |
| AD Russell | 2,651 | 1,522 | 174.18 | 136.30 | +37.88 |
| Abhishek Sharma | 2,379 | 1,389 | 171.27 | 144.76 | +26.51 |
| H Klaasen | 2,104 | 1,262 | 166.72 | 150.42 | +16.30 |
| SP Narine | 1,820 | 1,101 | 165.30 | 141.02 | +24.28 |
| N Pooran | 2,527 | 1,540 | 164.09 | 143.23 | +20.86 |

The adjustment matters most further down the list. Virender Sehwag struck at
155.44 in seasons where the league struck at 124.77, so he is +30.67 and moves
from seventh on the raw list to second on the adjusted one. Russell leads both,
so the raw leader here is not an artefact of when he played.

The other end is instructive. Of the six highest run scorers, the top two are
almost exactly league average for their seasons once the era is removed: Kohli
9,336 runs at 134.80 against an expected 134.22 (+0.58), Rohit Sharma 7,329 at
132.92 against 131.95 (+0.97). Their case is volume and longevity, which the
volume table already made. Shikhar Dhawan is 3.48 below his era. The most
negative adjusted figures belong to slower top-order batters of the early
seasons (Sourav Ganguly -17.84, Jacques Kallis -13.93), which is the same
finding from the other direction: in 2008-2013 the league struck in the low
120s, and a 107 strike rate was well behind it.

## Bowling

Lowest economy (1,000+ legal balls):

| Bowler | Wickets | Legal balls | Economy | Expected for their seasons | vs era |
| --- | --- | --- | --- | --- | --- |
| M Muralitharan | 63 | 1,524 | 6.68 | 7.75 | -1.07 |
| SP Narine | 207 | 4,651 | 6.79 | 8.42 | -1.63 |
| DW Steyn | 97 | 2,176 | 6.92 | 7.82 | -0.90 |
| Harbhajan Singh | 150 | 3,416 | 7.08 | 7.92 | -0.84 |
| SL Malinga | 170 | 2,827 | 7.14 | 7.84 | -0.70 |

Raw economy favours the earlier bowlers, and the adjustment reverses part of
that: Muralitharan's 6.68 came in seasons where the league went at 7.75
(-1.07), while Narine's 6.79 came in seasons where the league went at 8.42
(-1.63). On the adjusted measure Narine is the best in the snapshot, then
Rashid Khan (-1.40), Noor Ahmad (-1.22) and Jasprit Bumrah (-1.20).

Narine is also fifth on the batting strike-rate list, so the two tables agree
on one unusual player: in this snapshot he is the only name near the top of
both.

## Limitations

- The adjustment corrects for **when** a player played, not for **whom** they
  played against, venue, or role. A batter who mostly faced the new ball and a
  finisher batting in the last five overs are not comparable, and this table
  does not separate them.
- Minimum-workload cut-offs are choices, not natural boundaries. They are
  stated in the code (`MIN_BALLS_BATTER`, `MIN_BALLS_BOWLER`) and easy to
  change; a lower cut-off adds short careers with extreme rates.
- No batting average is reported. Dismissals are attributed to the bowler and
  fielder in this data, and computing not-out status per batter is a separate
  piece of work, so only rate metrics appear here.
- Super Overs are excluded with the other non-regular innings; DLS-affected
  matches are kept as recorded.
- Descriptive only. Nothing here adjusts for opposition strength, and a rate
  is not a projection of future performance.
