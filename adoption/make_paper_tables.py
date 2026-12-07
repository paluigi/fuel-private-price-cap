"""The tables of the paper, generated from the results folder.

Main text (paper_tables_main.tex): the data on the eve of the cap, the
company timing, the counterfactual gaps, the contribution to inflation,
the model of the main text (the hazard of adopting the ceiling) and the
exposure regressions.

Appendix (paper_tables_app.tex): every cell of the two panels, the strata
and the band variant, the Brent model, the dating of the Bulletin, the
units of the station-level models, the test of proportional hazards, the
Cox model and the price-level regression, the brand groups, the weekly
profile, the model of the main text on two other samples, the exposure
regressions on every station, the alternative diesel ceiling, the step of
28 October, the operator proxy, the served margin, the pass-through of
the excise steps, persistence, inference and the reference days.

No number is typed by hand: every cell is read from a results file of
the results folder of `config` (FUEL_OUTPUT redirects it) or from a fact
file of revision/v3/facts/.

A coefficient with its standard error is written either in two cells
beside each other (two or three coefficients in a row) or on two rows
(more coefficients in a row). Text in a numeric (S) column is braced.

Run from adoption/: uv run python -I make_paper_tables.py, which writes
paper_tables_main.tex, paper_tables_app_a.tex, paper_tables_app_f.tex and
paper_tables_app_g.tex.
"""

from __future__ import annotations

import datetime as dt
import math
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
import paper_numbers as pn  # noqa: E402

TAB = config.OUT_DIR / "tables"
ALT = config.OUT_DIR / "alt_diesel_250" / "tables"
FACTS = config._REPO_ROOT / "revision" / "v3" / "facts"
FUELS = (("petrol", "Petrol"), ("diesel", "Diesel"))
REGISTRY = {"petrol": "Benzina", "diesel": "Gasolio"}
BRANDS = ("Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands")
EVERY = "All stations"
COVARIATES = (
    ("pre_gap_10c", "Gap before the cap (per 10 c/l)"),
    ("nn_dist_km", "Nearest other station (km)"),
    ("cap_dist_km_d0", "Nearest below the cutoff on day 0 (km)"),
    ("pop_1000", "Population of the cell (thousands)"),
    ("chain_10", "Stations of the operator (tens)"),
)
SAMPLES = (
    ("all", "All roadside stations"),
    ("non_announcing", "Outside the announcing brands"),
    ("white_pumps", "White pumps"),
)
ESTIMATORS = {"E1": "DiD", "E2": "Synthetic DiD"}
PRE = {"P1": "8 weeks", "P2": "11 weeks", "P3": "5 weeks"}
DONORS = {
    "ALL": "All countries",
    "P": "Five selected countries",
    "P+IE": "Selected countries, with Ireland",
    "W": "Eight countries (a sensitivity)",
}
DATING = {"A1": "Week's average", "A2": "Monday's price"}
MAIN = "DiD, all countries"
MONDAY = "DiD, all countries, Monday dating"
DASH = "{---}"
MIDRULE = "\\midrule"
EVE = config.CAP_DATE - dt.timedelta(days=1)
END = " " + 2 * chr(92) + chr(10)  # closes a row
# the days of the cap that end the periods of the weekly profile, as in
# R/hazard_periods.R (day 0 is the cap)
WEEKLY_BREAKS = (6, 13, 20, 33, 47, 63)


def read(name: str, folder: Path = TAB) -> pl.DataFrame:
    """A results file with dates parsed and R's NA read as null."""
    return pn.read(folder / name)


def one(frame: pl.DataFrame, **eq) -> dict:
    return pn.one(frame, **eq)


def value_or_none(frame: pl.DataFrame, column: str, **eq) -> float | None:
    """A value of one row, or None when the row does not exist."""
    for key, value in eq.items():
        frame = frame.filter(pl.col(key) == value)
    return None if frame.is_empty() else frame[column][0]


