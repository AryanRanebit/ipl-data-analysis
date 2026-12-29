# IPL Data Analysis

Exploratory data analysis of Indian Premier League cricket: 19 seasons,
2008-2026, from 1,243 men's matches / 295,732 ball-by-ball deliveries
(snapshot current through 31 May 2026; men's IPL only, no duplicate
matches - verified from the dataset fields).

**Status: all planned stages complete, built in stages.**

- Stage 1 (done): reproducible data pipeline - fetch raw Cricsheet data and
  build flat CSV tables (`matches.csv`, `deliveries.csv`) with integrity checks.
- Stage 2 (done): analysis tables and tests - matches per season,
  top-ten batters by runs, and recorded outcome categories.
  [First analysis methods](docs/first-analysis.md). Bowler wicket rankings and
  season totals: [bowling methods and findings](docs/bowling-analysis.md).
  Team win rates and toss impact:
  [team and toss findings](docs/team-and-toss-analysis.md).
  Venue and season chasing/defending tables:
  [venue and chasing findings](docs/venue-and-chasing-analysis.md).
  Scoring rate by season: `src/analyze_scoring.py`.
  Phase analysis (powerplay, middle, death overs):
  [phase findings](docs/phase-analysis.md). Strike rate and economy, adjusted
  for the era a player played in, with a check on how much the minimum-workload
  cut-off changes the rankings: [rate analysis](docs/rate-analysis.md).
- Stage 3 (done): [chart gallery](docs/chart-gallery.md) with ten charts -
  season coverage, outcomes, player rankings, team win shares, toss impact
  and strategy, venue chasing shares and scoring rate - plus the closing
  [final findings and measured resume bullet](docs/final-findings.md).

## Data source and license

- Raw data: [Cricsheet](https://cricsheet.org/), IPL JSON download
  (<https://cricsheet.org/downloads/ipl_json.zip>), ball-by-ball, updated regularly.
- Licensed under the [ODC Attribution License (ODC-By)](https://opendatacommons.org/licenses/by/1-0/)
  (a copy is in `data/ODC-BY-LICENSE.txt`). Attribution: contains information
  from Cricsheet, made available under the ODC Attribution License.
- Player name register: <https://cricsheet.org/register/people.csv>

## Reproduce

```bash
pip install -r requirements.txt
python src/fetch_data.py     # downloads raw data from cricsheet.org
python src/build_dataset.py  # JSON -> data/processed/{matches,deliveries}.csv
python src/analyze.py        # first three descriptive tables
python src/analyze_bowling.py # bowler wickets overall and by season
python src/analyze_teams_toss.py # team win rates and toss impact
python src/analyze_venues.py # exact venue labels and season chasing outcomes
python src/analyze_scoring.py # scoring rate by season
python src/analyze_phases.py # powerplay/middle/death rates and powerplay win shares
python src/analyze_rates.py  # strike rate and economy, era-adjusted
python src/analyze_rate_sensitivity.py # the same rates at 500/1,000/2,000 balls
python src/plot_analysis.py  # ten headless PNG charts from the frozen snapshot
python -m pytest -q          # calculation and snapshot checks
```

To reproduce only the analysis, skip the download/build commands and run
`src/analyze.py`, `src/analyze_bowling.py`, `src/analyze_teams_toss.py`,
`src/analyze_venues.py`, `src/analyze_scoring.py`, `src/analyze_phases.py` and
`src/analyze_rates.py` on the committed CSVs. Fetching and rebuilding may
change the snapshot, so review any data changes before replacing it.

The processed CSVs under `data/processed/` are the frozen snapshot this
project's results are computed from.

## Layout

- `src/fetch_data.py` - download raw data
- `src/build_dataset.py` - parse JSON into flat CSVs
- `src/analyze.py` - produce the first three descriptive tables
- `src/analyze_bowling.py` - credited wicket totals and innings bowled
- `src/analyze_teams_toss.py` - team win rates and toss-win splits
- `src/analyze_venues.py` - venue and season chasing/defending outcomes
- `src/analyze_scoring.py` - scoring rate by season
- `src/analyze_phases.py` - powerplay/middle/death rates by season and era, powerplay-score win shares
- `src/analyze_rates.py` - batting strike rate and bowling economy with an era adjustment
- `src/analyze_rate_sensitivity.py` - those rates at three different minimum workloads
- `src/plot_analysis.py` - reproducible headless chart gallery
- `tests/` - examples, input checks and independent CSV recounts

- `data/processed/` - frozen dataset snapshot
- `results/` - reproducible analysis tables
- `docs/first-analysis.md` - first findings, definitions and limitations
- `docs/bowling-analysis.md` - bowling findings, wicket-credit rules and limits
- `docs/team-and-toss-analysis.md` - team win rates, toss findings and limits
- `docs/venue-and-chasing-analysis.md` - venue labels, chasing outcomes and limits
- `docs/phase-analysis.md` - phase rates by era, powerplay-score win shares and limits
- `docs/rate-analysis.md` - strike rate and economy, the era adjustment and its limits
- `docs/chart-gallery.md` - chart previews, definitions and reproduction steps
- `docs/final-findings.md` - closing measured findings, limits and resume bullet
- `figures/` - ten generated PNG charts, not live IPL records
