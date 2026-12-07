"""Daily maximum pump prices of Belgium and Luxembourg, and the D13 test.

D13 §5 (``revision/v3/memos/D13_counterfactual_prereg.md``) makes the
refined-product appendix model conditional on the daily maximum prices of
Belgium and Luxembourg forming a clean daily series: no missing working
day in 2026, and a weekly mean within 1.0 c/l of the Bulletin's value in
at least 45 of the 48 weeks (Mondays 2026-01-05 to 2026-11-30). This
script downloads the two official series and runs that test before any
estimate; it estimates nothing.

Sources (accessed 2026-12-05; raw downloads cached in
``data/external/product_cost/``):

- **Belgium** — the FPS Economy official rates, as republished by Statbel
  (be.STAT), view "Officieel tarief van de aardolieproducten in euro,
  laatste 365 wijzigingen": one row per product and calendar day, the
  rate is valid from its own day (every day of the year carries a rate).
  The FPS Economy page states that the history of the official rate is
  at Statbel. ``BE_VIEW_URL`` below.
- **Luxembourg** — STATEC/LUSTAT, the national statistics portal's
  record of the maxima fixed by the ministry
  (``prix-carburants.eco.public.lu`` does not resolve as of the access
  date; the open-data portal data.public.lu holds monthly averages
  only). Dataflows ``DSD_PRIX_ESSENCE@DF_E5301`` "Maxima motor petrol
  prices" (SP95, SP98) and ``@DF_E5302`` "Maxima diesel prices" (DIE),
  one row per update date; a price stays in force between updates.
  ``LU_DATA_URL`` below.

Product match: Belgium publishes 95 RON as E10 and E5 — the Bulletin's
"euro-super 95" is matched to ``Benzine 95 RON E10`` (the common pump
product; the E5 variant is reported in the .md note) and diesel to
``Diesel B7``. Luxembourg sells Super 95 as E10 — matched to SP95, and
diesel to DIE.

Net prices use the Bulletin's own tax rows for the country
(``output/tables/wob_taxes.csv``, built by ``build_wob_series.py``):
net = gross / (1 + VAT) - excise / 1000, euro per litre, so the
comparison with the Bulletin is not driven by a tax-table difference.
Luxembourg's excise cut of 2026-07-01 is applied day by day.

Outputs:
  adoption/output/tables/product_cost_daily.csv    one row per country
                   (BE, LU), product (euro95, diesel) and calendar day of
                   2026 to 2026-11-30: the gross maximum price in force,
                   its update date, the VAT and excise used, the net
                   price, and ``price_covered`` (False on a day with no
                   published price in force — never interpolated).
  revision/v3/facts/w0b/d13_product_criterion.csv  the D13 §5 test, one
                   row per country and product.

Usage (repository root): uv run python -I adoption/build_product_cost.py [--refresh]
"""

from __future__ import annotations

import datetime as dt
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

CACHE_DIR = config.EXTERNAL_DIR / "product_cost"
FACTS_DIR = config._REPO_ROOT / "revision" / "v3" / "facts" / "w0b"

# be.STAT: "Officieel tarief van de aardolieproducten in euro, laatste 365 wijzigingen"
BE_VIEW_URL = (
    "https://bestat.statbel.fgov.be/bestat/api/views/"
    "f8d4c0ce-bec4-4f58-b2a2-4f6b8667ad24/result/CSV"
)
# LUSTAT SDMX REST: one dataflow per fuel, updates from 2025-12-01 so the
# first Bulletin week of 2026 (29 Dec - 4 Jan) is covered
LU_DATA_URL = (
    "https://lustat.statec.lu/rest/data/LU1,DSD_PRIX_ESSENCE@DF_{flow},1.0"
    "/all?startPeriod=2025-12-01&endPeriod=2026-11-30"
)
SDMX_CSV = "application/vnd.sdmx.data+csv;version=2.0"

RAW = {
    "be_rates": ("be_official_rates_365.csv", BE_VIEW_URL, {}),
    "lu_petrol": (
        "lustat_max_petrol_e5301.csv",
        LU_DATA_URL.format(flow="E5301"),
        {"Accept": SDMX_CSV},
    ),
    "lu_diesel": (
        "lustat_max_diesel_e5302.csv",
        LU_DATA_URL.format(flow="E5302"),
        {"Accept": SDMX_CSV},
    ),
}