def blank(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


def num(x, digits: int = 2) -> str:
    """A number for an S column, or a dash; no negative zero."""
    if blank(x):
        return DASH
    text = f"{x:.{digits}f}"
    return text[1:] if text.startswith("-") and float(text) == 0 else text


def count(n) -> str:
    """A count for an S column, grouped by three digits."""
    return DASH if blank(n) else f"{{\\num{{{int(n)}}}}}"


def interval(low, high, digits: int = 2) -> str:
    """A closed range in brackets, for an S column: the only form that
    stays readable when both ends are negative."""
    return f"{{[{num(low, digits)}, {num(high, digits)}]}}"


def bracket(x, digits: int = 2) -> str:
    """A standard error in brackets, for an S column."""
    return f"{{({num(x, digits)})}}"


def pct(x, digits: int = 0) -> str:
    return DASH if blank(x) else f"{100 * x:.{digits}f}"


def pvalue(p, digits: int = 3) -> str:
    if blank(p):
        return DASH
    return "{$<0.001$}" if p < 0.001 else f"{p:.{digits}f}"


def day(d) -> str:
    return DASH if blank(d) else f"{d:%-d %b}"


def pair(
    fit: dict | None, digits: int = 3, scale: float = 1, column: str = "estimate"
) -> list[str]:
    """An estimate and its standard error, in two cells."""
    if fit is None:
        return [DASH, ""]
    return [num(fit[column] * scale, digits), bracket(fit["std_error"] * scale, digits)]


def block(
    label: str,
    cells: list[list[str]],
    lead: int = 0,
    tail: list[list[str]] | None = None,
) -> list[list[str]]:
    """Two rows of a coefficient table: `label`, `lead` empty cells, one
    column per estimate (`cells`, from `pair`), then `tail`; the standard
    errors stand below the estimates."""
    end = tail or []
    return [
        [label] + [""] * lead + [cell[0] for cell in cells] + [cell[0] for cell in end],
        [""] * (1 + lead) + [cell[1] for cell in cells] + [cell[1] for cell in end],
    ]


def title_of(title: str, numeric: bool) -> str:
    """The cell of a header. A title in a numeric column is braced, for
    siunitx; a `|` in a title breaks it on another line, so that a long
    title does not set the width of the column."""
    if title.startswith("{"):
        return title
    lines = title.split("|") if "|" in title else [title]
    if len(lines) == 1:
        return f"{{{title}}}" if numeric else title
    return "{\\shortstack{" + "\\\\".join(lines) + "}}"


def panel(text: str, span: int) -> list[list[str]]:
    """A panel: its title across all the columns."""
    return [[f"\\multicolumn{{{span}}}{{l}}{{\\textit{{{text}}}}}"]]


def table(
    label: str,
    caption: str,
    columns: str,
    header: list[str],
    rows: list,
    note: str = "",
    wide: bool = False,
    size: str = "",
    groups: list[tuple[int, str]] | None = None,
) -> str:
    """A booktabs table: caption on top, label, notes below.

    A row is a list of cells or one cell (a `panel`). Rows shorter than
    the header are completed with empty cells; a longer row is an error.
    `MIDRULE` writes a rule. `groups` adds a header row above `header`:
    a title over each group of columns.
    """
    kind = "table*" if wide else "table"
    assert len(columns) == len(
        header
    ), f"{label}: {len(columns)} columns for {len(header)} titles"
    assert sum(span for span, _ in groups) == len(header) if groups else True, label
    header = [
        title_of(title, spec == "S")
        for spec, title in zip(columns, header, strict=True)
    ]
    # no padding at the two ends of the rule
    columns = f"@{{}}{columns}@{{}}"
    above = (
        ""
        if not groups
        else "".join(
            f"\\multicolumn{{{span}}}{{c}}{{{title}}} "
            f"{' & ' if i < len(groups) - 1 else END}"
            for i, (span, title) in enumerate(groups)
        )
    )
    width = len(header)
    body = []
    for row in rows:
        if row == MIDRULE:
            body.append("\\midrule\n")
            continue
        cells = [row] if isinstance(row, str) else list(row)
        if len(cells) == 1 and cells[0].startswith("\\multicolumn{"):
            body.append(cells[0] + " \\\\\n")  # a panel: nothing to complete
            continue
        if len(cells) > width:
            raise ValueError(
                f"{label}: {len(cells)} cells for {width} columns: {cells[:3]}"
            )
        cells += [""] * (width - len(cells))
        body.append(" & ".join(cells) + " \\\\\n")
    notes = f"\\par\\smallskip\\footnotesize\\textit{{Notes:}} {note}\n" if note else ""
    if not size and (wide or len(header) >= 7):
        size = "small"
    # the smaller fonts go with less space between the columns
    padding = {"small": 4, "footnotesize": 3}.get(size)
    font = f"\\{size}\n" if size else ""
    if padding:
        font += f"\\setlength{{\\tabcolsep}}{{{padding}pt}}\n"
    return (
        f"\\begin{{{kind}}}[htbp]\\centering\n{font}"
        f"\\caption{{{caption}}}\\label{{{label}}}\n"
        f"\\begin{{tabular}}{{{columns}}}\n\\toprule\n{above}"
        f"{' & '.join(header)} \\\\\n\\midrule\n"
        + "".join(body)
        + f"\\bottomrule\n\\end{{tabular}}\n{notes}\\end{{{kind}}}\n\n"
    )


# ------------------------------------------------------------------ main text
def summary_table() -> str:
    """Table 1: the data on the eve of the cap."""
    groups = pl.read_csv(TAB / "station_groups.csv")
    roadside = groups.filter(pl.col("tipo_impianto") == config.ROADSIDE_TYPE).height
    daily = read(config.FUEL_DAILY_CSV.name)
    october = daily.filter(
        pl.col("date").is_between(dt.date(2026, 10, 1), config.OCTOBER_TO)
    )
    excise = read(config.EXCISE_DAILY_CSV.name)
    oil = read(config.OIL_FX_CSV.name)
    weekly = read("wob_weekly.csv")
    # the Bulletin is weekly: its last value on or before the eve
    italy = one(
        weekly.filter(pl.col("date") <= EVE).sort("date").tail(30), country="IT"
    )
    # the countries of the all-countries panel: those the leave-one-out drops
    donors = (
        read("cf_inference.csv")
        .filter(
            (pl.col("panel") == "all")
            & (pl.col("estimator") == "E1")
            & (pl.col("fuel") == "petrol")
            & (pl.col("method") == "leave-one-out")
        )["left_out"]
        .n_unique()
    )
    brent = oil.filter(
        (pl.col("date") <= EVE) & pl.col("brent_eur").is_not_null()
    ).sort("date")

    def cells(series: str, column: str, digits: int) -> list[str]:
        return [
            num(
                daily.filter(
                    (pl.col("date") == EVE)
                    & (pl.col("fuel") == REGISTRY[fuel])
                    & (pl.col("series") == series)
                )[column][0],
                digits,
            )
            for fuel, _ in FUELS
        ]

    rows = [
        ["Stations with a self-service price on the eve"] + cells("self", "n", 0),
        ["Mean self-service price on the eve, roadside (EUR/l)"]
        + cells("self_road", "mean_gross", 3),
        ["Mean served price on the eve, roadside (EUR/l)"]
        + cells("served_road", "mean_gross", 3),
        [
            f"Italy's net price, Bulletin of {italy['date']:%-d %B} (EUR/l)",
            num(italy["price_wo_tax_euro95"], 3),
            num(italy["price_wo_tax_diesel"], 3),
        ],
        ["Excise on the cap date (EUR/l)"]
        + [
            num(one(excise, date=config.CAP_DATE, fuel=REGISTRY[fuel])["excise"], 4)
            for fuel, _ in FUELS
        ],
        ["Self-service prices per day in October"]
        + [
            num(
                october.filter(
                    (pl.col("series") == "self") & (pl.col("fuel") == REGISTRY[f])
                )["n"].mean(),
                0,
            )
            for f, _ in FUELS
        ],
    ]
    return table(
        "tab:summary",
        "The data on the eve of the cap (27 September 2026)",
        "lSS",
        ["", "Petrol", "Diesel"],
        rows,
        f"The registry lists {roadside:,} roadside stations and "
        f"{groups.height - roadside:,} motorway "
        f"stations. The panel of donors counts {donors} countries. Brent was "
        f"{brent['brent_eur'][-1]:.2f} "
        "euro per barrel on the last trading day before the cap. Pump prices are gross "
        "of tax; the "
        "prices of the Bulletin are net of tax.",
    )


def timing_table() -> str:
    """Table 2: company timing on the roadside stations."""
    timing = read("company_timing.csv").filter(pl.col("stratum") == "road")
    days = ("day_0", "day_1", "day_3", "day_7", "day_14", "day_28")
    rows: list = []
    for fuel, label in FUELS:
        rows += panel(label, 9)
        for brand in BRANDS:
            r = one(timing, fuel=fuel, brand=brand)
            rows.append(
                [brand, num(r["days_to_half"], 0), num(r["days_to_ninety"], 0)]
                + [pct(r[c]) for c in days]
            )
    return table(
        "tab:timing",
        "Company timing: roadside stations priced below the cutoff, by brand group",
        "lSSSSSSSS",
        [
            "Brand group",
            "Days to half",
            "Days to 9|in 10",
            "Day 0",
            "Day 1",
            "Day 3",
            "Day 7",
            "Day 14",
            "Day 28",
        ],
        rows,
        "A unit adopts on the first day its self-service price is strictly below the "
        "cutoff. Day 0 is "
        "28 September. Days to half (to nine in ten): the first day on which half "
        "(nine in ten) of the "
        "stations of the brand group are below the cutoff. The last six columns give "
        "the share of the "
        "stations below the cutoff on the day, in per cent.",
    )


def gaps_table() -> str:
    """Table 3: the counterfactual gaps."""
    grid = read("cf_grid.csv")
    ranges = read("cf_range.csv")

    def cell(estimator: str, window: str, fuel: str, statistic: str) -> str:
        return num(
            one(
                grid,
                panel="all",
                estimator=estimator,
                pre="P1",
                dating="A1",
                donors="ALL",
                series="all",
                window=window,
                fuel=fuel,
                sparsified=False,
            )[statistic]
        )

    rows: list = []
    for estimator, label in ESTIMATORS.items():
        rows += panel(label, 3)
        for statistic, window, what in (
            ("H1", "headline", "October (28 September to 31 October)"),
            ("H2", "headline", "Four complete weeks (28 September to 25 October)"),
            ("H1", "extended", "October, fit on the extended window"),
            ("H3", "extended", "Extended window (28 September to 30 November)"),
        ):
            rows.append(
                [what] + [cell(estimator, window, fuel, statistic) for fuel, _ in FUELS]
            )
    rows += panel("Range of the October gap over the cells of a panel", 3)
    for panel_name, what in (
        ("all", "All countries"),
        ("selected", "Selected countries"),
    ):
        cells, n_cells = [], None
        for fuel, _ in FUELS:
            r = one(ranges, panel=panel_name, fuel=fuel)
            cells.append(interval(r["range_min"], r["range_max"]))
            n_cells = r["n_cells"]
        rows.append([f"{what} ({n_cells} cells)"] + cells)
    return table(
        "tab:gaps",
        "The gap between actual and no-cap prices, cents per litre",
        "lSS",
        ["", "Petrol", "Diesel"],
        rows,
        "A gap is the actual price minus the no-cap price, on net prices: a negative "
        "gap is a price "
        "below the no-cap path. A cell combines an estimator, a pre-period, a dating "
        "of the Bulletin "
        "and a set of donors; Table~\\ref{tab:selected} lists every cell.",
    )


def inflation_table() -> str:
    """Table 4: the contribution to inflation."""
    summary = read("inflation_summary.csv")
    november = read("inflation_november.csv")
    items = read("inflation_all_items.csv")
    ranges = read("inflation_range.csv")
    ranges_nov = read("inflation_range_november.csv")
    both = "petrol and diesel"

    def cells(frame: pl.DataFrame, field: str, digits: int) -> list[str]:
        """The three columns of the fuels; the column of all items is left empty."""
        return [
            num(one(frame, variant=MAIN, fuel=f)[field], digits)
            for f in ("petrol", "diesel", both)
        ]

    def items_cell(rate: str, column: str, digits: int) -> list[str]:
        return [
            DASH,
            DASH,
            DASH,
            num(one(items, variant=MAIN, rate=rate)[column], digits),
        ]

    def range_row(frame: pl.DataFrame, field: str, what: str) -> list[str]:
        """A row of the range panel: the range of the effect over the cells
        that form the all-countries panel, by fuel and for the two fuels
        together (cell by cell)."""
        key = ["estimator", "pre", "dating", "donors"]
        joined = (
            frame.filter(
                (pl.col("panel") == "all")
                & pl.col("in_panel")
                & (pl.col("fuel") == "petrol")
            )
            .select(key + [pl.col(field).alias("petrol")])
            .join(
                frame.filter(
                    (pl.col("panel") == "all")
                    & pl.col("in_panel")
                    & (pl.col("fuel") == "diesel")
                ).select(key + [pl.col(field).alias("diesel")]),
                on=key,
                how="inner",
            )
            .with_columns(both=pl.col("petrol") + pl.col("diesel"))
        )
        fuels = [
            interval(joined[f].min(), joined[f].max())
            for f in ("petrol", "diesel", "both")
        ]
        return [f"{what} ({joined.height} cells)"] + fuels + [""]

    rows: list = []
    rows += panel("October, month on month", 5)
    rows.append(
        ["Gap on the reference days (cents per litre)"]
        + cells(summary, "gap_cpl", 2)
        + [""]
    )
    rows.append(["Rate, actual (per cent)"] + cells(summary, "mom_actual", 2) + [""])
    rows.append(
        ["Rate without the cap (per cent)"] + cells(summary, "mom_nocap", 2) + [""]
    )
    rows.append(["Effect of the cap (points)"] + cells(summary, "effect", 3) + [""])
    rows.append(
        ["All-items rate, official (per cent)"]
        + items_cell("month on month", "official", 1)
    )
    rows.append(
        ["All-items rate without the cap (per cent)"]
        + items_cell("month on month", "nocap", 2)
    )
    rows += panel("October, year on year", 5)
    rows.append(["Rate, actual (per cent)"] + cells(summary, "yoy_actual", 2) + [""])
    rows.append(
        ["Rate without the cap (per cent)"] + cells(summary, "yoy_nocap", 2) + [""]
    )
    rows.append(["Effect of the cap (points)"] + cells(summary, "effect_yoy", 3) + [""])
    rows.append(
        ["All-items rate, official (per cent)"]
        + items_cell("year on year", "official", 1)
    )
    rows.append(
        ["All-items rate without the cap (per cent)"]
        + items_cell("year on year", "nocap", 2)
    )
    rows += panel("November, month on month", 5)
    rows.append(
        ["Gap on the reference days of November (c/l)"]
        + cells(november, "gap_cpl", 2)
        + [""]
    )
    rows.append(["Rate, actual (per cent)"] + cells(november, "mom_actual", 2) + [""])
    rows.append(
        ["Rate without the cap (per cent)"] + cells(november, "mom_nocap", 2) + [""]
    )
    rows.append(["Effect of the cap (points)"] + cells(november, "effect", 3) + [""])
    rows.append(
        ["All-items rate, official (per cent)"]
        + items_cell("month on month (November)", "official", 1)
    )
    rows.append(
        ["All-items rate without the cap (per cent)"]
        + items_cell("month on month (November)", "nocap", 2)
    )
    rows += panel("September to November, cumulative", 5)
    rows.append(
        ["Rate, actual (per cent)"] + cells(november, "cumulative_actual", 2) + [""]
    )
    rows.append(
        ["Rate without the cap (per cent)"]
        + cells(november, "cumulative_nocap", 2)
        + [""]
    )
    rows.append(
        ["Effect of the cap (points)"] + cells(november, "effect_cumulative", 3) + [""]
    )
    rows += panel("Range of the effect over the cells of the panel (points)", 5)
    rows.append(range_row(ranges, "effect", "October, month on month"))
    rows.append(range_row(ranges_nov, "effect_november", "November, month on month"))
    rows.append(range_row(ranges_nov, "effect_cumulative", "September to November"))
    return table(
        "tab:inflation",
        "The contribution of the cap to inflation: all countries, "
        "difference-in-differences",
        "lSSSS",
        ["", "Petrol", "Diesel", "Both fuels", "All items"],
        rows,
        "The effect is the weight of the fuel in the all-items basket times the "
        "difference between "
        "the actual rate and the rate without the cap, in points of the all-items "
        "rate. The rates of "
        "the fuels come from the registry's prices on the reference days (the 1st, the "
        "11th and the "
        "21st of a month); the official rate of the fuels in October is in "
        "Table~\\ref{tab:inflation-check}. The weights are those of the month. The "
        "last three rows "
        "give the smallest and the largest effect over the cells of the panel. The "
        "indices of the "
        "fuel items of November are not published: the rates of November rest on the "
        "registry's "
        "prices; the all-items rate of November is the one published for the month.",
        size="small",
    )


HAZARD_HEADER = [
    "",
    "October|only",
    "Extended|window",
    "October",
    "November",
    "Change",
    "p",
]
COVARIATE_NOTES = (
    "Gap before the cap: the mean self-service price of the unit over the week to 27 "
    "September "
    "minus the cutoff of the first day. Nearest other station: the distance to the "
    "nearest other "
    "station with a self-service price. Nearest below the cutoff on day 0: the "
    "distance to the "
    "nearest station already below the cutoff on the first day. Population of the "
    "cell: the "
    "inhabitants of the census cell of the station. Stations of the operator: the "
    "stations run by "
    "the same operator."
)
HAZARD_COLUMNS = "lSSSSSS"


def hazard_rows(hazard: pl.DataFrame, tests: pl.DataFrame, sample: str) -> list:
    """The model of the main text on one sample: the two specifications
    and what the fits use."""

    def coefficient(
        spec: str, covariate: str, period: str | None = None, window: str = "extended"
    ) -> dict:
        frame = hazard.filter(
            (pl.col("window") == window)
            & (pl.col("sample") == sample)
            & (pl.col("spec") == spec)
            & (pl.col("covariate") == covariate)
        )
        if period is not None:
            frame = frame.filter(pl.col("period") == period)
        return one(frame)

    rows: list = panel("One coefficient per covariate", 7)
    for covariate, label in COVARIATES:
        rows += block(
            label,
            [
                pair(coefficient("one", covariate, window="headline")),
                pair(coefficient("one", covariate)),
            ],
        )
    rows += panel("One coefficient for October and one for November", 7)
    for covariate, label in COVARIATES:
        test = one(tests, sample=sample, covariate=covariate)
        rows += block(
            label,
            [
                pair(coefficient("oct_nov", covariate, "oct")),
                pair(coefficient("oct_nov", covariate, "nov")),
                pair(test, column="difference"),
            ],
            lead=2,
            tail=[[pvalue(test["p_value"]), ""]],
        )
    october_only = coefficient("one", "pre_gap_10c", window="headline")
    extended = coefficient("one", "pre_gap_10c")
    october = coefficient("oct_nov", "pre_gap_10c", "oct")
    november = coefficient("oct_nov", "pre_gap_10c", "nov")
    rows.append(MIDRULE)
    rows.append(
        [
            "Units",
            count(october_only["units"]),
            count(extended["units"]),
            count(october["units"]),
            count(november["at_risk"]),
            "",
            "",
        ]
    )
    rows.append(
        [
            "Rows at risk (station-days)",
            count(october_only["rows"]),
            count(extended["rows"]),
            "",
            "",
            "",
            "",
        ]
    )
    rows.append(
        [
            "Units that adopted",
            count(october_only["events"]),
            count(extended["events"]),
            count(october["events"]),
            count(november["events"]),
            "",
            "",
        ]
    )
    return rows


def hazard_note(tests: pl.DataFrame, sample: str) -> str:
    joint = one(tests, sample=sample, covariate="joint")
    p = "< 0.001" if joint["p_value"] < 0.001 else f"= {joint['p_value']:.3f}"
    return (
        "Discrete-time logit hazard with day and region fixed effects and the fuel; "
        "standard errors clustered by operator in brackets, below the coefficients. "
        "A coefficient is a log-odd of adopting on a day for a unit not yet below "
        "the cutoff. The windows are 28 September to 31 October (October only) and "
        "28 September to 30 November (extended). The change is the October "
        "coefficient minus the November one; the last column its p-value. The "
        f"joint test of the {pn.word(len(COVARIATES))} differences: "
        f"$\\chi^2 = {joint['statistic']:.1f}$, p {p}. "
        + COVARIATE_NOTES
        + " Units: the stations and fuels a fit keeps; rows at risk: station-days; "
        "units that adopted: by the end of the window, or in the period. Units at "
        "risk in November: those not yet below the cutoff on 31 October."
    )


def hazard_table() -> str:
    """Table 5: the model of the main text."""
    hazard = read("hazard_periods.csv")
    tests = read("hazard_periods_tests.csv")
    return table(
        "tab:hazard",
        "The hazard of adopting the ceiling: every roadside station",
        HAZARD_COLUMNS,
        HAZARD_HEADER,
        hazard_rows(hazard, tests, "all"),
        hazard_note(tests, "all"),
    )


def exposure_rows(
    frame: pl.DataFrame, stations: str, sample: str = "non_announcing"
) -> list:
    base = frame.filter(
        (pl.col("window") == "extended")
        & (pl.col("stations") == stations)
        & (pl.col("sample") == sample)
        & (pl.col("model") == "base")
        & (pl.col("radius") == 3)
        & (pl.col("cluster") == "operator")
        & (pl.col("brand") == "all")
        & (pl.col("outcome") == "change")
    )
    rows: list = []
    for date_ in base["date"].unique().sort():
        cells: list[str] = []
        for fuel, _ in FUELS:
            cells += pair(one(base, date=date_, fuel=fuel), 2)
        rows.append([day(date_)] + cells)
    return rows


def exposure_table() -> str:
    """Table 6: the exposure regressions."""
    results = read("exposure_results.csv")
    rows = panel("By day: the change of the price since the eve of the cap", 5)
    rows += exposure_rows(results, "roadside")
    rows += panel("26 October: alternatives to the baseline", 5)
    base = results.filter(
        (pl.col("window") == "headline")
        & (pl.col("stations") == "roadside")
        & (pl.col("sample") == "non_announcing")
        & (pl.col("date") == dt.date(2026, 10, 26))
        & (pl.col("outcome") == "change")
    )

    def alternative(label: str, **eq) -> list[str]:
        cells: list[str] = []
        for fuel, _ in FUELS:
            cells += pair(one(base, fuel=fuel, **eq), 2)
        return [label] + cells

    rows.append(
        alternative(
            "Exposure within 1 kilometre", model="base", radius=1, cluster="operator"
        )
    )
    rows.append(
        alternative(
            "Exposure within 3 kilometres (the baseline)",
            model="base",
            radius=3,
            cluster="operator",
        )
    )
    rows.append(
        alternative(
            "Exposure within 5 kilometres", model="base", radius=5, cluster="operator"
        )
    )
    rows.append(
        alternative(
            "Standard errors clustered by brand group",
            model="base",
            radius=3,
            cluster="brand",
        )
    )
    rows.append(
        alternative(
            "Brand-group fixed effects", model="brand_fe", radius=3, cluster="operator"
        )
    )
    for brand in ("Esso", "Other brands", "White pumps"):
        rows.append(
            alternative(
                f"Stations of {brand} only",
                model="by_brand",
                radius=3,
                cluster="operator",
                brand=brand,
            )
        )
    return table(
        "tab:exposure",
        "The exposure to the announcing brands and the change of the price since the "
        "eve: roadside "
        "stations outside the announcing brands",
        "lSSSS",
        ["Day or specification", "Petrol", "", "Diesel", ""],
        rows,
        "The exposure of a station is the share of the other stations within 3 "
        "kilometres carrying "
        "the banner of an announcing brand on the eve of the cap. Coefficient of the "
        "exposure, in "
        "cents per litre for a change from no such neighbour to all of them; standard "
        "errors "
        "clustered by operator in brackets. Controls: price of the eve, logarithm of "
        "the population, "
        "distance to the nearest other station, region fixed effects.",
    )


# -------------------------------------------------------------------- appendix
def selected_panel_table() -> str:
    """Appendix: every cell of both panels."""
    grid = read("cf_grid.csv").filter(
        (pl.col("series") == "all") & ~pl.col("sparsified")
    )
    key = ["estimator", "pre", "dating", "donors"]
    names = {
        "ALL": "All countries",
        "P": "Five countries",
        "P+IE": "Five, with Ireland",
        "W": "Eight countries",
    }
    rows: list = []
    for panel_name, label in (
        ("all", "All countries"),
        ("selected", "Selected countries"),
    ):
        rows += panel(label, 8)
        cells = (
            grid.filter(
                (pl.col("panel") == panel_name)
                & (pl.col("fuel") == "petrol")
                & (pl.col("window") == "headline")
            )
            .select(key)
            .unique()
            .sort(key)
        )
        for c in cells.iter_rows(named=True):
            values = [
                num(
                    value_or_none(
                        grid, statistic, panel=panel_name, fuel=fuel, window=window, **c
                    )
                )
                for window, statistic in (("headline", "H1"), ("extended", "H3"))
                for fuel, _ in FUELS
            ]
            rows.append(
                [
                    ESTIMATORS[c["estimator"]],
                    PRE[c["pre"]],
                    DATING[c["dating"]],
                    names[c["donors"]],
                ]
                + values
            )
    return table(
        "tab:selected",
        "Every cell of the two panels: the gap, cents per litre",
        "llllSSSS",
        [
            "Estimator",
            "Pre-period",
            "Timing",
            "Donors",
            "Petrol,|October",
            "Diesel,|October",
            "Petrol,|extended",
            "Diesel,|extended",
        ],
        rows,
        "Net prices. October is the mean of 28 September to 31 October; extended the "
        "mean over the "
        "whole extended window, 28 September to 30 November, from the fit on it, where "
        "the cell is "
        "estimated on it. The "
        "pre-periods are the 8, the 11 and the 5 weeks before the cap. The five "
        "countries are "
        "Belgium, Finland, Lithuania, Luxembourg and the Netherlands; with Ireland, to "
        "31 October; "
        "the eight countries add Cyprus, Greece and Slovakia. The panel of the "
        "selected countries is "
        "formed by the first two sets of donors; the eight countries are a "
        "sensitivity.",
        wide=True,
        size="footnotesize",
    )


def strata_table() -> str:
    """Appendix: the strata of the Italian series and the band variant."""
    grid = read("cf_grid.csv")
    names = {
        "all": "Every price (the baseline)",
        "self_road": "Self-service, roadside",
        "self_motorway": "Self-service, motorway",
        "served_road": "Served, roadside",
        "served_motorway": "Served, motorway",
        "band": "Every price, band variant",
    }
    rows: list = []
    for series, label in names.items():
        rows.append(
            [label]
            + [
                num(
                    one(
                        grid,
                        panel="all",
                        estimator="E1",
                        pre="P1",
                        dating="A1",
                        donors="ALL",
                        series=series,
                        window=window,
                        fuel=fuel,
                        sparsified=False,
                    )["H1"]
                )
                for window in ("headline", "extended")
                for fuel, _ in FUELS
            ]
        )
    return table(
        "tab:strata",
        "The Italian series and the band variant: the gap of the DiD, cents per litre",
        "lSSSS",
        ["Series of the Italian price", "Petrol", "Diesel", "Petrol", "Diesel"],
        rows,
        "Net prices, all countries; the mean gap over October. Each series replaces "
        "the Italian "
        "price of the primary cell. The last two columns give the October of the fit "
        "on the extended "
        "window. The band variant leaves out every price further than 25 per cent from "
        "the mean of "
        "its province, fuel, service type and day.",
        groups=[(1, ""), (2, "October"), (2, "October, extended fit")],
    )


def brent_table() -> str:
    """Appendix: the Brent model."""
    box = read("brent_box_summary.csv")
    rows = []
    for fuel, label in FUELS:
        r = one(box, fuel=fuel)
        rows.append(
            [
                label,
                num(r["p"], 0),
                num(r["q"], 0),
                num(r["long_run_elasticity"], 3),
                num(r["backtest_rmse"], 2),
                num(r["backtest_rmse_rw"], 2),
                num(r["backtest_bias"], 2),
                num(r["H1"], 2),
                num(r["H1_bias_adjusted"], 2),
            ]
        )
    return table(
        "tab:brent",
        "The Brent model: fit, backtest and gaps",
        "lSSSSSSSS",
        [
            "Fuel",
            "Lags of|the price",
            "Lags of|Brent",
            "Long-run|elasticity",
            "RMSE",
            "RMSE,|random|walk",
            "Bias",
            "Gap,|October",
            "Gap, adjusted|for the bias",
        ],
        rows,
        "An autoregressive distributed-lag model of Italy's net price on Brent in "
        "euro, in logarithms, fitted on the pre-period. The backtest fits to 23 "
        "August and projects the thirty-four days to 26 September: RMSE and bias "
        "in cents per litre, the bias being the mean of the actual price minus "
        "the projected one. The gap is the mean of October (cents per litre); the "
        "adjusted gap subtracts the bias. The projection is corrected for the "
        "reversion of the logarithm.",
        wide=True,
        size="footnotesize",
    )


def dating_table() -> str:
    """Appendix: the validation under the Monday's price (A2)."""
    grid = read("cf_grid.csv")
    summary = read("inflation_summary.csv")
    november = read("inflation_november.csv")
    rows: list = []
    for dating, label in (
        ("A1", "The week's average (the primary convention)"),
        ("A2", "The Monday's price"),
    ):
        rows += panel(label, 4)
        for window, what in (("headline", "October"), ("extended", "extended window")):
            for estimator, name in ESTIMATORS.items():
                # H1: the mean over October; H3: over the whole extended window
                statistic = "H1" if window == "headline" else "H3"
                gaps = [
                    num(
                        one(
                            grid,
                            panel="all",
                            estimator=estimator,
                            pre="P1",
                            dating=dating,
                            donors="ALL",
                            series="all",
                            window=window,
                            fuel=fuel,
                            sparsified=False,
                        )[statistic]
                    )
                    for fuel, _ in FUELS
                ]
                rows.append([f"{name}: gap, {what} (cents per litre)"] + gaps + [DASH])
        variant = MAIN if dating == "A1" else MONDAY
        october = one(summary, variant=variant, fuel="petrol and diesel")
        nov = one(november, variant=variant, fuel="petrol and diesel")
        for what, value in (
            ("the October rate, month on month", october["effect"]),
            ("the November rate, month on month", nov["effect"]),
            ("the price level since September", nov["effect_cumulative"]),
        ):
            rows.append(
                [f"DiD: effect on {what} (points)"] + [DASH, DASH, num(value, 3)]
            )
    return table(
        "tab:dating",
        "The timing of the Bulletin: the two conventions",
        "lSSS",
        ["", "Petrol", "Diesel", "Both fuels"],
        rows,
        "Net prices, all countries. The gaps are means over October and over the whole "
        "extended "
        "window; the effects are those of the DiD on the all-items rate. The second "
        "panel places "
        "each value of the Bulletin on the Monday it is dated.",
    )


def units_table() -> str:
    """Appendix: the units of the station-level models."""
    units = read("w6_units.csv", FACTS)
    reasons = [
        ("file", "In the input file (roadside and motorway)"),
        ("motorway", "Motorway stations"),
        ("region", "Roadside, without a region"),
        ("covariate", "Roadside, with a null covariate"),
        ("used", "Units the models use"),
    ]
    rows = [
        [label]
        + [
            count(one(units, window=w, reason=r)["units"])
            for w in ("headline", "extended")
        ]
        for r, label in reasons
    ]
    rows.append(
        ["Adopted by the end of the window"]
        + [
            count(one(units, window=w, reason="used")["adopted"])
            for w in ("headline", "extended")
        ]
    )
    return table(
        "tab:units",
        "The units of the station-level models",
        "lSS",
        [
            "Units (a station and a fuel)",
            "28 September|to 31 October",
            "28 September|to 30 November",
        ],
        rows,
        "A unit leaves the models at the first step that applies to it; the counts of "
        "each row "
        "are those left after the step. A null covariate is a missing value of a "
        "variable the models "
        "use.",
        size="small",
    )


def ph_table() -> str:
    """Appendix: the test of the proportional-hazards assumption."""
    ph = read("w6_cox_ph.csv", FACTS)
    terms = (
        ("pre_gap_10c", "Gap"),
        ("nn_dist_km", "Nearest|station"),
        ("cap_dist_km_d0", "Day 0"),
        ("pop_1000", "Population"),
        ("chain_10", "Operator"),
        ("fuel", "Fuel"),
        ("GLOBAL", "All"),
    )
    names = {
        "all": "All stations",
        "non_announcing": "Outside the brands",
        "white_pumps": "White pumps",
    }
    rows: list = []
    for window, label in (
        ("headline", "October only"),
        ("extended", "Extended window"),
    ):
        rows += panel(label, 8)
        for sample, _ in SAMPLES:
            rows.append(
                [names[sample]]
                + [
                    pvalue(one(ph, window=window, sample=sample, term=t)["p"])
                    for t, _ in terms
                ]
            )
    return table(
        "tab:ph",
        "Test of the proportional-hazards assumption of the Cox model: p-values",
        "lSSSSSSS",
        [
            "Sample",
            "Gap",
            "Nearest|station",
            "Day 0",
            "Population",
            "Operator",
            "Fuel",
            "All",
        ],
        rows,
        "Scaled Schoenfeld residuals of the Cox model of Table~\\ref{tab:models}; a "
        "small p-value "
        "rejects the assumption that a covariate multiplies the hazard by the same "
        "factor on every "
        "day. The columns are the covariates of Table~\\ref{tab:hazard}, with their "
        "names there; "
        "day 0: the distance of that day; operator: the stations of the operator.",
        wide=True,
        size="footnotesize",
    )


def models_table() -> str:
    """Appendix: the Cox model and the price-level regression, by sample."""
    models = read("station_models.csv")
    terms = COVARIATES + (("fuelpetrol", "Petrol (the reference: diesel)"),)
    header = ["", "October|only", "Extended|window", "October|only", "Extended|window"]

    def fit(window: str, set_name: str, sample: str, term: str) -> dict | None:
        frame = models.filter(
            (pl.col("window") == window)
            & (pl.col("set") == set_name)
            & (pl.col("model") == "base")
            & (pl.col("sample") == sample)
            & (pl.col("term") == term)
        )
        return None if frame.is_empty() else frame.row(0, named=True)

    rows: list = []
    for sample, what in SAMPLES:
        rows += panel(what, 5)
        for term, label in terms:
            rows += block(
                label,
                [
                    pair(fit("headline", "duration_cox", sample, term)),
                    pair(fit("extended", "duration_cox", sample, term)),
                    pair(fit("headline", "price_lpm", sample, term), 2, 100),
                    pair(fit("extended", "price_lpm", sample, term), 2, 100),
                ],
            )
        used = [
            f
            for f in (
                fit("headline", "duration_cox", sample, "pre_gap_10c"),
                fit("extended", "duration_cox", sample, "pre_gap_10c"),
                fit("headline", "price_lpm", sample, "pre_gap_10c"),
                fit("extended", "price_lpm", sample, "pre_gap_10c"),
            )
            if f is not None
        ]
        rows.append(MIDRULE)
        rows.append(["Units"] + [count(f["units"]) for f in used])
        rows.append(["Units that adopted"] + [count(f["events"]) for f in used])
    return table(
        "tab:models",
        "The Cox model and the price-level regression, by sample",
        "lSSSS",
        header,
        rows,
        "Roadside stations; standard errors clustered by operator in brackets. The Cox "
        "model and "
        "the regression of the price level (the adoption by the end of the window) "
        "have the "
        "covariates of the main-text model and the fuel.",
        wide=True,
        size="small",
        groups=[
            (1, ""),
            (2, "Cox model (log hazard ratio)"),
            (2, "Price level (percentage points)"),
        ],
    )


def brand_table() -> str:
    """Appendix: the brand-group fixed effects."""
    models = read("station_models.csv")
    rows: list = []
    # the fixed effects of the discrete-time hazard are absorbed and not
    # reported by its estimator
    for set_name, label, scale, digits in (
        ("price_lpm", "Price level (percentage points)", 100, 1),
        ("duration_cox", "Cox model (log hazard ratio)", 1, 3),
    ):
        rows += panel(f"{label}: difference to Eni", 5)
        for brand in BRANDS[1:]:
            cells: list[str] = []
            for window in ("headline", "extended"):
                r = one(
                    models,
                    window=window,
                    set=set_name,
                    model="brand",
                    sample="all",
                    term=f"brand{brand}",
                )
                cells += pair(r, digits, scale)
            rows.append([brand] + cells)
    return table(
        "tab:brand",
        "The brand groups with the covariates of the models: difference to Eni",
        "lSSSS",
        ["Brand group", "October|only", "", "Extended|window", ""],
        rows,
        "Every roadside station, the covariates of the main-text model and the fuel "
        "included; "
        "standard errors clustered by operator in brackets.",
    )


def weekly_table() -> str:
    """Appendix: one coefficient per period."""
    hazard = read("hazard_periods.csv")
    cap = config.CAP_DATE
    periods = [f"p{i + 1}" for i in range(len(WEEKLY_BREAKS))]
    start, labels = -1, []
    for end in WEEKLY_BREAKS:
        labels.append(
            f"{cap + dt.timedelta(days=start + 1):%-d %b}|to "
            f"{cap + dt.timedelta(days=end):%-d %b}"
        )
        start = end
    rows: list = []
    for sample, what in (
        ("all", "All roadside stations"),
        ("non_announcing", "Outside the announcing brands"),
    ):
        rows += panel(what, 7)
        for covariate, label in COVARIATES:
            rows += block(
                label,
                [
                    pair(
                        one(
                            hazard,
                            window="extended",
                            sample=sample,
                            spec="weekly",
                            covariate=covariate,
                            period=period,
                        )
                    )
                    for period in periods
                ],
            )
    return table(
        "tab:weekly",
        "One coefficient per period: the model of the main text on the extended window",
        "lSSSSSS",
        ["Covariate"] + labels,
        rows,
        "Estimate with its standard error in brackets; day and region fixed effects; "
        "standard errors "
        "clustered by operator. As Table~\\ref{tab:hazard}.",
        wide=True,
        size="footnotesize",
    )


def hazard_sample_table(sample: str, label: str, caption: str) -> str:
    """Appendix: the model of the main text on one sample."""
    hazard = read("hazard_periods.csv")
    tests = read("hazard_periods_tests.csv")
    return table(
        label,
        caption,
        HAZARD_COLUMNS,
        HAZARD_HEADER,
        hazard_rows(hazard, tests, sample),
        "As Table~\\ref{tab:hazard}. " + hazard_note(tests, sample),
        size="small",
    )


def exposure_all_table() -> str:
    """Appendix: the exposure regressions on every station."""
    results = read("exposure_results.csv")
    rows = panel("Roadside stations (the main text)", 5)
    rows += exposure_rows(results, "roadside")
    rows += panel(
        "Every station, with an indicator of the motorway station among the controls", 5
    )
    rows += exposure_rows(results, "all")
    return table(
        "tab:exposure-all",
        "The exposure regressions by day: roadside stations and every station",
        "lSSSS",
        ["Day", "Petrol", "", "Diesel", ""],
        rows,
        "Stations outside the announcing brands; the change of the price since the "
        "eve. As "
        "Table~\\ref{tab:exposure}.",
    )


def diesel_alternative_table() -> str:
    """Appendix: the alternative diesel ceiling."""
    rows: list = []
    for sample, what in (
        ("all", "Every roadside station"),
        ("non_announcing", "Roadside stations outside the announcing brands"),
    ):
        for folder, label in (
            (TAB, "the rule, 2.261"),
            (ALT, "the alternative, 2.250"),
        ):
            hazard = read("hazard_periods.csv", folder)
            tests = read("hazard_periods_tests.csv", folder)
            rows += panel(f"{what}: {label}", 6)
            for covariate, name in COVARIATES:
                october = one(
                    hazard,
                    window="extended",
                    sample=sample,
                    spec="oct_nov",
                    covariate=covariate,
                    period="oct",
                )
                nov = one(
                    hazard,
                    window="extended",
                    sample=sample,
                    spec="oct_nov",
                    covariate=covariate,
                    period="nov",
                )
                test = one(tests, sample=sample, covariate=covariate)
                rows.append(
                    [name] + pair(october) + pair(nov) + [pvalue(test["p_value"])]
                )
    return table(
        "tab:diesel-alt",
        "The diesel cutoff of 2.250 instead of 2.261: the model of the main text",
        "lSSSSS",
        ["Covariate", "October", "", "November", "", "p of|the change"],
        rows,
        "One coefficient for October and one for November. The alternative cutoff is "
        "2.250 euro per "
        "litre on every day from 23 October on which the rule gives 2.261. As "
        "Table~\\ref{tab:hazard}.",
        size="small",
    )


def pass_october_table() -> str:
    """Appendix: the step of 28 October with its interval."""
    step = read("pass_through_interval.csv")
    horizons = (0, 1, 3, 7)
    header = ["Brand group"] + [f"Day {h}" for h in horizons]

    def row(fuel: str, brand: str, field: str) -> list[str]:
        cells = []
        for h in horizons:
            r = one(step, fuel=fuel, brand=brand, horizon=h)
            cells.append(
                num(r[field])
                if field == "change_cl"
                else interval(r["pass_through_low"], r["pass_through_high"])
            )
        return [brand] + cells

    gross = step["gross_change_cl"][0]
    rows: list = panel(
        "Diesel: the pass-through of the cut, with its 95 per cent interval", 5
    )
    rows += [row("diesel", brand, "pass_through") for brand in (EVERY,) + BRANDS]
    rows += panel("Petrol: the change of the price since the eve, cents per litre", 5)
    rows += [row("petrol", brand, "change_cl") for brand in (EVERY,) + BRANDS]
    return table(
        "tab:pass-october",
        "The step of 28 October: the pass-through of the diesel cut and the change of "
        "the petrol price",
        "lSSSS",
        header,
        rows,
        f"The cut of the diesel excise is {gross:.2f} cents per litre gross of VAT. "
        f"Diesel: the mean "
        "change of the price since the eve over the gross change of the excise, with "
        "its 95 per cent "
        "interval (standard errors clustered by operator). Petrol: the mean change "
        "since the eve; its "
        "excise does not change. Roadside stations, self-service prices.",
    )


def operator_table() -> str:
    """Appendix: the operator proxy."""
    proxy = read("w5_operator_proxy.csv", FACTS)
    rows: list = []
    # the proxy separates the operators of one banner: the groups of
    # banners (white pumps, other brands) are left out
    for fuel, label in FUELS:
        rows += panel(label, 7)
        for brand in BRANDS[:5]:
            cells: list[str] = []
            for kind in ("company-owned", "dealer"):
                frame = proxy.filter(
                    (pl.col("brand") == brand)
                    & (pl.col("operator_type") == kind)
                    & (pl.col("fuel") == fuel)
                )
                cells += [pct(frame[c][0]) for c in ("day_0", "day_7", "day_28")]
            rows.append([brand] + cells)
    return table(
        "tab:operator",
        "Stations below the cutoff by day: company-owned stations and dealers (per "
        "cent)",
        "lSSSSSS",
        ["Brand group", "Day 0", "Day 7", "Day 28", "Day 0", "Day 7", "Day 28"],
        rows,
        "Roadside stations, self-service prices. The operator with the most stations "
        "under a banner "
        "marks the company-owned stations; the other operators of the banner are "
        "dealers. The first "
        "three columns give the company-owned stations, the last three the dealers.",
    )


def margin_table() -> str:
    """Appendix: the served margin."""
    margin = read("w5_served_margin.csv", FACTS)
    weeks = sorted(margin["week"].unique())
    rows: list = []
    for type_, label in (
        ("road", "Roadside stations"),
        ("motorway", "Motorway stations"),
    ):
        rows += panel(label, 3)
        for week in weeks:
            rows.append(
                [f"Week of {week:%-d %b}"]
                + [
                    num(one(margin, week=week, fuel=fuel, type=type_)["margin_cl"], 1)
                    for fuel, _ in (("diesel", "Diesel"), ("petrol", "Petrol"))
                ]
            )
    return table(
        "tab:margin",
        "The served price minus the self-service price, cents per litre",
        "lSS",
        ["", "Diesel", "Petrol"],
        rows,
        "Mean over the days of the week, which starts on the Monday; every station of "
        "the type.",
    )


def pass_through_table() -> str:
    """Appendix: the pass-through of the excise steps."""
    steps = read("pass_through_steps.csv").filter(pl.col("brand") == "All stations")
    rows: list = []
    for in_force, label in (
        (False, "Steps before the cap"),
        (True, "Steps under the cap"),
    ):
        rows += panel(label, 7)
        firsts = steps.filter(
            pl.col("horizon") == 0, pl.col("cap_in_force") == in_force
        ).sort("date", "fuel")
        for r in firsts.iter_rows(named=True):
            rows.append(
                [
                    f"{r['date']:%-d %b}",
                    "Diesel" if r["fuel"] == "diesel" else "Petrol",
                    num(r["gross_change_cl"], 2),
                ]
                + [
                    (
                        DASH
                        if not blank(r["days_to_next_step"])
                        and h >= r["days_to_next_step"]
                        else num(
                            value_or_none(
                                steps,
                                "pass_through",
                                date=r["date"],
                                fuel=r["fuel"],
                                horizon=h,
                            )
                        )
                    )
                    for h in (0, 1, 3, 7)
                ]
            )
    return table(
        "tab:passthrough",
        "The pass-through of the excise steps: all stations",
        "lllSSSS",
        [
            "Day of the step",
            "Fuel",
            "Gross change|(c/l)",
            "Day 0",
            "Day 1",
            "Day 3",
            "Day 7",
        ],
        rows,
        "The change of the mean self-service roadside price since the eve of the step "
        "over the gross "
        "change of the excise (1.22 times its change). The step of 26 September "
        "precedes the cap by "
        "two days: its third and seventh day fall under the cap. A horizon that "
        "reaches the next step "
        "is left out.",
    )


def persistence_table() -> str:
    """Appendix: the share at the ceiling by week and brand group."""
    weekly = read("persistence_weekly.csv").filter(
        (pl.col("stratum") == "road") & (pl.col("week") >= config.CAP_DATE)
    )
    weeks = sorted(weekly["week"].unique())
    rows: list = []
    for fuel, label in FUELS:
        rows += panel(label, len(weeks) + 1)
        for brand in BRANDS:
            rows.append(
                [brand]
                + [
                    pct(
                        one(weekly, week=week, fuel=fuel, brand=brand)[
                            "share_at_ceiling"
                        ]
                    )
                    for week in weeks
                ]
            )
    return table(
        "tab:persistence",
        "Roadside stations priced at the ceiling, by brand group and week (per cent)",
        "l" + "S" * len(weeks),
        ["Brand group"] + [f"Week of|{w:%-d %b}" for w in weeks],
        rows,
        "At the ceiling: within one cent below the cutoff. The weeks start on the "
        "Monday.",
        wide=True,
        size="footnotesize",
    )


def inference_table() -> str:
    """Appendix: leave-one-out, placebo countries and placebo dates."""
    inference = read("cf_inference.csv")
    ranks = read("cf_ranks.csv")
    grid = read("cf_grid.csv")
    rows: list = []
    for panel_name, what in (
        ("all", "All countries"),
        ("selected", "Selected countries"),
    ):
        rows += panel(what, 8)
        for estimator, name in ESTIMATORS.items():
            for fuel, label in FUELS:
                point = one(
                    grid,
                    panel=panel_name,
                    estimator=estimator,
                    pre="P1",
                    dating="A1",
                    donors=pn.BASE[panel_name],
                    series="all",
                    window="headline",
                    fuel=fuel,
                    sparsified=False,
                )["H1"]
                base = inference.filter(
                    (pl.col("panel") == panel_name)
                    & (pl.col("estimator") == estimator)
                    & (pl.col("fuel") == fuel)
                )
                loo = base.filter(
                    (pl.col("method") == "leave-one-out")
                    & pl.col("H1_weekly").is_not_null()
                )
                dates = base.filter(pl.col("method") == "placebo dates")["effect"]
                rank = one(
                    ranks,
                    panel=panel_name,
                    estimator=estimator,
                    fuel=fuel,
                    method="placebo countries",
                )
                n_placebos = base.filter(pl.col("method") == "placebo countries").height
                rows.append(
                    [
                        f"{name}, {label}",
                        num(point),
                        num(loo["H1_weekly"].min()),
                        num(loo["H1_weekly"].max()),
                        num(dates.mean()),
                        num(dates.min()),
                        num(dates.max()),
                        f"{{{int(rank['rank_H2'])} of {n_placebos + 1}}}",
                    ]
                )
    return table(
        "tab:inference",
        "Inference: the October gap and its placebos, cents per litre",
        "lSSSSSSS",
        [
            "Panel, estimator, fuel",
            "Gap",
            "Leave-one-out,|smallest",
            "largest",
            "Placebo dates,|mean",
            "smallest",
            "largest",
            "Rank among|the placebo|countries",
        ],
        rows,
        "The gap is that of the headline window. Leave-one-out drops each donor in "
        "turn. The placebo "
        "dates put a cap on every Monday from 2 March to 27 July. The rank is that of "
        "the four-week "
        "gap of Italy among the placebo countries (1 is the largest effect).",
        wide=True,
        size="footnotesize",
    )


def reference_days_table() -> str:
    """Appendix: the gap on the reference days."""
    grid = read("cf_grid.csv")
    days = (
        ("oct01", "1 October"),
        ("oct11", "11 October"),
        ("oct21", "21 October"),
        ("nov01", "1 November"),
        ("nov11", "11 November"),
        ("nov21", "21 November"),
    )
    fits = (("headline", "October|fit"), ("extended", "Extended|fit"))

    def gap(window: str, estimator: str, fuel: str, code: str) -> str:
        if window == "headline" and code.startswith("nov"):
            return DASH  # the fit on October ends on 31 October
        return num(
            one(
                grid,
                panel="all",
                estimator=estimator,
                pre="P1",
                dating="A1",
                donors="ALL",
                series="all",
                window=window,
                fuel=fuel,
                sparsified=False,
            )[f"gap_{code}"]
        )

    rows: list = []
    for code, label in days:
        rows.append(
            [label]
            + [
                gap(window, estimator, fuel, code)
                for estimator in ESTIMATORS
                for window, _ in fits
                for fuel, _ in FUELS
            ]
        )
    header = ["Reference day"] + [
        title
        for _ in ESTIMATORS
        for title in (
            "Petrol,|October",
            "Diesel,|October",
            "Petrol,|November",
            "Diesel,|November",
        )
    ]
    return table(
        "tab:refdays",
        "The gap on the reference days, all countries, cents per litre",
        "l" + "S" * (4 * len(ESTIMATORS)),
        header,
        rows,
        "Net prices. The columns of October give the gap of the fit on October (to 31 "
        "October); the "
        "columns of November that of the fit on the extended window, which also gives "
        "the days of "
        "October.",
        wide=True,
        size="small",
        groups=[(1, ""), (4, "DiD"), (4, "Synthetic DiD")],
    )


def inflation_check_table() -> str:
    """Appendix: the registry's monthly rates against the official ones."""
    validation = read("inflation_validation.csv").filter(
        pl.col("month") >= dt.date(2026, 2, 1)
    )
    rows: list = []
    for month in sorted(validation["month"].unique()):
        cells: list[str] = []
        for fuel, _ in FUELS:
            r = one(validation, month=month, fuel=fuel)
            cells += [
                num(r["mom_registry"], 2),
                num(r["official_mom"], 1),
                num(r["difference"], 2),
            ]
        rows.append([f"{month:%B %Y}"] + cells)
    return table(
        "tab:inflation-check",
        "The monthly rate of the two fuels on the registry's reference days and the "
        "official rate",
        "l" + "SSS" * 2,
        [""] + ["Registry", "Official", "Difference"] * 2,
        rows,
        "Per cent, month on month. A month's registry price is the mean of its prices "
        "on the 1st, "
        "the 11th and the 21st; the difference is the registry's rate minus the "
        "official one. The "
        "official rates are those of the harmonised index of Italy (Eurostat).",
        groups=[(1, ""), (3, "Petrol"), (3, "Diesel")],
        size="small",
    )


def main() -> int:
    """Write the tables: those of the main text and one file per appendix
    that carries tables (A to D, F and G)."""
    files = {
        "paper_tables_main.tex": [
            summary_table(),
            timing_table(),
            gaps_table(),
            inflation_table(),
            hazard_table(),
            exposure_table(),
        ],
        "paper_tables_app_a.tex": [
            selected_panel_table(),
            strata_table(),
            brent_table(),
            dating_table(),
            inflation_check_table(),
        ],
        "paper_tables_app_f.tex": [
            units_table(),
            ph_table(),
            models_table(),
            brand_table(),
            weekly_table(),
            hazard_sample_table(
                "non_announcing",
                "tab:hazard-outside",
                "The hazard of adopting the ceiling: roadside stations outside the "
                "announcing brands",
            ),
            hazard_sample_table(
                "white_pumps",
                "tab:hazard-white",
                "The hazard of adopting the ceiling: white pumps",
            ),
            exposure_all_table(),
            diesel_alternative_table(),
            pass_october_table(),
            operator_table(),
            margin_table(),
        ],
        "paper_tables_app_g.tex": [
            pass_through_table(),
            persistence_table(),
            inference_table(),
            reference_days_table(),
        ],
    }
    for name, parts in files.items():
        Path(name).write_text("".join(parts))
        print(
            f"wrote {name} "
            f"({sum(part.count(chr(92) + 'begin{table') for part in parts)} tables)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
