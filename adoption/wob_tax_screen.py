"""Tax screen of the Weekly Oil Bulletin countries, for the donor list of D13.

From the Bulletin's own record of excise duties and VAT
(``output/tables/wob_taxes.csv``, built by ``build_wob_series.py``), gives
for every country and fuel the excise and the VAT in force on three days
(the start of the pre-period, the eve of the cap, the end of the data
window) and the dates of every change between the first and the last.

Output: revision/v3/facts/w0b/d13_tax_screen.csv

Usage (repository root): uv run python -I adoption/wob_tax_screen.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

EURO_AREA = (
    "AT",
    "BE",
    "CY",
    "DE",
    "EE",
    "ES",
    "FI",
    "FR",
    "GR",
    "HR",
    "IE",
    "IT",
    "LT",
    "LU",
    "LV",
    "MT",
    "NL",
    "PT",
    "SI",
    "SK",
)
PRE_FROM = dt.date(2026, 8, 3)
CAP_EVE = dt.date(2026, 9, 27)
LAST = config.MACRO_TO


def level(tax: pl.DataFrame, country: str, column: str, day: dt.date) -> float | None:
    rows = tax.filter(
        (pl.col("country") == country)
        & (pl.col("since") <= day)
        & pl.col(column).is_not_null()
    ).sort("since")
    return rows[column][-1] if rows.height else None


def changes(
    tax: pl.DataFrame, country: str, column: str, lo: dt.date, hi: dt.date
) -> list[str]:
    """Dates from lo (exclusive) to hi (inclusive) on which the level changes."""
    rows = (
        tax.filter((pl.col("country") == country) & pl.col(column).is_not_null())
        .sort("since")
        .with_columns(changed=pl.col(column) != pl.col(column).shift(1))
    )
    picked = rows.filter(
        pl.col("changed").fill_null(True)
        & (pl.col("since") > lo)
        & (pl.col("since") <= hi)
    )
    return [f"{d.isoformat()}" for d in picked["since"]]


def main() -> int:
    tax = pl.read_csv(config.OUT_DIR / "tables" / "wob_taxes.csv", try_parse_dates=True)
    rows = []
    for country in EURO_AREA:
        for fuel, excise_col, vat_col in (
            ("Benzina", "excise_euro95", "vat_euro95"),
            ("Gasolio", "excise_diesel", "vat_diesel"),
        ):
            pre = [
                level(tax, country, excise_col, PRE_FROM),
                level(tax, country, excise_col, CAP_EVE),
            ]
            post = [
                level(tax, country, excise_col, CAP_EVE),
                level(tax, country, excise_col, LAST),
            ]
            rows.append(
                {
                    "country": country,
                    "fuel": fuel,
                    "excise_on_pre_start": pre[0],
                    "excise_on_cap_eve": pre[1],
                    "excise_on_last_day": post[1],
                    "excise_change_in_pre_period": (
                        (pre[1] - pre[0]) if None not in pre else None
                    ),
                    "excise_change_in_cap_window": (
                        (post[1] - post[0]) if None not in post else None
                    ),
                    "excise_change_dates": "; ".join(
                        changes(tax, country, excise_col, dt.date(2026, 7, 5), LAST)
                    ),
                    "vat_on_cap_eve": level(tax, country, vat_col, CAP_EVE),
                    "vat_change_dates": "; ".join(
                        changes(tax, country, vat_col, dt.date(2026, 7, 5), LAST)
                    ),
                }
            )
    screen = pl.DataFrame(rows).with_columns(
        taxes_unchanged=(
            pl.col("excise_change_in_pre_period").fill_null(0.0).abs() < 1e-9
        )
        & (pl.col("excise_change_in_cap_window").fill_null(0.0).abs() < 1e-9)
        & (pl.col("vat_change_dates") == "")
    )
    out = config._REPO_ROOT / "revision" / "v3" / "facts" / "w0b" / "d13_tax_screen.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    screen.write_csv(out)
    pl.Config.set_tbl_rows(60)
    pl.Config.set_tbl_width_chars(200)
    pl.Config.set_fmt_str_lengths(60)
    print(
        screen.select(
            "country",
            "fuel",
            "excise_on_pre_start",
            "excise_on_cap_eve",
            "excise_on_last_day",
            "excise_change_dates",
            "vat_change_dates",
            "taxes_unchanged",
        )
    )
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
