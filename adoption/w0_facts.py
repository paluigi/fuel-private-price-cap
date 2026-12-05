"""W0 fact checks on the v2 data (self-service extract, all stations).

Answers, from the registry, the questions the reviews left open:
 1. brand-by-day mean and modal prices 27 Sep - 5 Nov: the diesel level of
    each brand group (Eni at 2.19 against the followers near 2.259?);
 2. the petrol mass just above the ceiling (2.000-2.009) and where the
    three-decimal prices sit by brand (which price is the focal one);
 3. how Table 9's two-decimal endings relate to the three-decimal masses
    and what its denominator is;
 4. motorway stations: how many, and their price fall against roadside;
 5. the null covariates behind the unrecorded listwise deletions of the
    duration models (39,425 units in the table, 39,279 fitted);
 6. station-day counts for the windows quoted in the paper.

Inputs: the v2 intermediates in adoption/output/tables and data/.
Outputs: revision/v3/facts/w0_*.csv and a console summary.
Run from the repository root: uv run python -I adoption/w0_facts.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402
from analysis_decomposition import GROUPS  # noqa: E402

FACTS = config._REPO_ROOT / "revision" / "v3" / "facts"
FROM = pl.date(2026, 9, 27)
TO = pl.date(2026, 11, 5)
GROUP_ORDER = ["Eni", "Q8", "Api-Ip", "Esso", "Tamoil", "Other brands", "White pumps"]


def roadside_cap_window() -> pl.DataFrame:
    """Effective prices 27 Sep - 5 Nov with brand group, roadside only."""
    p = pl.read_parquet(
        config.STATION_DAY, columns=["date", "fuel", "id_impianto", "prezzo"],
    ).filter(pl.col("date").is_between(FROM, TO))
    cov = pl.read_parquet(
        config.STATION_STATIC, columns=["id_impianto", "bandiera"],
    )
    return (
        p.join(cov, on="id_impianto", how="inner")
        .with_columns(group=pl.col("bandiera").replace_strict(GROUPS, default="Other brands"))
        .drop("bandiera")
    )


def brand_day(df: pl.DataFrame) -> None:
    counts = (
        df.group_by("date", "fuel", "group", "prezzo").len()
        .sort("date", "fuel", "group", "len", descending=[False, False, False, True])
    )
    mode = counts.group_by("date", "fuel", "group", maintain_order=True).agg(
        modal_price=pl.col("prezzo").first(),
        share_at_mode=(100 * pl.col("len").first() / pl.col("len").sum()).round(2),
    )
    out = (
        df.group_by("date", "fuel", "group")
        .agg(n=pl.len(), mean=pl.col("prezzo").mean())
        .join(mode, on=["date", "fuel", "group"], how="left")
        .with_columns(
            mean=pl.col("mean").round(4),
            group=pl.col("group").cast(pl.Enum(GROUP_ORDER)),
        )
        .sort("fuel", "date", "group")
        .select("date", "fuel", "group", "n", "mean", "modal_price", "share_at_mode")
    )
    out.write_csv(FACTS / "w0_brand_day_prices.csv")

    print("== 1. Diesel by brand group: mean price on selected days ==")
    sel_days = [dt.date(2026, 9, 27), dt.date(2026, 10, 5), dt.date(2026, 10, 6),
                dt.date(2026, 10, 7), dt.date(2026, 10, 15), dt.date(2026, 10, 27),
                dt.date(2026, 10, 28), dt.date(2026, 10, 31), dt.date(2026, 11, 2),
                dt.date(2026, 11, 5)]
    sel = out.filter((pl.col("fuel") == "Gasolio") & pl.col("date").is_in(pl.Series(sel_days, dtype=pl.Date).implode()))
    pl.Config.set_tbl_rows(80)
    pl.Config.set_tbl_width_chars(200)
    print(sel.pivot(index="date", on="group", values="mean").sort("date"))
    print("\n== 1b. Diesel modal price and share at the mode on selected days ==")
    print(
        sel.select("date", "group", "modal_price", "share_at_mode")
        .sort("date", "group")
    )

    print("\n== 1c. Petrol by brand group: mean price on selected days ==")
    print(
        out.filter(
            (pl.col("fuel") == "Benzina")
            & pl.col("date").is_in(pl.Series(sel["date"].unique().to_list(), dtype=pl.Date).implode())
        )
        .pivot(index="date", on="group", values="mean")
        .sort("date")
    )


def focal_prices(df: pl.DataFrame) -> None:
    post = df.filter(pl.col("date") >= config.CAP_DATE)
    tot = post.group_by("fuel", "group").agg(n_group=pl.len())
    top = (
        post.group_by("fuel", "group", "prezzo").agg(n=pl.len())
        .join(tot, on=["fuel", "group"])
        .with_columns(share=(100 * pl.col("n") / pl.col("n_group")).round(2))
        .sort("fuel", "group", "n", descending=[False, False, True])
    )
    top = top.with_columns(
        rank=pl.int_range(1, pl.len() + 1).over("fuel", "group", order_by=pl.col("n"), descending=True)
    )
    top.filter(pl.col("rank") <= 12).drop("rank").write_csv(FACTS / "w0_top_prices_by_brand.csv")
    print("\n== 2. Most frequent three-decimal prices, 28 Sep - 5 Nov (share within brand group) ==")
    pl.Config.set_tbl_rows(80)
    print(top.filter(pl.col("rank") <= 3).select("fuel", "group", "prezzo", "share"))

    # petrol mass just above the ceiling, by day
    bins = post.filter(
        (pl.col("fuel") == "Benzina") & (pl.col("prezzo") >= 1.980) & (pl.col("prezzo") < 2.030)
    )
    mass = (
        bins.group_by("date", "prezzo").agg(n=pl.len())
        .join(post.filter(pl.col("fuel") == "Benzina").group_by("date").agg(n_day=pl.len()),
              on="date")
        .with_columns(share=(100 * pl.col("n") / pl.col("n_day")).round(3))
        .sort("date", "prezzo")
        .select("date", "prezzo", "n", "share")
    )
    mass.write_csv(FACTS / "w0_petrol_mass.csv")
    print("\n== 2b. Petrol prices 1.990-2.009, share of all petrol observations, selected days ==")
    print(
        mass.filter(
            pl.col("date").is_in(pl.Series([
                                  dt.date(2026, 9, 28), dt.date(2026, 10, 1),
                                  dt.date(2026, 10, 11), dt.date(2026, 10, 21),
                                  dt.date(2026, 10, 31)], dtype=pl.Date).implode())
            & (pl.col("prezzo") >= 1.990) & (pl.col("prezzo") <= 2.009)
        )
        .pivot(index="date", on="prezzo", values="share")
        .sort("date")
    )
    BANDS = ["below 2.000", "2.000-2.009", "2.010 and above"]
    band = (
        post.filter(pl.col("fuel") == "Benzina")
        .with_columns(band=pl.when(pl.col("prezzo") < 2.000).then(pl.lit("below 2.000"))
                      .when(pl.col("prezzo") < 2.010).then(pl.lit("2.000-2.009"))
                      .otherwise(pl.lit("2.010 and above")))
        .group_by("date", "band").agg(n=pl.len())
        .with_columns(share=(100 * pl.col("n") / pl.col("n").sum().over("date")).round(2))
        .pivot(index="date", on="band", values="share")
        # polars orders pivoted columns arbitrarily: fix the price order
        .select(["date", *BANDS])
        .sort("date")
    )
    band.write_csv(FACTS / "w0_petrol_bands.csv")
    print("\n== 2c. Petrol bands by day (per cent of petrol observations) ==")
    print(band.head(40))


def endings_check(df: pl.DataFrame) -> None:
    """What Table 9 measures: two-decimal endings, denominator both fuels."""
    pre = df.filter(pl.col("date") <= pl.date(2026, 9, 27))
    post = df.filter(pl.col("date") >= config.CAP_DATE)
    rows = []
    for tag, d in (("pre", pre), ("post", post)):
        d = d.with_columns(ending=pl.col("prezzo").round(2).mod(1.0).round(2))
        for f in ("Benzina", "Gasolio"):
            for price in (1.999, 2.000, 2.199, 2.259, 2.260, 1.990):
                n_exact = d.filter((pl.col("fuel") == f) & (pl.col("prezzo") == price)).height
                if n_exact:
                    cls = round(float(d.filter((pl.col("prezzo") == price))["ending"][0]), 2)
                    rows.append({
                        "window": tag, "fuel": f, "price": price,
                        "two_decimal_class": cls,
                        "share_of_fuel_obs": round(100 * n_exact / d.filter(pl.col("fuel") == f).height, 3),
                        "share_of_all_obs": round(100 * n_exact / d.height, 3),
                    })
        e = d.group_by("ending").agg(n=pl.len()).with_columns(
            share_all=(100 * pl.col("n") / d.height).round(3)
        ).sort("n", descending=True)
        print(f"\n== 3. Two-decimal endings, {tag}-cap, share of ALL observations (both fuels) ==")
        print(e.head(8))
    out = pl.DataFrame(rows)
    out.write_csv(FACTS / "w0_endings_check.csv")
    print("\n== 3b. Where the three-decimal masses fall in the two-decimal classes ==")
    print(out)


def motorway(df_all: pl.DataFrame | None = None) -> None:
    st = pl.read_parquet(
        config.STATIONS_PARQUET, columns=["id_impianto", "date", "tipo_impianto"],
    ).sort("date").group_by("id_impianto").last().select("id_impianto", "tipo_impianto")
    print("\n== 4. Stations by type, latest weekly snapshot ==")
    print(st.group_by("tipo_impianto").agg(n=pl.len()).sort("n", descending=True))
    p = pl.read_parquet(
        config.STATION_DAY, columns=["date", "fuel", "id_impianto", "prezzo"],
    ).filter(pl.col("date").is_between(FROM, TO))
    p = p.join(st, on="id_impianto", how="inner").filter(pl.col("tipo_impianto").is_not_null())
    daily = (
        p.group_by("date", "fuel", "tipo_impianto")
        .agg(n=pl.len(), mean=pl.col("prezzo").mean())
        .with_columns(mean=pl.col("mean").round(4))
        .sort("fuel", "tipo_impianto", "date")
    )
    daily.write_csv(FACTS / "w0_motorway_daily.csv")
    print("\n== 4b. Mean price by station type (self service) on selected days ==")
    sel = [dt.date(2026, 9, 27), dt.date(2026, 10, 23), dt.date(2026, 10, 31),
           dt.date(2026, 11, 5)]
    for f in ("Benzina", "Gasolio"):
        w = (
            daily.filter(pl.col("fuel") == f)
            .pivot(index="date", on="tipo_impianto", values="mean")
            .sort("date")
        )
        print(f)
        print(w.filter(pl.col("date").is_in(pl.Series(sel, dtype=pl.Date).implode())))
        for a, b, label in (
            (dt.date(2026, 9, 27), dt.date(2026, 10, 23), "27 Sep -> 23 Oct"),
            (dt.date(2026, 9, 27), dt.date(2026, 10, 31), "27 Sep -> 31 Oct"),
            (dt.date(2026, 9, 27), dt.date(2026, 11, 5), "27 Sep -> 5 Nov"),
        ):
            pa = w.filter(pl.col("date") == a)
            pb = w.filter(pl.col("date") == b)
            if pa.height and pb.height:
                change = {c: round(100 * (pb[c][0] - pa[c][0]), 1)
                          for c in w.columns if c != "date"}
                print(f"   {label}: change in c/l {change}")
    print("\n== 4c. Stations reporting a price on 27 Sep by type and fuel ==")
    print(
        p.filter(pl.col("date") == pl.date(2026, 9, 27))
        .group_by("fuel", "tipo_impianto").agg(n=pl.col("id_impianto").n_unique())
        .sort("fuel", "tipo_impianto")
    )


def deletions() -> None:
    s = pl.read_csv(config.SURVIVAL_INPUT)
    covs = ["nn_dist_km", "cap_dist_km_d0", "pop_density_cell", "pre_gap_vs_cap",
            "n_stations_gestore", "regione", "bandiera", "gestore"]
    print("\n== 5. Duration-model input ==")
    print("rows:", s.height)
    rows = []
    for c in covs:
        n_null = s[c].null_count()
        rows.append({"covariate": c, "null": n_null})
        if n_null:
            print(f"  null {c}: {n_null}")
    any_null = s.filter(pl.any_horizontal([pl.col(c).is_null() for c in covs]))
    no_region = s.filter(pl.col("regione").is_null() | (pl.col("regione") == ""))
    print("rows with any null model covariate:", any_null.height,
          "| -> complete:", s.height - any_null.height)
    print("rows without region:", no_region.height)
    pl.DataFrame(rows).write_csv(FACTS / "w0_deletions.csv")
    # which covariates are missing together
    print(
        s.with_columns(
            no_cap_dist=pl.col("cap_dist_km_d0").is_null(),
            no_pre_gap=pl.col("pre_gap_vs_cap").is_null(),
            no_region=pl.col("regione").is_null() | (pl.col("regione") == ""),
        )
        .group_by("no_cap_dist", "no_pre_gap", "no_region").agg(n=pl.len())
        .sort("no_cap_dist", "no_pre_gap", "no_region")
    )


def counts(df: pl.DataFrame) -> None:
    print("\n== 6. Station-day counts, roadside self service ==")
    full = pl.read_parquet(config.STATION_DAY, columns=["date", "id_impianto"]).join(
        pl.read_parquet(config.STATION_STATIC, columns=["id_impianto"]), on="id_impianto", how="inner"
    )
    for name, a, b in (
        ("1 Jul - 31 Oct (adoption panel window)", pl.date(2026, 7, 1), pl.date(2026, 10, 31)),
        ("28 Sep - 31 Oct (post-cap window)", pl.date(2026, 9, 28), pl.date(2026, 10, 31)),
    ):
        d = full.filter(pl.col("date").is_between(a, b))
        print(f"  {name}: {d.height:,} station-days, "
              f"{d['id_impianto'].n_unique():,} stations, {d['date'].n_unique()} days "
              f"({d.height / d['id_impianto'].n_unique() / d['date'].n_unique():.2f} fuels per station)")
    # the text's share at exactly 1.999: the same window on the two sources
    # the paper draws on (station-day prices; adoption panel, the subset of
    # stations with covariates, prices identical where both exist)
    a, b = config.CAP_DATE, config.ANALYSIS_TO
    for name, d in (
        ("station-day prices", pl.read_parquet(config.STATION_DAY, columns=["date", "fuel", "id_impianto", "prezzo"])),
        ("adoption panel", pl.read_parquet(config.ADOPTION_PANEL, columns=["date", "fuel", "id_impianto", "prezzo"])),
    ):
        pet = d.filter((pl.col("fuel") == "Benzina") & pl.col("date").is_between(a, b))
        print(f"  petrol observations at exactly 1.999, 28 Sep - 31 Oct, {name}: "
              f"{pet.filter(pl.col('prezzo') == 1.999).height:,} of {pet.height:,} "
              f"({100 * pet.filter(pl.col('prezzo') == 1.999).height / pet.height:.2f}%)")


def main() -> int:
    FACTS.mkdir(parents=True, exist_ok=True)
    df = roadside_cap_window()
    brand_day(df)
    focal_prices(df)
    endings_check(df)
    motorway()
    deletions()
    counts(df)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
