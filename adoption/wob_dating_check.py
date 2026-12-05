"""Which days the Bulletin's weekly value covers: evidence for its dating.

The Bulletin is dated on Mondays and does not document the days its prices
cover. D13 makes two assumptions (A1: the value dated T is the average of
Monday T-7 to Sunday T-1; A2: it is the price of Monday T) and takes A1
as the primary. This script compares the gross value dated T with four
candidates taken from a daily series of the same country:

- ``price_on_monday``: the price in force on Monday T (A2);
- ``prev_week``: the mean over T-7 .. T-1 (A1);
- ``same_week``: the mean over T .. T+6;
- ``two_weeks_before``: the mean over T-14 .. T-8.

Daily series: the maximum prices in force in Belgium and Luxembourg
(``tables/product_cost_daily.csv``, built by ``build_product_cost.py``)
and the pooled mean of the registry for Italy (``tables/fuel_daily_prices.csv``,
series ``all``). A series of maxima identifies the convention exactly where
the Bulletin reports the maximum (Luxembourg); elsewhere only the
co-movement of the weekly changes is informative. The statistics, over
the weeks of 2026 in which all four candidates can be computed:

- ``mean_cl``, ``mad_cl``, ``sd_cl``: mean, mean absolute value and
  standard deviation of the difference Bulletin minus candidate, in cents
  per litre;
- ``share_equal``: share of the weeks with an absolute difference of at
  most 0.5 c/l (the Bulletin rounds to the cent);
- ``sd_change_cl``: standard deviation of the difference of the weekly
  changes, in cents per litre; the candidate with the smallest value is
  the one whose changes the Bulletin's changes follow.

It estimates nothing.

Outputs:
  adoption/output/tables/wob_dating_check.csv            one row per country and product
  revision/v3/facts/w0b/w1_dating_evidence.csv           the same table

Usage (repository root): FUEL_OUTPUT=<folder> uv run python adoption/wob_dating_check.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

FACTS_DIR = config._REPO_ROOT / "revision" / "v3" / "facts" / "w0b"
PRODUCTS = ("euro95", "diesel")
BULLETIN_COL = {"euro95": "price_with_tax_euro95", "diesel": "price_with_tax_diesel"}
REGISTRY_FUEL = {"euro95": "Benzina", "diesel": "Gasolio"}
GRID_FROM = dt.date(2026, 1, 1)
GRID_TO = config.MACRO_TO
MONDAYS = (dt.date(2026, 1, 5), dt.date(2026, 11, 30))
CANDIDATES = ("price_on_monday", "prev_week", "same_week", "two_weeks_before")
SERIES_LABEL = {
    "BE": "maximum price in force (FPS Economy)",
    "LU": "maximum price in force (STATEC)",
    "IT": "mean of every price of the registry",
}
TOLERANCE_CL = 0.5  # the Bulletin rounds its prices to the cent
SOURCE_FILES = ("product_cost_daily.csv", "fuel_daily_prices.csv", "wob_weekly.csv")


def daily_prices() -> pl.DataFrame:
    """(country, product, day, price): the price in force on every day of
    the grid for BE, LU (maxima) and IT (pooled mean of the registry)."""
    days = pl.date_range(GRID_FROM, GRID_TO, "1d", eager=True).alias("day").to_frame()
    grid = days.join(pl.DataFrame({"country": ["BE", "LU", "IT"]}), how="cross").join(
        pl.DataFrame({"product": list(PRODUCTS)}), how="cross"
    )
    tables = config.OUT_DIR / "tables"
    maxima = (
        pl.read_csv(
            tables / "product_cost_daily.csv", schema_overrides={"date": pl.Date}
        )
        .filter(pl.col("date") <= GRID_TO)
        .select(
            "country",
            "product",
            pl.col("date").alias("day"),
            pl.col("gross_eur_per_l").alias("price"),
        )
    )
    registry = (
        pl.read_csv(
            tables / "fuel_daily_prices.csv", schema_overrides={"date": pl.Date}
        )
        .filter(pl.col("series") == "all")
        .select(
            pl.lit("IT").alias("country"),
            pl.col("fuel")
            .replace_strict({fuel: product for product, fuel in REGISTRY_FUEL.items()})
            .alias("product"),
            pl.col("date").alias("day"),
            pl.col("mean_gross").alias("price"),
        )
    )
    out = (
        grid.join(
            pl.concat([maxima, registry]), on=["country", "product", "day"], how="left"
        )
        .sort("country", "product", "day")
        .with_columns(pl.col("price").forward_fill().over("country", "product"))
    )
    missing = out.filter(pl.col("price").is_null()).height
    if missing:
        raise RuntimeError(f"{missing} days without a price in force")
    return out.select("country", "product", "day", "price")


def bulletin_values() -> pl.DataFrame:
    """(country, product, monday, bulletin): the gross values dated on the
    Mondays of 2026."""
    weekly = (
        pl.read_csv(config.OUT_DIR / "tables" / "wob_weekly.csv", infer_schema_length=0)
        .with_columns(monday=pl.col("date").str.slice(0, 10).str.to_date("%Y-%m-%d"))
        .filter(
            pl.col("country").is_in(["BE", "LU", "IT"])
            & pl.col("monday").is_between(*MONDAYS)
        )
    )
    return pl.concat(
        [
            weekly.select(
                "country",
                pl.col("monday"),
                pl.lit(product).alias("product"),
                pl.col(BULLETIN_COL[product]).cast(pl.Float64).alias("bulletin"),
            )
            for product in PRODUCTS
        ]
    ).sort("country", "product", "monday")


def compare_country(
    daily: pl.DataFrame, values: pl.DataFrame, country: str, product: str
) -> dict[str, object]:
    """The statistics of one country and product."""
    series = (
        daily.filter((pl.col("country") == country) & (pl.col("product") == product))
        .sort("day")
        .with_columns(
            price_on_monday=pl.col("price"),
            prev_week=pl.col("price").shift(1).rolling_mean(window_size=7),
            same_week=pl.col("price").rolling_mean(window_size=7).shift(-6),
            two_weeks_before=pl.col("price").shift(8).rolling_mean(window_size=7),
        )
        .select("day", *CANDIDATES)
    )
    weeks = (
        values.filter((pl.col("country") == country) & (pl.col("product") == product))
        .join(series, left_on="monday", right_on="day", how="left")
        .drop_nulls()
        .sort("monday")
    )
    if weeks.height == 0:
        raise RuntimeError(f"no Bulletin value for {country} {product}")
    row: dict[str, object] = {
        "country": country,
        "product": product,
        "series": SERIES_LABEL[country],
        "n_weeks": weeks.height,
        "first_monday": weeks["monday"].min(),
        "last_monday": weeks["monday"].max(),
        "bulletin_sd_change_cl": weeks["bulletin"].diff().std() * 100,
    }
    change = pl.col("bulletin").diff()
    for name in CANDIDATES:
        difference = (pl.col("bulletin") - pl.col(name)) * 100
        row.update(
            {
                f"{name}_mean_cl": weeks.select(difference.mean()).item(),
                f"{name}_mad_cl": weeks.select(difference.abs().mean()).item(),
                f"{name}_sd_cl": weeks.select(difference.std()).item(),
                f"{name}_share_equal": weeks.select(
                    (difference.abs() <= TOLERANCE_CL).mean()
                ).item(),
                f"{name}_sd_change_cl": weeks.select(
                    ((change - pl.col(name).diff()) * 100).std()
                ).item(),
            }
        )
    return row


def dating_check() -> pl.DataFrame:
    """One row per country and product."""
    daily = daily_prices()
    values = bulletin_values()
    rows = [
        compare_country(daily, values, country, product)
        for country in ("IT", "BE", "LU")
        for product in PRODUCTS
    ]
    return pl.DataFrame(rows).sort("country", "product")


def main() -> None:
    check = dating_check()
    check.write_csv(config.OUT_DIR / "tables" / "wob_dating_check.csv")
    FACTS_DIR.mkdir(parents=True, exist_ok=True)
    check.write_csv(FACTS_DIR / "w1_dating_evidence.csv")

    pl.Config.set_tbl_rows(20)
    pl.Config.set_tbl_cols(40)
    pl.Config.set_tbl_width_chars(250)
    for name in CANDIDATES:
        print(f"\n== {name} ==")
        print(
            check.select(
                "country",
                "product",
                "n_weeks",
                "bulletin_sd_change_cl",
                f"{name}_mean_cl",
                f"{name}_mad_cl",
                f"{name}_sd_cl",
                f"{name}_share_equal",
                f"{name}_sd_change_cl",
            )
        )
    print(f"\nwrote {config.OUT_DIR / 'tables' / 'wob_dating_check.csv'}")
    print(f"wrote {FACTS_DIR / 'w1_dating_evidence.csv'}")


if __name__ == "__main__":
    main()
