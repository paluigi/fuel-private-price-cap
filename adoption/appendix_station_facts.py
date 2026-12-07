"""Three facts of appendix F (the station level) on the roadside stations
and their self-service prices; the definitions are the W6 notes of
revision/decision_log.md.

1. Prices by brand group: on three days, the stations at each exact price,
   in bins of half a cent per litre around the cutoff of the day.
2. The event study to the end of each window: unit fixed effects, one
   coefficient per day of the cap (the eve is the reference), standard
   errors clustered by operator; by fuel, for every roadside unit and by
   brand group. A coefficient is the change since the eve of the share of
   the units below the cutoff.
3. The pass-through of the step of 28 October with an interval: the mean
   change of the price since the eve at days 0, 1, 3 and 7, with a 95 per
   cent interval (standard errors clustered by operator), by brand group
   and for every station.
4. The most frequent diesel price of each brand group on every day of
   October, and the share of the stations of the group at it.

Reads (results folder): tables/station_day_prices.parquet,
    tables/adoption_panel.parquet, tables/adoption_panel_extended.parquet,
    tables/station_covariates.parquet, tables/station_groups.csv
Writes: tables/hist_brand.csv, tables/event_study.csv,
    tables/pass_through_interval.csv, tables/diesel_mode_by_brand.csv,
    appendix_station_facts.txt

Usage (repository root):
    FUEL_OUTPUT=<folder> uv run python adoption/appendix_station_facts.py
"""

import datetime as dt
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

TAB = config.OUT_DIR / "tables"
FUEL_EN = {"Benzina": "petrol", "Gasolio": "diesel"}
PETROL, DIESEL = "Benzina", "Gasolio"
LEADER = "Eni"
BRANDS = ["Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands"]
EVERY = "All stations"
HISTOGRAM_DAYS = [dt.date(2026, 9, 29), dt.date(2026, 10, 6), dt.date(2026, 10, 27)]
BELOW, ABOVE, BIN = 12.0, 8.0, 0.5  # cents per litre around the cutoff
STEP_DAY = config.GASOLIO_TAX_CUT
HORIZONS = [0, 1, 3, 7]
LEVEL = norm.ppf(0.975)


def stations() -> pl.DataFrame:
    """The roadside stations with their brand group and their operator."""
    groups = pl.read_csv(TAB / "station_groups.csv").filter(
        pl.col("tipo_impianto") == config.ROADSIDE_TYPE
    )
    operators = pl.read_parquet(
        config.STATION_STATIC, columns=["id_impianto", "gestore"]
    )
    labelled = groups.join(operators, on="id_impianto", how="left").select(
        "id_impianto",
        "brand",
        # a station without an operator is a cluster of its own
        pl.col("gestore").fill_null(pl.format("station {}", pl.col("id_impianto"))),
    )
    return labelled.with_columns(pl.col("gestore").cast(pl.Categorical))


def share_below(counts: pl.DataFrame) -> pl.DataFrame:
    """The share of a brand group's stations in every bin."""
    return counts.with_columns(
        share=pl.col("stations")
        / pl.col("stations").sum().over("date", "fuel", "brand")
    )


def histograms(roadside: pl.DataFrame) -> pl.DataFrame:
    """The stations at each price, in half-cent bins from the cutoff."""
    prices = (
        pl.scan_parquet(config.STATION_DAY)
        .filter(pl.col("is_self"), pl.col("date").is_in(HISTOGRAM_DAYS))
        .select("date", "fuel", "id_impianto", "prezzo", "cap_threshold")
        .collect()
        .join(roadside, on="id_impianto", how="inner")
        .with_columns(
            pl.col("fuel").replace_strict(FUEL_EN),
            below_c=(pl.col("cap_threshold") - pl.col("prezzo")) * 100,
        )
        .filter((pl.col("below_c") >= -ABOVE) & (pl.col("below_c") < BELOW))
        .with_columns(offset_cl=(pl.col("below_c") / BIN).floor() * BIN)
        .group_by("date", "fuel", "brand", "offset_cl")
        .agg(pl.len().alias("stations"))
    )
    return share_below(prices).sort("fuel", "date", "brand", "offset_cl")


