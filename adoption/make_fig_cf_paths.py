"""No-cap paths of the revised paper: actual price, the two cross-country
estimators of D13 (difference-in-differences and synthetic
difference-in-differences, primary specification), the range over the
cells of the selected panel and the Brent model of the appendix box.

Reads the outputs of R/wob_counterfactual.R, R/inflation_tables.R's inputs
and R/brent_box.R in the results folder of `config` (FUEL_OUTPUT redirects
it) and writes figures/fig_cf_paths.png.

Usage (repository root):
    FUEL_OUTPUT=<folder> uv run python adoption/make_fig_cf_paths.py
"""

import datetime as dt
import sys
from pathlib import Path

import plotly.graph_objects as go
import polars as pl
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

FIG = config.OUT_DIR / "figures"
TAB = config.OUT_DIR / "tables"
FROM = dt.date(2026, 8, 3)  # the run-up to the cap
FUELS = (("petrol", "Petrol", "Benzina"), ("diesel", "Diesel", "Gasolio"))

# Okabe-Ito colour-blind-safe palette
O_BLUE, O_ORANGE, O_GREEN, O_BLACK = "#0072B2", "#E69F00", "#009E73", "#000000"
GREY = "#7f7f7f"
FONT = dict(family="Helvetica, Arial, sans-serif", size=19, color="#000000")

# the primary specification of D13: E1 or E2 / P1 / A1 / P
PRIMARY = dict(panel="selected", pre="P1", dating="A1", donors="P")


def cell(daily: pl.DataFrame, estimator: str) -> pl.DataFrame:
    """The daily path of the primary cell of one estimator, both fuels: the
    cell fitted on the headline window to 31 October, the one fitted on the
    extended window after it."""
    is_cell = (
        (pl.col("panel") == PRIMARY["panel"])
        & (pl.col("estimator") == estimator)
        & (pl.col("pre") == PRIMARY["pre"])
        & (pl.col("dating") == PRIMARY["dating"])
        & (pl.col("donors") == PRIMARY["donors"])
        & (pl.col("series") == "all")
        & ~pl.col("sparsified")
    )
    return pl.concat(
        [
            daily.filter(is_cell & (pl.col("window") == "headline")),
            daily.filter(
                is_cell
                & (pl.col("window") == "extended")
                & (pl.col("date") > config.OCTOBER_TO)
            ),
        ]
    )


def range_band(daily: pl.DataFrame) -> pl.DataFrame:
    """Smallest and largest no-cap price over the cells of the selected
    panel: the headline cells to 31 October, the extended ones after."""
    in_range = (
        (pl.col("panel") == "selected")
        & (pl.col("series") == "all")
        & (pl.col("donors").is_in(["P", "P+IE"]))
        & ~pl.col("sparsified")
    )
    paths = pl.concat(
        [
            daily.filter(in_range & (pl.col("window") == "headline")),
            daily.filter(
                in_range
                & (pl.col("window") == "extended")
                & (pl.col("date") > config.OCTOBER_TO)
            ),
        ]
    )
    return paths.group_by("fuel", "date").agg(
        low=pl.col("nocap_gross").min(),
        high=pl.col("nocap_gross").max(),
    )


def main() -> None:
    daily = pl.read_csv(TAB / "cf_daily.csv", try_parse_dates=True)
    brent = pl.read_csv(TAB / "brent_box_daily.csv", try_parse_dates=True)
    band = range_band(daily)
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
        subplot_titles=[row[1] for row in FUELS],
    )
    prices = pl.read_csv(TAB / "fuel_daily_prices.csv", try_parse_dates=True).filter(
        pl.col("series") == "all"
    )
    for k, (fuel, _, registry_fuel) in enumerate(FUELS):
        col = k + 1
        show = k == 0
        primary = cell(daily, "E1").filter(pl.col("fuel") == fuel).sort("date")
        series = prices.filter(pl.col("fuel") == registry_fuel).sort("date")
        sdid = cell(daily, "E2").filter(pl.col("fuel") == fuel).sort("date")
        bnd = band.filter(pl.col("fuel") == fuel).sort("date")
        bx = brent.filter(pl.col("fuel") == fuel).sort("date")
        fig.add_trace(
            go.Scatter(
                x=bnd["date"],
                y=bnd["high"],
                mode="lines",
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scatter(
                x=bnd["date"],
                y=bnd["low"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(0,0,0,0.10)",
                hoverinfo="skip",
                name="Range over the cells",
                showlegend=show,
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scatter(
                x=series["date"],
                y=series["mean_gross"],
                mode="lines",
                name="Actual",
                line=dict(color=O_BLUE, width=3),
                showlegend=show,
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scatter(
                x=primary["date"],
                y=primary["nocap_gross"],
                mode="lines",
                name="No-cap path, difference-in-differences",
                line=dict(color=O_BLACK, width=3, dash="dash"),
                showlegend=show,
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scatter(
                x=sdid["date"],
                y=sdid["nocap_gross"],
                mode="lines",
                name="No-cap path, synthetic difference-in-differences",
                line=dict(color=O_GREEN, width=3, dash="dot"),
                showlegend=show,
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scatter(
                x=bx["date"],
                y=bx["nocap_gross"],
                mode="lines",
                name="No-cap path, Brent model",
                line=dict(color=GREY, width=3, dash="dashdot"),
                showlegend=show,
            ),
            row=1,
            col=col,
        )
        fig.add_vline(
            x=config.CAP_DATE,
            line=dict(color=GREY, width=1.2, dash="dash"),
            row=1,
            col=col,
        )
    fig.update_yaxes(title="Gross pump price (EUR/l)")
    fig.update_xaxes(
        range=[FROM, dt.date(2026, 11, 30)], tickformat="%b %Y", dtick="M1"
    )
    fig.update_annotations(font_size=18)
    fig.update_layout(
        template="plotly_white",
        font=FONT,
        width=1350,
        height=640,
        margin=dict(l=70, r=30, t=30, b=150),
        showlegend=True,
        legend=dict(orientation="h", y=-0.28, x=0.0, bgcolor="rgba(0,0,0,0)"),
    )
    FIG.mkdir(parents=True, exist_ok=True)
    fig.write_image(FIG / "fig_cf_paths.png", scale=2)
    print(f"wrote {FIG / 'fig_cf_paths.png'}")


if __name__ == "__main__":
    main()
