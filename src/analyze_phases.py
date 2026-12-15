"""Phase-of-innings scoring (powerplay, middle, death) for the IPL snapshot.

Run: python src/analyze_phases.py
Phases by over number: powerplay 1-6, middle 7-15, death 16-20. Only regular
innings (1 and 2) of decided matches are used, and D/L matches are dropped
because their innings are shortened. Super Overs are excluded. Runs include
extras; wides and no-balls are not legal balls, matching analyze_scoring.py.
Results are descriptive. They do not show that any phase caused a result.
"""

from pathlib import Path

import pandas as pd

from analyze import validate_data

ROOT = Path(__file__).resolve().parents[1]
PHASES = {"powerplay": (1, 6), "middle": (7, 15), "death": (16, 20)}
PP_BUCKETS = [0, 44, 54, 64, 200]
PERIODS = {"2008-2016": (2008, 2016), "2017-2022": (2017, 2022),
           "2023-2026": (2023, 2026)}
PP_LABELS = ["under 45", "45-54", "55-64", "65+"]


def phase_deliveries(matches: pd.DataFrame, deliveries: pd.DataFrame) -> pd.DataFrame:
    """Regular-innings deliveries from full-length decided matches, with a phase."""
    validate_data(matches, deliveries)
    full = matches.loc[matches["method"].isna() & matches["result"].eq("normal"),
                       "match_id"]
    rows = deliveries.loc[deliveries["innings"].le(2)
                          & deliveries["match_id"].isin(full)].copy()
    rows["phase"] = pd.cut(rows["over"], [0, 6, 15, 20], labels=list(PHASES))
    rows["legal"] = (rows["is_wide"].eq(0) & rows["is_noball"].eq(0)).astype(int)
    return rows.loc[rows["phase"].notna()]


def phase_rates_by_season(rows: pd.DataFrame) -> pd.DataFrame:
    """Runs per over and wickets per 10 overs for each season and phase."""
    g = rows.groupby(["season", "phase"], observed=True).agg(
        runs=("total_runs", "sum"), legal_balls=("legal", "sum"),
        wickets=("is_wicket", "sum")).reset_index()
    g["runs_per_over"] = (g["runs"] / g["legal_balls"] * 6).round(2)
    g["wickets_per_10_overs"] = (g["wickets"] / g["legal_balls"] * 60).round(2)
    return g


def _period(season: int) -> str:
    for label, (start, end) in PERIODS.items():
        if start <= season <= end:
            return label
    raise ValueError(f"season {season} is outside the documented periods")


def phase_rates_by_period(rates: pd.DataFrame) -> pd.DataFrame:
    """Era rates from the season table: sums of runs, balls and wickets, then divided.

    Summing the balls and runs rather than averaging the season rates keeps each
    era weighted by the cricket actually played in it.
    """
    rows = rates.copy()
    rows["period"] = pd.Categorical(rows["season"].map(_period),
                                    categories=list(PERIODS), ordered=True)
    rows["phase"] = pd.Categorical(rows["phase"], categories=list(PHASES),
                                   ordered=True)
    g = rows.groupby(["period", "phase"], observed=True).agg(
        runs=("runs", "sum"), legal_balls=("legal_balls", "sum"),
        wickets=("wickets", "sum")).reset_index()
    g["runs_per_over"] = (g["runs"] / g["legal_balls"] * 6).round(2)
    g["wickets_per_10_overs"] = (g["wickets"] / g["legal_balls"] * 60).round(2)
    return g


def powerplay_score_vs_win(matches: pd.DataFrame, rows: pd.DataFrame) -> pd.DataFrame:
    """Win share of the team batting first, grouped by its powerplay score."""
    first = rows.loc[rows["innings"].eq(1) & rows["phase"].eq("powerplay")]
    score = first.groupby("match_id").agg(
        pp_runs=("total_runs", "sum"), team=("batting_team", "first")).reset_index()
    score = score.merge(matches[["match_id", "winner"]], on="match_id")
    score["bat_first_won"] = score["team"].eq(score["winner"])
    score["pp_band"] = pd.cut(score["pp_runs"], PP_BUCKETS, labels=PP_LABELS)
    t = score.groupby("pp_band", observed=True).agg(
        matches=("match_id", "size"), bat_first_wins=("bat_first_won", "sum")
    ).reset_index()
    t["bat_first_win_pct"] = (t["bat_first_wins"] / t["matches"] * 100).round(2)
    return t


def main() -> None:
    matches = pd.read_csv(ROOT / "data/processed/matches.csv")
    deliveries = pd.read_csv(ROOT / "data/processed/deliveries.csv")
    rows = phase_deliveries(matches, deliveries)
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    rates = phase_rates_by_season(rows)
    periods = phase_rates_by_period(rates)
    bands = powerplay_score_vs_win(matches, rows)
    rates.to_csv(output / "phase_rates_by_season.csv", index=False)
    periods.to_csv(output / "phase_rates_by_period.csv", index=False)
    bands.to_csv(output / "powerplay_score_vs_win.csv", index=False)
    print(rates.pivot(index="season", columns="phase", values="runs_per_over"))
    print(periods.pivot(index="period", columns="phase", values="runs_per_over"))
    print(bands.to_string(index=False))


if __name__ == "__main__":
    main()
