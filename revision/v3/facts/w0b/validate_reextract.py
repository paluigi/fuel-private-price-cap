"""Validate the re-extracted price cache against the second version's cache.

The cache now holds both service types; restricted to the self-service
rows and to the extract days of the earlier cache (1 July - 5 November),
it must equal that cache row for row: the rebuilt data are the same
observations plus the served prices and the days to 30 November.

Usage (repository root):
    uv run python -I revision/v3/facts/w0b/validate_reextract.py \
        data/v2_backup/prices_raw.parquet data/prices_raw_new.parquet
Exit status 0 when the two agree.
"""

from __future__ import annotations

import sys

import polars as pl

old_path, new_path = sys.argv[1], sys.argv[2]
old = pl.read_parquet(old_path)
new = pl.read_parquet(new_path)
print(f"earlier cache: {old.height:,} rows, {old['date'].min()} .. {old['date'].max()}")
print(f"rebuilt cache: {new.height:,} rows, {new['date'].min()} .. {new['date'].max()}")

KEY = ["date", "id_impianto", "fuel", "prezzo", "dt_comu"]
scope = new.filter(pl.col("is_self") & (pl.col("date") <= old["date"].max())).drop("is_self")
old_u, new_u = old.unique(KEY), scope.unique(KEY)
only_old = old_u.join(new_u, on=KEY, how="anti")
only_new = new_u.join(old_u, on=KEY, how="anti")
print(f"self-service rows up to {old['date'].max()}: rebuilt {scope.height:,}, "
      f"earlier {old.height:,}; distinct {new_u.height:,} against {old_u.height:,}")
print(f"rows only in the earlier cache: {only_old.height:,}; only in the rebuilt one: "
      f"{only_new.height:,}")
if only_old.height or only_new.height:
    print(only_old.head(5))
    print(only_new.head(5))

# duplicates of the key the cache keeps one row of
dup = scope.group_by("date", "id_impianto", "fuel", "prezzo").len().filter(pl.col("len") > 1)
print(f"keys (date, station, fuel, prezzo) with several communications: {dup.height:,}")
print(new.group_by("date").agg(pl.len().alias("rows"), pl.col("id_impianto").n_unique().alias("stations"))
      .filter((pl.col("rows") < 60_000) | (pl.col("date") == pl.col("date").max()))
      .sort("date"))
ok = not only_old.height and not only_new.height
print("the rebuilt cache reproduces the earlier one" if ok else "DIFFERENCES")
sys.exit(0 if ok else 1)