# the Bulletin's "euro-super 95" / "automotive diesel" matched to the
# product labels of each source
BE_PRODUCTS = {
    "Benzine 95 RON E10 (€/L)": "euro95",
    "Diesel B7 (€/L)": "diesel",
}
LU_PRODUCTS = {"SP95": "euro95", "DIE": "diesel"}
SOURCE_PRODUCT = {
    ("BE", "euro95"): "Benzine 95 RON E10",
    ("BE", "diesel"): "Diesel B7",
    ("LU", "euro95"): "Super 95 (SP95)",
    ("LU", "diesel"): "Diesel (DIE)",
}
BULLETIN_NET_COL = {"euro95": "price_wo_tax_euro95", "diesel": "price_wo_tax_diesel"}
TAX_COLS = {
    "euro95": ("vat_euro95", "excise_euro95"),
    "diesel": ("vat_diesel", "excise_diesel"),
}
GRID_FROM = dt.date(2025, 12, 29)  # seven days before the first Bulletin Monday
GRID_TO = config.MACRO_TO
MONDAYS = (dt.date(2026, 1, 5), dt.date(2026, 11, 30))


def fetch(
    url: str,
    headers: dict[str, str] | None = None,
    attempts: int = 3,
    timeout: int = 60,
) -> bytes:
    """GET with retries; falls back to curl (urllib is blocked on some hosts)."""
    headers = {"User-Agent": "Mozilla/5.0", **(headers or {})}
    last_err: Exception | None = None
    for i in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = e
            print(f"  attempt {i}/{attempts} failed: {e}", flush=True)
    # curl fallback (different TLS/proxy stack)
    try:
        args = ["curl", "-sS", "-f", "-m", str(timeout)]
        for key, value in headers.items():
            args += ["-H", f"{key}: {value}"]
        out = subprocess.run(args + [url], capture_output=True, check=True)
        return out.stdout
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"  curl fallback failed: {e}", flush=True)
        raise RuntimeError(
            f"download failed after {attempts} attempts: {url}"
        ) from last_err or e


