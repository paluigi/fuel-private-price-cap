"""Daily national price series: gross, net-of-tax, effective vs extract.

Builds the national daily average price per fuel, series and day, used by
the counterfactual and by the reference-day inflation comparison.

Price concepts (per fuel x series x day):
  effective — price in force on day D = last communication with
              comu_date <= D (dtComu reconstruction, build_station_day.py);
  extract   — mean of the raw daily extract rows (the 8am-cut snapshot);
  net       — effective gross minus excise, VAT removed:
              net = prezzo / (1 + VAT) - excise(fuel, day)
              (mirrors src/fuel_price_cap/enrich.py NetPriceCalculator).

Series (column `series`): every price (`all`); by service type (`self`,
`served`); by station type (`road`, `motorway`); and the four crossed.
Every mean is a mean over the station-price observations of the series,
so `all` weighs self-service and served prices by the number of prices.
Only stations the weekly registry lists enter the series.

Outputs (adoption/output/tables):
  fuel_daily_prices.csv  long: date, fuel, series, n, mean_gross, mean_net,
                         extract_n, extract_mean_gross
  fuel_daily_band.csv    the same series after the band variant of the
                         panel: a price further than 25 per cent from the
                         mean of its province, fuel, service type and day
                         is left out (a station without a province, or in a
                         day-cell of fewer than two prices, keeps its price)

With FUEL_COMPAT=1 the file holds the self-service roadside slice in the
layout of the second version of the paper (eff_/naive_/bal_/reg_ columns).
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402
from build_station_day import build_station_day, load_prices  # noqa: E402

VAT = 1.22  # mirror src config.VAT_RATE
BAND = 0.25
MIN_CELL = 2  # a day-cell needs two prices for its mean to screen them
ROAD, MOTORWAY = "Stradale", "Autostradale"
SERIES: dict[str, pl.Expr] = {
    "all": pl.lit(True),
    "self": pl.col("is_self"),
    "served": ~pl.col("is_self"),
    "road": pl.col("tipo_impianto") == ROAD,
    "motorway": pl.col("tipo_impianto") == MOTORWAY,
    "self_road": pl.col("is_self") & (pl.col("tipo_impianto") == ROAD),
    "self_motorway": pl.col("is_self") & (pl.col("tipo_impianto") == MOTORWAY),
    "served_road": ~pl.col("is_self") & (pl.col("tipo_impianto") == ROAD),
    "served_motorway": ~pl.col("is_self") & (pl.col("tipo_impianto") == MOTORWAY),
}


def excise_long() -> pl.DataFrame:
    """Daily excise calendar per fuel (EUR/l), mirroring enrich.py."""
    prices = pl.read_parquet(config.PRICES_PARQUET, columns=["date"])
    lo, hi = (
        max(prices["date"].min(), config.SERIES_FROM),
        config.DATA_TO,
    )
    tax = pl.read_parquet(config.TAX_PARQUET).select(
        "application_date", "benzina_tax", "gasolio_tax"
    )
    calendar = (
        pl.date_range(lo, hi, "1d", eager=True)
        .alias("date")
        .to_frame()
        .join_asof(tax.sort("application_date"), left_on="date",
                   right_on="application_date", strategy="backward")
    )
    return (
        calendar.unpivot(
            index="date",
            on=("benzina_tax", "gasolio_tax"),
            variable_name="tax_col",
            value_name="excise",
        )
        .with_columns(
            fuel=pl.when(pl.col("tax_col") == "benzina_tax")
            .then(pl.lit(config.FUELS[0]))
            .otherwise(pl.lit(config.FUELS[1])),
            excise=pl.col("excise") / 1000.0,
        )
        .select("date", "fuel", "excise")
    )


def station_type() -> pl.DataFrame:
    """Latest tipo_impianto per station from the weekly anagrafica."""
    stations = pl.read_parquet(
        config.STATIONS_PARQUET,
        columns=["id_impianto", "date", "tipo_impianto"],
    )
    return (
        stations.sort("date")
        .group_by("id_impianto")
        .last()  # most recent snapshot wins
        .select("id_impianto", "tipo_impianto")
    )


def with_net(panel: pl.DataFrame) -> pl.DataFrame:
    return panel.join(excise_long(), on=["date", "fuel"], how="left").with_columns(
        net_price=pl.col("prezzo") / VAT - pl.col("excise")
    )


def inside_band(panel: pl.DataFrame, band: float = BAND) -> pl.DataFrame:
    """The band variant: drops a price further than `band` (relative) from
    the mean of its province, fuel, service type and day. The mean is
    taken before any drop, on every price of the cell; a cell of fewer
    than MIN_CELL prices and a station without a province keep their
    prices. Adds `band_kept` (false for a dropped price)."""
    cell = ["provincia_istat", "fuel", "is_self", "date"]
    stats = (
        panel.group_by(*cell)
        .agg(cell_mean=pl.col("prezzo").mean(), cell_n=pl.len())
    )
    return (
        panel.join(stats, on=cell, how="left")
        .with_columns(
            band_kept=(
                pl.col("provincia_istat").is_null()
                | (pl.col("cell_n") < MIN_CELL)
                | ((pl.col("prezzo") - pl.col("cell_mean")).abs() <= band * pl.col("cell_mean"))
            )
        )
        .drop("cell_mean", "cell_n")
    )


def series_means(df: pl.DataFrame, extract: bool = False) -> pl.DataFrame:
    """(date x fuel x series) observation count and means."""
    parts = []
    for name, mask in SERIES.items():
        exprs = [pl.len().alias("n" if not extract else "extract_n"),
                 pl.col("prezzo").mean().alias("mean_gross" if not extract else "extract_mean_gross")]
        if not extract and "net_price" in df.columns:
            exprs.append(pl.col("net_price").mean().alias("mean_net"))
        parts.append(
            df.filter(mask).group_by("date", "fuel").agg(exprs).with_columns(series=pl.lit(name))
        )
    order = ["date", "fuel", "series"]
    table = pl.concat(parts).select(
        *order, *[c for c in parts[0].columns if c not in order]
    )
    # every series on every (day, fuel): a series without a price has n = 0
    grid = df.select("date", "fuel").unique().join(
        pl.DataFrame({"series": list(SERIES)}), how="cross"
    )
    count = "n" if not extract else "extract_n"
    return (
        grid.join(table, on=order, how="left")
        .with_columns(pl.col(count).fill_null(0))
        .sort("series", "fuel", "date")
    )


def build_daily() -> tuple[pl.DataFrame, pl.DataFrame]:
    """The two files of the new design: every series, and the band variant."""
    panel = with_net(
        build_station_day()
        .filter(pl.col("date") <= config.DATA_TO)
        .join(station_type(), on="id_impianto", how="inner")
    )
    raw = (
        load_prices()
        .filter(pl.col("date") <= config.DATA_TO)
        .join(station_type(), on="id_impianto", how="inner")
    )
    daily = series_means(panel).join(
        series_means(raw, extract=True), on=["date", "fuel", "series"], how="full"
    ).sort("series", "fuel", "date")

    provinces = pl.read_parquet(config.STATION_STATIC, columns=["id_impianto", "provincia_istat"])
    banded = inside_band(panel.join(provinces, on="id_impianto", how="left"))
    band = series_means(banded.filter(pl.col("band_kept"))).sort("series", "fuel", "date")

    if panel.filter(pl.col("tipo_impianto").is_null() | ~pl.col("tipo_impianto").is_in([ROAD, MOTORWAY])).height:
        raise ValueError("a station without a known type entered the daily series")
    print(f"effective panel: {panel.height:,} station-days")
    print(f"band variant: {banded.height - banded['band_kept'].sum():,} of {banded.height:,} "
          f"prices left out ({100 * (banded.height - banded['band_kept'].sum()) / banded.height:.3f}%)")
    summary = (
        daily.filter(pl.col("series") == "all")
        .group_by("fuel")
        .agg(
            pl.col("date").min().alias("from"),
            pl.col("date").max().alias("to"),
            pl.col("n").mean().round(0).alias("mean_prices_per_day"),
            pl.col("mean_gross").last().alias("last_gross"),
            pl.col("mean_net").last().alias("last_net"),
        )
        .sort("fuel")
    )
    print(summary)
    print(daily.filter(pl.col("date") == config.CAP_DATE))
    return daily, band


# ------------------------------------------------------------------ compat
BALANCED_SHARE = 0.95  # station present on >= 95% of window days
# sample restriction of the second version: units with at least this many
# distinct communications over config.COMPAT_REG_WINDOW
REG_MIN_COMMS = config.COMPAT_REG_MIN_COMMS


def agg(df: pl.DataFrame, prefix: str) -> pl.DataFrame:
    """Per (date x fuel) mean/count, columns prefixed with `prefix`."""
    exprs = [
        pl.col("prezzo").mean().alias(f"{prefix}_mean_gross"),
        pl.len().alias(f"{prefix}_n"),
    ]
    if "net_price" in df.columns:
        exprs.append(pl.col("net_price").mean().alias(f"{prefix}_mean_net"))
    return df.group_by("date", "fuel").agg(exprs)


def build_compat() -> pl.DataFrame:
    """The self-service roadside slice in the layout of the second version."""
    tipo = station_type()
    panel = (
        build_station_day(compat=True)
        .filter(pl.col("date") <= config.DATA_TO)
        .join(tipo, on="id_impianto", how="inner")
        .filter(pl.col("tipo_impianto") == config.COMPAT_TIPO)
    )
    panel = panel.join(excise_long(), on=["date", "fuel"], how="left").with_columns(
        net_price=pl.col("prezzo") / VAT - pl.col("excise")
    )
    raw = (
        load_prices(compat=True)
        .filter(pl.col("date") <= config.DATA_TO)
        .join(tipo, on="id_impianto", how="inner")
        .filter(pl.col("tipo_impianto") == config.COMPAT_TIPO)
    )

    # balanced-panel variant: stations reporting on >= BALANCED_SHARE days
    n_days = panel["date"].n_unique()
    presence = panel.group_by("id_impianto", "fuel").agg(
        pl.col("date").n_unique().alias("n_days")
    )
    keep = presence.filter(pl.col("n_days") >= BALANCED_SHARE * n_days)
    balanced = panel.join(
        keep.select("id_impianto", "fuel"),
        on=["id_impianto", "fuel"],
        how="semi",
    )

    # variant on the restricted sample: units with >= REG_MIN_COMMS distinct
    # communications in config.COMPAT_REG_WINDOW
    pre = panel.filter(
        pl.col("date").is_between(*config.COMPAT_REG_WINDOW)
    )
    n_comms = pre.group_by("id_impianto", "fuel").agg(
        pl.col("comu_at").n_unique().alias("n_comu")
    )
    regular = n_comms.filter(pl.col("n_comu") >= REG_MIN_COMMS).select(
        "id_impianto", "fuel"
    )
    reg_panel = panel.join(regular, on=["id_impianto", "fuel"], how="semi")
    print(
        f"restricted sample (>= {REG_MIN_COMMS} communications over "
        f"{config.COMPAT_REG_WINDOW[0]} .. {config.COMPAT_REG_WINDOW[1]}): "
        f"{regular.height:,} of {n_comms.height:,} units "
        f"({100 * regular.height / n_comms.height:.1f}%)"
    )

    daily = (
        agg(panel, "eff")
        .join(agg(raw, "naive"), on=["date", "fuel"], how="outer")
        .join(agg(balanced, "bal"), on=["date", "fuel"], how="left")
        .join(agg(reg_panel, "reg"), on=["date", "fuel"], how="left")
        .sort("date", "fuel")
    )
    print(daily.group_by("fuel").agg(
        pl.col("date").min().alias("from"),
        pl.col("date").max().alias("to"),
        pl.col("eff_n").mean().round(0).alias("mean_stations_per_day"),
        pl.col("eff_mean_gross").last().alias("last_gross"),
        pl.col("eff_mean_net").last().alias("last_net"),
        pl.col("bal_n").mean().round(0).alias("mean_bal_per_day"),
    ))
    return daily


def main() -> None:
    if config.COMPAT:
        daily = build_compat()
        daily.write_csv(config.FUEL_DAILY_CSV)
        print(f"wrote {config.FUEL_DAILY_CSV} ({daily.height} rows)")
        return
    daily, band = build_daily()
    excise = excise_long()
    daily.write_csv(config.FUEL_DAILY_CSV)
    band.write_csv(config.FUEL_DAILY_BAND_CSV)
    excise.write_csv(config.EXCISE_DAILY_CSV)
    print(f"wrote {config.FUEL_DAILY_CSV} ({daily.height} rows), "
          f"{config.FUEL_DAILY_BAND_CSV} ({band.height} rows) and "
          f"{config.EXCISE_DAILY_CSV} ({excise.height} rows)")


if __name__ == "__main__":
    main()
