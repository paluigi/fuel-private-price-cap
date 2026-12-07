"""Local exposure to the announcing brands, and the prices of the days the
exposure regressions use.

Exposure of a station, for a fuel: on the eve of the cap (27 September),
among the other stations with a self-service price of that fuel within R
kilometres, the share that carry the banner of an announcing brand
(`config.ANNOUNCING_BRANDS`). R is 3 kilometres in the baseline and 1 and 5
in the alternatives. A station without another station within R has no
value. The positions are those of the station-level layer (the centre of
the station's 1-km grid cell, EPSG:3035), the banner the one of the
station's static attributes.

Outputs (results folder):
    tables/station_definitions.csv
        the station-level definitions of `config`, for the R scripts
    tables/station_groups.csv
        id_impianto, bandiera, brand, white_pump, independent, tipo_impianto
    tables/station_exposure.parquet
        id_impianto, fuel, neighbours_<r>, exposure_<r>
    tables/exposure_prices.csv, tables/exposure_prices_extended.csv
        one row per station, fuel and day of the exposure regressions: the
        price, the cutoff of the day, the price of the eve, the exposure
        at every radius and the controls

Usage (repository root): uv run python adoption/build_exposure.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402
from build_brand_series import BRAND_GROUPS, OTHER  # noqa: E402

DAY = dt.timedelta(days=1)
DAYS_HEADLINE = (
    config.CAP_DATE,
    config.CAP_DATE + DAY,
    dt.date(2026, 10, 5),
    dt.date(2026, 10, 12),
    dt.date(2026, 10, 19),
    dt.date(2026, 10, 26),
)
DAYS_EXTENDED = DAYS_HEADLINE + (
    dt.date(2026, 11, 2),
    dt.date(2026, 11, 9),
    dt.date(2026, 11, 16),
    dt.date(2026, 11, 23),
    dt.date(2026, 11, 30),
)
WINDOWS = (
    (config.MICRO_TO, "", DAYS_HEADLINE),
    (config.MICRO_TO_EXTENDED, "_extended", DAYS_EXTENDED),
)
COLUMNS = [
    "id_impianto",
    "fuel",
    "date",
    "brand",
    "announcing",
    "gestore",
    "independent",
    "tipo_impianto",
    "regione",
    "pop_cell",
    "nn_dist_eve",
    "prezzo",
    "eve_price",
    "cutoff",
]
RADIUS_TAG = {3.0: "3", 1.0: "1", 5.0: "5"}


def eve_stations() -> pl.LazyFrame:
    """The stations with a self-service price on the eve, with their banner
    and their position."""
    static = pl.scan_parquet(config.STATION_STATIC).select(
        "id_impianto",
        "bandiera",
        "cell_x",
        "cell_y",
    )
    return (
        pl.scan_parquet(config.STATION_DAY)
        .filter(pl.col("is_self") & (pl.col("date") == config.EXPOSURE_DAY))
        .select("id_impianto", "fuel")
        .join(static, on="id_impianto", how="inner")
    )


def exposure(points: pl.DataFrame) -> pl.DataFrame:
    """Exposure of every station at every radius, for one fuel."""
    xy = points.select("cell_x", "cell_y").to_numpy()
    announcing = points["bandiera"].is_in(list(config.ANNOUNCING_BRANDS)).to_numpy()
    out = points.select("id_impianto", "fuel")
    tree = cKDTree(xy)
    for radius in config.EXPOSURE_RADII_KM:
        tag = RADIUS_TAG[radius]
        others, of_announcing = [], []
        for i, ball in enumerate(tree.query_ball_point(xy, 1000 * radius)):
            near = [j for j in ball if j != i]
            others.append(len(near))
            of_announcing.append(int(announcing[near].sum()))
        out = out.with_columns(
            pl.Series(f"neighbours_{tag}", others, dtype=pl.Int64),
            pl.Series(f"announcing_{tag}", of_announcing, dtype=pl.Int64),
        ).with_columns(
            (
                pl.when(pl.col(f"neighbours_{tag}") > 0)
                .then(pl.col(f"announcing_{tag}") / pl.col(f"neighbours_{tag}"))
                .otherwise(None)
            ).alias(f"exposure_{tag}")
        )
    return out.drop(pl.col("^announcing_.*$"))


def exposure_table() -> pl.DataFrame:
    stations = eve_stations().collect(engine="streaming")
    parts = [exposure(stations.filter(pl.col("fuel") == fuel)) for fuel in config.FUELS]
    return pl.concat(parts).sort("fuel", "id_impianto")


def prices(
    suffix: str, days: tuple[dt.date, ...], exposure_: pl.DataFrame
) -> pl.DataFrame:
    """The rows of the exposure regressions of one window."""
    static = pl.scan_parquet(config.STATION_STATIC).select(
        "id_impianto",
        "bandiera",
        "gestore",
        "n_stations_gestore",
        "tipo_impianto",
        "regione",
        "pop_cell",
    )
    panel = pl.scan_parquet(
        config.ADOPTION_PANEL.with_name(f"adoption_panel{suffix}.parquet")
    )
    eve = panel.filter(pl.col("date") == config.EXPOSURE_DAY).select(
        "id_impianto", "fuel", eve_price="prezzo", nn_dist_eve="nn_dist_km"
    )
    rows = (
        panel.filter(pl.col("date").is_in(list(days)))
        .select("id_impianto", "fuel", "date", "prezzo")
        .join(static, on="id_impianto", how="inner")
        .collect(engine="streaming")
        .join(eve.collect(engine="streaming"), on=["id_impianto", "fuel"], how="inner")
        .join(exposure_, on=["id_impianto", "fuel"], how="left")
    )
    return (
        config.with_cap_threshold(rows)
        .rename({"cap_threshold": "cutoff"})
        .with_columns(
            brand=pl.col("bandiera").replace_strict(BRAND_GROUPS, default=OTHER),
            announcing=pl.col("bandiera").is_in(list(config.ANNOUNCING_BRANDS)),
            independent=pl.col("n_stations_gestore") < config.INDEPENDENT_MAX_STATIONS,
        )
        .filter(pl.col("regione").is_not_null() & (pl.col("regione") != ""))
        .select(*COLUMNS, pl.col("^exposure_.*$"), pl.col("^neighbours_.*$"))
        .sort("fuel", "id_impianto", "date")
    )


def definitions() -> pl.DataFrame:
    """The station-level definitions of `config`, one (key, value) row each."""
    return pl.DataFrame(
        {
            "key": ["white_pump", "independent_max_stations", "announcing_brands"],
            "value": [
                config.WHITE_PUMP,
                str(config.INDEPENDENT_MAX_STATIONS),
                "|".join(config.ANNOUNCING_BRANDS),
            ],
        }
    )


def station_groups() -> pl.DataFrame:
    """Brand group, white-pump and independent flags and station type of
    every station of the static attributes."""
    return (
        pl.read_parquet(config.STATION_STATIC)
        .select("id_impianto", "bandiera", "tipo_impianto", "n_stations_gestore")
        .with_columns(
            brand=pl.col("bandiera").replace_strict(BRAND_GROUPS, default=OTHER),
            white_pump=pl.col("bandiera") == config.WHITE_PUMP,
            independent=pl.col("n_stations_gestore") < config.INDEPENDENT_MAX_STATIONS,
        )
        .drop("n_stations_gestore")
        .sort("id_impianto")
    )


def main() -> None:
    definitions().write_csv(config.OUT_DIR / "tables" / "station_definitions.csv")
    groups = station_groups()
    groups.write_csv(config.OUT_DIR / "tables" / "station_groups.csv")
    print(f"station_groups.csv: {groups.height} stations")
    table = exposure_table()
    table.write_parquet(config.EXPOSURE)
    print(f"station_exposure.parquet: {table.height} rows")
    print(
        table.group_by("fuel")
        .agg(
            stations=pl.len(),
            with_neighbours=pl.col("exposure_3").is_not_null().mean(),
            mean_exposure=pl.col("exposure_3").mean(),
        )
        .sort("fuel")
    )
    for _, suffix, days in WINDOWS:
        frame = prices(suffix, days, table)
        target = config.OUT_DIR / "tables" / f"exposure_prices{suffix}.csv"
        frame.write_csv(target)
        span = f"{frame['date'].min()} to {frame['date'].max()}"
        print(f"{target.name}: {frame.height} rows, {span}")


if __name__ == "__main__":
    main()
