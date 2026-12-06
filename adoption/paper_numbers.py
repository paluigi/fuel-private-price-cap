"""Registry of every number quoted in the paper's prose and table notes.

Each entry is computed from the pipeline outputs when `numbers()` is called,
so that `make_numbers_tex.py` (which renders `paper_numbers.tex`, one
`\\newcommand{\\pn...}` per number) and the numeric gate
(`revision/check_numbers.py`) read the same values. Nothing here is typed by
hand: a number enters the paper only through a macro.

Unit codes drive the gate's literal scan: a macro with a unit is searched
for in the paper as a bare literal followed by that unit, and any hit is a
number that has not been migrated to its macro.

Run the gate from the repository root: uv run python -I revision/check_numbers.py
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import config
import polars as pl

TAB = config.OUT_DIR / "tables"
VAT = 1.22
PET, DIE = "Benzina", "Gasolio"
FUELS = (("petrol", "Petrol"), ("diesel", "Diesel"))
WINDOW = (config.CAP_DATE, config.OCTOBER_TO)

# the two donor panels of the counterfactual: the base set of each and the
# cell the text quotes on it (D13: DiD, eight pre weeks, dating A1)
BASE = {"all": "ALL", "selected": "P"}
MAIN, SELECTED = "all", "selected"
PRIMARY_VARIANT = "DiD, all countries"
SELECTED_VARIANT = "DiD, selected countries"

GRID, DAILY, RANGE = "cf_grid.csv", "cf_daily.csv", "cf_range.csv"
INFLATION, ALL_ITEMS, INFLATION_RANGE = (
    "inflation_summary.csv",
    "inflation_all_items.csv",
    "inflation_range.csv",
)
BOX, RANKS, INFERENCE = "brent_box_summary.csv", "cf_ranks.csv", "cf_inference.csv"
INFLATION_NOVEMBER = "inflation_november.csv"
PERSISTENCE, PASS_THROUGH = "persistence_weekly.csv", "pass_through_steps.csv"
# the Mondays since the cap, by revision/v3/w2_crash_lag.R
CRASH_LAG = (
    Path(__file__).resolve().parent.parent
    / "revision"
    / "v3"
    / "facts"
    / "w2_crash_lag_under_cap.csv"
)
CRASH_SUMMARY = CRASH_LAG.with_name("w2_crash_lag_summary.csv")
MONDAY_VARIANT = "DiD, all countries, Monday dating"
NOVEMBER_RATE = "month on month (November)"
# Mondays: the first week of the cap; the last week in which the ceiling
# bound most stations; the last week of the data
WEEK_FIRST, WEEK_HIGH, WEEK_LAST = (
    dt.date(2026, 9, 28),
    dt.date(2026, 11, 2),
    dt.date(2026, 11, 30),
)

# what follows a bare literal of a number with that unit (regex, applied to
# whitespace-normalised text)
UNITS = {
    "cl": r"\$?\s*(?:~\s*)?\\cl",  # 17.4~\cl{}, $-22.4$~\cl{}
    "pct": r"\\%",
    "pp": r"\s*percentage\s+points",
    "million": r"\s+million",
    "obs": r"\s+(?:daily\s+)?observations",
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
    return fmt(abs(float(x)), d)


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


def word(n: int) -> str:
    """0..99 in words (the paper spells small counts out)."""
    if n < 20:
        return _ONES[n]
    if n < 100:
        t, o = divmod(n, 10)
        return _TENS[t] + ("-" + _ONES[o] if o else "")
    raise ValueError(f"no word form for {n}")


def long_date(d: dt.date) -> str:
    return f"{d.day} {d:%B}"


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

    # ------------------------------------------------- daily price series
    fd = read(config.FUEL_DAILY_CSV).filter(pl.col("series") == "all")
    eve = WINDOW[0] - dt.timedelta(days=1)  # last day before the cap
    october = fd.filter(
        pl.col("date").is_between(dt.date(2026, 10, 1), WINDOW[1])
    )  # the calendar month
    for f, tag in FUELS:
        registry_fuel = PET if f == "petrol" else DIE
        p_eve = one(fd, date=eve, fuel=registry_fuel)["mean_gross"]
        p_end = one(fd, date=WINDOW[1], fuel=registry_fuel)["mean_gross"]
        add(f"priceSep{tag}", fmt(p_eve, 3), config.FUEL_DAILY_CSV.name)
        add(f"priceEnd{tag}", fmt(p_end, 3), config.FUEL_DAILY_CSV.name)
        add(
            f"fall{tag}",
            unsigned(100 * (p_end - p_eve), 1),
            config.FUEL_DAILY_CSV.name,
            "cl",
        )
        add(
            f"pricesPerDay{tag}",
            tex_int(
                round_half_up(
                    october.filter(pl.col("fuel") == registry_fuel)["n"].mean()
                )
            ),
            config.FUEL_DAILY_CSV.name,
        )

    # ------------------------------------------------------- diesel excise
    excise = read(config.EXCISE_DAILY_CSV)
    day = dt.timedelta(days=1)

    def excise_on(d: dt.date) -> float:
        return one(excise, date=d, fuel=DIE)["excise"]

    up = VAT * (
        excise_on(config.GASOLIO_TAX_BACK) - excise_on(config.GASOLIO_TAX_BACK - day)
    )
    down = VAT * (
        excise_on(config.GASOLIO_TAX_CUT) - excise_on(config.GASOLIO_TAX_CUT - day)
    )
    add("exciseStepUp", fmt(100 * up, 1), config.EXCISE_DAILY_CSV.name, "cl")
    add("exciseStepDown", fmt(-100 * down, 1), config.EXCISE_DAILY_CSV.name, "cl")
    add("mechAdjustment", fmt(-100 * down, 2), config.EXCISE_DAILY_CSV.name, "cl")

    # ------------------------------------------------------ counterfactual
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
    for f, tag in FUELS:
        add(f"gapMean{tag}", unsigned(cell(grid, MAIN, fuel=f)["H1"], 1), GRID, "cl")
        add(
            f"gapFourWeek{tag}", unsigned(cell(grid, MAIN, fuel=f)["H2"], 1), GRID, "cl"
        )
        add(
            f"gapSdid{tag}",
            unsigned(cell(grid, MAIN, "E2", fuel=f)["H1"], 1),
            GRID,
            "cl",
        )
        add(
            f"gapMonday{tag}",
            unsigned(cell(grid, MAIN, dating="A2", fuel=f)["H1"], 1),
            GRID,
            "cl",
        )
        add(
            f"gapBand{tag}",
            unsigned(cell(grid, MAIN, series="band", fuel=f)["H1"], 1),
            GRID,
            "cl",
        )
        add(
            f"gapSelected{tag}",
            unsigned(cell(grid, SELECTED, fuel=f)["H1"], 1),
            GRID,
            "cl",
        )
        add(
            f"gapSelectedMonday{tag}",
            unsigned(cell(grid, SELECTED, dating="A2", fuel=f)["H1"], 1),
            GRID,
            "cl",
        )
        add(f"preFit{tag}", fmt(cell(grid, MAIN, fuel=f)["pre_rmse"], 1), GRID, "cl")
        add(
            f"preFitSelected{tag}",
            fmt(cell(grid, SELECTED, fuel=f)["pre_rmse"], 1),
            GRID,
            "cl",
        )
        # the range brackets the point estimate: the smallest magnitude is the low end
        for panel, prefix in ((MAIN, "gapRange"), (SELECTED, "gapSelectedRange")):
            r = one(rng, panel=panel, fuel=f)
            add(f"{prefix}{tag}Lo", unsigned(r["range_max"], 1), RANGE, "cl")
            add(f"{prefix}{tag}Hi", unsigned(r["range_min"], 1), RANGE, "cl")
        p = one(path, fuel=f)
        add(f"actPrice{tag}", fmt(p["act"], 3), DAILY)
        add(f"nocapPrice{tag}", fmt(p["nocap"], 3), DAILY)

    # ------------------------------------------- inflation contribution
    inflation = read(TAB / INFLATION)
    for variant, stem in (
        (PRIMARY_VARIANT, "cpiEffect"),
        ("Synthetic DiD, all countries", "cpiEffectSdid"),
        ("DiD, all countries, Monday dating", "cpiEffectMonday"),
        ("DiD, all countries, band variant", "cpiEffectBand"),
        (SELECTED_VARIANT, "cpiEffectSelected"),
    ):
        r = one(inflation, variant=variant, fuel="petrol and diesel")
        add(stem, unsigned(r["effect"], 2), INFLATION, "pp")
    both = one(inflation, variant=PRIMARY_VARIANT, fuel="petrol and diesel")
    add("cpiEffectYoy", unsigned(both["effect_yoy"], 2), INFLATION, "pp")
    add(
        "weightPetrolPct",
        fmt(
            100 * one(inflation, variant=PRIMARY_VARIANT, fuel="petrol")["weight_oct"],
            2,
        ),
        INFLATION,
        "pct",
    )
    add(
        "weightDieselPct",
        fmt(
            100 * one(inflation, variant=PRIMARY_VARIANT, fuel="diesel")["weight_oct"],
            2,
        ),
        INFLATION,
        "pct",
    )
    for f, tag in FUELS:
        add(
            f"cpiEffect{tag}",
            unsigned(one(inflation, variant=PRIMARY_VARIANT, fuel=f)["effect"], 2),
            INFLATION,
            "pp",
        )

    # the all-items rates with and without the cap
    items = read(TAB / ALL_ITEMS)
    for rate, stem, d_off, d_nocap in (
        ("month on month", "allItemsOct", 1, 2),
        ("year on year", "allItemsOctYoy", 1, 2),
    ):
        r = one(items, variant=PRIMARY_VARIANT, rate=rate)
        add(stem, fmt(r["official"], d_off), ALL_ITEMS, "pct")
        add(f"{stem}Nocap", fmt(r["nocap"], d_nocap), ALL_ITEMS, "pct")

    # the range of the effect over the cells that form the grid of each panel
    per_cell = (
        read(TAB / INFLATION_RANGE)
        .group_by("panel", "estimator", "pre", "dating", "donors")
        .agg(pl.col("effect").sum())
    )
    for panel, prefix in ((MAIN, "cpiRange"), (SELECTED, "cpiSelectedRange")):
        x = per_cell.filter(pl.col("panel") == panel)["effect"]
        add(f"{prefix}Lo", unsigned(x.max(), 2), INFLATION_RANGE, "pp")
        add(f"{prefix}Hi", unsigned(x.min(), 2), INFLATION_RANGE, "pp")

    # ----------------------------------------------------------- Brent box
    box = read(TAB / BOX)
    for f, tag in FUELS:
        b = one(box, fuel=f)
        add(f"brentGap{tag}", unsigned(b["H1"], 1), BOX, "cl")
        add(f"brentRmse{tag}", fmt(b["backtest_rmse"], 1), BOX, "cl")
        add(f"brentRmseRw{tag}", fmt(b["backtest_rmse_rw"], 1), BOX, "cl")
        add(f"brentElasticity{tag}", fmt(b["long_run_elasticity"], 2), BOX)

    # ---------------------------------------------------------- inference
    ranks = read(TAB / RANKS)
    loo = read(TAB / INFERENCE).filter(
        pl.col("method") == "leave-one-out",
        pl.col("panel") == MAIN,
        pl.col("estimator") == "E1",
    )
    dates = one(
        ranks, panel=MAIN, estimator="E1", fuel="petrol", method="placebo dates"
    )
    countries = one(
        ranks, panel=MAIN, estimator="E1", fuel="petrol", method="placebo countries"
    )
    add("placeboDates", str(dates["n_placebos"]), RANKS)
    add("placeboCountries", str(countries["n_placebos"]), RANKS)
    for f, tag in FUELS:
        d = one(ranks, panel=MAIN, estimator="E1", fuel=f, method="placebo dates")
        add(f"placeboDateRank{tag}", str(d["rank_H2"]), RANKS)
        add(
            f"placeboDateShare{tag}",
            str(round_half_up(100 * d["share_H2"])),
            RANKS,
            "pct",
            scan=False,
        )
        c = one(ranks, panel=MAIN, estimator="E1", fuel=f, method="placebo countries")
        add(f"placeboCountryRank{tag}", str(c["rank_H2"]), RANKS)
        x = loo.filter(pl.col("fuel") == f)["H1_weekly"]
        add(f"loo{tag}Lo", unsigned(x.max(), 1), INFERENCE, "cl")
        add(f"loo{tag}Hi", unsigned(x.min(), 1), INFERENCE, "cl")

    # ------------------------------------------- extended window (November)
    # cells fitted on the extended window: the average gap over it and the
    # gap on the reference days of November (signed: a negative gap is a
    # price below the no-cap path)
    for f, tag in FUELS:
        ext = cell(grid, MAIN, fuel=f, window="extended")
        add(f"gapExtended{tag}", signed(ext["H3"], 1), GRID, "cl")
        gaps = [ext[k] for k in ("gap_nov01", "gap_nov11", "gap_nov21")]
        add(f"gapNovember{tag}", signed(sum(gaps) / 3, 1), GRID, "cl")

    november = read(TAB / INFLATION_NOVEMBER)

    def nov(variant: str, fuel: str, column: str = "effect") -> float:
        return one(november, variant=variant, fuel=fuel)[column]

    both = "petrol and diesel"
    for f, tag in FUELS:
        add(
            f"novEffect{tag}",
            signed(nov(PRIMARY_VARIANT, f), 2),
            INFLATION_NOVEMBER,
            "pp",
        )
    for variant, stem in (
        (PRIMARY_VARIANT, "novEffect"),
        ("Synthetic DiD, all countries", "novEffectSdid"),
        (MONDAY_VARIANT, "novEffectMonday"),
        (SELECTED_VARIANT, "novEffectSelected"),
    ):
        add(stem, signed(nov(variant, both), 2), INFLATION_NOVEMBER, "pp")
    add(
        "novCumulative",
        signed(nov(PRIMARY_VARIANT, both, "effect_cumulative"), 2),
        INFLATION_NOVEMBER,
        "pp",
    )
    # the all-items rate of November, with and without the cap
    r = one(items, variant=PRIMARY_VARIANT, rate=NOVEMBER_RATE)
    add("allItemsNov", fmt(r["official"], 1), ALL_ITEMS, "pct")
    add("allItemsNovNocap", fmt(r["nocap"], 2), ALL_ITEMS, "pct")

    # ------------------------------------------------- persistence by brand
    weekly = read(TAB / PERSISTENCE)
    road = weekly.filter((pl.col("stratum") == "road") & (pl.col("fuel") == "petrol"))

    def eni(day: dt.date, column: str) -> float:
        return one(road, week=day, brand="Eni")[column]

    add(
        "ceilingEniFirst",
        fmt(100 * eni(WEEK_FIRST, "share_at_ceiling"), 0),
        PERSISTENCE,
        "pct",
        scan=False,
    )
    add(
        "ceilingEniHigh",
        fmt(100 * eni(WEEK_HIGH, "share_at_ceiling"), 0),
        PERSISTENCE,
        "pct",
        scan=False,
    )
    add(
        "ceilingEniLast",
        fmt(100 * eni(WEEK_LAST, "share_at_ceiling"), 0),
        PERSISTENCE,
        "pct",
        scan=False,
    )
    add("priceEniHigh", fmt(eni(WEEK_HIGH, "mean"), 3), PERSISTENCE)
    add("priceEniLast", fmt(eni(WEEK_LAST, "mean"), 3), PERSISTENCE)
    for name, day in (("First", WEEK_FIRST), ("High", WEEK_HIGH), ("Last", WEEK_LAST)):
        # every roadside station, the brand groups weighed by their stations
        every = (
            road.filter(pl.col("week") == day)
            .select(
                (pl.col("share_at_ceiling") * pl.col("stations_per_day")).sum()
                / pl.col("stations_per_day").sum()
            )
            .item()
        )
        add(f"ceilingAll{name}", fmt(100 * every, 0), PERSISTENCE, "pct", scan=False)

    # --------------------------------------------- pass-through of the excise
    pt = read(TAB / PASS_THROUGH)

    def passed(day: dt.date, fuel: str, horizon: int) -> float:
        r = one(
            pt,
            date=day,
            fuel=fuel,
            horizon=horizon,
            brand="All stations",
        )
        return r["pass_through"]

    add(
        "passThroughBefore",
        fmt(passed(dt.date(2026, 7, 4), "petrol", 0), 2),
        PASS_THROUGH,
        scan=False,
    )
    add(
        "passThroughBeforeWeek",
        fmt(passed(dt.date(2026, 7, 4), "petrol", 7), 2),
        PASS_THROUGH,
        scan=False,
    )
    add(
        "passThroughUnder",
        fmt(passed(dt.date(2026, 10, 6), "diesel", 0), 2),
        PASS_THROUGH,
        scan=False,
    )
    add(
        "passThroughUnderWeek",
        fmt(passed(dt.date(2026, 10, 6), "diesel", 7), 2),
        PASS_THROUGH,
        scan=False,
    )
    add(
        "passThroughLast",
        fmt(passed(dt.date(2026, 11, 24), "diesel", 3), 2),
        PASS_THROUGH,
        scan=False,
    )

    # ---------------------- the fall of the oil price in November 2026
    # Brent from the Monday before the fall to the Monday after it; then the
    # net prices of the donors and of Italy over the five weeks to 30
    # November (the Bulletin's series, revision/v3/w2_crash_lag.R), and
    # Italy's difference to the donors in the falls before the cap
    oil = read(config.OIL_FX_CSV)
    add(
        "brentFall",
        unsigned(
            between(oil, "brent_usd", dt.date(2026, 10, 26), dt.date(2026, 11, 9)), 0
        ),
        config.OIL_FX_CSV.name,
        "pct",
        scan=False,
    )
    crash = read(CRASH_LAG)
    past = read(CRASH_SUMMARY)
    for f, tag in FUELS:
        now = one(crash, week=WEEK_LAST, fuel=f)
        add(f"donorsNetFall{tag}", signed(now["donors_5"], 1), CRASH_LAG.name, "cl")
        add(f"italyNetFall{tag}", signed(now["Italy_5"], 1), CRASH_LAG.name, "cl")
        add(f"lagNet{tag}", signed(now["diff_5"], 1), CRASH_LAG.name, "cl")
        was = one(past, fuel=f)
        add(
            f"lagPastMin{tag}",
            signed(was["diff_5_min"], 1),
            CRASH_SUMMARY.name,
            "cl",
        )
        add(
            f"lagPastMax{tag}",
            signed(was["diff_5_max"], 1),
            CRASH_SUMMARY.name,
            "cl",
        )
        add(f"lagPastEpisodes{tag}", str(int(was["episodes"])), CRASH_SUMMARY.name)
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
