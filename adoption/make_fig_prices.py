"""Figure 1 of the paper: the daily mean pump price from the run-up to the
cap to 30 November 2026, by fuel, service type and type of station, with
the cutoff of the cap.

A panel per fuel. On each: the mean self-service price of the roadside
stations, the mean served price of the roadside stations, and the two
means of the motorway stations; the cutoff from 28 September.

Reads tables/fuel_daily_prices.csv in the results folder of `config`
(FUEL_OUTPUT redirects it) and writes figures/fig_prices.png.

Usage (repository root):
    FUEL_OUTPUT=<folder> uv run python adoption/make_fig_prices.py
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
FROM = dt.date(2026, 8, 24)  # five weeks before the cap
TO = config.MACRO_TO
FUELS = (("petrol", "Petrol", "Benzina"), ("diesel", "Diesel", "Gasolio"))
# Okabe-Ito colour-blind-safe palette
ROAD, MOTORWAY, BLACK, GREY = "#0072B2", "#E69F00", "#000000", "#7f7f7f"
FONT = dict(family="Helvetica, Arial, sans-serif", size=19, color="#000")
SERIES = (
    ("self_road", "Roadside, self-service", ROAD, 3.2),
    ("served_road", "Roadside, served", ROAD, 1.4),
    ("self_motorway", "Motorway, self-service", MOTORWAY, 3.2),
    ("served_motorway", "Motorway, served", MOTORWAY, 1.4),
)


def cutoff(fuel: str) -> list[tuple[dt.date, float]]:
    """The cutoff of a fuel from the cap to the end of the window, every
    day it is in force (so that the line is a staircase)."""
    return [
        (day, config.cap_threshold(fuel, day))
        for day in (
            config.CAP_DATE + dt.timedelta(days=i)
            for i in range((TO - config.CAP_DATE).days + 1)
        )
    ]


def figure(prices: pl.DataFrame) -> go.Figure:
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
        subplot_titles=[row[1] for row in FUELS],
    )
    for k, (_fuel, _, registry_fuel) in enumerate(FUELS):
        col, show = k + 1, k == 0
        frame = prices.filter(pl.col("fuel") == registry_fuel)
        for series, name, colour, width in SERIES:
            line = frame.filter(pl.col("series") == series).sort("date")
            fig.add_trace(
                go.Scatter(
                    x=line["date"],
                    y=line["mean_gross"],
                    mode="lines",
                    name=name,
                    line=dict(
                        color=colour, width=width, dash="solid" if width > 2 else "dot"
                    ),
                    legendgroup=series,
                    showlegend=show,
                ),
                row=1,
                col=col,
            )
        steps = cutoff(registry_fuel)
        fig.add_trace(
            go.Scatter(
                x=[day for day, _ in steps],
                y=[level for _, level in steps],
                mode="lines",
                name="Cutoff",
                line=dict(color=BLACK, width=1.6, dash="dash"),
                line_shape="hv",
                legendgroup="cutoff",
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
        fig.update_yaxes(
            title_text="Gross pump price (EUR/l)" if col == 1 else None, row=1, col=col
        )
    fig.update_xaxes(range=[FROM, TO], tickformat="%-d %b")
    fig.update_layout(
        template="plotly_white",
        font=FONT,
        width=1400,
        height=700,
        margin=dict(l=110, r=30, t=50, b=190),
        legend=dict(orientation="h", y=-0.22, x=0.0, bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def main() -> None:
    prices = (
        pl.scan_csv(config.FUEL_DAILY_CSV, try_parse_dates=True)
        .filter(
            pl.col("date").is_between(FROM, TO),
            pl.col("series").is_in([s[0] for s in SERIES]),
        )
        .select("date", "fuel", "series", "mean_gross")
        .collect()
    )
    FIG.mkdir(parents=True, exist_ok=True)
    target = FIG / "fig_prices.png"
    figure(prices).write_image(target, scale=2)
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
