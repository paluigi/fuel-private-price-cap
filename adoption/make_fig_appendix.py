"""Two figures of appendix F (the station level), on the roadside stations
and their self-service prices.

1. The prices by brand group: for each fuel, the share of a brand group's
   stations in every bin of half a cent per litre around the cutoff, on
   three days (rows: brand groups; columns: days).
2. The event study to the end of the extended window: the change since the
   eve of the share of the units below the cutoff, by day, for every brand
   group and for every unit (with its 95 per cent band), for each fuel.

Reads tables/hist_brand.csv and tables/event_study.csv in the results
folder of `config` (FUEL_OUTPUT redirects it), both written by
appendix_station_facts.py, and writes figures/fig_hist_brand_<fuel>.png
and figures/fig_event_study.png.

Usage (repository root):
    FUEL_OUTPUT=<folder> uv run python adoption/make_fig_appendix.py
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
BIN = 0.5  # cents per litre
COLOURS = {
    "Eni": ("#000000", 3.2),
    "Q8": ("#E69F00", 3.0),
    "Api-Ip": ("#56B4E9", 2.4),
    "Tamoil": ("#009E73", 2.4),
    "Esso": ("#CC79A7", 2.4),
    "White pumps": ("#7f7f7f", 2.4),
    "Other brands": ("#0072B2", 1.8),
}
EVERY = "All stations"
FUEL_LABEL = {"petrol": "Petrol", "diesel": "Diesel"}
FONT = dict(family="Helvetica, Arial, sans-serif", size=15, color="#000")


def hist_figure(hist: pl.DataFrame, fuel: str) -> go.Figure:
    """The price distribution of every brand group on three days."""
    days = hist.filter(pl.col("fuel") == fuel)["date"].unique().sort().to_list()
    brands = list(COLOURS)
    fig = make_subplots(
        rows=len(brands),
        cols=len(days),
        horizontal_spacing=0.05,
        vertical_spacing=0.035,
        # the dates head the first row; each brand group is written in
        # its first panel
        subplot_titles=[f"{day:%-d %b %Y}" for day in days]
        + [""] * (len(days) * (len(brands) - 1)),
    )
    for i, brand in enumerate(brands):
        for j, day in enumerate(days):
            frame = hist.filter(
                (pl.col("fuel") == fuel)
                & (pl.col("brand") == brand)
                & (pl.col("date") == day)
            )
            fig.add_trace(
                go.Bar(
                    x=frame["offset_cl"] + BIN / 2,
                    y=frame["share"],
                    width=BIN,
                    marker_color=COLOURS[brand][0],
                    showlegend=False,
                ),
                row=i + 1,
                col=j + 1,
            )
            fig.add_vline(
                x=0,
                line=dict(color="#000000", width=1.0, dash="dash"),
                row=i + 1,
                col=j + 1,
            )
            fig.update_yaxes(
                range=[0, 1],
                tickvals=[0, 0.5, 1],
                tickformat=".0%",
                row=i + 1,
                col=j + 1,
            )
            # the scale is written under the last row only
            fig.update_xaxes(
                range=[-8, 12.5],
                tickvals=[-8, -4, 0, 4, 8, 12],
                showticklabels=i == len(brands) - 1,
                row=i + 1,
                col=j + 1,
            )
        fig.add_annotation(
            text=f"<b>{brand}</b>",
            xref="x domain",
            yref="y domain",
            x=0.0,
            y=0.99,
            xanchor="left",
            yanchor="top",
            showarrow=False,
            font_size=13,
            row=i + 1,
            col=1,
        )
    fig.update_layout(barmode="overlay", template="plotly_white", font=FONT)
    fig.update_annotations(font_size=13)
    fig.add_annotation(
        text="Cents per litre below the cutoff (the dashed line)",
        xref="paper",
        yref="paper",
        x=0.5,
        y=-0.04,
        showarrow=False,
        font_size=15,
    )
    fig.update_layout(width=1250, height=1750, margin=dict(l=70, r=20, t=40, b=70))
    return fig


def event_figure(study: pl.DataFrame) -> go.Figure:
    """The event study on the extended window, by fuel and brand group."""
    extended = study.filter(
        (pl.col("window") == "extended") & (pl.col("brand") != EVERY)
    )
    fig = make_subplots(rows=2, cols=1, vertical_spacing=0.08)
    for i, fuel in enumerate(("petrol", "diesel")):
        col, show = i + 1, i == 0
        every = study.filter(
            (pl.col("window") == "extended")
            & (pl.col("fuel") == fuel)
            & (pl.col("brand") == EVERY)
        ).sort("day")
        upper = every["estimate"] + 1.96 * every["std_error"]
        lower = every["estimate"] - 1.96 * every["std_error"]
        fig.add_trace(
            go.Scatter(
                x=pl.concat([every["day"], every["day"].reverse()]),
                y=pl.concat([upper, lower.reverse()]),
                fill="toself",
                mode="none",
                fillcolor="rgba(0,0,0,0.10)",
                line=dict(width=0),
                name="95 per cent band, every unit",
                legendgroup="band",
                showlegend=show,
            ),
            row=col,
            col=1,
        )
        for brand, (colour, width) in COLOURS.items():
            frame = extended.filter(
                (pl.col("fuel") == fuel) & (pl.col("brand") == brand)
            ).sort("day")
            fig.add_trace(
                go.Scatter(
                    x=frame["day"],
                    y=frame["estimate"],
                    mode="lines",
                    name=brand,
                    line=dict(color=colour, width=width),
                    legendgroup=brand,
                    showlegend=show,
                ),
                row=col,
                col=1,
            )
        fig.add_trace(
            go.Scatter(
                x=every["day"],
                y=every["estimate"],
                mode="lines",
                name="Every unit",
                line=dict(color="#000000", width=1.2, dash="dash"),
                legendgroup="every",
                showlegend=show,
            ),
            row=col,
            col=1,
        )
        fig.update_yaxes(
            title_text=FUEL_LABEL[fuel],
            range=[-0.05, 1.05],
            tickformat=".0%",
            row=col,
            col=1,
        )
        fig.update_xaxes(
            title_text="Day of the cap" if col == 2 else None, row=col, col=1
        )
    fig.update_layout(
        template="plotly_white",
        font=FONT,
        width=1250,
        height=1000,
        margin=dict(l=90, r=30, t=40, b=150),
        legend=dict(orientation="h", y=-0.14, x=0.0, bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def main() -> None:
    hist = pl.read_csv(TAB / "hist_brand.csv").with_columns(
        pl.col("date").str.to_date()
    )
    study = pl.read_csv(TAB / "event_study.csv")
    FIG.mkdir(parents=True, exist_ok=True)
    for fuel in ("petrol", "diesel"):
        target = FIG / f"fig_hist_brand_{fuel}.png"
        hist_figure(hist, fuel).write_image(target, scale=2)
        print(f"wrote {target}")
    target = FIG / "fig_event_study.png"
    event_figure(study).write_image(target, scale=2)
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
