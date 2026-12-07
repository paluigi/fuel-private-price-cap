"""Fetch the daily price extract from MongoDB into the parquet cache.

One row per (extract date, station, fuel, service type): ``is_self`` is
True for the self-service price of a station and False for the served one.
Only Benzina and Gasolio are fetched. The query is run per service type,
so that it uses the collection's index on (isSelf, descCarburante, date).

Usage (repository root):

    uv run python -I adoption/mongo_refresh_incremental.py
        appends the days after the last cached one, up to the end of the
        data window (config.MACRO_TO)

    uv run python -I adoption/mongo_refresh_incremental.py \\
        --from 2026-07-01 --to 2026-11-30 --replace
        rebuilds the cache from the given range: the cached rows of those
        days are discarded, the fetched rows are written

Without ``--replace`` the fetched rows are merged into the cache and win
on a duplicate key.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import sys
import time
from pathlib import Path

import polars as pl
from dotenv import load_dotenv
from pymongo import MongoClient

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, str(REPO / "adoption"))
load_dotenv(os.path.join(REPO, ".env"))

from fuel_price_cap import config as src_config  # noqa: E402
from fuel_price_cap.data import PRICES_PROJECT  # noqa: E402
import config  # noqa: E402

PARQUET = config.PRICES_RAW
WINDOW_DAYS = 10
# a key repeated across documents keeps its last row, as in the earlier
# increments of the cache
KEY = ["date", "id_impianto", "fuel", "is_self", "prezzo"]


def fetch(coll, lo: dt.date, hi: dt.date, is_self: bool) -> pl.DataFrame:
    """Rows of one extract-date window for one service type."""
    pipe = [
        {
            "$match": {
                "isSelf": int(is_self),
                "descCarburante": {"$in": list(src_config.FUELS)},
                "date": {"$gte": lo.isoformat(), "$lte": hi.isoformat()},
            }
        },
        {"$project": PRICES_PROJECT},
    ]
    docs = list(coll.aggregate(pipe, allowDiskUse=True))
    if not docs:
        return pl.DataFrame(schema=RAW)
    return pl.DataFrame(docs, schema=RAW).select(
        pl.col("idImpianto").alias("id_impianto"),
        pl.col("date").str.to_date("%Y-%m-%d", strict=False),
        pl.col("descCarburante").alias("fuel"),
        pl.lit(is_self).alias("is_self"),
        pl.col("prezzo"),
        pl.col("dtComu").alias("dt_comu"),
    )


RAW = {
    "idImpianto": pl.Int64,
    "date": pl.String,
    "descCarburante": pl.String,
    "prezzo": pl.Float64,
    "dtComu": pl.String,
}


def fetch_range(coll, lo: dt.date, hi: dt.date) -> pl.DataFrame:
    frames = []
    d = lo
    while d <= hi:
        nxt = min(d + dt.timedelta(days=WINDOW_DAYS - 1), hi)
        t0 = time.time()
        for is_self in (True, False):
            frames.append(fetch(coll, d, nxt, is_self))
        print(f"  {d} .. {nxt}: {frames[-1].height + frames[-2].height:,} rows "
              f"({time.time() - t0:.0f}s)", flush=True)
        d = nxt + dt.timedelta(days=1)
    return pl.concat(frames)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="from_day", type=dt.date.fromisoformat,
                    help="first extract date to fetch (default: the day after the cache)")
    ap.add_argument("--to", dest="to_day", type=dt.date.fromisoformat,
                    help=f"last extract date to fetch (default: {config.MACRO_TO})")
    ap.add_argument("--replace", action="store_true",
                    help="discard the cached rows of the fetched days before writing")
    ap.add_argument("--out", type=Path, default=PARQUET,
                    help="cache file to update (default: data/prices_raw.parquet); a "
                         "new file is created when it does not exist")
    args = ap.parse_args(argv)

    cache: Path = args.out
    if not cache.exists() and not (args.from_day and args.to_day):
        print(f"ERROR: {cache} does not exist; give --from and --to", file=sys.stderr)
        return 2
    old = pl.read_parquet(cache) if cache.exists() else pl.DataFrame(schema=SCHEMA)
    if old.height and "is_self" not in old.columns:
        print(f"ERROR: {cache} has no is_self column (the layout of the second "
              "version); rebuild it with --from and --to", file=sys.stderr)
        return 2
    lo = args.from_day
    if lo is None:
        lo = old["date"].max() + dt.timedelta(days=1)
    hi = args.to_day or config.MACRO_TO
    if hi < lo:
        print(f"nothing to fetch: the cache ends on {old['date'].max()}, "
              f"the data window on {hi}")
        return 0

    client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=15_000)
    coll = client[src_config.DB_NAME]["prices"]
    print(f"cache: {old.height:,} rows"
          + (f", {old['date'].min()} .. {old['date'].max()}" if old.height else "")
          + f" | fetching {lo} .. {hi}", flush=True)
    new = fetch_range(coll, lo, hi)
    print(f"fetched: {new.height:,} rows, {new['date'].min()} .. {new['date'].max()}")

    bad_date = new.filter(pl.col("date").is_null()).height
    bad_price = new.filter(
        pl.col("prezzo").is_null() | (pl.col("prezzo") <= 0) | (pl.col("prezzo") > 5)
    )
    print(f"rows without a date: {bad_date}; rows with prezzo null, <= 0 or > 5: "
          f"{bad_price.height:,} ({bad_price['id_impianto'].n_unique():,} stations)")
    new = new.filter(pl.col("date").is_not_null() & pl.col("prezzo").is_not_null()
                     & (pl.col("prezzo") > 0))
    if new.height == 0:
        print("no rows fetched: cache unchanged")
        return 0

    if args.replace:
        kept = old.filter((pl.col("date") < lo) | (pl.col("date") > hi))
        print(f"--replace: {kept.height:,} cached rows outside {lo} .. {hi} are kept")
        kept = kept.select(*SCHEMA.keys())
    else:
        kept = old.select(*SCHEMA.keys())
    comb = (
        pl.concat([kept, new.select(*SCHEMA.keys())], how="vertical")
        .unique(subset=KEY, keep="last")
        .sort(["date", "id_impianto", "fuel", "is_self"])
    )
    comb.write_parquet(cache)
    print(f"wrote {cache}: {comb.height:,} rows, {comb['date'].min()} .. "
          f"{comb['date'].max()}, {comb['date'].n_unique()} extract days, "
          f"{comb['id_impianto'].n_unique():,} stations")
    print(comb.group_by("is_self", "fuel").len().sort("is_self", "fuel"))
    return 0


SCHEMA = {
    "id_impianto": pl.Int64,
    "date": pl.Date,
    "fuel": pl.String,
    "is_self": pl.Boolean,
    "prezzo": pl.Float64,
    "dt_comu": pl.String,
}

if __name__ == "__main__":
    raise SystemExit(main())
