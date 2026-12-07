"""No-cap paths of the paper: actual price, the two cross-country
estimators of D13 (difference-in-differences and synthetic
difference-in-differences, primary specification), the range over the
cells of a panel and the Brent model of the appendix box.

One figure per donor panel, as the paper reports them: the all-countries
panel in the main text, the selected panel in the appendix. On each, the
primary cell is DiD or synthetic DiD with eight pre weeks and dating A1;
the path is the cell fitted on the headline window up to 31 October and
the cell fitted on the extended window after it.

Reads the outputs of R/wob_counterfactual.R and R/brent_box.R in the
results folder of `config` (FUEL_OUTPUT redirects it) and writes
figures/fig_cf_paths.png (all countries) and
figures/fig_cf_paths_selected.png (selected countries).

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
TO = config.MACRO_TO
FUELS = (("petrol", "Petrol", "Benzina"), ("diesel", "Diesel", "Gasolio"))

# Okabe-Ito colour-blind-safe palette
O_BLUE, O_GREEN, O_BLACK = "#0072B2", "#009E73", "#000000"
GREY = "#7f7f7f"
FONT = dict(family="Helvetica, Arial, sans-serif", size=19, color="#000")

# the primary specification of D13: E1 or E2 / P1 / A1, on the base set of
# each panel; the range runs over the cells that form the grid on it
PRIMARY = dict(pre="P1", dating="A1")
PANELS = (
    dict(panel="all", donors="ALL", range_donors=("ALL",), file="fig_cf_paths.png"),
    dict(
        panel="selected",
        donors="P",
        range_donors=("P", "P+IE"),
        file="fig_cf_paths_selected.png",
    ),
)


def both_windows(frame: pl.DataFrame, mask: pl.Expr) -> pl.DataFrame:
    """The rows of the headline window up to 31 October and those of the
    extended window after it (a headline cell has no path after October)."""
    is_extended = pl.col("window") == "extended"
    is_after_october = pl.col("date") > config.OCTOBER_TO
    return pl.concat(
        [
            frame.filter(mask & (pl.col("window") == "headline")),
            frame.filter(mask & is_extended & is_after_october),
        ]
    )


def cell(daily: pl.DataFrame, panel: dict, estimator: str) -> pl.DataFrame:
    """The daily no-cap path of the primary cell of one estimator, both
    fuels, on one panel."""
    return both_windows(
        daily,
        (pl.col("panel") == panel["panel"])
        & (pl.col("estimator") == estimator)
        & (pl.col("pre") == PRIMARY["pre"])
        & (pl.col("dating") == PRIMARY["dating"])
        & (pl.col("donors") == panel["donors"])
        & (pl.col("series") == "all")
        & ~pl.col("sparsified"),
    )


def range_band(daily: pl.DataFrame, panel: dict) -> pl.DataFrame:
    """Smallest and largest no-cap price over the cells of the panel, by
    fuel and day."""
    paths = both_windows(
        daily,
        (pl.col("panel") == panel["panel"])
        & (pl.col("series") == "all")
        & pl.col("donors").is_in(list(panel["range_donors"]))
        & ~pl.col("sparsified"),
    )
    return paths.group_by("fuel", "date").agg(
        low=pl.col("nocap_gross").min(), high=pl.col("nocap_gross").max()
    )


def paths_figure(
    daily: pl.DataFrame,
    brent: pl.DataFrame,
    prices: pl.DataFrame,
    panel: dict,
) -> go.Figure:
    """The no-cap paths of one panel: a panel per fuel, the actual price,
    the two estimators, the range and the Brent model."""
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
        subplot_titles=[row[1] for row in FUELS],
    )
    band = range_band(daily, panel)
    for k, (fuel, _, registry_fuel) in enumerate(FUELS):
        col, show = k + 1, k == 0
        series = prices.filter(pl.col("fuel") == registry_fuel).sort("date")
        did = cell(daily, panel, "E1").filter(pl.col("fuel") == fuel).sort("date")
        sdid = cell(daily, panel, "E2").filter(pl.col("fuel") == fuel).sort("date")
        bnd = band.filter(pl.col("fuel") == fuel).sort("date")
        bx = brent.filter(pl.col("fuel") == fuel).sort("date")
        traces = [
            go.Scatter(
                x=bnd["date"],
                y=bnd["high"],
                mode="lines",
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            ),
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
            go.Scatter(
                x=series["date"],
                y=series["mean_gross"],
                mode="lines",
                name="Actual",
                line=dict(color=O_BLUE, width=3),
                showlegend=show,
            ),
            go.Scatter(
                x=did["date"],
                y=did["nocap_gross"],
                mode="lines",
                name="No-cap path, difference-in-differences",
                line=dict(color=O_BLACK, width=3, dash="dash"),
                showlegend=show,
            ),
            go.Scatter(
                x=sdid["date"],
                y=sdid["nocap_gross"],
                mode="lines",
                name="No-cap path, synthetic difference-in-differences",
                line=dict(color=O_GREEN, width=3, dash="dot"),
                showlegend=show,
            ),
            go.Scatter(
                x=bx["date"],
                y=bx["nocap_gross"],
                mode="lines",
                name="No-cap path, Brent model",
                line=dict(color=GREY, width=3, dash="dashdot"),
                showlegend=show,
            ),
        ]
        for trace in traces:
            fig.add_trace(trace, row=1, col=col)
        fig.add_vline(
            x=config.CAP_DATE,
            line=dict(color=GREY, width=1.2, dash="dash"),
            row=1,
            col=col,
        )
    fig.update_yaxes(title="Gross pump price (EUR/l)")
    fig.update_xaxes(range=[FROM, TO], tickformat="%b %Y", dtick="M1")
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
    return fig


def main() -> None:
    daily = pl.read_csv(
        TAB / "cf_daily.csv", try_parse_dates=True, null_values=["NA"]
    ).with_columns(pl.col("date").cast(pl.Date))
    brent = pl.read_csv(TAB / "brent_box_daily.csv", try_parse_dates=True)
    prices = pl.read_csv(TAB / "fuel_daily_prices.csv", try_parse_dates=True).filter(
        pl.col("series") == "all"
    )
    FIG.mkdir(parents=True, exist_ok=True)
    for panel in PANELS:
        figure = paths_figure(daily, brent, prices, panel)
        target = FIG / panel["file"]
        figure.write_image(target, scale=2)
        print(f"wrote {target}")


if __name__ == "__main__":
    main()
