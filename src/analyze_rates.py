"""Batting strike rates and bowling economy for the committed IPL snapshot.

The existing tables rank players by volume (runs, wickets). Volume rewards a
long career, so this adds the rate metrics those tables cannot show: strike
rate and economy, with a minimum workload so a two-innings cameo cannot top a
table. It also adjusts for era, because scoring rose across the snapshot
(powerplay 7.41 to 9.51 runs per over between 2008-2016 and 2023-2026, see
docs/phase-analysis.md): a 2008 strike rate and a 2026 strike rate are not the
same achievement.

The adjustment is deliberately simple: each player's expected rate is the
league rate in the seasons they actually batted or bowled, weighted by their
own workload. It corrects for when they played, not for who they played
against, and it is not a forecast.

Run: python src/analyze_rates.py
Only regular innings (1 and 2) are included, matching the other analyses.
"""

from pathlib import Path

import pandas as pd

from analyze import validate_data

ROOT = Path(__file__).resolve().parents[1]

# 1,000 balls is roughly three seasons of top-order batting or front-line
# bowling in this snapshot; below that a single hot streak dominates.
MIN_BALLS_BATTER = 1000
MIN_BALLS_BOWLER = 1000

# Runs that are not charged to the bowler.
NOT_BOWLER_RUNS = {"byes", "legbyes", "penalty"}


def validate_rates(deliveries: pd.DataFrame) -> None:
    """Fail early if the columns these rates depend on are missing or odd."""
    required = {
        "match_id", "season", "innings", "batter", "bowler", "runs_batter",
        "extras_runs", "total_runs", "extras_type", "is_wide", "is_noball",
    }
    missing = required - set(deliveries.columns)
    if missing:
        raise ValueError(f"deliveries: missing rate columns {sorted(missing)}")
    if deliveries.empty:
        raise ValueError("deliveries: table is empty")
    if deliveries["batter"].isna().any() or deliveries["bowler"].isna().any():
        raise ValueError("batter and bowler must be present")
    if not deliveries["total_runs"].eq(
        deliveries["runs_batter"] + deliveries["extras_runs"]
    ).all():
        raise ValueError("total_runs must equal runs_batter + extras_runs")
    allowed = {"wides", "noballs", "byes", "legbyes", "penalty"}
    unknown = set(deliveries["extras_type"].fillna("")) - allowed - {""}
    if unknown:
        raise ValueError(f"Unknown extras types: {sorted(unknown)}")
    for column in ["is_wide", "is_noball"]:
        if not deliveries[column].isin([0, 1]).all():
            raise ValueError(f"{column} must be a binary flag")


def _regular(deliveries: pd.DataFrame) -> pd.DataFrame:
    """Regular innings only, with the two ball-accounting flags spelled out."""
    regular = deliveries.loc[deliveries["innings"].le(2)].copy()
    wide = regular["is_wide"].astype(bool)
    noball = regular["is_noball"].astype(bool)
    # A batter does not face a wide; a no-ball is faced and faced legally for
    # the batter's count. A bowler is charged a ball only for neither.
    regular["ball_faced"] = (~wide).astype(int)
    regular["legal_ball"] = (~wide & ~noball).astype(int)
    charged = regular["total_runs"].copy()
    for extra in NOT_BOWLER_RUNS:
        charged = charged - regular["extras_runs"].where(
            regular["extras_type"].eq(extra), 0
        )
    regular["runs_conceded"] = charged
    return regular


def league_rates(deliveries: pd.DataFrame) -> pd.DataFrame:
    """League batting strike rate and bowling economy per season.

    Both are expressed per 100 balls so they compare directly with a player's
    strike rate; economy is converted to per-over at the end.
    """
    regular = _regular(deliveries)
    table = regular.groupby("season").agg(
        bat_runs=("runs_batter", "sum"),
        balls_faced=("ball_faced", "sum"),
        conceded=("runs_conceded", "sum"),
        legal_balls=("legal_ball", "sum"),
    )
    table["league_sr"] = 100 * table["bat_runs"] / table["balls_faced"]
    table["league_econ"] = 6 * table["conceded"] / table["legal_balls"]
    return table[["league_sr", "league_econ"]]


