"""Registry of every number quoted in the paper's prose, captions and notes.

Each entry is computed from the pipeline outputs when `numbers()` is called,
so that `make_numbers_tex.py` (which renders `paper_numbers.tex`, one
`\\newcommand{\\pn...}` per number) and the numeric gate
(`revision/check_numbers.py`) read the same values. Nothing here is typed by
hand: a number enters the paper only through a macro. The tables read the
same files through `make_paper_tables.py`.

Unit codes drive the gate's literal scan: a macro with a unit is searched
for in the paper as a bare literal followed by that unit, and any hit is a
number that has not been migrated to its macro.

A gap is the actual price minus the no-cap price, in cents per litre (c/l):
a negative gap is a price below the no-cap path. The paper quotes the size
of a gap as a positive number of cents below the path and signs it where it
writes the gap itself.

Run the gate from the repository root: uv run python -I revision/check_numbers.py
"""

from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import config
import polars as pl

TAB = config.OUT_DIR / "tables"
FACTS = config._REPO_ROOT / "revision" / "v3" / "facts"
PET, DIE = "Benzina", "Gasolio"
FUELS = (("petrol", "Petrol"), ("diesel", "Diesel"))
BOTH = "petrol and diesel"
EVE = config.CAP_DATE - dt.timedelta(days=1)
OCTOBER = (dt.date(2026, 10, 1), config.OCTOBER_TO)  # the calendar month
# the Mondays of the last week in which the ceiling bound most stations
# and of the last week of the data
WEEK_HIGH, WEEK_LAST = dt.date(2026, 11, 2), config.MACRO_TO

# the two donor panels of the counterfactual: the base set of each and the
# cell the text quotes on it (D13: DiD, eight pre weeks, dating A1)
BASE = {"all": "ALL", "selected": "P"}
MAIN, SELECTED = "all", "selected"
PRIMARY_VARIANT = "DiD, all countries"
SELECTED_VARIANT = "DiD, selected countries"
SDID_VARIANT = "Synthetic DiD, all countries"
MONDAY_VARIANT = "DiD, all countries, Monday dating"
NOVEMBER_RATE = "month on month (November)"

# results files, by the name the registry reports as the source
GRID, DAILY, RANGE = "cf_grid.csv", "cf_daily.csv", "cf_range.csv"
RANKS, INFERENCE, BOX = "cf_ranks.csv", "cf_inference.csv", "brent_box_summary.csv"
INFLATION, ALL_ITEMS = "inflation_summary.csv", "inflation_all_items.csv"
INFLATION_RANGE, INFLATION_VALIDATION = (
    "inflation_range.csv",
    "inflation_validation.csv",
)
INFLATION_NOVEMBER, INFLATION_RANGE_NOVEMBER = (
    "inflation_november.csv",
    "inflation_range_november.csv",
)
HAZARD, HAZARD_TESTS = "hazard_periods.csv", "hazard_periods_tests.csv"
STATION_MODELS, EXPOSURE = "station_models.csv", "exposure_results.csv"
TIMING, PERSISTENCE, PASS_THROUGH = (
    "company_timing.csv",
    "persistence_weekly.csv",
    "pass_through_steps.csv",
)
PASS_INTERVAL, EVENT_STUDY = "pass_through_interval.csv", "event_study.csv"
DIESEL_MODE = "diesel_mode_by_brand.csv"
GROUPS, PANEL = "station_groups.csv", "adoption_panel_extended.parquet"
STATION_DAY = config.STATION_DAY.name
FUEL_DAILY, OIL = config.FUEL_DAILY_CSV.name, config.OIL_FX_CSV.name
# facts written by the revision scripts
CRASH, CRASH_SUMMARY = "w2_crash_lag_under_cap.csv", "w2_crash_lag_summary.csv"
MARGIN, PROXY, STATION_UNITS, PH = (
    "w5_served_margin.csv",
    "w5_operator_proxy.csv",
    "w6_units.csv",
    "w6_cox_ph.csv",
)
# the documented reference period of the Bulletin's values, by country
# (revision/v3/sources/wob_methodology.md)
REFERENCE_PERIOD = "wob_reference_period.csv"
# the alternative diesel ceiling: a results folder of its own (config)
ALT = config.OUT_DIR / "alt_diesel_250" / "tables"

# what follows a bare literal of a number with that unit (regex, applied to
# whitespace-normalised text)
UNITS = {
    "cl": r"\$?\s*(?:~\s*)?\\cl",  # 17.4~\cl{}, $-22.4$~\cl{}
    "pct": r"\\%",
    "pp": r"\s*percentage\s+points",
}
MACRO = re.compile(r"\\pn([A-Z][A-Za-z]+)")


@dataclass(frozen=True)
class Number:
    """One quoted number: its macro name, ready-made LaTeX, and origin."""

    name: str
    value: str
    source: str
    unit: str | None = None
    scan: bool = True  # False for values too short to search for safely


# ----------------------------------------------------------------- formatting
def fmt(x: float, d: int) -> str:
    """Half-up fixed-point rendering (Python's round is half-even)."""
    q = Decimal(1).scaleb(-d)
    return f"{Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP):.{d}f}"


def tex_int(n: int) -> str:
    return f"{n:,}".replace(",", "{,}")


def signed(x: float, d: int) -> str:
    """$-0.37$ or $+5.3$: a signed number in math mode."""
    q = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    return f"${q:+.{d}f}$"


def unsigned(x: float, d: int) -> str:
    """The size of a number, as a positive number."""
    return fmt(abs(float(x)), d)


def maths(x: float, d: int) -> str:
    """A number in math mode: the minus sign is kept, no plus sign is added."""
    return f"${fmt(x, d)}$"


def round_half_up(x: float) -> int:
    return int(Decimal(repr(float(x))).quantize(Decimal(1), rounding=ROUND_HALF_UP))


_TENS = {
    0: "zero",
    1: "ten",
    2: "twenty",
    3: "thirty",
    4: "forty",
    5: "fifty",
    6: "sixty",
    7: "seventy",
    8: "eighty",
    9: "ninety",
}
_ONES = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]


