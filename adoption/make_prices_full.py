"""Concatenate the H1-2026 MIMIT archive with the H2 MongoDB cache.

Builds ``data/prices_full_2026.parquet`` = prices_archive (Jan-Jun, from
``build_archive_prices.py``) + prices_raw (Jul-Nov cache), the input the
adoption pipeline reads (``config.PRICES_PARQUET``) since decision D6.

One row per (extract date, station, fuel, service type): ``is_self`` is
True for the self-service price of a station and False for the served one.

Usage (repository root): uv run python -I adoption/make_prices_full.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

KEY = ["id_impianto", "date", "fuel", "is_self"]


def stack(arch: pl.DataFrame, raw: pl.DataFrame) -> pl.DataFrame:
    """The two extracts in one frame; fails on a schema mismatch, an overlap
    of the date ranges or a duplicate key."""
    if arch.schema != raw.schema:
        raise ValueError(f"schema mismatch\n{arch.schema}\n{raw.schema}")
    if arch["date"].max() >= raw["date"].min():
        raise ValueError(
            f"date ranges overlap ({arch['date'].max()} >= {raw['date'].min()})"
        )
    full = pl.concat([arch, raw.select(*arch.columns)], how="vertical").sort(*KEY)
    dup = full.group_by(KEY).len().filter(pl.col("len") > 1)
    if dup.height:
        raise ValueError(f"{dup.height} duplicate keys after concat")
    return full


def main() -> int:
    full = stack(pl.read_parquet(config.PRICES_ARCHIVE), pl.read_parquet(config.PRICES_RAW))
    full.write_parquet(config.PRICES_PARQUET)
    print(
        f"wrote {config.PRICES_PARQUET}: {full.height:,} rows, "
        f"{full['date'].min()} .. {full['date'].max()}, "
        f"{full['date'].n_unique()} extract days, "
        f"{full['id_impianto'].n_unique():,} stations"
    )
    print(full.group_by("is_self", "fuel").len().sort("is_self", "fuel"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