def modal_prices(roadside: pl.DataFrame) -> pl.DataFrame:
    """The most frequent self-service diesel price of each brand group on
    each day of October, and the share of the stations of the group at it."""
    first = config.OCTOBER_TO.replace(day=1)
    days = [first + dt.timedelta(days=n) for n in range(config.OCTOBER_TO.day)]
    prices = (
        pl.scan_parquet(config.STATION_DAY)
        .filter(
            pl.col("is_self"),
            pl.col("fuel") == DIESEL,
            pl.col("date").is_in(days),
        )
        .select("date", "id_impianto", "prezzo")
        .collect()
        .join(roadside, on="id_impianto", how="inner")
    )
    counts = (
        prices.group_by("date", "brand", "prezzo")
        .agg(pl.col("id_impianto").n_unique().alias("at_price"))
        .with_columns(
            share=pl.col("at_price") / pl.col("at_price").sum().over("date", "brand")
        )
    )
    # a tie between two prices goes to the higher one
    ranked = counts.sort(
        "date", "brand", "at_price", "prezzo", descending=[False, False, True, True]
    )
    return ranked.group_by("date", "brand", maintain_order=True).agg(
        pl.col("prezzo").first().alias("mode"),
        pl.col("at_price").first().alias("stations_at_mode"),
        pl.col("at_price").sum().alias("stations"),
        pl.col("share").first().alias("share_at_mode"),
    )


def balanced_panel(window: str, roadside: pl.DataFrame) -> pl.DataFrame:
    """The units with a price on the eve and on every day of the window."""
    end = config.MICRO_TO_EXTENDED if window == "extended" else config.MICRO_TO
    length = (end - config.CAP_DATE).days + 2  # the eve and every day of the cap
    name = (
        "adoption_panel_extended.parquet"
        if window == "extended"
        else "adoption_panel.parquet"
    )
    panel = (
        pl.scan_parquet(TAB / name)
        .filter(
            (pl.col("tipo_impianto") == config.ROADSIDE_TYPE)
            & (pl.col("days_since_cap") >= -1)
            & (pl.col("days_since_cap") <= length - 2)
        )
        .select("id_impianto", "fuel", "days_since_cap", "at_cap")
        .collect()
        .join(roadside, on="id_impianto", how="inner")
        .with_columns(unit=pl.concat_str([pl.col("id_impianto"), pl.col("fuel")]))
    )
    return (
        panel.group_by("unit")
        .agg(
            pl.col("fuel").first(),
            pl.col("brand").first(),
            pl.col("gestore").first(),
            pl.len().alias("rows"),
            pl.col("at_cap").is_null().sum().alias("nulls"),
            pl.col("at_cap").sort_by("days_since_cap").alias("at_cap"),
        )
        .filter((pl.col("rows") == length) & (pl.col("nulls") == 0))
        .with_columns(pl.col("fuel").replace_strict(FUEL_EN))
    )