def download_raw(force: bool = False) -> dict[str, Path]:
    """Fetch the three files into data/external/product_cost/ (cached).

    Existing non-empty files are kept unless force=True (pass --refresh),
    as in build_oil_series.py.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for name, (filename, url, headers) in RAW.items():
        dest = CACHE_DIR / filename
        if force or not dest.exists() or dest.stat().st_size == 0:
            print(f"downloading {url} -> {dest}", flush=True)
            dest.write_bytes(fetch(url, headers))
        else:
            print(f"using existing {dest}", flush=True)
        paths[name] = dest
    return paths


def read_be_rates(path: Path) -> pl.DataFrame:
    """(date, product, gross price) from the be.STAT CSV: one row per
    product and day, the rate dated a day is the maximum price in force
    on that day (the rates are published every calendar day)."""
    # the date label is "01apr26": swap the Dutch month for its number
    be_months = {
        "jan": "01",
        "feb": "02",
        "mrt": "03",
        "apr": "04",
        "mei": "05",
        "jun": "06",
        "jul": "07",
        "aug": "08",
        "sep": "09",
        "okt": "10",
        "nov": "11",
        "dec": "12",
    }
    raw = pl.read_csv(path, infer_schema_length=0)
    out = (
        raw.rename(
            {
                "Dag": "date_raw",
                "Product": "product_raw",
                "Prijs incl. BTW": "gross_eur_per_l",
            }
        )
        .filter(pl.col("product_raw").is_in(list(BE_PRODUCTS)))
        .with_columns(
            product=pl.col("product_raw").replace_strict(BE_PRODUCTS),
            date=pl.col("date_raw").str.replace_many(be_months).str.to_date("%d%m%y"),
            gross_eur_per_l=pl.col("gross_eur_per_l").cast(pl.Float64, strict=False),
        )
        .select("date", "product", "gross_eur_per_l")
        .drop_nulls("gross_eur_per_l")
    )
    if out.height != out.unique(["date", "product"]).height:
        raise RuntimeError(f"duplicate (date, product) rows in {path.name}")
    return out


def read_lu_updates(path: Path) -> pl.DataFrame:
    """(date, product, gross price) update rows from one LUSTAT SDMX CSV:
    a price is in force from its date until the next update."""
    raw = pl.read_csv(path, infer_schema_length=0)
    out = (
        raw.filter(pl.col("MOTOR_ENERGY").is_in(list(LU_PRODUCTS)))
        .with_columns(
            product=pl.col("MOTOR_ENERGY").replace_strict(LU_PRODUCTS),
            date=pl.col("TIME_PERIOD").str.to_date("%Y-%m-%d"),
            gross_eur_per_l=pl.col("OBS_VALUE").cast(pl.Float64, strict=False),
        )
        .select("date", "product", "gross_eur_per_l")
        .drop_nulls("gross_eur_per_l")
        .sort("date")
    )
    if out.height != out.unique(["date", "product"]).height:
        raise RuntimeError(f"duplicate (date, product) rows in {path.name}")
    return out


def build_daily(be: pl.DataFrame, lu: pl.DataFrame) -> pl.DataFrame:
    """One row per country, product and day from GRID_FROM: the gross
    maximum price in force and the date of the price in force (Belgium:
    the rate dated that day; Luxembourg: the last update on or before
    it, carried over weekends and holidays)."""
    days = pl.date_range(GRID_FROM, GRID_TO, "1d", eager=True).alias("date").to_frame()
    grid = days.join(pl.DataFrame({"country": ["BE", "LU"]}), how="cross").join(
        pl.DataFrame({"product": ["euro95", "diesel"]}), how="cross"
    )
    belgium = (
        grid.filter(pl.col("country") == "BE")
        .join(be, on=["date", "product"], how="left")
        .with_columns(price_update_date=pl.col("date"))
    )
    luxembourg = grid.filter(pl.col("country") == "LU").join_asof(
        lu.rename({"date": "price_update_date"}),
        left_on="date",
        right_on="price_update_date",
        by="product",
        strategy="backward",
        check_sortedness=False,
    )
    return pl.concat([belgium.select(luxembourg.columns), luxembourg]).sort(
        "country", "product", "date"
    )


def attach_taxes(daily: pl.DataFrame) -> pl.DataFrame:
    """Adds the VAT and excise in force on each day, read from the
    Bulletin's tax table (last level dated on or before the day, per
    fuel; a row that records only the other fuel's change is skipped)."""
    taxes = pl.read_csv(
        config.OUT_DIR / "tables" / "wob_taxes.csv", infer_schema_length=0
    ).with_columns(pl.col("since").str.to_date("%Y-%m-%d"))
    parts = []
    for product, (vat_col, excise_col) in TAX_COLS.items():
        vat = (
            taxes.select(
                "country",
                pl.col("since").alias("tax_date"),
                pl.col(vat_col).cast(pl.Float64, strict=False).alias("vat_percent"),
            )
            .drop_nulls("vat_percent")
            .sort("tax_date")
        )
        excise = (
            taxes.select(
                "country",
                pl.col("since").alias("tax_date"),
                pl.col(excise_col)
                .cast(pl.Float64, strict=False)
                .alias("excise_per_1000l"),
            )
            .drop_nulls("excise_per_1000l")
            .sort("tax_date")
        )
        parts.append(
            daily.filter(pl.col("product") == product)
            .sort("date")
            .join_asof(
                vat,
                left_on="date",
                right_on="tax_date",
                by="country",
                strategy="backward",
                check_sortedness=False,
            )
            .drop("tax_date")
            .join_asof(
                excise,
                left_on="date",
                right_on="tax_date",
                by="country",
                strategy="backward",
                check_sortedness=False,
            )
            .drop("tax_date")
        )
    out = pl.concat(parts).sort("country", "product", "date")
    return out.with_columns(
        net_eur_per_l=pl.col("gross_eur_per_l") / (1 + pl.col("vat_percent") / 100)
        - pl.col("excise_per_1000l") / 1000,
        price_covered=pl.col("gross_eur_per_l").is_not_null(),
    )


