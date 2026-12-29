"""How much does the minimum-workload cut-off change the rate rankings?

src/analyze_rates.py ranks players with 1,000+ balls and states the cut-off as
a limitation: it is a choice, not a natural boundary. This stage measures what
that choice does, by rerunning the same rates at 500, 1,000 and 2,000 balls and
recording who leads.

Reads data/processed/deliveries.csv (no download) and writes
results/rate_cutoff_sensitivity.csv with the top five for four metrics at each
cut-off, plus how many players qualify.

Run: python src/analyze_rate_sensitivity.py
"""

import csv
from pathlib import Path

import pandas as pd

from analyze import validate_data
from analyze_rates import batting_rates, bowling_rates, validate_rates

ROOT = Path(__file__).resolve().parents[1]
CUTOFFS = (500, 1000, 2000)
TOP_N = 5

# metric -> (table, column to rank on, ascending, workload column)
METRICS = {
    "strike_rate": ("bat", "strike_rate", False, "balls_faced"),
    "sr_vs_era": ("bat", "sr_vs_era", False, "balls_faced"),
    "economy": ("bowl", "economy", True, "legal_balls"),
    "econ_vs_era": ("bowl", "econ_vs_era", True, "legal_balls"),
}
PLAYER_COLUMN = {"bat": "batter", "bowl": "bowler"}


def sensitivity(deliveries: pd.DataFrame, cutoffs=CUTOFFS) -> list[dict]:
    rows = []
    for cutoff in cutoffs:
        batting = batting_rates(deliveries, min_balls=cutoff)
        bowling = bowling_rates(deliveries, min_balls=cutoff)
        tables = {"bat": batting, "bowl": bowling}
        for metric, (kind, column, ascending, workload) in METRICS.items():
            table = tables[kind]
            ranked = table.sort_values(column, ascending=ascending).head(TOP_N)
            for rank, (_, row) in enumerate(ranked.iterrows(), start=1):
                rows.append({
                    "metric": metric,
                    "cutoff_balls": cutoff,
                    "qualifying_players": len(table),
                    "rank": rank,
                    "player": row[PLAYER_COLUMN[kind]],
                    "value": row[column],
                    "workload_balls": int(row[workload]),
                })
    return rows


def main() -> None:
    matches = pd.read_csv(ROOT / "data/processed/matches.csv")
    deliveries = pd.read_csv(ROOT / "data/processed/deliveries.csv")
    validate_data(matches, deliveries)
    validate_rates(deliveries)

    rows = sensitivity(deliveries)
    output = ROOT / "results" / "rate_cutoff_sensitivity.csv"
    with output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote results/rate_cutoff_sensitivity.csv ({len(rows)} rows)")

    for metric in METRICS:
        print(f"\n{metric}")
        for cutoff in CUTOFFS:
            leaders = [r for r in rows
                       if r["metric"] == metric and r["cutoff_balls"] == cutoff]
            names = ", ".join(f"{r['player']} ({r['value']:.2f})" for r in leaders[:3])
            print(f"  {cutoff:>5} balls, {leaders[0]['qualifying_players']:>3} players: {names}")


if __name__ == "__main__":
    main()
