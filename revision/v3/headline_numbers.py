"""Print the headline v2 numbers from a result folder (baseline or live).

Usage (repo root):
    uv run python -I revision/v3/headline_numbers.py revision/v3/baseline_v2
    uv run python -I revision/v3/headline_numbers.py adoption/output/tables

The folder must hold counterfactual_daily.csv, inflation_summary.csv,
backtest_origins.csv, survival_input.csv (baseline has all of them at its
root; the live tables folder has the first three, survival_input.csv sits
there too).
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

REF_DAYS = ("2026-10-01", "2026-10-11", "2026-10-21")


def main(folder: str) -> int:
    d = Path(folder)
    cf = pl.read_csv(d / "counterfactual_daily.csv", try_parse_dates=True)
    cf = cf.filter(pl.col("date") >= pl.date(2026, 9, 28))
    print("== counterfactual gaps (gross c/l, actual minus no-cap) ==")
    print(
        cf.group_by("fuel").agg(
            mean_gap=pl.col("gap_cpl").mean().round(2),
            gap_31oct=pl.col("gap_cpl").filter(pl.col("date") == pl.date(2026, 10, 31)).first().round(1),
            n_days=pl.len(),
        ).sort("fuel")
    )
    print("reference days:")
    print(cf.filter(pl.col("date").cast(pl.Utf8).is_in(list(REF_DAYS)))
             .select("date", "fuel", pl.col("gap_cpl").round(1)).sort("fuel", "date"))

    infl = pl.read_csv(d / "inflation_summary.csv")
    print("\n== inflation ==")
    print(infl.select("fuel", *[pl.col(c).round(3) for c in
                                ("mom_actual_pct", "mom_cf_pct", "cpi_effect_pp")]))

    bt = pl.read_csv(d / "backtest_origins.csv")
    print("\n== backtest origins: columns", bt.columns)
    rmse, rw = [c for c in bt.columns if "rmse" in c.lower()][:2]
    # the 28-day windows from the 31 Aug and 13 Sep origins run past the
    # fit end and are not scored (null)
    scored = bt.filter(pl.col(rmse).is_not_null() & pl.col(rw).is_not_null())
    wins = scored.filter(pl.col(rmse) < pl.col(rw)).height
    print(f"oil model beats random walk in {wins} of {scored.height} scored cells")
    print(scored.select(scored.columns[0], *scored.columns[1:3], rmse, rw)
          .sort(scored.columns[0], scored.columns[2]))

    surv_path = d / "survival_input.csv"
    if surv_path.exists():
        s = pl.read_csv(surv_path)
        print("\n== adoption panel ==")
        print(f"units {s.height}, adopted {int(s['adopted'].sum())}")
        print(s.group_by("fuel").agg(n=pl.len(), share=pl.col("adopted").mean().round(4)).sort("fuel"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
