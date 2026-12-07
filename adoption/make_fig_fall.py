"""The fall of the net price under the cap against the comparable falls
since 2010 (D15, point 8): Italy against the mean of the donor countries,
for petrol and for diesel.

An episode is a Monday by which the donors' net price has fallen by at
least 8 cents per litre in four weeks (the rule of
revision/v3/w2_crash_lag.R). Each line is the change of the net price
since four weeks before that Monday, week by week. Thick lines: the fall
under the cap. Thin lines: the falls before the cap.

Reads revision/v3/facts/w2_fall_paths.csv (written by
revision/v3/w2_crash_lag.R) and writes figures/fig_fall.png in the results
folder of `config` (FUEL_OUTPUT redirects it).

Usage (repository root):
    uv run python adoption/make_fig_fall.py
"""

import sys
from pathlib import Path

import plotly.graph_objects as go
import polars as pl
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent))
import config  # noqa: E402

FIG = config.OUT_DIR / "figures"
PATHS = config._REPO_ROOT / "revision" / "v3" / "facts" / "w2_fall_paths.csv"
FUELS = (("petrol", "Petrol (Euro 95)"), ("diesel", "Diesel"))
UNDER_CAP = "fall under the cap"

FONT = dict(family="Helvetica, Arial, sans-serif", size=19, color="#000")
GREY = "#7f7f7f"
# Okabe-Ito palette: the fall under the cap in full colour, the earlier falls lighter
COLOURS = {
    (UNDER_CAP, "Italy"): ("#D55E00", 3.6, True),
    (UNDER_CAP, "donors"): ("#0072B2", 3.6, True),
    ("earlier", "Italy"): ("#EBB29D", 1.6, False),
    ("earlier", "donors"): ("#9CCDEC", 1.6, False),
}
LEGEND = {
    (UNDER_CAP, "Italy"): "Italy, fall under the cap",
    (UNDER_CAP, "donors"): "Donors, fall under the cap",
    ("earlier", "Italy"): "Italy, falls since 2010",
    ("earlier", "donors"): "Donors, falls since 2010",
}


def read_paths() -> pl.DataFrame:
    """The weekly paths of every episode, in long form."""
    return (
        pl.read_csv(PATHS, null_values=["NA"])
        .select("fuel", "path", "episode", "offset", "Italy", "donors")
        .unpivot(
            index=["fuel", "path", "episode", "offset"],
            on=["Italy", "donors"],
            variable_name="series",
            value_name="change",
        )
        .with_columns(
            group_name=pl.when(pl.col("path") == UNDER_CAP)
            .then(pl.lit(UNDER_CAP))
            .otherwise(pl.lit("earlier"))
        )
        .sort("fuel", "episode", "series", "offset")
    )


def fall_figure(paths: pl.DataFrame) -> go.Figure:
    """One panel per fuel: every episode's path, the fall under the cap
    in front."""
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
        subplot_titles=[label for _, label in FUELS],
    )
    for k, (fuel, _) in enumerate(FUELS):
        col, show = k + 1, k == 0
        for group in ("earlier", UNDER_CAP):
            for series in ("Italy", "donors"):
                colour, width, markers = COLOURS[(group, series)]
                key = (group, series)
                episodes = (
                    paths.filter(
                        (pl.col("fuel") == fuel)
                        & (pl.col("series") == series)
                        & pl.col("group_name").eq(group)
                    )
                    .get_column("episode")
                    .unique()
                    .sort()
                )
                for number, episode in enumerate(episodes):  # one legend entry
                    leg = show and number == 0  # per group and series
                    line = paths.filter(
                        (pl.col("fuel") == fuel)
                        & (pl.col("episode") == episode)
                        & (pl.col("series") == series)
                        & pl.col("group_name").eq(group)
                    )
                    fig.add_trace(
                        go.Scatter(
                            x=line["offset"],
                            y=line["change"],
                            mode="lines+markers" if markers else "lines",
                            name=LEGEND[key],
                            line=dict(color=colour, width=width),
                            marker=dict(size=9, color=colour) if markers else None,
                            legendgroup=f"{group}-{series}",
                            showlegend=leg,
                        ),
                        row=1,
                        col=col,
                    )
        fig.add_hline(y=0, line=dict(color=GREY, width=1.0), row=1, col=col)
        fig.add_vline(
            x=0, line=dict(color=GREY, width=1.2, dash="dash"), row=1, col=col
        )
        fig.update_xaxes(
            title="Weeks from the Monday that completes the fall",
            tickvals=[-4, -3, -2, -1, 0, 1, 2, 3],
            range=[-4.2, 3.2],
            row=1,
            col=col,
        )
        fig.update_yaxes(
            title="Change of the net price (cents per litre)" if col == 1 else None,
            zeroline=False,
            row=1,
            col=col,
        )
    fig.update_annotations(font_size=18)
    fig.update_layout(
        template="plotly_white",
        font=FONT,
        width=1350,
        height=640,
        margin=dict(l=100, r=30, t=50, b=40),
        showlegend=True,
        legend=dict(orientation="h", y=-0.22, x=0.0, bgcolor="rgba(0,0,0,0)"),
    )
    return fig


def main() -> None:
    paths = read_paths()
    FIG.mkdir(parents=True, exist_ok=True)
    target = FIG / "fig_fall.png"
    fall_figure(paths).write_image(target, scale=2)
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