_ORDINALS = {
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
    8: "eighth",
}


def rank_word(n: int) -> str:
    """The place in a ranking, as the paper reads it: `largest`, `second
    largest`, ..."""
    return "largest" if n == 1 else f"{_ORDINALS[n]} largest"


def word(n: int) -> str:
    """0..99 in words (the paper spells small counts out)."""
    if n < 20:
        return _ONES[n]
    if n < 100:
        t, o = divmod(n, 10)
        return _TENS[t] + ("-" + _ONES[o] if o else "")
    raise ValueError(f"no word form for {n}")


# ------------------------------------------------------------------- parsing
def read(path: Path) -> pl.DataFrame:
    """CSV with date columns parsed and R's NA read as null, so that date
    keys compare as dates."""
    return pl.read_csv(path, try_parse_dates=True, null_values=["NA"])


def one(df: pl.DataFrame, **eq) -> dict:
    """The single row of `df` where each column equals the given value."""
    for k, v in eq.items():
        df = df.filter(pl.col(k) == v)
    if df.height != 1:
        raise ValueError(f"expected one row for {eq}, found {df.height}")
    return df.row(0, named=True)


def cell(
    grid: pl.DataFrame,
    panel: str,
    estimator: str = "E1",
    dating: str = "A1",
    series: str = "all",
    fuel: str = "petrol",
    window: str = "headline",
) -> dict:
    """One row of the grid of the counterfactual: a cell of D13 on a panel
    (eight pre weeks) for one fuel, on the headline window or the extended
    one."""
    return one(
        grid,
        panel=panel,
        estimator=estimator,
        pre="P1",
        dating=dating,
        donors=BASE[panel],
        series=series,
        window=window,
        fuel=fuel,
        sparsified=False,
    )


def between(frame: pl.DataFrame, column: str, first: dt.date, last: dt.date) -> float:
    """Relative change of a column between two dates, in per cent."""
    a = one(frame, date=first)[column]
    b = one(frame, date=last)[column]
    return 100 * (b - a) / a


