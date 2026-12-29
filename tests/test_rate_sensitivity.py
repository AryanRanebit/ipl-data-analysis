"""Checks for the rate cut-off sensitivity table.

The point of that table is that the rankings move when the minimum workload
moves, so these tests assert the movement is real and that the 1,000-ball rows
still agree with the tables src/analyze_rates.py publishes.
"""

import csv
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analyze_rate_sensitivity import CUTOFFS, METRICS, TOP_N, sensitivity
from analyze_rates import batting_rates, bowling_rates

DELIVERIES = ROOT / "data/processed/deliveries.csv"
RESULTS = ROOT / "results"
SENSITIVITY = RESULTS / "rate_cutoff_sensitivity.csv"

pytestmark = pytest.mark.skipif(
    not (DELIVERIES.exists() and SENSITIVITY.exists()),
    reason="run src/analyze_rate_sensitivity.py first",
)


@pytest.fixture(scope="module")
def published():
    with SENSITIVITY.open() as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def deliveries():
    return pd.read_csv(DELIVERIES)


def test_every_metric_and_cutoff_is_covered(published):
    seen = {(r["metric"], int(r["cutoff_balls"])) for r in published}
    expected = {(m, c) for m in METRICS for c in CUTOFFS}
    assert seen == expected
    assert len(published) == len(expected) * TOP_N


def test_workload_always_meets_the_cutoff(published):
    for r in published:
        assert int(r["workload_balls"]) >= int(r["cutoff_balls"]), r


def test_qualifying_counts_shrink_as_the_bar_rises(published):
    for metric in METRICS:
        counts = [int(next(r for r in published
                           if r["metric"] == metric and int(r["cutoff_balls"]) == c)
                      ["qualifying_players"])
                  for c in sorted(CUTOFFS)]
        assert counts == sorted(counts, reverse=True), metric
        assert len(set(counts)) == len(counts), f"{metric} should not tie across cut-offs"


def test_thousand_ball_rows_agree_with_the_published_rate_tables(published):
    batting = pd.read_csv(RESULTS / "batter_strike_rates.csv")
    bowling = pd.read_csv(RESULTS / "bowler_economy.csv")
    # The published tables are sorted by strike rate and economy; the
    # sensitivity table ranks each metric on its own column, so sort here too.
    pairs = {"strike_rate": (batting, "batter", "strike_rate", False),
             "sr_vs_era": (batting, "batter", "sr_vs_era", False),
             "economy": (bowling, "bowler", "economy", True),
             "econ_vs_era": (bowling, "bowler", "econ_vs_era", True)}
    for metric, (table, name, column, ascending) in pairs.items():
        rows = [r for r in published
                if r["metric"] == metric and int(r["cutoff_balls"]) == 1000]
        assert len(rows) == TOP_N
        ranked = table.sort_values(column, ascending=ascending)[name].head(TOP_N).tolist()
        assert [r["player"] for r in rows] == ranked, metric
        for r in rows:
            expected = table.loc[table[name] == r["player"], column].iloc[0]
            assert float(r["value"]) == pytest.approx(expected, abs=0.01)


def test_rankings_move_with_the_cutoff_except_adjusted_economy(published):
    """The finding the doc states, pinned so it cannot silently stop being true."""
    def leaders(metric):
        return {int(r["cutoff_balls"]): r["player"] for r in published
                if r["metric"] == metric and r["rank"] == "1"}

    strike_rate = leaders("strike_rate")
    assert len(set(strike_rate.values())) == len(CUTOFFS), (
        "the raw strike-rate leader is expected to change at every cut-off")

    econ_vs_era = leaders("econ_vs_era")
    assert len(set(econ_vs_era.values())) == 1, (
        "the era-adjusted economy leader is expected to be stable")


def test_sensitivity_recomputes_from_the_data(deliveries):
    fresh = sensitivity(deliveries)
    with SENSITIVITY.open() as f:
        saved = list(csv.DictReader(f))
    assert len(fresh) == len(saved)
    for a, b in zip(fresh, saved):
        assert a["metric"] == b["metric"]
        assert a["cutoff_balls"] == int(b["cutoff_balls"])
        assert a["player"] == b["player"]
        assert a["value"] == pytest.approx(float(b["value"]), abs=0.01)


def test_lower_cutoff_includes_players_the_main_table_excludes(deliveries):
    low = batting_rates(deliveries, min_balls=500)
    main = batting_rates(deliveries, min_balls=1000)
    extra = set(low["batter"]) - set(main["batter"])
    assert extra, "a 500-ball cut-off should add players"
    assert all(low.set_index("batter").loc[p, "balls_faced"] < 1000 for p in extra)
