"""Worked phase examples and an independent csv audit."""

from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analyze_phases import (phase_deliveries, phase_rates_by_period,
                            phase_rates_by_season, powerplay_score_vs_win)


def make():
    matches = pd.DataFrame({
        "match_id": [1, 2, 3], "date": ["2025-04-01"] * 3, "season": [2025] * 3,
        "result": ["normal", "normal", "normal"], "win_by_runs": [5, None, 1],
        "win_by_wickets": [None, 3, None], "method": [None, None, "D/L"],
        "winner": ["A", "B", "A"],
    })
    rows = [  # match_id, innings, team, over, runs, wide, noball, wicket
        (1, 1, "A", 1, 4, 0, 0, 0), (1, 1, "A", 6, 2, 0, 0, 1),
        (1, 1, "A", 6, 1, 1, 0, 0), (1, 1, "A", 7, 6, 0, 0, 0),
        (1, 1, "A", 16, 10, 0, 0, 0), (1, 3, "A", 1, 99, 0, 0, 0),
        (2, 1, "B", 1, 50, 0, 0, 0), (3, 1, "A", 1, 77, 0, 0, 0),
    ]
    cols = ["match_id", "innings", "batting_team", "over", "total_runs",
            "is_wide", "is_noball", "is_wicket"]
    d = pd.DataFrame(rows, columns=cols)
    d["season"] = 2025
    d["batter"] = "x"
    d["runs_batter"] = 0
    return matches, d


def test_phase_rates_hand_worked():
    matches, d = make()
    rates = phase_rates_by_season(phase_deliveries(matches, d))
    pp = rates[rates["phase"] == "powerplay"].iloc[0]
    # Powerplay of matches 1 and 2: runs 4+2+1+50 = 57; legal balls 3
    # (the wide is not legal); 1 wicket. Super Over and the D/L match drop.
    assert (pp["runs"], pp["legal_balls"], pp["wickets"]) == (57, 3, 1)
    assert pp["runs_per_over"] == 114.0
    assert pp["wickets_per_10_overs"] == 20.0
    death = rates[rates["phase"] == "death"].iloc[0]
    assert (death["runs"], death["legal_balls"]) == (10, 1)


def test_powerplay_bands():
    matches, d = make()
    t = powerplay_score_vs_win(matches, phase_deliveries(matches, d))
    # Match 1: A scored 7 in the powerplay and won. Match 2: B scored 50 and won.
    got = t.set_index("pp_band")["bat_first_wins"].to_dict()
    assert got == {"under 45": 1, "45-54": 1}


def test_period_rates_weight_by_balls_not_averaged_season_rates():
    rates = pd.DataFrame({
        "season": [2010, 2012], "phase": ["powerplay", "powerplay"],
        "runs": [60, 900], "legal_balls": [50, 150], "wickets": [1, 9],
        "runs_per_over": [7.2, 36.0], "wickets_per_10_overs": [1.2, 3.6],
    })
    row = phase_rates_by_period(rates).iloc[0]
    assert (row["period"], row["runs"], row["legal_balls"]) == ("2008-2016", 960, 200)
    # 960 runs off 200 legal balls. Averaging the two season rates would give 21.6.
    assert row["runs_per_over"] == 28.8
    assert row["wickets_per_10_overs"] == 3.0


def test_period_rates_reject_a_season_outside_the_documented_periods():
    rates = pd.DataFrame({
        "season": [2027], "phase": ["powerplay"], "runs": [1],
        "legal_balls": [1], "wickets": [0], "runs_per_over": [6.0],
        "wickets_per_10_overs": [0.0],
    })
    with pytest.raises(ValueError):
        phase_rates_by_period(rates)


def test_period_rates_match_the_committed_tables():
    season = pd.read_csv(ROOT / "results/phase_rates_by_season.csv")
    period = pd.read_csv(ROOT / "results/phase_rates_by_period.csv")
    pd.testing.assert_frame_equal(
        phase_rates_by_period(season).astype({"period": str, "phase": str}), period)
    # Every run, legal ball and wicket in the season table survives the grouping.
    assert period["runs"].sum() == season["runs"].sum()
    assert period["legal_balls"].sum() == season["legal_balls"].sum()
    assert period["wickets"].sum() == season["wickets"].sum()
    # The era table in docs/phase-analysis.md, Finding 1.
    rates = period.set_index(["period", "phase"])["runs_per_over"]
    assert [rates[("2008-2016", "powerplay")], rates[("2023-2026", "powerplay")]] == [7.41, 9.51]
    assert [rates[("2008-2016", "death")], rates[("2023-2026", "death")]] == [9.7, 10.84]


def test_snapshot_audit():
    matches = pd.read_csv(ROOT / "data/processed/matches.csv")
    deliveries = pd.read_csv(ROOT / "data/processed/deliveries.csv")
    rows = phase_deliveries(matches, deliveries)
    assert rows["match_id"].nunique() == 1195  # 1,218 decided minus 23 D/L
    assert set(rows["over"].unique()) == set(range(1, 21))
    rates = phase_rates_by_season(rows)
    assert rates["legal_balls"].sum() == int(rows["legal"].sum())
    bands = powerplay_score_vs_win(matches, rows)
    assert bands["matches"].sum() == 1195
