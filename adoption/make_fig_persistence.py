"""Persistence of the announced prices: the self-service price of the
roadside stations by brand group, and the share of them priced at the
ceiling, from the week before the cap to 30 November.

Top row: the mean price by brand group by day, and the cutoff (petrol
2.000; diesel from the excise). Bottom row: the share of the stations
priced within one cent below the cutoff, by week.

Reads tables/brand_day_prices.csv and tables/brand_week_prices.csv in the
results folder of `config` (FUEL_OUTPUT redirects it), both written by
build_brand_series.py, and writes figures/fig_persistence.png.

Usage (repository root):
    FUEL_OUTPUT=<folder> uv run python adoption/make_fig_persistence.py
"""

import sys
from pathlib import Path

import plotly.graph_objects as go
import polars as pl
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

FIG = config.OUT_DIR / "figures"
TAB = config.OUT_DIR / "tables"
FROM = config.CAP_DATE.replace(day=21)  # the Monday of the week before the cap
TO = config.MACRO_TO
ROAD = "road"
FUELS = (("petrol", "Petrol", "Benzina"), ("diesel", "Diesel", "Gasolio"))

FONT = dict(family="Helvetica, Arial, sans-serif", size=19, color="#000")
GREY = "#7f7f7f"
FORTNIGHT = 14 * 24 * 3600 * 1000  # a tick every two Mondays, in milliseconds

# brand groups: line colour and width (Okabe-Ito palette)
BRANDS = {
    "Eni": ("#000000", 3.2),
    "Q8": ("#E69F00", 3.0),
    "Api-Ip": ("#56B4E9", 2.4),
    "Tamoil": ("#009E73", 2.4),
    "Esso": ("#CC79A7", 2.4),
    "White pumps": (GREY, 2.4),
    "Other brands": ("#0072B2", 1.8),
}


def read(name: str, date_column: str) -> pl.DataFrame:
    frame = pl.read_csv(TAB / name, null_values=["NA"])
    return frame.with_columns(pl.col(date_column).str.to_date().alias(date_column))


def cutoff(registry_fuel: str) -> pl.DataFrame:
    """The cutoff by day, as a step from the cap date on."""
    days = pl.date_range(FROM, TO, "1d", eager=True)
    return pl.DataFrame(
        {
            "date": days,
            "cutoff": [config.cap_threshold(registry_fuel, d) for d in days],
        }
    )


def persistence_figure(day: pl.DataFrame, week: pl.DataFrame) -> go.Figure:
    """One column per fuel: the mean price by day on top, the share at the
    ceiling by week below."""
    fig = make_subplots(
        rows=2,
        cols=2,
        horizontal_spacing=0.08,
        vertical_spacing=0.10,
        subplot_titles=[row[1] for row in FUELS],
    )
    for k, (_, _, registry_fuel) in enumerate(FUELS):
        col, show = k + 1, k == 0
        prices = day.filter(
            (pl.col("fuel") == registry_fuel) & (pl.col("stratum") == ROAD)
        )
        shares = week.filter(
            (pl.col("fuel") == registry_fuel) & (pl.col("stratum") == ROAD)
        )
        for brand, (colour, width) in BRANDS.items():
            by_day = prices.filter(pl.col("brand") == brand).sort("date")
            by_week = shares.filter(pl.col("brand") == brand).sort("week")
            fig.add_trace(
                go.Scatter(
                    x=by_day["date"],
                    y=by_day["mean"],
                    mode="lines",
                    name=brand,
                    line=dict(color=colour, width=width),
                    legendgroup=brand,
                    showlegend=show,
                ),
                row=1,
                col=col,
            )
            fig.add_trace(
                go.Scatter(
                    x=by_week["week"],
                    y=by_week["share_at_ceiling"],
                    mode="lines+markers",
                    name=brand,
                    line=dict(color=colour, width=width),
                    marker=dict(size=9, color=colour),
                    legendgroup=brand,
                    showlegend=False,
                ),
                row=2,
                col=col,
            )
        step = cutoff(registry_fuel)
        fig.add_trace(
            go.Scatter(
                x=step["date"].tail(-1),  # the cutoff starts on the cap date
                y=step["cutoff"].tail(-1),
                mode="lines",
                name="Cutoff",
                line=dict(color="#000000", width=1.5, dash="dash"),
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
        fig.add_vline(
            x=config.CAP_DATE,
            line=dict(color=GREY, width=1.2, dash="dash"),
            row=2,
            col=col,
        )
        fig.update_yaxes(
            title="Self-service price (EUR/l)" if col == 1 else None,
            range=[1.85, 2.45],
            row=1,
            col=col,
        )
        fig.update_yaxes(
            title="Share of stations at the ceiling" if col == 1 else None,
            tickformat=".0%",
            range=[-0.03, 1.03],
            row=2,
            col=col,
        )
        fig.update_xaxes(
            range=[FROM, TO],
            tickformat="%-d %b",
            dtick=FORTNIGHT,
            tick0=FROM,
            row=1,
            col=col,
        )
        fig.update_xaxes(
            range=[FROM, TO],
            tickformat="%-d %b",
            dtick=FORTNIGHT,
            tick0=FROM,
            row=2,
            col=col,
        )
    fig.update_annotations(font_size=18)
    fig.update_layout(
        template="plotly_white",
        font=FONT,
        width=1350,
        height=980,
        margin=dict(l=90, r=30, t=40, b=150),
        showlegend=True,
        legend=dict(orientation="h", y=-0.13, x=0.0, bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def main() -> None:
    day = read("brand_day_prices.csv", "date").filter(pl.col("date") >= FROM)
    week = read("brand_week_prices.csv", "week").filter(
        pl.col("week") >= config.CAP_DATE
    )
    FIG.mkdir(parents=True, exist_ok=True)
    target = FIG / "fig_persistence.png"
    persistence_figure(day, week).write_image(target, scale=2)
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
