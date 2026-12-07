"""Decomposition and bunching analyses (Steps 10-11).

1. 6 October diesel compliance jump: mechanical (ceiling 2.200 -> 2.261 moves
   the compliant band) vs behavioural (stations re-communicating on the day).
2. Most frequent exact prices pre vs post cap (prices carry three
   decimals, so the exact price is the finest ending the registry knows).
3. Contribution of brand groups to the national mean price movement
   (descriptive decomposition of actual minus no-cap by group share).
4. Dispersion with consistent windows: SD / p90-p10 / adopter-nonadopter gap,
   pre = 1-27 Sep and 21-27 Sep, post = 28 Sep-31 Oct.

Output: revision/decomposition_6oct.csv, revision/price_endings_{pre,post}.csv,
        revision/group_decomposition.csv, revision/dispersion_summary.csv
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "revision"
VAT = 1.22

GROUPS = {
    "Agip Eni": "Eni",
    "Q8": "Q8",
    "Api-Ip": "Api-Ip",
    "Esso": "Esso",
    "Tamoil": "Tamoil",
    "Pompe Bianche": "White pumps",
}


def load_panel() -> pl.DataFrame:
    return pl.read_parquet(
        config.ADOPTION_PANEL,
        columns=["date", "fuel", "id_impianto", "prezzo", "at_cap",
                 "bandiera", "comu_day"],
    )


def jump_decomposition(p: pl.DataFrame) -> None:
    d = p.filter(
        (pl.col("fuel") == "Gasolio")
        & pl.col("date").is_between(pl.date(2026, 10, 4), pl.date(2026, 10, 7))
    ).with_columns(
        below_old=pl.col("prezzo") < 2.200,
        below_new=pl.col("prezzo") < 2.261,
        fresh=pl.col("comu_day") >= pl.date(2026, 10, 6),
    )
    rows = (
        d.group_by("date")
        .agg(
            n=pl.len(),
            below_old=(100 * pl.col("below_old").mean()).round(2),
            below_new=(100 * pl.col("below_new").mean()).round(2),
            in_band=(100 * ((pl.col("prezzo") >= 2.200) & (pl.col("prezzo") < 2.261)).mean()).round(2),
            in_band_stale=(
                100
                * (
                    (pl.col("prezzo") >= 2.200)
                    & (pl.col("prezzo") < 2.261)
                    & ~pl.col("fresh")
                ).mean()
            ).round(2),
            in_band_fresh=(
                100
                * (
                    (pl.col("prezzo") >= 2.200)
                    & (pl.col("prezzo") < 2.261)
                    & pl.col("fresh")
                ).mean()
            ).round(2),
            moved_4_8=(
                100 * (pl.col("prezzo").is_between(2.24, 2.28)).mean()
            ).round(2),
        )
        .sort("date")
    )
    rows.write_csv(OUT / "decomposition_6oct.csv")
    print("== 6 Oct diesel jump decomposition ==")
    print(rows)


def endings(p: pl.DataFrame) -> None:
    """Most frequent exact prices before and after the cap.

    Prices carry three decimals, so the exact price is the finest "ending"
    the registry knows (a two-decimal ending lumps 1.999 with 1.990 and
    2.259 with 2.250). Shares are within the fuel over the window:
    1-27 September, and 28 September to the end of the analysis window.

    Source: the effective station-day prices of the adoption panel.
    Output: revision/price_endings_{pre,post}.csv with the ten most
    frequent prices per fuel (fuel, price, n, pct_of_fuel, rank).
    """
    post = p.filter(pl.col("date") >= config.CAP_DATE)
    pre = p.filter(
        pl.col("date").is_between(pl.date(2026, 9, 1), config.CAP_DATE - dt.timedelta(days=1))
    )
    for tag, df in (("pre", pre), ("post", post)):
        e = (
            df.group_by("fuel", "prezzo")
            .agg(n=pl.len())
            .with_columns((100 * pl.col("n") / pl.col("n").sum().over("fuel")).round(3).alias("pct_of_fuel"))
            # count first, then price: ties come out in a fixed order
            .sort(["fuel", "n", "prezzo"], descending=[False, True, False])
            .with_columns(rank=pl.int_range(1, pl.len() + 1).over("fuel"))
            .filter(pl.col("rank") <= 10)
        )
        e.write_csv(OUT / f"price_endings_{tag}.csv")
        print(f"== most frequent exact prices, {tag}-cap (share of the fuel's observations) ==")
        print(e)


def group_decomposition(p: pl.DataFrame) -> None:
    cf = pl.read_csv(
        config.OUT_DIR / "tables" / "counterfactual_daily.csv",
        try_parse_dates=True,
    )
    grp = p.with_columns(
        group=pl.col("bandiera").replace_strict(GROUPS, default="Other brands")
    )
    # 27 Sep actual -> 31 Oct actual, and mean gap vs counterfactual by group
    first = grp.filter(pl.col("date") == pl.date(2026, 9, 27)).group_by(
        "fuel", "group"
    ).agg(p0=pl.col("prezzo").mean(), n0=pl.len())
    last = grp.filter(pl.col("date") == pl.date(2026, 10, 31)).group_by(
        "fuel", "group"
    ).agg(p1=pl.col("prezzo").mean(), n1=pl.len())
    base = first.join(last, on=["fuel", "group"], how="inner").with_columns(
        share=pl.col("n1") / pl.col("n1").sum().over("fuel"),
        delta=(pl.col("p1") - pl.col("p0")) * 100,
    )
    # contribution of each group to the fuel-level mean change
    tot = base.group_by("fuel").agg(tot_delta=pl.col("delta").dot(pl.col("share")))
    base = base.join(tot, on="fuel").with_columns(
        contrib=pl.col("delta") * pl.col("share"),
        pct_of_move=100 * pl.col("delta") * pl.col("share") / pl.col("tot_delta"),
    )
    base.sort("fuel", "share", descending=True).write_csv(
        OUT / "group_decomposition.csv"
    )
    print("== group decomposition of 27 Sep -> 31 Oct mean move (c/l) ==")
    print(base.sort("fuel", "share", descending=True).head(16))
    print("fuel-level total moves:", tot.sort("fuel"))


def dispersion(p: pl.DataFrame) -> None:
    prov = pl.read_parquet(
        config.OUT_DIR / "tables" / "adoption_panel.parquet",
        columns=["date", "fuel", "id_impianto", "prezzo", "provincia_istat",
                 "at_cap"],
    )
    wins = {
        "pre_full (1-27 Sep)": (pl.date(2026, 9, 1), pl.date(2026, 9, 27)),
        "pre_week (21-27 Sep)": (pl.date(2026, 9, 21), pl.date(2026, 9, 27)),
        "post (28 Sep-31 Oct)": (config.CAP_DATE, config.OCTOBER_TO),
    }
    rows = []
    for wname, (a, b) in wins.items():
        for f in config.FUELS:
            d = prov.filter(
                (pl.col("fuel") == f) & pl.col("date").is_between(a, b)
            )
            day_sd = d.group_by("date", "provincia_istat").agg(
                sd=pl.col("prezzo").std()
            )
            day_gap = d.group_by("date", "provincia_istat").agg(
                p90=pl.col("prezzo").quantile(0.9),
                p10=pl.col("prezzo").quantile(0.1),
            )
            na_gap = d.filter(pl.col("date") >= config.CAP_DATE).group_by(
                "date", "provincia_istat"
            ).agg(
                g_ado=pl.col("prezzo").filter(pl.col("at_cap")).mean(),
                g_non=pl.col("prezzo").filter(~pl.col("at_cap")).mean(),
            ) if wname.startswith("post") else None
            row = {
                "window": wname, "fuel": f,
                "pooled_sd": round(d["prezzo"].std() * 100, 2),
                "mean_within_prov_sd": round(day_sd["sd"].mean() * 100, 2),
                "median_within_prov_sd": round(day_sd["sd"].median() * 100, 2),
                "mean_p90p10": round((day_gap["p90"] - day_gap["p10"]).mean() * 100, 2),
            }
            if na_gap is not None:
                row["adopter_minus_non_gap"] = round(
                    (na_gap["g_ado"] - na_gap["g_non"]).mean() * 100, 2
                )
            rows.append(row)
    pl.DataFrame(rows).write_csv(OUT / "dispersion_summary.csv")
    print("== dispersion summary (c/l) ==")
    print(pl.DataFrame(rows))


def boundary_table(p: pl.DataFrame) -> pl.DataFrame:
    """Exact-boundary and bunching-bin counts by fuel-ceiling segment.

    For every segment (fuel, operational ceiling, dates over which it is in
    force inside the analysis window) count the observations priced exactly
    two and one tenth of a cent below the ceiling, at the ceiling, and one
    tenth above it; shares are within the segment. Prices are compared in
    integer thousandths of a euro, so 2.26 equals 2.260 exactly.

    Source: the effective station-day prices of the adoption panel
    (`load_panel()`), i.e. the same reconstruction as every other table.
    """
    def milli(x: float) -> int:
        return int(round(x * 1000))

    rows = []
    for fuel, steps in config.threshold_by_date(config.OCTOBER_TO).items():
        # segments inside the analysis window: the longest run of days over
        # which the fuel's ceiling is unchanged (the petrol ceiling does not
        # step when the diesel one does), each running to the day before the
        # next change or to the window end
        active = []
        for d, th in steps:
            if d > config.OCTOBER_TO:
                break
            if active and active[-1][1] == th:
                continue
            active.append((max(d, config.CAP_DATE), th))
        for i, (start, th) in enumerate(active):
            end = active[i + 1][0] - dt.timedelta(days=1) if i + 1 < len(active) else config.OCTOBER_TO
            seg = p.filter(
                (pl.col("fuel") == fuel) & pl.col("date").is_between(start, end)
            ).with_columns(milli=(pl.col("prezzo") * 1000).round(0).cast(pl.Int64))
            n_seg = seg.height
            for k in (-2, -1, 0, 1):
                price_m = milli(th) + k
                n_at = seg.filter(pl.col("milli") == price_m).height
                rows.append({
                    "fuel": fuel,
                    "threshold": f"{th:.3f}",
                    "date_from": start.isoformat(),
                    "date_to": end.isoformat(),
                    "price": f"{price_m / 1000:.3f}",
                    "n_obs": n_at,
                    "share_pct": round(100 * n_at / n_seg, 3) if n_seg else 0.0,
                    "segment_obs": n_seg,
                })
    return pl.DataFrame(rows)


def boundary_counts(p: pl.DataFrame) -> None:
    """Write the boundary table (read by make_paper_v2_tables.py for the
    appendix table and by paper_numbers.py for the quoted shares).
    Output: revision/threshold_boundary_counts.csv"""
    out = boundary_table(p)
    out.write_csv(OUT / "threshold_boundary_counts.csv")
    print("== exact prices at the ceiling and in the bunching bin (share of segment) ==")
    pl.Config.set_tbl_rows(40)
    print(out)


def brand_compliance_28oct(p: pl.DataFrame) -> None:
    """D8: who kept treating the corrected 2.212 ceiling as binding after
    the 28 Oct excise cut? By brand group: mean price on 27 Oct vs 31 Oct
    and the share below the new ceiling on 28 and 31 Oct."""
    grp = p.with_columns(
        group=pl.col("bandiera").replace_strict(GROUPS, default="Other brands")
    )
    d27 = grp.filter(pl.col("date") == pl.date(2026, 10, 27)).group_by(
        "fuel", "group").agg(p27=pl.col("prezzo").mean(), n=pl.len())
    d31 = grp.filter(pl.col("date") == pl.date(2026, 10, 31)).group_by(
        "fuel", "group").agg(p31=pl.col("prezzo").mean())
    b28 = (grp.filter((pl.col("date") == pl.date(2026, 10, 28)))
           .group_by("fuel", "group").agg(s28=pl.col("at_cap").mean()))
    b31 = (grp.filter((pl.col("date") == pl.date(2026, 10, 31)))
           .group_by("fuel", "group").agg(s31=pl.col("at_cap").mean()))
    t = (d27.join(d31, on=["fuel", "group"]).join(b28, on=["fuel", "group"])
         .join(b31, on=["fuel", "group"])
         .with_columns(delta_cpl=(pl.col("p31") - pl.col("p27")) * 100)
         .sort("fuel", "s31", descending=True))
    t.select(
        "fuel", "group", "n",
        delta_cpl=pl.col("delta_cpl").round(2),
        p31=pl.col("p31").round(3),
        share_below_28=pl.col("s28").round(3),
        share_below_31=pl.col("s31").round(3),
    ).write_csv(OUT / "brand_compliance_28oct.csv")
    print("== brand compliance around the 28 Oct ceiling step (diesel) ==")
    pl.Config.set_tbl_rows(12)
    print(t.filter(pl.col("fuel") == "Gasolio").select(
        "group", "n", "delta_cpl", "p27", "p31", "s28", "s31"))


def main() -> int:
    p = load_panel()
    jump_decomposition(p)
    endings(p)
    boundary_counts(p)
    group_decomposition(p)
    dispersion(p)
    brand_compliance_28oct(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