def event_study(y: np.ndarray, cluster: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The coefficients of one dummy per day (the first day is the
    reference) with unit fixed effects, and their standard errors clustered
    as `cluster` says.

    With one row per unit and day, the within transformation of the
    dummies has a known form, so the coefficients and the sandwich
    variance are computed without forming the design matrix.
    """
    units, days = y.shape
    mean_unit = y.mean(axis=1, keepdims=True)
    cross = (y[:, 1:] - mean_unit).sum(axis=0)
    beta = (cross + cross.sum()) / units
    alpha = mean_unit[:, 0] - beta.sum() / days
    residual = y - alpha[:, None]
    residual[:, 1:] -= beta[None, :]
    tilted = residual - residual.mean(axis=1, keepdims=True)
    groups = int(cluster.max()) + 1
    scores = np.zeros((groups, days - 1))
    np.add.at(scores, cluster, tilted[:, 1:])
    bread_inverse = (np.eye(days - 1) + np.ones((days - 1, days - 1))) / units
    variance = bread_inverse @ (scores.T @ scores) @ bread_inverse
    return beta, np.sqrt(np.diag(variance) * groups / (groups - 1))


def event_studies(roadside: pl.DataFrame) -> pl.DataFrame:
    """The event study of every window, fuel and group of brand."""
    results = []
    for window in ("headline", "extended"):
        panel = balanced_panel(window, roadside)
        for fuel in ("petrol", "diesel"):
            for brand in BRANDS + [EVERY]:
                frame = panel.filter(
                    (pl.col("fuel") == fuel)
                    & ((pl.col("brand") == brand) | (brand == EVERY))
                )
                at_cap = np.array(frame["at_cap"].to_list(), dtype=float)
                codes = frame["gestore"].cast(pl.Categorical).to_physical().to_numpy()
                _, cluster = np.unique(codes, return_inverse=True)
                beta, se = event_study(at_cap, cluster)
                results.append(
                    pl.DataFrame(
                        {
                            "window": window,
                            "fuel": fuel,
                            "brand": brand,
                            "day": np.arange(beta.size),
                            "estimate": beta,
                            "std_error": se,
                            "units": at_cap.shape[0],
                            "operators": int(cluster.max()) + 1,
                        }
                    )
                )
    return pl.concat(results)


def clustered_mean(change: np.ndarray, cluster: np.ndarray) -> tuple[float, float]:
    """The mean of `change` and its standard error, clustered as `cluster`."""
    mean = float(change.mean())
    total = np.zeros(int(cluster.max()) + 1)
    np.add.at(total, cluster, change - mean)
    groups = total.size
    variance = float(total @ total) * groups / (groups - 1) / change.size**2
    # the regression of the change on a constant only: the same mean and
    # the same clustered variance as its coefficient
    return mean, float(np.sqrt(variance))


def pass_through(roadside: pl.DataFrame) -> pl.DataFrame:
    """The change of the price since the eve of the step of 28 October, at
    every horizon, with its interval."""
    gross = (
        100
        * config.VAT
        * (  # signed: a cut is negative
            pl.read_csv(TAB / "excise_steps.csv")
            .with_columns(pl.col("date").str.to_date())
            .filter(pl.col("date") == STEP_DAY, pl.col("fuel") == "diesel")
            .item(0, "change_eur_l")
        )
    )
    eve_day = STEP_DAY - dt.timedelta(days=1)
    days = [STEP_DAY + dt.timedelta(days=h) for h in HORIZONS]
    names = {
        str(day): f"day_{h}"
        for h, day in zip([-1] + HORIZONS, [eve_day] + days, strict=True)
    }
    prices = (
        pl.scan_parquet(config.STATION_DAY)
        .filter(pl.col("is_self"), pl.col("date").is_in([eve_day] + days))
        .select("date", "fuel", "id_impianto", "prezzo")
        .collect()
        .join(roadside, on="id_impianto", how="inner")
        .with_columns(pl.col("fuel").replace_strict(FUEL_EN))
        .pivot(
            on="date",
            index=["id_impianto", "fuel", "brand", "gestore"],
            values="prezzo",
        )
        .rename(names)
    )
    eve = pl.col("day_-1")
    results = []
    for horizon in HORIZONS:
        column = f"day_{horizon}"
        change = prices.with_columns(change_cl=100 * (pl.col(column) - eve)).drop_nulls(
            "change_cl"
        )
        for fuel in ("petrol", "diesel"):
            for brand in BRANDS + [EVERY]:
                frame = change.filter(
                    (pl.col("fuel") == fuel)
                    & ((pl.col("brand") == brand) | (brand == EVERY))
                )
                values = frame["change_cl"].to_numpy()
                operators = (
                    frame["gestore"].cast(pl.Categorical).to_physical().to_numpy()
                )
                _, cluster = np.unique(operators, return_inverse=True)
                mean, se = clustered_mean(values, cluster)
                results.append(
                    {
                        "date": STEP_DAY,
                        "horizon": horizon,
                        "fuel": fuel,
                        "brand": brand,
                        "stations": values.size,
                        "change_cl": mean,
                        "std_error": se,
                        "low": mean - LEVEL * se,
                        "high": mean + LEVEL * se,
                        # a cut has a negative gross change: the bounds
                        # of the ratio are the smaller and the larger one
                        "pass_through": mean / gross,
                        "pass_through_low": min(
                            (mean - LEVEL * se) / gross, (mean + LEVEL * se) / gross
                        ),
                        "pass_through_high": max(
                            (mean - LEVEL * se) / gross, (mean + LEVEL * se) / gross
                        ),
                    }
                )
    frame = pl.DataFrame(results)
    return frame.with_columns(gross_change_cl=gross)


def main() -> None:
    roadside = stations()
    hist = histograms(roadside)
    hist.write_csv(TAB / "hist_brand.csv")
    studies = event_studies(roadside)
    studies.write_csv(TAB / "event_study.csv")
    step = pass_through(roadside)
    step.write_csv(TAB / "pass_through_interval.csv")
    modes = modal_prices(roadside)
    modes.write_csv(TAB / "diesel_mode_by_brand.csv")
    # the runs of one price: the days on which the most frequent price stays
    runs = (
        modes.filter(pl.col("brand") == LEADER)
        .sort("date")
        .with_columns((pl.col("mode") != pl.col("mode").shift()).cum_sum().alias("run"))
        .group_by("run", maintain_order=True)
        .agg(
            pl.col("date").first().alias("first"),
            pl.col("date").last().alias("last"),
            pl.col("mode").first(),
            pl.col("share_at_mode").min().alias("low"),
            pl.col("share_at_mode").max().alias("high"),
        )
    )
    lines = [
        "== Stations at each price: bins of half a cent below the cutoff, three days "
        "==",
        f"{hist.height} rows; the largest share in one bin: {hist['share'].max():.3f}",
        "",
        "== Event study: the change since the eve of the share below the cutoff ==",
    ]
    for window in ("headline", "extended"):
        for brand in (EVERY,):
            for fuel in ("petrol", "diesel"):
                frame = studies.filter(
                    (pl.col("window") == window)
                    & (pl.col("brand") == brand)
                    & (pl.col("fuel") == fuel)
                ).sort("day")
                last = frame.row(-1, named=True)
                seventh = frame.row(7, named=True)
                lines.append(
                    f"{window} {fuel} {brand}: units {last['units']}, operators "
                    f"{last['operators']}; "
                    f"day 7 {seventh['estimate']:.3f} ({seventh['std_error']:.3f}); "
                    f"last day {last['day']} {last['estimate']:.3f} "
                    f"({last['std_error']:.3f})"
                )
    lines += [
        "",
        "== Pass-through of 28 October: mean change (standard error), pass-through ==",
    ]
    for row in (
        step.filter(pl.col("brand") == EVERY)
        .sort("fuel", "horizon")
        .iter_rows(named=True)
    ):
        lines.append(
            f"{row['fuel']:6s} day {row['horizon']}: {row['stations']} stations, "
            f"{row['change_cl']:+.2f} ({row['std_error']:.2f}) c/l, "
            f"pass-through {row['pass_through']:.2f} [{row['pass_through_low']:.2f}, "
            f"{row['pass_through_high']:.2f}]"
        )
    lines += ["", f"== Diesel: the most frequent price of {LEADER} by day =="]
    for row in runs.iter_rows(named=True):
        if row["first"] == row["last"]:
            span = f"{row['first']:%-d %b}"
        else:
            span = f"{row['first']:%-d %b} to {row['last']:%-d %b}"
        lines.append(
            f"{span}: {row['mode']:.3f} euro per litre, "
            f"{100 * row['low']:.0f} to {100 * row['high']:.0f} per cent "
            "of the stations"
        )
    (config.OUT_DIR / "appendix_station_facts.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
