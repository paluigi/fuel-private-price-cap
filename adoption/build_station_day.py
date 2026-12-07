"""Build the station-day price panel from dtComu (communication) semantics.

Problem: the repo's daily extract (`date`-keyed prices) snapshots the
market before each day's 00:00-08:00 communication wave, so a station's
"price on day D" may reflect a communication made days earlier. Any
adoption analysis keyed to the cap date would then misdate adoptions by
1-3 days.

Fix: treat each price communication (dtComu) as the atomic event. For
every station x fuel x service type, sort communications by dtComu; the
price in force on day D is the last communication with comu_date <= D.
This reconstructs the *effective* price path at daily granularity
regardless of when the extractor happened to snapshot it.

A station reports one self-service and one served price per fuel, each
with its own communications: the unit is the station x fuel x service
type. Only stations the weekly registry lists enter the panel.

Inputs: data/prices_full_2026.parquet (one row per extract date x station
x fuel x service type, with dt_comu; a communication repeated on
consecutive extract dates is collapsed).
Output: config.STATION_DAY, from config.SERIES_FROM to config.DATA_TO.

With FUEL_COMPAT=1 the panel holds the self-service prices only, in the
layout of the second version of the paper.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

KEY = ["id_impianto", "fuel", "is_self"]


def listed_stations() -> pl.DataFrame:
    """Stations the weekly registry lists in at least one snapshot."""
    return pl.read_parquet(config.STATIONS_PARQUET, columns=["id_impianto"]).unique()


def keep_listed(prices: pl.DataFrame, listed: pl.DataFrame) -> pl.DataFrame:
    """The extracts of the stations `listed` holds (id_impianto)."""
    return prices.join(listed, on="id_impianto", how="semi")


def load_prices(compat: bool = config.COMPAT) -> pl.DataFrame:
    """Extracts from SERIES_FROM on, for the stations the weekly registry
    lists. The compat slice keeps the self-service prices up to the second
    version's horizon and every station."""
    prices = pl.read_parquet(config.PRICES_PARQUET).filter(
        pl.col("date") >= config.SERIES_FROM
    )
    if compat:
        prices = prices.filter(pl.col("is_self") & (pl.col("date") <= config.COMPAT_RAW_TO)).drop(
            "is_self"
        )
    else:
        prices = keep_listed(prices, listed_stations())
    return prices


def unlisted_stations() -> int:
    """Stations with an extract that the weekly registry does not list."""
    all_stations = pl.read_parquet(config.PRICES_PARQUET, columns=["id_impianto"]).unique()
    return all_stations.join(listed_stations(), on="id_impianto", how="anti").height


def communications(prices: pl.DataFrame, key: list[str]) -> pl.DataFrame:
    """Unique price communications per unit.

    The same communication appears on consecutive extract dates until the
    operator sends a new one; deduplicate on (unit, dtComu) keeping the
    first extract date it was seen in.
    """
    comms = (
        prices.with_columns(
            comu_at=pl.col("dt_comu").str.strptime(
                pl.Datetime, "%d/%m/%Y %H:%M:%S", strict=False
            )
        )
        .filter(pl.col("comu_at").is_not_null())
        .group_by(*key, "comu_at")
        .agg(
            prezzo=pl.col("prezzo").max(),  # identical across repeats
            first_seen=pl.col("date").min(),
        )
        .sort(*key, "comu_at")
    )
    return comms


def effective_panel(prices: pl.DataFrame, series_from: dt.date, data_to: dt.date,
                    key: list[str]) -> pl.DataFrame:
    """Unit x day effective price, from series_from to data_to.

    Strategy: explode the communication history to a daily calendar via
    join_asof per unit. A unit is 'alive' from its first in-window
    communication to the last extract date on which it appears (so
    stations that close / stop reporting are not silently carried forward
    at stale prices forever). The calendar spans ALL calendar days in that
    interval, not just extract dates: because prices are assigned by
    communication date, a missing download (e.g. 16-17 October 2026, never
    published by MIMIT) is fully recoverable from later extracts — only a
    price change communicated AND superseded entirely inside the gap would
    be lost (D7).
    """
    comms = communications(prices, key)

    # unit liveness bounds on extract dates
    pair_bounds = (
        prices.select("date", *key)
        .unique()
        .group_by(*key)
        .agg(first_extract=pl.col("date").min(), last_extract=pl.col("date").max())
    )
    first_comm = comms.group_by(*key).agg(first_comu=pl.col("comu_at").min())
    pair_bounds = pair_bounds.join(first_comm, on=key, how="inner")

    # full calendar-day range, cross-joined with the alive bounds
    calendar = pl.date_range(
        series_from, min(max(prices["date"].max(), series_from), data_to), "1d", eager=True
    ).alias("date").to_frame()

    cal = (
        pair_bounds.join(calendar, how="cross")
        # alive: between first and last extract appearance, and no price in
        # force before the unit's first in-window communication
        .filter(
            (pl.col("date") >= pl.col("first_extract"))
            & (pl.col("date") <= pl.col("last_extract"))
            & (pl.col("date") >= pl.col("first_comu").dt.date())
        )
        .select("date", *[c for c in ("fuel", "id_impianto", "is_self") if c in key])
        .sort("date")
    )
    comms_day = comms.with_columns(comu_day=pl.col("comu_at").dt.date())
    panel = cal.join_asof(
        comms_day,
        left_on="date",
        right_on="comu_day",
        by=key,
        strategy="backward",
    )
    # a fixed row order, so that repeated builds give the same file
    return panel.sort("date", "fuel", "id_impianto", *[c for c in ("is_self",) if c in key])


def finish(panel: pl.DataFrame) -> pl.DataFrame:
    """Adds the ceiling of the day and, from the cap date, compliance with it."""
    panel = config.with_cap_threshold(panel)
    return panel.with_columns(
        compliance_at_cap=pl.when(pl.col("date") >= config.CAP_DATE)
        # STRICT rule (author decision D3): compliant = prezzo < threshold;
        # with 3-decimal prices this excludes exact 2.000/2.200/2.261/2.212.
        .then(pl.col("prezzo") < pl.col("cap_threshold"))
        .otherwise(None)
    )


def build_station_day(compat: bool = config.COMPAT) -> pl.DataFrame:
    key = KEY[:-1] if compat else KEY
    return finish(effective_panel(load_prices(compat), config.SERIES_FROM, config.DATA_TO, key))


if __name__ == "__main__":
    panel = build_station_day()
    panel.write_parquet(config.STATION_DAY)
    print(f"wrote {config.STATION_DAY}: {panel.height:,} rows, "
          f"days {panel['date'].min()} .. {panel['date'].max()}")
    if not config.COMPAT:
        print(f"stations the weekly registry does not list (left out): "
              f"{unlisted_stations():,}")
        print(panel.group_by("is_self", "fuel").agg(
            n=pl.len(), stations=pl.col("id_impianto").n_unique(),
            first=pl.col("date").min(), last=pl.col("date").max(),
        ).sort("is_self", "fuel"))