def d13_criterion(daily: pl.DataFrame) -> pl.DataFrame:
    """The two D13 §5 conditions per country and product.

    The "weekly mean" of a Bulletin Monday T is the mean of the daily
    net maximum prices in force from T-7 to T-1; a week counts only if
    all seven days have a price in force. Differences in c/l.
    """
    bulletin = (
        pl.read_csv(config.OUT_DIR / "tables" / "wob_weekly.csv", infer_schema_length=0)
        .with_columns(
            pl.col("date").str.slice(0, 10).str.to_date("%Y-%m-%d").alias("monday")
        )
        .filter(
            pl.col("country").is_in(["BE", "LU"])
            & pl.col("monday").is_between(*MONDAYS)
        )
    )
    # a day belongs to the week whose Bulletin Monday follows it
    weeks = (
        daily.filter(pl.col("price_covered"))
        .with_columns(
            monday=pl.col("date") + pl.duration(days=8 - pl.col("date").dt.weekday())
        )
        .group_by("country", "product", "monday")
        .agg(n_days=pl.len(), net_week_mean=pl.col("net_eur_per_l").mean())
        .filter((pl.col("n_days") == 7) & pl.col("monday").is_between(*MONDAYS))
    )
    rows = []
    for country in ("BE", "LU"):
        for product in ("euro95", "diesel"):
            week = (
                weeks.filter(
                    (pl.col("country") == country) & (pl.col("product") == product)
                )
                .join(
                    bulletin.select(
                        "monday",
                        "country",
                        pl.col(BULLETIN_NET_COL[product])
                        .cast(pl.Float64)
                        .alias("bulletin_net"),
                    ),
                    on=["monday", "country"],
                    how="left",
                )
                .with_columns(
                    diff_cl=(pl.col("net_week_mean") - pl.col("bulletin_net")) * 100
                )
                .sort("monday")
            )
            pairs: list[tuple[dt.date, float]] = list(
                week.select("monday", "diff_cl").iter_rows()
            )
            if any(x is None for _, x in pairs):
                raise RuntimeError(
                    f"missing Bulletin net value for {country} {product}"
                )
            beyond = [(m, x) for m, x in pairs if abs(x) > 1.0]
            working = daily.filter(
                (pl.col("country") == country)
                & (pl.col("product") == product)
                & (pl.col("date") >= dt.date(2026, 1, 1))
                & (pl.col("date").dt.weekday() <= 5)
            )
            rows.append(
                {
                    "country": country,
                    "product": product,
                    "source_product": SOURCE_PRODUCT[(country, product)],
                    "working_days_2026": working.height,
                    "working_days_without_price": working.filter(
                        pl.col("gross_eur_per_l").is_null()
                    ).height,
                    "weeks_complete": len(pairs),
                    "weeks_within_1cl": sum(abs(x) <= 1.0 for _, x in pairs),
                    "mean_abs_diff_cl": sum(abs(x) for _, x in pairs) / len(pairs),
                    "max_abs_diff_cl": max(abs(x) for _, x in pairs),
                    "weeks_beyond_1cl": "; ".join(
                        f"{m.isoformat()}:{x:+.2f}" for m, x in beyond
                    ),
                    "criterion_daily_ok": working.filter(
                        pl.col("gross_eur_per_l").is_null()
                    ).height
                    == 0,
                    "criterion_weekly_ok": sum(abs(x) <= 1.0 for _, x in pairs) >= 45,
                    "criterion_met": (
                        working.filter(pl.col("gross_eur_per_l").is_null()).height == 0
                        and sum(abs(x) <= 1.0 for _, x in pairs) >= 45
                    ),
                }
            )
    return pl.DataFrame(rows)


def main() -> None:
    force = "--refresh" in sys.argv
    raw = download_raw(force=force)
    be = read_be_rates(raw["be_rates"])
    lu = pl.concat(
        [read_lu_updates(raw["lu_petrol"]), read_lu_updates(raw["lu_diesel"])]
    )
    if lu["date"].min() > GRID_FROM or be["date"].min() > GRID_FROM:
        raise RuntimeError("raw series do not reach back to the first test week")
    daily = attach_taxes(build_daily(be, lu)).sort("country", "product", "date")
    table = daily.filter(pl.col("date") >= dt.date(2026, 1, 1))
    table.write_csv(config.OUT_DIR / "tables" / "product_cost_daily.csv")

    criterion = d13_criterion(daily)
    FACTS_DIR.mkdir(parents=True, exist_ok=True)
    criterion.write_csv(FACTS_DIR / "d13_product_criterion.csv")

    for country in ("BE", "LU"):
        part = table.filter(pl.col("country") == country)
        uncovered = part.filter(~pl.col("price_covered")).height
        print(
            f"{country}: {part.height} rows "
            f"{part['date'].min()} .. {part['date'].max()}, "
            f"days without a published price: {uncovered}"
        )
        for product in ("euro95", "diesel"):
            prod = part.filter(pl.col("product") == product)
            prod = prod.drop_nulls("gross_eur_per_l")
            print(
                f"  {product} ({SOURCE_PRODUCT[(country, product)]}): "
                f"{prod.height} priced days, "
                f"last price {prod['gross_eur_per_l'][-1]:.3f} on {prod['date'][-1]}"
            )
    pl.Config.set_tbl_width_chars(200)
    print(
        criterion.select(
            "country",
            "product",
            "working_days_without_price",
            "weeks_complete",
            "weeks_within_1cl",
            "mean_abs_diff_cl",
            "max_abs_diff_cl",
            "criterion_daily_ok",
            "criterion_weekly_ok",
            "criterion_met",
        )
    )
    print(f"wrote {config.OUT_DIR / 'tables' / 'product_cost_daily.csv'}")
    print(f"wrote {FACTS_DIR / 'd13_product_criterion.csv'}")


if __name__ == "__main__":
    main()
