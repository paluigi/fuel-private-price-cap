"""Facts about the rebuilt dataset (W0b): coverage, price age, band variant.

Reads the rebuilt daily series and station-level panel (the folder of
`config`, so FUEL_OUTPUT redirects it) and writes tables to
`revision/v3/facts/w0b/`. Descriptive only: no counterfactual is
estimated here (the pre-specification memo D13 comes first).

Usage (repository root):
    FUEL_OUTPUT=output/rebuild uv run python -I adoption/w0b_rebuild_facts.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

OUT = config._REPO_ROOT / "revision" / "v3" / "facts" / "w0b"
KEY_DAYS = (
    dt.date(2026, 9, 27),
    dt.date(2026, 9, 28),
    dt.date(2026, 10, 1),
    dt.date(2026, 10, 6),
    dt.date(2026, 10, 11),
    dt.date(2026, 10, 21),
    dt.date(2026, 10, 28),
    dt.date(2026, 10, 31),
    dt.date(2026, 11, 8),
    dt.date(2026, 11, 10),
    dt.date(2026, 11, 24),
    dt.date(2026, 11, 30),
)


def section(title: str) -> None:
    print(f"\n== {title} ==")


def coverage(daily: pl.DataFrame) -> None:
    section(f"coverage of the daily series (results folder: {config.OUT_DIR})")
    by_series = (
        daily.group_by("series", "fuel")
        .agg(
            days=pl.col("date").n_unique(),
            first=pl.col("date").min(),
            last=pl.col("date").max(),
            mean_prices_per_day=pl.col("n").mean().round(0),
            last_gross=pl.col("mean_gross").last().round(4),
            last_net=pl.col("mean_net").last().round(4),
        )
        .sort("series", "fuel")
    )
    print(by_series)
    by_series.write_csv(OUT / "w0b_coverage_by_series.csv")
    month = (
        daily.filter(pl.col("series") == "all")
        .with_columns(month=pl.col("date").dt.strftime("%Y-%m"))
        .group_by("month", "fuel")
        .agg(
            days=pl.col("date").n_unique(),
            mean_prices_per_day=pl.col("n").mean().round(0),
            mean_gross=pl.col("mean_gross").mean().round(4),
        )
        .sort("month", "fuel")
    )
    print(month)
    missing = (
        pl.date_range(daily["date"].min(), daily["date"].max(), "1d", eager=True)
        .alias("date")
        .to_frame()
        .join(
            daily.filter(pl.col("series") == "all").select("date").unique(),
            on="date",
            how="anti",
        )
    )
    print("calendar days without an extract:", missing["date"].to_list())


def key_days(daily: pl.DataFrame) -> None:
    section("mean gross price (euro per litre) by series on key days")
    wide = (
        daily.filter(pl.col("date").is_in(list(KEY_DAYS)))
        .pivot(on="series", index=["date", "fuel"], values="mean_gross")
        .sort("fuel", "date")
    )
    print(wide)
    wide.write_csv(OUT / "w0b_key_days_gross.csv")
    counts = (
        daily.filter(pl.col("date").is_in(list(KEY_DAYS)))
        .pivot(on="series", index=["date", "fuel"], values="n")
        .sort("fuel", "date")
    )
    print(counts)
    counts.write_csv(OUT / "w0b_key_days_counts.csv")
    net = (
        daily.filter(pl.col("date").is_in(list(KEY_DAYS)))
        .pivot(on="series", index=["date", "fuel"], values="mean_net")
        .sort("fuel", "date")
    )
    net.write_csv(OUT / "w0b_key_days_net.csv")


def margins(daily: pl.DataFrame) -> None:
    section(
        "served minus self-service, motorway minus roadside (cents per litre, gross)"
    )
    out = []
    for fuel in config.FUELS:
        d = daily.filter(pl.col("fuel") == fuel).pivot(
            on="series", index="date", values="mean_gross"
        )
        for a, b, name in (
            ("served", "self", "served - self"),
            ("motorway", "road", "motorway - road"),
            ("served_road", "self_road", "roadside: served - self"),
            ("served_motorway", "self_motorway", "motorway: served - self"),
        ):
            x = (
                d.with_columns(diff=(100 * (pl.col(a) - pl.col(b))).round(3))
                .select(
                    "date",
                    pl.lit(fuel).alias("fuel"),
                    pl.lit(name).alias("margin"),
                    "diff",
                )
                .with_columns(month=pl.col("date").dt.strftime("%Y-%m"))
            )
            out.append(x)
    margins = pl.concat(out)
    by_month = (
        margins.group_by("fuel", "margin", "month")
        .agg(mean=pl.col("diff").mean().round(3), sd=pl.col("diff").std().round(3))
        .sort("margin", "fuel", "month")
    )
    print(by_month)
    by_month.write_csv(OUT / "w0b_margins_by_month.csv")
    margins.drop("month").write_csv(OUT / "w0b_margins_daily.csv")


def band(banded: pl.DataFrame, daily: pl.DataFrame) -> None:
    section(
        "band variant: prices further than 25 per cent from their "
        "province x fuel x service x day mean"
    )
    cmp = (
        daily.select("date", "fuel", "series", n="n")
        .join(
            banded.select("date", "fuel", "series", n_band="n"),
            on=["date", "fuel", "series"],
            how="left",
        )
        .with_columns(
            left_out=pl.col("n") - pl.col("n_band"),
            share_pct=(100 * (pl.col("n") - pl.col("n_band")) / pl.col("n")).round(4),
            month=pl.col("date").dt.strftime("%Y-%m"),
        )
    )
    table = (
        cmp.filter(pl.col("date") >= dt.date(2026, 9, 1))
        .group_by("series", "month")
        .agg(
            n=pl.col("n").sum(),
            left_out=pl.col("left_out").sum(),
            share_pct=(100 * pl.col("left_out").sum() / pl.col("n").sum()).round(4),
        )
        .sort("series", "month")
    )
    print(table)
    table.write_csv(OUT / "w0b_band_left_out.csv")
    effect = (
        daily.select("date", "fuel", "series", mean_gross="mean_gross")
        .join(
            banded.select("date", "fuel", "series", band_gross="mean_gross"),
            on=["date", "fuel", "series"],
            how="left",
        )
        .with_columns(
            diff_cpl=(100 * (pl.col("mean_gross") - pl.col("band_gross"))).round(4)
        )
        .filter(pl.col("date").is_in(list(KEY_DAYS)))
        .pivot(on="series", index=["date", "fuel"], values="diff_cpl")
        .sort("fuel", "date")
    )
    print("mean gross price without the band minus with it (c/l):")
    print(effect)
    effect.write_csv(OUT / "w0b_band_effect_key_days.csv")


def price_age(station_day: pl.DataFrame) -> None:
    section("age of the price in force (days since its communication)")
    age = station_day.select(
        "date",
        "fuel",
        "is_self",
        "prezzo",
        age=(pl.col("date") - pl.col("comu_day")).dt.total_days(),
    ).with_columns(month=pl.col("date").dt.strftime("%Y-%m"))
    table = (
        age.group_by("month", "is_self")
        .agg(
            n=pl.len(),
            median=pl.col("age").median(),
            share_over_7=(100 * (pl.col("age") > 7).mean()).round(3),
            share_over_30=(100 * (pl.col("age") > 30).mean()).round(3),
            share_over_90=(100 * (pl.col("age") > 90).mean()).round(3),
            max=pl.col("age").max(),
        )
        .sort("month", "is_self")
    )
    print(table)
    table.write_csv(OUT / "w0b_price_age_by_month.csv")


def stations() -> None:
    section("stations by type")
    registry = (
        pl.read_parquet(config.STATIONS_PARQUET)
        .sort("date")
        .group_by("id_impianto")
        .last()
    )
    cov = pl.read_parquet(
        config.STATION_STATIC,
        columns=["id_impianto", "tipo_impianto", "provincia_istat"],
    )
    print(registry.group_by("tipo_impianto").len().sort("tipo_impianto"))
    print(
        cov.group_by("tipo_impianto")
        .agg(
            n=pl.len(),
            with_province=pl.col("provincia_istat").is_not_null().sum(),
        )
        .sort("tipo_impianto")
    )
    prices = pl.read_parquet(
        config.PRICES_PARQUET, columns=["id_impianto", "date", "is_self"]
    ).filter(pl.col("date") >= config.SERIES_FROM)
    registry_ids = registry.select("id_impianto")
    print(
        "stations in the price file:",
        prices.select("id_impianto").n_unique(),
        "| never listed in the weekly registry (left out of every series):",
        prices.select("id_impianto")
        .unique()
        .join(registry_ids, on="id_impianto", how="anti")
        .height,
    )
    raw = prices.filter(pl.col("date") >= config.CAP_DATE)
    reporting = raw.group_by("id_impianto").agg(
        self_rows=pl.col("is_self").sum(), served_rows=(~pl.col("is_self")).sum()
    )
    print("stations reporting from the cap date on:", reporting.height)
    print(
        "  not listed in the weekly registry (left out of every series):",
        reporting.join(registry_ids, on="id_impianto", how="anti").height,
    )
    listed = reporting.join(registry_ids, on="id_impianto", how="semi")
    print("  listed, the stations of every series:", listed.height)
    print(
        "    without a self-service price:",
        listed.filter(pl.col("self_rows") == 0).height,
    )
    print(
        "    without a served price:", listed.filter(pl.col("served_rows") == 0).height
    )
    both = listed.filter((pl.col("self_rows") > 0) & (pl.col("served_rows") > 0)).height
    print("    with both service types:", both)
    print(
        "    without a row in the anagrafica of the static attributes (no province):",
        listed.join(cov.select("id_impianto"), on="id_impianto", how="anti").height,
    )


def micro() -> None:
    """Station-level layer: self-service prices, every station, by window."""
    section("station-level layer (self-service prices, every station), by window")
    rows = []
    tipo = pl.read_parquet(
        config.STATION_STATIC, columns=["id_impianto", "tipo_impianto"]
    )
    for end, suffix in config.MICRO_WINDOWS:
        surv = pl.read_csv(
            config.OUT_DIR / "tables" / f"survival_input{suffix}.csv",
            columns=["id_impianto", "fuel", "adopted", "duration"],
        )
        units = surv.join(tipo, on="id_impianto", how="left")
        for (station_type, fuel), g in units.group_by("tipo_impianto", "fuel"):
            rows.append(
                {
                    "window_end": str(end),
                    "tipo_impianto": station_type,
                    "fuel": fuel,
                    "units": g.height,
                    "adopters": g["adopted"].sum(),
                    "median_days_to_adopt": g.filter(pl.col("adopted"))[
                        "duration"
                    ].median(),
                }
            )
        panel = pl.read_parquet(
            config.OUT_DIR / "tables" / f"adoption_panel{suffix}.parquet",
            columns=["date"],
        )
        print(f"window to {end}: {panel.height:,} station-days")
    table = (
        pl.DataFrame(rows)
        .with_columns(share=(pl.col("adopters") / pl.col("units")).round(4))
        .sort("window_end", "tipo_impianto", "fuel")
    )
    print(table)
    table.write_csv(OUT / "w0b_station_units_by_window.csv")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    daily = pl.read_csv(config.FUEL_DAILY_CSV, try_parse_dates=True)
    banded = pl.read_csv(config.FUEL_DAILY_BAND_CSV, try_parse_dates=True)
    print(
        f"results folder: {config.OUT_DIR} | daily series {daily.height:,} rows, "
        f"{daily['date'].min()} .. {daily['date'].max()}"
    )
    coverage(daily)
    key_days(daily)
    margins(daily)
    band(banded, daily)
    price_age(
        pl.read_parquet(
            config.STATION_DAY,
            columns=["date", "fuel", "is_self", "prezzo", "comu_day"],
        )
    )
    stations()
    micro()


if __name__ == "__main__":
    main()
