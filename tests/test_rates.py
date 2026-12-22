"""Worked examples for the rate tables, plus an independent csv audit.

The worked examples pin the ball and run accounting (what a wide, a no-ball,
byes, leg-byes and penalty runs do to each rate). The audit recomputes a
handful of published numbers from the committed CSV with the standard library,
so the tables cannot drift from the data.
"""

import csv
from collections import defaultdict
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analyze_rates import (batting_rates, bowling_rates, league_rates,
                           validate_rates)

DELIVERIES = ROOT / "data/processed/deliveries.csv"
RESULTS = ROOT / "results"


@pytest.fixture
def example():
    """One over's worth of odd deliveries, all in season 2026.

    Row 1: 4 off the bat.  Row 2: wide (1).  Row 3: no-ball (1 run off bat,
    1 extra).  Row 4: 2 byes.  Row 5: 5 penalty runs.  Row 6: 6 off the bat.
    """
    return pd.DataFrame({
        "match_id": [1] * 6,
        "season": [2026] * 6,
        "innings": [1] * 6,
        "batter": ["A"] * 6,
        "bowler": ["B"] * 6,
        "runs_batter": [4, 0, 1, 0, 0, 6],
        "extras_runs": [0, 1, 1, 2, 5, 0],
        "total_runs": [4, 1, 2, 2, 5, 6],
        "extras_type": [None, "wides", "noballs", "byes", "penalty", None],
        "is_wide": [0, 1, 0, 0, 0, 0],
        "is_noball": [0, 0, 1, 0, 0, 0],
        "bowler_wicket": [0, 0, 0, 0, 0, 0],
    })


def test_batter_does_not_face_a_wide_but_faces_a_no_ball(example):
    table = batting_rates(example, min_balls=1)
    row = table.iloc[0]
    assert row["runs"] == 11          # 4 + 0 + 1 + 0 + 0 + 6
    assert row["balls_faced"] == 5    # six deliveries, the wide excluded
    assert row["strike_rate"] == pytest.approx(220.0)


def test_bowler_is_charged_wides_and_no_balls_but_not_byes_or_penalty(example):
    table = bowling_rates(example, min_balls=1)
    row = table.iloc[0]
    # Conceded: 4 + 1 (wide) + 2 (no-ball) + 6 = 13; byes and penalty excluded.
    assert row["conceded"] == 13
    # Legal balls: four of six; the wide and the no-ball do not count.
    assert row["legal_balls"] == 4
    assert row["economy"] == pytest.approx(6 * 13 / 4)


def test_minimum_workload_filters_small_samples(example):
    assert len(batting_rates(example, min_balls=6)) == 0
    assert len(batting_rates(example, min_balls=5)) == 1


def test_era_adjustment_uses_the_seasons_played(example):
    league = league_rates(example)
    assert league.loc[2026, "league_sr"] == pytest.approx(100 * 11 / 5)
    row = batting_rates(example, min_balls=1).iloc[0]
    assert row["expected_sr"] == pytest.approx(round(100 * 11 / 5, 2))
    assert row["sr_vs_era"] == pytest.approx(row["strike_rate"] - row["expected_sr"])


def test_expected_rate_is_workload_weighted_across_seasons():
    rows = []
    # Season 1 league SR 100 (1 run per ball); season 2 league SR 200.
    for season, runs_per_ball in [(1, 1), (2, 2)]:
        for _ in range(10):
            rows.append({
                "match_id": 1, "season": season, "innings": 1,
                "batter": "P", "bowler": "Q",
                "runs_batter": runs_per_ball, "extras_runs": 0,
                "total_runs": runs_per_ball, "extras_type": None,
                "is_wide": 0, "is_noball": 0, "bowler_wicket": 0,
            })
    # P bats only one season (season 2), so their expectation is that season's.
    frame = pd.DataFrame(rows)
    one_season = frame.loc[frame["season"].eq(2)]
    assert batting_rates(one_season, min_balls=1).iloc[0]["expected_sr"] == pytest.approx(200.0)
    both = batting_rates(frame, min_balls=1).iloc[0]
    assert both["expected_sr"] == pytest.approx(150.0)


def test_validate_rejects_unknown_extras(example):
    broken = example.copy()
    broken.loc[0, "extras_type"] = "sunstroke"
    with pytest.raises(ValueError, match="Unknown extras"):
        validate_rates(broken)


def test_validate_rejects_inconsistent_totals(example):
    broken = example.copy()
    broken.loc[0, "total_runs"] = 99
    with pytest.raises(ValueError, match="total_runs"):
        validate_rates(broken)


# --- independent audit of the committed tables ---------------------------
needs_data = pytest.mark.skipif(
    not DELIVERIES.exists(), reason="committed deliveries snapshot missing"
)


@needs_data
def test_published_strike_rate_matches_a_counter_recount():
    published = pd.read_csv(RESULTS / "batter_strike_rates.csv").set_index("batter")
    target = published.index[0]
    runs = balls = 0
    with open(DELIVERIES, newline="") as f:
        for row in csv.DictReader(f):
            if row["batter"] != target or int(row["innings"]) > 2:
                continue
            runs += int(row["runs_batter"])
            if row["is_wide"] == "0":
                balls += 1
    assert published.loc[target, "runs"] == runs
    assert published.loc[target, "balls_faced"] == balls
    assert published.loc[target, "strike_rate"] == pytest.approx(
        round(100 * runs / balls, 2)
    )


@needs_data
def test_published_economy_matches_a_counter_recount():
    published = pd.read_csv(RESULTS / "bowler_economy.csv").set_index("bowler")
    target = published.index[0]
    conceded = legal = 0
    with open(DELIVERIES, newline="") as f:
        for row in csv.DictReader(f):
            if row["bowler"] != target or int(row["innings"]) > 2:
                continue
            conceded += int(row["total_runs"])
            if row["extras_type"] in ("byes", "legbyes", "penalty"):
                conceded -= int(row["extras_runs"])
            if row["is_wide"] == "0" and row["is_noball"] == "0":
                legal += 1
    assert published.loc[target, "conceded"] == conceded
    assert published.loc[target, "legal_balls"] == legal
    assert published.loc[target, "economy"] == pytest.approx(
        round(6 * conceded / legal, 2)
    )


@needs_data
def test_tables_respect_the_minimum_workload():
    bat = pd.read_csv(RESULTS / "batter_strike_rates.csv")
    bowl = pd.read_csv(RESULTS / "bowler_economy.csv")
    assert bat["balls_faced"].min() >= 1000
    assert bowl["legal_balls"].min() >= 1000
    assert bat["strike_rate"].is_monotonic_decreasing
    assert bowl["economy"].is_monotonic_increasing


@needs_data
def test_league_rates_are_per_100_balls_and_per_over():
    deliveries = pd.read_csv(DELIVERIES)
    league = league_rates(deliveries)
    assert set(league.columns) == {"league_sr", "league_econ"}
    assert league["league_sr"].between(100, 200).all()
    assert league["league_econ"].between(6, 12).all()
