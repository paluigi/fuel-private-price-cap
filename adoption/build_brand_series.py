"""Self-service prices by brand group, by day and by week.

The effective station-day panel (`tables/station_day_prices.parquet`)
holds every listed station, roadside and motorway, from 1 January to 30
November. This script aggregates its self-service prices by brand group,
fuel and day, and by week starting on a Monday, for the exhibits on who
kept the announced level and on the pass-through of the excise steps
before and after the cap.

- `n` (by day) or `station_days` (by week): the stations with a price in
  force, or the station-days of the week (`days_of_data` is the number of
  its days in the data);
- `mean`: the mean price, euro per litre;
- `modal`, `share_modal`: the price in force at most stations and its
  share;
- `share_at_ceiling`: the share of the stations priced within one cent
  below the cutoff, from the cap date on (null before);
- `share_complying`: the share priced below the cutoff, from the cap
  date on (null before).

Brand groups: Eni (Agip Eni), Q8, Api-Ip, Esso, Tamoil, the white pumps
(`Pompe Bianche`), and every other bandiera as `Other brands`. The brand
and the type of a station (`stratum`: road or motorway) are the ones of
its static attributes, the ones the station-level models use; a station
without them takes them from its latest weekly registry snapshot. The
cutoff is the one of `config` (petrol 2.000; diesel from the excise).

Outputs (results folder): tables/brand_day_prices.csv
                        tables/brand_week_prices.csv

Usage (repository root): uv run python adoption/build_brand_series.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

BRAND_GROUPS = {
    "Agip Eni": "Eni",
    "Q8": "Q8",
    "Api-Ip": "Api-Ip",
    "Esso": "Esso",
    "Tamoil": "Tamoil",
    "Pompe Bianche": "White pumps",
}
OTHER = "Other brands"
ORDER = ("Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands")
STRATA = {"Stradale": "road", "Autostradale": "motorway"}
ONE_CENT = 0.010  # a price from one cent to just below the cutoff is at the ceiling
GROUPS = ["brand", "stratum"]
DAY_KEYS = ["date", "fuel", *GROUPS]
WEEK_KEYS = ["week", "fuel", *GROUPS]


def station_groups() -> pl.LazyFrame:
    """(id_impianto, brand, stratum): the brand group and the type of the
    station's static attributes; a station without them takes them from its
    latest weekly registry snapshot."""
    attributes = ["bandiera", "tipo_impianto"]
    static = pl.scan_parquet(config.STATION_STATIC).select("id_impianto", *attributes)
    registry = (
        pl.scan_parquet(config.STATIONS_PARQUET)
        .sort("date")
        .group_by("id_impianto")
        .agg(pl.col(attributes).last().name.suffix("_registry"))
    )
    joined = static.join(
        registry, on="id_impianto", how="full", suffix="_registry", coalesce=True
    )
    return joined.select(
        "id_impianto",
        brand=pl.coalesce("bandiera", "bandiera_registry").replace_strict(
            BRAND_GROUPS, default=OTHER
        ),
        stratum=pl.coalesce("tipo_impianto", "tipo_impianto_registry").replace_strict(
            STRATA
        ),
    )


def station_prices() -> pl.LazyFrame:
    """The self-service prices in force, with the brand group and a flag
    for a price at the ceiling (within one cent below the cutoff)."""
    return (
        pl.scan_parquet(config.STATION_DAY)
        .filter(pl.col("is_self"))
        .join(station_groups(), on="id_impianto", how="left")
        .with_columns(
            at_ceiling=pl.when(pl.col("compliance_at_cap").is_null())
            .then(None)
            .otherwise(
                pl.col("prezzo").is_between(
                    pl.col("cap_threshold") - ONE_CENT - 0.001,
                    pl.col("cap_threshold") - 0.001,
                )
            )
        )
    )


def with_modal(frame: pl.LazyFrame, keys: list[str]) -> pl.LazyFrame:
    """The price with the most observations of each group, and their
    number; a tie goes to the lower price."""
    ranked = (
        frame.group_by([*keys, "prezzo"])
        .agg(pl.len().alias("at_price"))
        .sort(
            *keys, "at_price", "prezzo", descending=[False] * len(keys) + [True, False]
        )
    )
    return ranked.group_by(keys, maintain_order=True).agg(
        modal=pl.first("prezzo"), n_modal=pl.first("at_price")
    )


def by_day(prices: pl.LazyFrame) -> pl.DataFrame:
    """One row per day, fuel and brand group."""
    return (
        prices.group_by(DAY_KEYS)
        .agg(
            pl.len().alias("n"),
            pl.col("prezzo").mean().alias("mean"),
            pl.col("at_ceiling").mean().alias("share_at_ceiling"),
            pl.col("compliance_at_cap").mean().alias("share_complying"),
        )
        .join(with_modal(prices, DAY_KEYS), on=DAY_KEYS, how="left")
        .with_columns(share_modal=pl.col("n_modal") / pl.col("n"))
        .drop("n_modal")
        .sort("fuel", "brand", "date")
        .collect(engine="streaming")
    )


def by_week(prices: pl.LazyFrame) -> pl.DataFrame:
    """One row per week (its Monday), fuel and brand group."""
    weeks = prices.with_columns(
        week=pl.col("date") - pl.duration(days=pl.col("date").dt.weekday() - 1)
    )
    return (
        weeks.group_by(WEEK_KEYS)
        .agg(
            pl.len().alias("station_days"),
            pl.col("date").n_unique().alias("days_of_data"),
            pl.col("prezzo").mean().alias("mean"),
            pl.col("at_ceiling").mean().alias("share_at_ceiling"),
            pl.col("compliance_at_cap").mean().alias("share_complying"),
        )
        .join(with_modal(weeks, WEEK_KEYS), on=WEEK_KEYS, how="left")
        .with_columns(share_modal=pl.col("n_modal") / pl.col("station_days"))
        .drop("n_modal")
        .sort("fuel", "brand", "week")
        .collect(engine="streaming")
    )


def span(frame: pl.DataFrame, column: str) -> str:
    days: list[dt.date] = frame[column].to_list()
    return f"{min(days)} to {max(days)}"


def main() -> None:
    prices = station_prices()
    day = by_day(prices)
    week = by_week(prices)
    if day.filter(pl.any_horizontal(pl.col(GROUPS).is_null())).height:
        raise RuntimeError("a station of the panel has no brand group or stratum")
    if day["date"].min() != config.SERIES_FROM or day["date"].max() != config.MACRO_TO:
        raise RuntimeError("the panel does not run over the whole daily series")
    day.write_csv(config.OUT_DIR / "tables" / "brand_day_prices.csv")
    week.write_csv(config.OUT_DIR / "tables" / "brand_week_prices.csv")
    print(f"brand_day_prices.csv: {day.height} rows, {span(day, 'date')}")
    print(f"brand_week_prices.csv: {week.height} rows, {span(week, 'week')}")
    last = day.filter(pl.col("date") == day["date"].max(), pl.col("fuel") == "Benzina")
    groups = sorted(last["brand"].unique().to_list(), key=ORDER.index)
    print("brand groups:", ", ".join(groups))
    print(
        "stations on the last day by stratum (petrol):",
        last.group_by("stratum")
        .agg(pl.col("n").sum())
        .sort("stratum")
        .to_dict(as_series=False),
    )


if __name__ == "__main__":
    main()