def _expected(per_season: pd.DataFrame, league: pd.DataFrame, rate_column: str,
              balls_column: str, key: str) -> pd.Series:
    """Workload-weighted league rate over the seasons a player actually played."""
    joined = per_season.reset_index().merge(league.reset_index(), on="season")
    joined["weighted"] = joined[balls_column] * joined[rate_column]
    totals = joined.groupby(key).agg(
        weighted=("weighted", "sum"), balls=(balls_column, "sum")
    )
    return (totals["weighted"] / totals["balls"]).rename("expected")


def batting_rates(deliveries: pd.DataFrame,
                  min_balls: int = MIN_BALLS_BATTER) -> pd.DataFrame:
    """Strike rate per batter, with the league rate in their own seasons.

    `sr_vs_era` is the strike rate minus that expectation: positive means the
    batter scored faster than the league did in the seasons they played.
    """
    validate_rates(deliveries)
    regular = _regular(deliveries)
    per_season = regular.groupby(["batter", "season"]).agg(
        runs=("runs_batter", "sum"),
        balls_faced=("ball_faced", "sum"),
    )
    totals = per_season.groupby(level="batter").agg(
        runs=("runs", "sum"), balls_faced=("balls_faced", "sum")
    )
    totals["strike_rate"] = (100 * totals["runs"] / totals["balls_faced"]).round(2)
    totals = totals.join(
        _expected(per_season, league_rates(deliveries), "league_sr",
                  "balls_faced", "batter").round(2).rename("expected_sr")
    )
    totals["sr_vs_era"] = (totals["strike_rate"] - totals["expected_sr"]).round(2)
    table = totals.reset_index().rename(columns={"batter": "batter"})
    table = table.loc[table["balls_faced"].ge(min_balls)]
    return table.sort_values(
        ["strike_rate", "balls_faced", "batter"], ascending=[False, False, True]
    ).reset_index(drop=True)


def bowling_rates(deliveries: pd.DataFrame,
                  min_balls: int = MIN_BALLS_BOWLER) -> pd.DataFrame:
    """Economy per bowler, with the league economy in their own seasons.

    `econ_vs_era` is negative when the bowler conceded fewer runs per over than
    the league did in the seasons they bowled.
    """
    validate_rates(deliveries)
    regular = _regular(deliveries)
    per_season = regular.groupby(["bowler", "season"]).agg(
        conceded=("runs_conceded", "sum"),
        legal_balls=("legal_ball", "sum"),
        wickets=("bowler_wicket", "sum"),
    )
    totals = per_season.groupby(level="bowler").agg(
        conceded=("conceded", "sum"),
        legal_balls=("legal_balls", "sum"),
        wickets=("wickets", "sum"),
    )
    totals["economy"] = (6 * totals["conceded"] / totals["legal_balls"]).round(2)
    totals = totals.join(
        _expected(per_season, league_rates(deliveries), "league_econ",
                  "legal_balls", "bowler").round(2).rename("expected_econ")
    )
    totals["econ_vs_era"] = (totals["economy"] - totals["expected_econ"]).round(2)
    table = totals.reset_index()
    table = table.loc[table["legal_balls"].ge(min_balls)]
    return table.sort_values(
        ["economy", "legal_balls", "bowler"], ascending=[True, False, True]
    ).reset_index(drop=True)


def main() -> None:
    matches = pd.read_csv(ROOT / "data/processed/matches.csv")
    deliveries = pd.read_csv(ROOT / "data/processed/deliveries.csv")
    validate_data(matches, deliveries)
    validate_rates(deliveries)

    batting = batting_rates(deliveries)
    bowling = bowling_rates(deliveries)
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    batting.to_csv(output / "batter_strike_rates.csv", index=False)
    bowling.to_csv(output / "bowler_economy.csv", index=False)

    print(f"batter_strike_rates: {len(batting)} batters with "
          f"{MIN_BALLS_BATTER}+ balls faced")
    print(batting.head(10).to_string(index=False))
    print(f"\nbowler_economy: {len(bowling)} bowlers with "
          f"{MIN_BALLS_BOWLER}+ legal balls")
    print(bowling.head(10).to_string(index=False))
    print("\nlargest sr_vs_era")
    print(batting.nlargest(5, "sr_vs_era").to_string(index=False))
    print("\nbest econ_vs_era")
    print(bowling.nsmallest(5, "econ_vs_era").to_string(index=False))


if __name__ == "__main__":
    main()
