"""Read the Weekly Oil Bulletin history into two tables.

The European Commission's Weekly Oil Bulletin publishes, for every Monday,
consumer prices of petroleum products with and without taxes by country,
and the taxes in force (excise duties, VAT). The workbook
``data/external/Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx``
holds the history: sheets ``Prices with taxes`` and ``Prices wo taxes``
with the names in row 1, the units in row 3 and one row per Monday from
row 4 on (prices in EUR per 1,000 litres); sheets ``Excise duties`` and
``VAT`` with, per country, the levels in force from a date on (excise in
national currency per 1,000 litres, VAT in per cent).

Outputs (adoption/output/tables):
  wob_weekly.csv   date, country, price_with_tax_euro95, price_with_tax_diesel,
                   price_wo_tax_euro95, price_wo_tax_diesel (EUR per litre)
  wob_taxes.csv    country, since, excise_euro95, excise_diesel (per 1,000
                   litres, national currency), vat_euro95, vat_diesel (per cent)

Usage (repository root): uv run python -I adoption/build_wob_series.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

FUELS = {"euro95": "Benzina", "diesel": "Gasolio"}


def read_prices(sheet: str, kind: str) -> pl.DataFrame:
    """(date, country, price per litre) for one price sheet."""
    # read as text: the three rows above the data would otherwise force
    # every column to a string anyway, or fail a numeric schema
    raw = pl.read_excel(
        config.EXTERNAL_DIR / "Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx",
        sheet_name=sheet,
        has_header=False,
        drop_empty_rows=False,
        drop_empty_cols=False,
        infer_schema_length=0,
    )
    names = _unique([str(c) for c in raw.row(0, named=True).values()])
    names[0] = (
        "date"  # the first column holds the Mondays; its first cell is the sheet title
    )
    frame = raw[3:].rename(dict(zip(raw.columns, names, strict=True)))
    price_cols = [
        c
        for c in frame.columns
        if c.endswith(f"_price_{kind}_euro95") or c.endswith(f"_price_{kind}_diesel")
    ]
    long = (
        frame.select("date", *price_cols)
        .with_columns(
            pl.col("date").str.to_datetime("%Y-%m-%d %H:%M:%S", strict=False),
            pl.col(price_cols).cast(pl.Float64, strict=False),
        )
        .unpivot(
            index="date", on=price_cols, variable_name="column", value_name="value"
        )
    )
    parts = long.with_columns(
        country=pl.col("column").str.slice(0, 2),
        fuel=pl.when(pl.col("column").str.ends_with("euro95"))
        .then(pl.lit("price_euro95"))
        .otherwise(pl.lit("price_diesel")),
    ).drop("column")
    return (
        parts.pivot(
            on="fuel",
            index=["date", "country"],
            values="value",
            aggregate_function="first",
        )
        .rename(
            {
                "price_euro95": f"price_{kind}_euro95",
                "price_diesel": f"price_{kind}_diesel",
            }
        )
        .with_columns(pl.col(f"price_{kind}_euro95", f"price_{kind}_diesel") / 1000.0)
        .filter(pl.col("country").str.len_chars() == 2)
    )


def _unique(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for name in names:
        if name in seen:
            seen[name] += 1
            out.append(f"{name}__{seen[name]}")
        else:
            seen[name] = 0
            out.append(name)
    return out


def read_taxes() -> pl.DataFrame:
    """(country, since, excise per 1000 l, VAT per cent), one row per change."""
    book = config.EXTERNAL_DIR / "Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx"
    columns = [
        "country_raw",
        "since",
        "euro95",
        "diesel",
        "heating",
        "fuel_oil_1",
        "fuel_oil_2",
        "lpg",
    ]

    def sheet(name: str) -> pl.DataFrame:
        raw = pl.read_excel(
            book,
            sheet_name=name,
            has_header=False,
            drop_empty_rows=False,
            drop_empty_cols=False,
            infer_schema_length=0,
        )
        return (
            raw.rename(dict(zip(raw.columns, columns, strict=True)))
            .select(columns[:4])
            .with_columns(
                pl.col("since").str.to_date("%Y-%m-%d %H:%M:%S", strict=False),
                pl.col("euro95", "diesel").cast(pl.Float64, strict=False),
            )
        )

    excise = sheet("Excise duties").rename(
        {"euro95": "excise_euro95", "diesel": "excise_diesel"}
    )
    vat = sheet("VAT").rename({"euro95": "vat_euro95", "diesel": "vat_diesel"})

    def clean(df: pl.DataFrame) -> pl.DataFrame:
        # the country code opens a block of dated rows; the rows below it
        # carry the date only
        return (
            df.with_columns(pl.col("country_raw").fill_null(strategy="forward"))
            .filter(pl.col("country_raw").str.strip_chars().str.len_chars() == 3)
            .filter(pl.col("country_raw").str.strip_chars() != "CTR")
            .with_columns(
                country=pl.col("country_raw").str.strip_chars().str.slice(0, 2)
            )
            .drop("country_raw")
            .filter(pl.col("since").is_not_null())
        )

    return (
        clean(excise)
        .join(clean(vat), on=["country", "since"], how="full", coalesce=True)
        .sort("country", "since")
    )


def main() -> int:
    with_tax = read_prices("Prices with taxes", "with_tax")
    wo_tax = read_prices("Prices wo taxes", "wo_tax")
    weekly = with_tax.join(wo_tax, on=["date", "country"], how="outer_coalesce").sort(
        "country", "date"
    )
    weekly.write_csv(config.OUT_DIR / "tables" / "wob_weekly.csv")
    taxes = read_taxes()
    taxes.write_csv(config.OUT_DIR / "tables" / "wob_taxes.csv")
    it = weekly.filter(pl.col("country") == "IT")
    print(
        f"weekly: {weekly.height:,} rows, {weekly['country'].n_unique()} countries, "
        f"{weekly['date'].min()} .. {weekly['date'].max()}"
    )
    print(
        f"Italy: {it.height} Mondays, {it['date'].min()} .. {it['date'].max()}, "
        f"null net prices: {it['price_wo_tax_euro95'].is_null().sum()} (petrol), "
        f"{it['price_wo_tax_diesel'].is_null().sum()} (diesel)"
    )
    print(
        f"taxes: {taxes.height:,} rows, {taxes['country'].n_unique()} countries, "
        f"{taxes['since'].min()} .. {taxes['since'].max()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