# ------------------------------------------------------------------ registry
def numbers() -> dict[str, Number]:
    """Compute every registered number from the pipeline outputs."""
    out: dict[str, Number] = {}

    def add(
        name: str, value, source: str, unit: str | None = None, scan: bool = True
    ) -> None:
        if name in out:
            raise ValueError(f"duplicate number {name}")
        out[name] = Number(name, str(value), source, unit, scan)

    # -------------------------------------------------------- the data (§3)
    groups = pl.read_csv(TAB / GROUPS)
    roadside = groups.filter(pl.col("tipo_impianto") == config.ROADSIDE_TYPE)
    announcing = roadside.filter(
        pl.col("bandiera").is_in(list(config.ANNOUNCING_BRANDS))
    )
    add("stationsRoadside", tex_int(roadside.height), GROUPS)
    add("stationsMotorway", tex_int(groups.height - roadside.height), GROUPS)
    add("stationsAnnouncing", tex_int(announcing.height), GROUPS)
    add(
        "shareAnnouncing",
        fmt(100 * announcing.height / roadside.height, 0),
        GROUPS,
        "pct",
    )

    daily = read(config.FUEL_DAILY_CSV)
    october = daily.filter(pl.col("date").is_between(*OCTOBER))  # the calendar month
    every = daily.filter(pl.col("series") == "all")
    for registry_fuel, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        n = october.filter(
            (pl.col("series") == "self") & (pl.col("fuel") == registry_fuel)
        )["n"]
        add(f"pricesPerDay{tag}", tex_int(round_half_up(n.mean())), FUEL_DAILY)
        series = every.filter(pl.col("fuel") == registry_fuel).sort("date")

        def on(day: dt.date, prices: pl.DataFrame = series) -> float:
            return one(prices, date=day)["mean_gross"]

        add(f"priceEve{tag}", fmt(on(EVE), 3), FUEL_DAILY)
        add(
            f"fallOctober{tag}",
            unsigned(100 * (on(config.OCTOBER_TO) - on(EVE)), 1),
            FUEL_DAILY,
            "cl",
        )
        add(
            f"fallNovember{tag}",
            unsigned(100 * (on(config.MACRO_TO) - on(EVE)), 1),
            FUEL_DAILY,
            "cl",
        )

    # the countries of the all-countries panel: those the leave-one-out
    # drops, one at a time
    donors = (
        read(TAB / INFERENCE)
        .filter(
            (pl.col("panel") == MAIN)
            & (pl.col("estimator") == "E1")
            & (pl.col("fuel") == "petrol")
            & (pl.col("method") == "leave-one-out")
        )["left_out"]
        .unique()
        .to_list()
    )
    add("donors", str(len(donors)), INFERENCE)
    add("donorsWord", word(len(donors)), INFERENCE)
    documented = pl.read_csv(
        config._REPO_ROOT / "revision" / "v3" / "sources" / REFERENCE_PERIOD
    ).filter(pl.col("country").is_in(donors))
    for code, name in (
        ("monday", "Monday"),
        ("previous_friday", "PreviousFriday"),
        ("tuesday_to_monday", "TuesdayToMonday"),
        ("weekly_average", "WeeklyAverage"),
        ("not_stated", "NotStated"),
    ):
        add(
            f"donors{name}",
            str(documented.filter(pl.col("reference_period") == code).height),
            REFERENCE_PERIOD,
        )

    oil = read(config.OIL_FX_CSV)
    january = oil.filter(
        pl.col("date").is_between(dt.date(2026, 1, 1), dt.date(2026, 1, 31))
        & pl.col("brent_eur").is_not_null()
    )["brent_eur"].mean()
    eve_quote = oil.filter(
        (pl.col("date") <= EVE) & pl.col("brent_eur").is_not_null()
    ).sort("date")
    add("brentJanuary", fmt(january, 0), OIL)
    add("brentEve", fmt(eve_quote["brent_eur"][-1], 0), OIL)
    add(
        "brentFall",
        unsigned(
            between(oil, "brent_usd", dt.date(2026, 10, 26), dt.date(2026, 11, 9)), 0
        ),
        OIL,
        "pct",
    )

    # ------------------------------------ prices under the ceiling (§4, §8)
    # the roadside units (a station and a fuel) priced below the cutoff, by
    # day of the cap and by fuel
    by_fuel = (
        pl.scan_parquet(TAB / PANEL)
        .filter(
            (pl.col("tipo_impianto") == config.ROADSIDE_TYPE)
            & (pl.col("days_since_cap") >= 0)
            & pl.col("at_cap").is_not_null()
        )
        .group_by("days_since_cap", "fuel")
        .agg(pl.len().alias("units"), pl.col("at_cap").sum().alias("below"))
        .collect()
        .with_columns(share=pl.col("below") / pl.col("units"))
        .sort("days_since_cap", "fuel")
    )
    panel = (
        by_fuel.group_by("days_since_cap")
        .agg(pl.col("below").sum(), pl.col("units").sum())
        .with_columns(share=pl.col("below") / pl.col("units"))
        .sort("days_since_cap")
    )

    def share(day: int) -> float:
        return panel.filter(pl.col("days_since_cap") == day)["share"][0]

    for day, name in (
        (0, "DayZero"),
        (7, "Week"),
        (33, "EndOctober"),
        (63, "EndNovember"),
    ):
        add(f"shareBelow{name}", fmt(100 * share(day), 0), PANEL, "pct")
    # the end of October by fuel: the diesel cutoff had just fallen
    for fuel, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        add(
            f"shareBelowEndOctober{tag}",
            fmt(100 * one(by_fuel, days_since_cap=33, fuel=fuel)["share"], 0),
            PANEL,
            "pct",
        )
    add(
        "daysToHalf",
        word(int(panel.filter(pl.col("share") >= 0.5)["days_since_cap"].min())),
        PANEL,
    )

    timing = read(TAB / TIMING).filter(pl.col("stratum") == "road")

    def timed(brand: str, fuel: str, column: str) -> float:
        return one(timing, brand=brand, fuel=fuel)[column]

    # the shares quoted in the text: petrol, by brand group and day
    for brand, brand_tag, column, day in (
        ("Eni", "Eni", "day_0", "DayZero"),
        ("Q8", "Qeight", "day_0", "DayZero"),
        ("Q8", "Qeight", "day_3", "DayThree"),
        ("Q8", "Qeight", "day_7", "Week"),
        ("Tamoil", "Tamoil", "day_3", "DayThree"),
        ("Api-Ip", "ApiIp", "day_28", "DayTwentyeight"),
        ("Esso", "Esso", "day_7", "Week"),
    ):
        add(
            f"timing{brand_tag}{day}Petrol",
            fmt(100 * timed(brand, "petrol", column), 0),
            TIMING,
            "pct",
        )
    add(
        "timingWhiteDaysHalfPetrol",
        str(int(timed("White pumps", "petrol", "days_to_half"))),
        TIMING,
    )
    add(
        "timingWhiteDaysHalfDiesel",
        str(int(timed("White pumps", "diesel", "days_to_half"))),
        TIMING,
    )

    # Eni's diesel price around the return of the excise of 6 October: the
    # most frequent price of its stations on each day of October. The text
    # says that Eni moved up on the day of the step, stayed at another price
    # for some days and came back to the level of the eve: the registry
    # stops if the days do not show that pattern.
    eni = read(TAB / DIESEL_MODE).filter(pl.col("brand") == "Eni").sort("date")
    step = config.GASOLIO_TAX_BACK
    end_mode = one(eni, date=config.OCTOBER_TO)["mode"]
    eve_mode = one(eni, date=step - dt.timedelta(days=1))["mode"]
    if eve_mode != end_mode:
        raise ValueError(
            f"Eni's diesel price: {eve_mode} before the step, {end_mode} at the end"
        )
    # the first day of the last run of the price of the end of October
    back = eni.filter(pl.col("mode") != end_mode)["date"].max() + dt.timedelta(days=1)
    after = eni.filter(
        pl.col("date").is_between(
            step + dt.timedelta(days=1), back - dt.timedelta(days=1)
        )
    )
    if after.height == 0 or after["mode"].n_unique() != 1:
        raise ValueError(
            "Eni's diesel price: no single price between the step and the return"
        )
    add("eniDieselModeStep", fmt(one(eni, date=step)["mode"], 3), DIESEL_MODE)
    add(
        "eniDieselShareStep",
        fmt(100 * one(eni, date=step)["share_at_mode"], 0),
        DIESEL_MODE,
        "pct",
    )
    add("eniDieselModeAfter", fmt(after["mode"][0], 3), DIESEL_MODE)
    add("eniDieselDaysAfter", word(after.height), DIESEL_MODE)
    add("eniDieselModeEnd", fmt(end_mode, 3), DIESEL_MODE)
    add("eniDieselBackDay", str(back.day), DIESEL_MODE)
    add(
        "eniDieselShareEnd",
        fmt(100 * one(eni, date=config.OCTOBER_TO)["share_at_mode"], 0),
        DIESEL_MODE,
        "pct",
    )

    weekly = read(TAB / PERSISTENCE)
    road = weekly.filter(pl.col("stratum") == "road")

    def at_ceiling(week: dt.date, brand: str) -> float:
        return one(road, week=week, fuel="petrol", brand=brand)["share_at_ceiling"]

    def every_station(week: dt.date) -> float:
        frame = road.filter((pl.col("week") == week) & (pl.col("fuel") == "petrol"))
        return (frame["share_at_ceiling"] * frame["stations_per_day"]).sum() / frame[
            "stations_per_day"
        ].sum()

    for week, name in ((WEEK_HIGH, "High"), (WEEK_LAST, "Last")):
        add(
            f"ceilingEni{name}",
            fmt(100 * at_ceiling(week, "Eni"), 0),
            PERSISTENCE,
            "pct",
        )
        add(f"ceilingAll{name}", fmt(100 * every_station(week), 0), PERSISTENCE, "pct")
    add(
        "priceEniHigh",
        fmt(one(road, week=WEEK_HIGH, fuel="petrol", brand="Eni")["mean"], 3),
        PERSISTENCE,
    )
    # the levels of the last week at three decimals, as the price of the
    # week of 2 November above and the prices of the registry
    add(
        "priceEniLast",
        fmt(one(road, week=WEEK_LAST, fuel="petrol", brand="Eni")["mean"], 3),
        PERSISTENCE,
    )
    for fuel, tag in FUELS:
        means = road.filter((pl.col("week") == WEEK_LAST) & (pl.col("fuel") == fuel))[
            "mean"
        ]
        add(f"price{tag}LastLow", fmt(means.min(), 3), PERSISTENCE)
        add(f"price{tag}LastHigh", fmt(means.max(), 3), PERSISTENCE)

    steps = read(TAB / PASS_THROUGH)

    def passed(
        day: dt.date, fuel: str, horizon: int, brand: str = "All stations"
    ) -> float:
        return one(steps, date=day, fuel=fuel, horizon=horizon, brand=brand)[
            "pass_through"
        ]

    for fuel, tag in FUELS:
        for horizon, name in ((0, "Day"), (3, "ThirdDay")):
            add(
                f"passJuly{tag}{name}",
                fmt(passed(dt.date(2026, 7, 4), fuel, horizon), 2),
                PASS_THROUGH,
            )
    add(
        "passSeptemberDay",
        fmt(passed(dt.date(2026, 9, 18), "diesel", 0), 2),
        PASS_THROUGH,
    )
    add(
        "passStepUpDay", fmt(passed(dt.date(2026, 10, 6), "diesel", 0), 2), PASS_THROUGH
    )
    add(
        "passStepUpWeek",
        fmt(passed(dt.date(2026, 10, 6), "diesel", 7), 2),
        PASS_THROUGH,
    )
    add(
        "passStepUpQeightDay",
        fmt(passed(dt.date(2026, 10, 6), "diesel", 0, "Q8"), 2),
        PASS_THROUGH,
    )
    add(
        "passStepUpQeightWeek",
        fmt(passed(dt.date(2026, 10, 6), "diesel", 7, "Q8"), 2),
        PASS_THROUGH,
    )
    add(
        "passCutDayZero",
        fmt(passed(dt.date(2026, 10, 28), "diesel", 0), 2),
        PASS_THROUGH,
    )
    add("passCutWeek", fmt(passed(dt.date(2026, 10, 28), "diesel", 7), 2), PASS_THROUGH)
    cut = read(TAB / PASS_INTERVAL).filter(
        (pl.col("fuel") == "diesel") & (pl.col("brand") == "All stations")
    )
    add("exciseCutGross", unsigned(cut["gross_change_cl"][0], 2), PASS_INTERVAL, "cl")
    week = one(cut, horizon=7)
    add("passCutWeekLow", fmt(week["pass_through_low"], 2), PASS_INTERVAL)
    add("passCutWeekHigh", fmt(week["pass_through_high"], 2), PASS_INTERVAL)

    margin = read(FACTS / MARGIN).filter(pl.col("type") == "road")
    for fuel, tag in FUELS:
        add(
            f"margin{tag}",
            fmt(margin.filter(pl.col("fuel") == fuel)["margin_cl"].mean(), 1),
            MARGIN,
            "cl",
        )

    # ------------------------------------------------- the counterfactual (§5)
    grid, rng = read(TAB / GRID), read(TAB / RANGE)
    path = (
        read(TAB / DAILY)
        .filter(
            pl.col("panel") == MAIN,
            pl.col("estimator") == "E1",
            pl.col("pre") == "P1",
            pl.col("dating") == "A1",
            pl.col("donors") == BASE[MAIN],
            pl.col("series") == "all",
            pl.col("window") == "headline",
            ~pl.col("sparsified"),
        )
        .group_by("fuel")
        .agg(act=pl.col("actual_gross").mean(), nocap=pl.col("nocap_gross").mean())
    )
    box = read(TAB / BOX)
    for fuel, tag in FUELS:
        primary = cell(grid, MAIN, fuel=fuel)
        add(f"gapMean{tag}", unsigned(primary["H1"], 1), GRID, "cl")
        add(f"gapFourWeek{tag}", unsigned(primary["H2"], 1), GRID, "cl")
        for code, name in (("oct01", "First"), ("oct11", "Second"), ("oct21", "Third")):
            add(f"gapRef{name}{tag}", signed(primary[f"gap_{code}"], 2), GRID)
        p = one(path, fuel=fuel)
        add(f"actPrice{tag}", fmt(p["act"], 3), DAILY)
        add(f"nocapPrice{tag}", fmt(p["nocap"], 3), DAILY)
        add(f"preFit{tag}", fmt(primary["pre_rmse"], 1), GRID, "cl")
        # the fit of the primary cell on the selected panel: a property of
        # the panel, beside the gaps it gives in appendix A
        add(
            f"preFitSelected{tag}",
            fmt(cell(grid, SELECTED, fuel=fuel)["pre_rmse"], 1),
            GRID,
            "cl",
        )
        add(
            f"gapSdid{tag}",
            unsigned(cell(grid, MAIN, "E2", fuel=fuel)["H1"], 1),
            GRID,
            "cl",
        )
        add(
            f"gapMonday{tag}",
            unsigned(cell(grid, MAIN, dating="A2", fuel=fuel)["H1"], 1),
            GRID,
            "cl",
        )
        add(
            f"gapSelected{tag}",
            unsigned(cell(grid, SELECTED, fuel=fuel)["H1"], 1),
            GRID,
            "cl",
        )
        r = one(rng, panel=MAIN, fuel=fuel)
        add(f"gapRange{tag}Low", unsigned(r["range_max"], 1), RANGE, "cl")
        add(f"gapRange{tag}High", unsigned(r["range_min"], 1), RANGE, "cl")
        for series, name in (
            ("self_road", "Roadside"),
            ("self_motorway", "Motorway"),
            ("band", "Band"),
        ):
            add(
                f"gap{name}{tag}",
                unsigned(cell(grid, MAIN, series=series, fuel=fuel)["H1"], 1),
                GRID,
                "cl",
            )
        b = one(box, fuel=fuel)
        add(f"brentGap{tag}", unsigned(b["H1"], 1), BOX, "cl")
        add(f"brentRmse{tag}", fmt(b["backtest_rmse"], 1), BOX, "cl")
        add(f"brentRmseRw{tag}", fmt(b["backtest_rmse_rw"], 1), BOX, "cl")

    ranks, inference = read(TAB / RANKS), read(TAB / INFERENCE)
    base = inference.filter((pl.col("panel") == MAIN) & (pl.col("estimator") == "E1"))
    for fuel, tag in FUELS:
        left_out = base.filter(
            (pl.col("method") == "leave-one-out")
            & (pl.col("fuel") == fuel)
            & pl.col("H1_weekly").is_not_null()
        )["H1_weekly"]
        add(f"loo{tag}Low", unsigned(left_out.max(), 1), INFERENCE, "cl")
        add(f"loo{tag}High", unsigned(left_out.min(), 1), INFERENCE, "cl")
        dates = base.filter(
            (pl.col("method") == "placebo dates") & (pl.col("fuel") == fuel)
        )["effect"]
        add(f"placeboDate{tag}Low", signed(dates.min(), 1), INFERENCE)
        add(f"placeboDate{tag}High", signed(dates.max(), 1), INFERENCE)
    add(
        "placeboDates",
        str(
            int(
                one(
                    ranks,
                    panel=MAIN,
                    estimator="E1",
                    fuel="petrol",
                    method="placebo dates",
                )["n_placebos"]
            )
        ),
        RANKS,
    )
    for fuel, tag in FUELS:
        add(
            f"placeboDateRankWord{tag}",
            rank_word(
                int(
                    one(
                        ranks,
                        panel=MAIN,
                        estimator="E1",
                        fuel=fuel,
                        method="placebo dates",
                    )["rank_H2"]
                )
            ),
            RANKS,
        )
        add(
            f"placeboCountryRankWord{tag}",
            rank_word(
                int(
                    one(
                        ranks,
                        panel=MAIN,
                        estimator="E1",
                        fuel=fuel,
                        method="placebo countries",
                    )["rank_H1_weekly"]
                )
            ),
            RANKS,
        )

    # ------------------------------------------- inflation contribution (§6)
    inflation, items = read(TAB / INFLATION), read(TAB / ALL_ITEMS)
    for fuel, tag in FUELS:
        r = one(inflation, variant=PRIMARY_VARIANT, fuel=fuel)
        add(f"reduction{tag}October", unsigned(r["effect"], 3), INFLATION, "pp")
        add(f"weight{tag}Pct", fmt(100 * r["weight_oct"], 2), INFLATION, "pct")
        add(f"gapReference{tag}", unsigned(r["gap_cpl"], 1), INFLATION, "cl")
        add(f"rateActual{tag}", maths(r["mom_actual"], 2), INFLATION, "pct")
        add(f"rateNocap{tag}", maths(r["mom_nocap"], 2), INFLATION, "pct")
    # the effects as reductions, for the sentences whose verb gives the sign
    both = one(inflation, variant=PRIMARY_VARIANT, fuel=BOTH)
    add("reductionOctober", unsigned(both["effect"], 3), INFLATION, "pp")
    add("reductionYear", unsigned(both["effect_yoy"], 3), INFLATION, "pp")
    for rate, stem in (
        ("month on month", "allItemsOctober"),
        ("year on year", "allItemsYear"),
    ):
        r = one(items, variant=PRIMARY_VARIANT, rate=rate)
        add(stem, maths(r["official"], 1), ALL_ITEMS, "pct")
        add(f"{stem}Nocap", maths(r["nocap"], 2), ALL_ITEMS, "pct")
    key = ["panel", "estimator", "pre", "dating", "donors"]

    def cell_sums(frame: pl.DataFrame, column: str) -> pl.Series:
        """The effect on both fuels of every cell that forms the all-countries
        panel: the effects of the two fuels summed cell by cell."""
        petrol = frame.filter(
            pl.col("in_panel")
            & (pl.col("panel") == MAIN)
            & (pl.col("fuel") == "petrol")
        )
        diesel = frame.filter(
            pl.col("in_panel")
            & (pl.col("panel") == MAIN)
            & (pl.col("fuel") == "diesel")
        )
        return (
            petrol.select(key + [pl.col(column).alias("petrol")])
            .join(
                diesel.select(key + [pl.col(column).alias("diesel")]),
                on=key,
                how="inner",
            )
            .select((pl.col("petrol") + pl.col("diesel")).alias(column))
        )[column]

    october_range = cell_sums(read(TAB / INFLATION_RANGE), "effect")
    add("effectRangeLow", unsigned(october_range.max(), 2), INFLATION_RANGE, "pp")
    add("effectRangeHigh", unsigned(october_range.min(), 2), INFLATION_RANGE, "pp")
    # the cells quoted beside the primary effect: the same precision as its
    add(
        "effectMonday",
        unsigned(one(inflation, variant=MONDAY_VARIANT, fuel=BOTH)["effect"], 3),
        INFLATION,
        "pp",
    )
    add(
        "effectSdid",
        unsigned(one(inflation, variant=SDID_VARIANT, fuel=BOTH)["effect"], 3),
        INFLATION,
        "pp",
    )
    validation = read(TAB / INFLATION_VALIDATION)
    add(
        "validationMax",
        fmt(validation["difference"].abs().max(), 2),
        INFLATION_VALIDATION,
        "pp",
    )
    add(
        "validationMean",
        fmt(validation["difference"].abs().mean(), 2),
        INFLATION_VALIDATION,
        "pp",
    )
    for fuel, tag in FUELS:
        r = one(validation, month=dt.date(2026, 10, 1), fuel=fuel)
        add(
            f"officialRate{tag}",
            maths(r["official_mom"], 1),
            INFLATION_VALIDATION,
            "pct",
        )

    # ------------------------------------------------ station level (§7, F)
    hazard, hazard_tests = read(TAB / HAZARD), read(TAB / HAZARD_TESTS)

    def hazard_row(
        sample: str,
        spec: str,
        covariate: str,
        period: str | None = None,
        window: str = "extended",
    ) -> dict:
        """One coefficient of the model of the main text."""
        frame = hazard.filter(
            (pl.col("window") == window)
            & (pl.col("sample") == sample)
            & (pl.col("spec") == spec)
            & (pl.col("covariate") == covariate)
        )
        if period is not None:
            frame = frame.filter(pl.col("period") == period)
        return one(frame)

    def pm(row: dict, digits: int = 2) -> str:
        """`estimate (standard error)` in math mode."""
        return f"${fmt(row['estimate'], digits)}$ (${fmt(row['std_error'], digits)})$"

    every_fit = hazard_row("all", "one", "pre_gap_10c")
    october_fit = hazard_row("all", "one", "pre_gap_10c", window="headline")
    add("unitsModels", tex_int(every_fit["units"]), HAZARD)
    add("adoptedByOctober", tex_int(october_fit["events"]), HAZARD)
    add("adoptedByNovember", tex_int(every_fit["events"]), HAZARD)
    add(
        "adoptedShareOctober",
        fmt(100 * october_fit["events"] / october_fit["units"], 0),
        HAZARD,
        "pct",
    )
    add(
        "unitsOutside",
        tex_int(hazard_row("non_announcing", "one", "pre_gap_10c")["units"]),
        HAZARD,
    )
    add(
        "unitsWhite",
        tex_int(hazard_row("white_pumps", "one", "pre_gap_10c")["units"]),
        HAZARD,
    )
    for sample, tag in (("all", ""), ("non_announcing", "Outside")):
        for covariate, name in (("pre_gap_10c", "Gap"), ("nn_dist_km", "Nearest")):
            add(f"hz{name}{tag}", pm(hazard_row(sample, "one", covariate)), HAZARD)
            add(
                f"hz{name}{tag}OctoberOnly",
                pm(hazard_row(sample, "one", covariate, window="headline")),
                HAZARD,
            )
            add(
                f"hz{name}{tag}Oct",
                pm(hazard_row(sample, "oct_nov", covariate, "oct")),
                HAZARD,
            )
            add(
                f"hz{name}{tag}Nov",
                pm(hazard_row(sample, "oct_nov", covariate, "nov")),
                HAZARD,
            )
            test = one(hazard_tests, sample=sample, covariate=covariate)
            add(f"hz{name}{tag}Diff", signed(test["difference"], 2), HAZARD_TESTS)
            p_value = float(test["p_value"])
            add(
                f"hz{name}{tag}DiffP",
                "$<0.001$" if p_value < 0.001 else f"${p_value:.3f}$",
                HAZARD_TESTS,
            )
    add("hzGapWhite", pm(hazard_row("white_pumps", "one", "pre_gap_10c")), HAZARD)
    add(
        "hzGapWhiteOct",
        pm(hazard_row("white_pumps", "oct_nov", "pre_gap_10c", "oct")),
        HAZARD,
    )
    add(
        "hzGapWhiteNov",
        pm(hazard_row("white_pumps", "oct_nov", "pre_gap_10c", "nov")),
        HAZARD,
    )
    add(
        "hzGapOddsOctober",
        fmt(
            math.exp(hazard_row("all", "oct_nov", "pre_gap_10c", "oct")["estimate"]), 2
        ),
        HAZARD,
    )
    joint = one(hazard_tests, sample="all", covariate="joint")
    add("hzJointChi", fmt(joint["statistic"], 1), HAZARD_TESTS)

    units = read(FACTS / STATION_UNITS)
    add(
        "unitsFile",
        tex_int(one(units, window="headline", reason="file")["units"]),
        STATION_UNITS,
    )
    add(
        "unitsMotorway",
        tex_int(one(units, window="headline", reason="motorway")["units"]),
        STATION_UNITS,
    )
    ph = read(FACTS / PH)
    add(
        "phGapExtended",
        fmt(one(ph, window="extended", sample="all", term="pre_gap_10c")["p"], 3),
        PH,
    )
    add(
        "phNearestExtended",
        fmt(one(ph, window="extended", sample="all", term="nn_dist_km")["p"], 3),
        PH,
    )
    proxy = read(FACTS / PROXY)
    for brand, brand_tag, kind, kind_tag, column, day in (
        ("Q8", "Qeight", "company-owned", "Owned", "day_3", "DayThree"),
        ("Q8", "Qeight", "dealer", "Dealer", "day_7", "Week"),
        ("Eni", "Eni", "company-owned", "Owned", "day_0", "DayZero"),
        ("Eni", "Eni", "dealer", "Dealer", "day_0", "DayZero"),
    ):
        r = one(proxy, brand=brand, operator_type=kind, fuel="petrol")
        add(f"proxy{brand_tag}{kind_tag}{day}", fmt(100 * r[column], 0), PROXY, "pct")

    # the alternative diesel ceiling (2.250): how far the coefficients of
    # the October and November specification move, and one p-value that
    # crosses the five per cent threshold
    moves = []
    for sample in ("all", "non_announcing"):
        for covariate in (
            "pre_gap_10c",
            "nn_dist_km",
            "cap_dist_km_d0",
            "pop_1000",
            "chain_10",
        ):
            for period in ("oct", "nov"):
                rule = hazard_row(sample, "oct_nov", covariate, period)
                alternative = one(
                    read(ALT / HAZARD),
                    window="extended",
                    sample=sample,
                    spec="oct_nov",
                    covariate=covariate,
                    period=period,
                )
                moves.append(abs(rule["estimate"] - alternative["estimate"]))
    add("ceilingAltMaxMove", fmt(max(moves), 3), HAZARD)
    for folder, name in (
        (TAB, "hzPopulationOutsideDiffP"),
        (ALT, "hzPopulationOutsideDiffPAlt"),
    ):
        p_value = float(
            one(
                read(folder / HAZARD_TESTS),
                sample="non_announcing",
                covariate="pop_1000",
            )["p_value"]
        )
        add(name, "$<0.001$" if p_value < 0.001 else f"${p_value:.3f}$", HAZARD_TESTS)

    models = read(TAB / STATION_MODELS)

    def model_row(
        window: str, set_name: str, model: str, sample: str, term: str
    ) -> dict:
        return one(
            models, window=window, set=set_name, model=model, sample=sample, term=term
        )

    cox = model_row("headline", "duration_cox", "base", "all", "pre_gap_10c")
    add("coxGapHr", fmt(math.exp(cox["estimate"]), 2), STATION_MODELS)
    add(
        "lpmGap",
        unsigned(
            100
            * model_row("headline", "price_lpm", "base", "all", "pre_gap_10c")[
                "estimate"
            ],
            1,
        ),
        STATION_MODELS,
    )
    for brand, tag in (
        ("Q8", "Qeight"),
        ("Api-Ip", "ApiIp"),
        ("Tamoil", "Tamoil"),
        ("Esso", "Esso"),
        ("White pumps", "White"),
        ("Other brands", "Other"),
    ):
        row = model_row("headline", "price_lpm", "brand", "all", f"brand{brand}")
        add(f"lpmBrand{tag}", unsigned(100 * row["estimate"], 1), STATION_MODELS)

    # the exposure regressions: roadside stations outside the announcing
    # brands, the change of the price since the eve, the baseline
    exposure = read(TAB / EXPOSURE).filter(
        (pl.col("window") == "extended")
        & (pl.col("stations") == "roadside")
        & (pl.col("sample") == "non_announcing")
        & (pl.col("model") == "base")
        & (pl.col("radius") == 3)
        & (pl.col("cluster") == "operator")
        & (pl.col("brand") == "all")
        & (pl.col("outcome") == "change")
    )
    for fuel, tag in FUELS:
        for day, day_tag in (
            (dt.date(2026, 9, 28), "DayZero"),
            (dt.date(2026, 10, 5), "OctFive"),
            (dt.date(2026, 10, 12), "OctTwelve"),
            (dt.date(2026, 10, 19), "OctNineteen"),
            (dt.date(2026, 10, 26), "OctTwentysix"),
            (dt.date(2026, 11, 30), "NovThirty"),
        ):
            add(
                f"exposure{tag}{day_tag}",
                pm(one(exposure, date=day, fuel=fuel)),
                EXPOSURE,
            )
    settled = exposure.filter(
        pl.col("date").is_between(dt.date(2026, 10, 5), WEEK_HIGH)
    )["estimate"].abs()
    add("exposureLow", fmt(settled.min(), 1), EXPOSURE, "cl")
    add("exposureHigh", fmt(settled.max(), 1), EXPOSURE, "cl")
    # the same baseline on every station, with an indicator of the motorway
    every_station = (
        read(TAB / EXPOSURE)
        .filter(
            (pl.col("window") == "extended")
            & (pl.col("stations") == "all")
            & (pl.col("sample") == "non_announcing")
            & (pl.col("model") == "base")
            & (pl.col("radius") == 3)
            & (pl.col("cluster") == "operator")
            & (pl.col("brand") == "all")
            & (pl.col("outcome") == "change")
        )
        .select("date", "fuel", every=pl.col("estimate"))
    )
    beside = exposure.select("date", "fuel", roadside=pl.col("estimate")).join(
        every_station, on=["date", "fuel"], how="inner"
    )
    add(
        "exposureAllMaxDiff",
        fmt(
            beside.select((pl.col("every") - pl.col("roadside")).abs().max()).item(), 1
        ),
        EXPOSURE,
        "cl",
    )
    # the mean cut of the same stations since the eve, on 26 October
    definitions = (
        pl.read_csv(TAB / GROUPS)
        .filter(
            (pl.col("tipo_impianto") == config.ROADSIDE_TYPE)
            & ~pl.col("bandiera").is_in(list(config.ANNOUNCING_BRANDS))
        )
        .select("id_impianto")
    )
    for registry_fuel, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        prices = (
            pl.scan_parquet(config.STATION_DAY)
            .filter(
                pl.col("is_self")
                & pl.col("date").is_in([EVE, dt.date(2026, 10, 26)])
                & (pl.col("fuel") == registry_fuel)
            )
            .select("date", "id_impianto", "prezzo")
            .collect()
            .pivot(on="date", values="prezzo", index="id_impianto")
            .rename({str(EVE): "eve", str(dt.date(2026, 10, 26)): "day"})
            .join(definitions, on="id_impianto", how="inner")
            .drop_nulls()
        )
        add(
            f"cutOutside{tag}",
            unsigned(100 * (prices["day"] - prices["eve"]).mean(), 1),
            STATION_DAY,
            "cl",
        )

    study = read(TAB / EVENT_STUDY)
    for fuel, tag in FUELS:
        every_unit = study.filter(
            (pl.col("window") == "extended")
            & (pl.col("brand") == "All stations")
            & (pl.col("fuel") == fuel)
        )
        for day, name in ((7, "Week"), (33, "EndOctober"), (63, "EndNovember")):
            add(
                f"eventStudy{name}{tag}",
                fmt(100 * one(every_unit, day=day)["estimate"], 0),
                EVENT_STUDY,
                "pct",
            )

    # ----------------------------------------------------- November (§8)
    for fuel, tag in FUELS:
        # the fit on the extended window: H1 is the mean over its October,
        # H3 the mean over the whole window (28 September to 30 November)
        extended = cell(grid, MAIN, fuel=fuel, window="extended")
        add(f"gapExtendedOctober{tag}", signed(extended["H1"], 1), GRID, "cl")
        add(f"gapExtendedWhole{tag}", signed(extended["H3"], 1), GRID, "cl")
        for code, name in (("nov01", "First"), ("nov11", "Second"), ("nov21", "Third")):
            add(f"gapNovRef{name}{tag}", signed(extended[f"gap_{code}"], 1), GRID)

    november = read(TAB / INFLATION_NOVEMBER)

    def nov(variant: str, fuel: str, column: str = "effect") -> float:
        return one(november, variant=variant, fuel=fuel)[column]

    # the gap on the reference days of November: the mean of the three days
    for fuel, tag in FUELS:
        add(
            f"gapNovemberReference{tag}",
            signed(nov(PRIMARY_VARIANT, fuel, "gap_cpl"), 1),
            INFLATION_NOVEMBER,
            "cl",
        )
        add(
            f"novEffect{tag}",
            signed(nov(PRIMARY_VARIANT, fuel), 3),
            INFLATION_NOVEMBER,
            "pp",
        )
    add("novEffect", signed(nov(PRIMARY_VARIANT, BOTH), 3), INFLATION_NOVEMBER, "pp")
    add(
        "reductionNovember",
        unsigned(nov(PRIMARY_VARIANT, BOTH), 3),
        INFLATION_NOVEMBER,
        "pp",
    )
    add(
        "reductionCumulative",
        unsigned(nov(PRIMARY_VARIANT, BOTH, "effect_cumulative"), 3),
        INFLATION_NOVEMBER,
        "pp",
    )
    # signed, as the effect of November: the cells differ in sign; three
    # decimals, as the effect they stand beside
    for variant, name in (
        (MONDAY_VARIANT, "novEffectMonday"),
        (SDID_VARIANT, "novEffectSdid"),
    ):
        add(name, signed(nov(variant, BOTH), 3), INFLATION_NOVEMBER, "pp")
    add(
        "novEffectSelected",
        signed(nov(SELECTED_VARIANT, BOTH), 3),
        INFLATION_NOVEMBER,
        "pp",
    )
    r = one(items, variant=PRIMARY_VARIANT, rate=NOVEMBER_RATE)
    add("allItemsNovember", maths(r["official"], 1), ALL_ITEMS, "pct")
    add("allItemsNovemberNocap", maths(r["nocap"], 2), ALL_ITEMS, "pct")
    november_range = cell_sums(read(TAB / INFLATION_RANGE_NOVEMBER), "effect_november")
    add("novRangeLow", signed(november_range.min(), 2), INFLATION_RANGE_NOVEMBER, "pp")
    add("novRangeHigh", signed(november_range.max(), 2), INFLATION_RANGE_NOVEMBER, "pp")

    # Italy against the donors in the fall under the cap and in the
    # comparable falls since 2010 (revision/v3/w2_crash_lag.R)
    # the five weeks to 30 November: the donors' and Italy's change and
    # Italy's difference to the donors
    under_cap = read(FACTS / CRASH)
    past = read(FACTS / CRASH_SUMMARY)
    for fuel, tag in FUELS:
        now = one(under_cap, fuel=fuel, week=WEEK_LAST)
        # sizes: the sentences give the direction (the price fell by, lagged by)
        add(f"fallDonors{tag}", unsigned(now["donors_5"], 1), CRASH, "cl")
        add(f"fallItaly{tag}", unsigned(now["Italy_5"], 1), CRASH, "cl")
        add(f"fallLag{tag}", unsigned(now["diff_5"], 1), CRASH, "cl")
        add(f"donorsFallPerWeek{tag}", unsigned(now["donors_5"] / 5, 1), CRASH, "cl")
        was = one(past, fuel=fuel)
        # petrol: Italy always fell less than the donors (a positive difference);
        # diesel: it fell more in some episodes and less in others
        if fuel == "petrol":
            add(f"lagPast{tag}Low", signed(was["diff_5_min"], 1), CRASH_SUMMARY, "cl")
            add(f"lagPast{tag}High", signed(was["diff_5_max"], 1), CRASH_SUMMARY, "cl")
            # the same bounds as sizes, for the sentence that says "less"
            add(
                f"lagPast{tag}LessLow",
                unsigned(was["diff_5_min"], 1),
                CRASH_SUMMARY,
                "cl",
            )
            add(
                f"lagPast{tag}LessHigh",
                unsigned(was["diff_5_max"], 1),
                CRASH_SUMMARY,
                "cl",
            )
        else:
            add(
                f"lagPast{tag}More", unsigned(was["diff_5_min"], 1), CRASH_SUMMARY, "cl"
            )
            add(
                f"lagPast{tag}Less", unsigned(was["diff_5_max"], 1), CRASH_SUMMARY, "cl"
            )
        add(f"lagPastEpisodes{tag}", word(int(was["episodes"])), CRASH_SUMMARY)
    return out


# ------------------------------------------------------------------ rendering
def render(nums: dict[str, Number]) -> str:
    lines = [
        "% Auto-generated by make_numbers_tex.py from adoption/paper_numbers.py:",
        "% do not edit by hand. One \\newcommand per number quoted in the paper.",
    ]
    for n in nums.values():
        lines.append(f"% {n.source}")
        lines.append(
            f"\\newcommand{{\\pn{n.name[0].upper() + n.name[1:]}}}{{{n.value}}}"
        )
    return "\n".join(lines) + "\n"


def literal_pattern(n: Number) -> re.Pattern | None:
    """Regex matching a bare literal of `n` in whitespace-normalised text,
    or None when the value is not distinctive enough to search for: a one-
    or two-character number (a count, a share rounded to a whole number)
    is also a legitimate typed constant elsewhere (22 per cent is the VAT
    rate as well as a brand share)."""
    if not n.scan or n.unit is None:
        return None
    if len(n.value.strip("$").replace("{,}", "")) < 3:
        return None
    return re.compile(
        r"(?<![\d.])(?<![\d])" + re.escape(n.value) + r"(?![\d])" + UNITS[n.unit]
    )
