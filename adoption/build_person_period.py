"""Person-period dataset for the discrete-time hazard model.

One row per station-fuel unit per day AT RISK: from the cap date (day 0)
until the day of first compliance (event) or the unit's last observed day
(censored). event = 1 on the adoption day. Covariates from
survival_input.csv (as in the Cox/LPM models), rescaled to the paper's
readable units: pre-gap per 10 c/l, chain per 10 stations, population per
1,000 residents.

Built for every station-level window of config.MICRO_WINDOWS; the files of
a window carry its suffix (adoption_person_period_extended for the
window to the end of the data).

Output: output/tables/adoption_person_period[suffix].{parquet,csv}
Run from adoption/: uv run python build_person_period.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402


def build(to: dt.date, suffix: str = "") -> int:
    def out(name: str, ext: str):
        return config.OUT_DIR / "tables" / f"{name}{suffix}.{ext}"

    panel = pl.read_parquet(
        out("adoption_panel", "parquet"),
        columns=["date", "fuel", "id_impianto", "at_cap", "post", "adopt_date",
                 "days_since_cap"],
    ).filter(pl.col("post"))
    sv = pl.read_csv(
        out("survival_input", "csv"),
        columns=["id_impianto", "fuel", "nn_dist_km", "cap_dist_km_d0",
                 "pop_cell", "pre_gap_vs_cap", "n_stations_gestore",
                 "bandiera", "gestore", "regione"],
    ).with_columns(
        pre_gap_10c=pl.col("pre_gap_vs_cap") * 10,
        chain_10=pl.col("n_stations_gestore") / 10,
        pop_1000=pl.col("pop_cell") / 1000,
    )
    # drop stations with no region (failed province attribution): a handful
    # of units whose empty-string level would otherwise form a spurious
    # fixed effect in the hazard model (D12)
    n_sv0 = sv.height
    sv = sv.filter(
        pl.col("regione").is_not_null() & (pl.col("regione").str.strip_chars() != "")
    )
    print(f"no-region drop: {n_sv0 - sv.height:,} of {n_sv0:,} units removed")

    # first below-ceiling day and last observed day per unit
    firsts = (
        panel.filter(pl.col("at_cap"))
        .group_by("id_impianto", "fuel")
        .agg(adopt_day=pl.col("days_since_cap").min())
    )
    lasts = panel.group_by("id_impianto", "fuel").agg(
        last_day=pl.col("days_since_cap").max()
    )
    spans = lasts.join(firsts, on=["id_impianto", "fuel"], how="left").with_columns(
        adopted=pl.col("adopt_day").is_not_null(),
        # at risk through the adoption day (event) or last observed day
        end_day=pl.when(pl.col("adopt_day").is_not_null())
        .then(pl.col("adopt_day"))
        .otherwise(pl.col("last_day")),
    )
    # keep only units that survive the region filter (covariate frame)
    spans = spans.join(
        sv.select("id_impianto", "fuel").unique(), on=["id_impianto", "fuel"],
        how="semi",
    )

    # day grid per unit, event flag on the terminal day for adopters
    grid = (
        spans.join(
            # day 0 is the cap date; the last day is the window end
            pl.int_range(0, (to - config.CAP_DATE).days + 1, eager=True)
            .alias("day").to_frame(),
            how="cross",
        )
        .filter(pl.col("day") <= pl.col("end_day"))
        .with_columns(event=(pl.col("adopted") & (pl.col("day") == pl.col("end_day"))))
        .select("id_impianto", "fuel", "day", "event")
        .sort("id_impianto", "fuel", "day")
    )

    pp = grid.join(sv, on=["id_impianto", "fuel"], how="inner")
    pp.write_parquet(out("adoption_person_period", "parquet"))
    # CSV twin for the R layer (no R parquet reader in ~/Rlibs)
    pp.write_csv(out("adoption_person_period", "csv"))
    print(
        f"wrote {out('adoption_person_period', 'parquet')}: {pp.height:,} rows, "
        f"{pp['id_impianto'].n_unique():,} station-days per unit avg "
        f"{pp.height / pp['id_impianto'].n_unique():.1f}, events {pp['event'].sum():,}"
    )
    # sanity: events must equal adopted units
    adopted_units = spans["adopted"].sum()
    assert pp["event"].sum() == adopted_units, (
        f"events {pp['event'].sum()} != adopted units {adopted_units}"
    )
    print(f"sanity ok: {adopted_units:,} events = adopted units")
    return 0


if __name__ == "__main__":
    for end, tag in config.MICRO_WINDOWS:
        build(end, tag)
