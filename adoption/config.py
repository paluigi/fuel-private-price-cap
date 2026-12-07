"""Configuration and shared paths for the cap-adoption analysis.

All scripts in adoption/ import from here. Data conventions follow the
repo's italian-open-data skill notes (MIMIT quirks, dtComu semantics).

Two environment variables redirect the scripts without changing an
analysis definition; a third selects the alternative diesel ceiling of
the appendix.

``FUEL_OUTPUT``  folder the builders and estimators write to, instead of
                 ``adoption/output`` (a relative path is taken from
                 ``adoption/``).
``FUEL_COMPAT=1`` the builders produce the self-service roadside slice in
                 the layout of the second version of the paper. That
                 layout is read only by the frozen estimators of
                 ``revision/v3/gate_b_regression.R``.
``FUEL_DIESEL_ALT=1``  the diesel ceiling is 2.250, instead of 2.261, on
                 every day from 23 October on which the rule of the
                 ceiling gives 2.261 (D15, point 6: the appendix variant).
                 Run it with another ``FUEL_OUTPUT``; the station-level
                 layer and the exposure are the only results it moves.
"""

from __future__ import annotations

import bisect
import datetime as dt
import os
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path

import polars as pl

ADOPTION_DIR = Path(__file__).resolve().parent
DATA_DIR = ADOPTION_DIR / "data"
_out = os.environ.get("FUEL_OUTPUT", "output")
OUT_DIR = Path(_out) if os.path.isabs(_out) else ADOPTION_DIR / _out
R_DIR = ADOPTION_DIR / "R"
for _p in (OUT_DIR, OUT_DIR / "tables", OUT_DIR / "figures", R_DIR):
    _p.mkdir(parents=True, exist_ok=True)

COMPAT = os.environ.get("FUEL_COMPAT", "") == "1"
COMPAT_TIPO = "Stradale"  # station type of the second version's slice
# Sample restriction of the second version (read by its paper scripts while
# the paper is re-estimated): a unit enters the restricted sample with at
# least COMPAT_REG_MIN_COMMS distinct communications over COMPAT_REG_WINDOW.
COMPAT_REG_WINDOW = (dt.date(2026, 7, 1), dt.date(2026, 9, 27))
COMPAT_REG_MIN_COMMS = 40
# Last extract date of the second version's cache. The compat slice reads
# the rebuilt extracts up to it: a unit is alive until the last date it
# reports, so the horizon of the data leaves a trace on the earlier days.
COMPAT_RAW_TO = dt.date(2026, 11, 5)

# ---------------------------------------------------------------- #
# Analysis window
# ---------------------------------------------------------------- #
SERIES_FROM = dt.date(2026, 1, 1)  # daily series: H1 archives + H2 cache
CAP_DATE = dt.date(2026, 9, 28)  # cap effective date
OCTOBER_TO = dt.date(2026, 10, 31)  # headline window: the cap month
MACRO_TO = dt.date(2026, 11, 30)  # last day of the data (extended analysis)
PRE_WINDOW = (dt.date(2026, 9, 21), dt.date(2026, 9, 27))  # 7d pre-cap
# Pre phase for the DESCRIPTIVE dispersion/competitiveness tables and maps
# (sec 7 + appendix D): the full September run-up. Kept separate from
# PRE_WINDOW, which feeds the pre_gap_vs_cap covariate in the survival/LPM
# models and must stay the 7-day window closest to the cap.
PRE_WINDOW_DISP = (dt.date(2026, 9, 1), dt.date(2026, 9, 27))
# Micro (station-level) layer: self-service prices, every station, over the
# headline window (D6b: the span is fixed at 1 July, so covariates such as
# mean nearest-neighbour distance keep their definition when the daily
# series are extended).
MICRO_FROM = dt.date(2026, 7, 1)
# The station-level layer is built over two windows, and the two analyses
# are kept apart: the headline window, and the extended one to the end of
# the data (files with the suffix `_extended`).
MICRO_TO = OCTOBER_TO
MICRO_TO_EXTENDED = MACRO_TO
# Last day of the rebuilt panel and of the daily series. The compat slice
# ends with the headline window, as the second version did.
DATA_TO = OCTOBER_TO if COMPAT else MACRO_TO

FUELS = ("Benzina", "Gasolio")
VAT = 1.22  # prezzo = (net + excise) * (1 + VAT)

# ---------------------------------------------------------------- #
# Station level: the definitions every script shares (W5 notes)
# ---------------------------------------------------------------- #
WHITE_PUMP = "Pompe Bianche"  # the registry's bandiera of an unbranded station
INDEPENDENT_MAX_STATIONS = 10  # an operator with fewer stations is an independent
# the networks that announced a ceiling (D15, point 5); the exposure of a
# station is the local share of their stations
ANNOUNCING_BRANDS = ("Agip Eni", "Q8", "Api-Ip", "Tamoil")
# The station-level models are estimated on roadside stations only; a
# station is roadside or motorway by the type of its latest registry
# snapshot (D15, point 2).
ROADSIDE_TYPE = "Stradale"
EXPOSURE_RADII_KM = (3.0, 1.0, 5.0)  # the baseline, then the alternatives
EXPOSURE_DAY = CAP_DATE - dt.timedelta(days=1)  # the eve of the cap

# ---------------------------------------------------------------- #
# Compliance ceilings (gross, EUR per litre)
# ---------------------------------------------------------------- #
# Announced by Eni on 2026-09-25: 1.99 petrol / 2.19 diesel. The
# operational cutoffs are the rounded-up 2.00 / 2.20; compliance uses a
# STRICT inequality, prezzo < threshold (author rule D3): with 3-decimal
# prices, petrol <= 1.999 and diesel <= 2.199 comply, 2.000 / 2.200 do not.
THRESHOLDS = {"Benzina": 2.00, "Gasolio": 2.20}
# The diesel cutoff follows the excise (author decision, 5 Dec 2026).
# From the level in force at the cap, an excise change moves the cutoff by
# VAT times that change, on the three-decimal grid: 672.90 EUR per 1000
# litres gives 2.261 (6 October), 632.90 gives 2.212 (28 October), and
# 672.90 again 2.261 (8 November). The steps are read from the tax table
# (data/tax.parquet), so a later change is picked up without an edit here.
# Days before the cap carry the announced cutoff.
GASOLIO_BASE_EXCISE = 622.90  # EUR per 1000 litres on the cap date
# Dates of the two excise steps inside the headline window, used as event
# dates by the decomposition and the exhibits.
GASOLIO_TAX_BACK = dt.date(2026, 10, 6)  # +5 c/l
GASOLIO_TAX_CUT = dt.date(2026, 10, 28)  # -4 c/l
# Alternative diesel ceiling of the appendix (D15, point 6): from the day
# the companies communicated 2.25, the ceiling is that level on every day
# on which the rule above gives 2.261; the other steps of the rule stay.
DIESEL_ALT_FROM = dt.date(2026, 10, 23)
DIESEL_ALT_LEVEL = 2.250
DIESEL_ALT = os.environ.get("FUEL_DIESEL_ALT", "") == "1"


def round_grid(x: float, step: str = "0.001") -> float:
    """Round half up to the three-decimal grid (prices carry three decimals)."""
    return float(Decimal(str(x)).quantize(Decimal(step), rounding=ROUND_HALF_UP))


def diesel_threshold(excise_per_1000l: float) -> float:
    """Diesel cutoff for an excise in EUR per 1000 litres."""
    change = Decimal(str(excise_per_1000l)) - Decimal(str(GASOLIO_BASE_EXCISE))
    return round_grid(
        float(Decimal(str(THRESHOLDS["Gasolio"])) + Decimal(str(VAT)) * change / 1000)
    )


def alt_diesel_threshold(day: dt.date, rule_level: float) -> float:
    """Diesel ceiling of the appendix for a day on which the rule gives
    `rule_level` (D15, point 6)."""
    if day >= DIESEL_ALT_FROM and rule_level == diesel_threshold(672.90):
        return DIESEL_ALT_LEVEL
    return rule_level


def threshold_steps(tax: pl.DataFrame) -> list[tuple[dt.date, float]]:
    """(first day, diesel cutoff) for every level the cutoff takes from the
    cap date on, read from a table with application_date and gasolio_tax."""
    steps: list[tuple[dt.date, float]] = [(CAP_DATE, THRESHOLDS["Gasolio"])]
    calendar = tax.select("application_date", "gasolio_tax").sort("application_date")
    for day, excise in calendar.iter_rows():
        if day < CAP_DATE:
            continue
        level = diesel_threshold(excise)
        if level != steps[-1][1]:
            steps.append((day, level))
    return steps


class _DieselCalendar:
    """Cutoff by day, from one list of (first day, cutoff) steps."""

    def __init__(self, steps: list[tuple[dt.date, float]]) -> None:
        self.steps = steps
        self.days = [d for d, _ in steps]
        self.levels = [x for _, x in steps]

    def __call__(self, day: dt.date) -> float:
        i = bisect.bisect_right(self.days, day) - 1
        return self.levels[i] if i >= 0 else THRESHOLDS["Gasolio"]


def threshold_by_date(end: dt.date) -> dict[str, list[tuple[dt.date, float]]]:
    """{fuel: [(first day, cutoff), ...]} for every level the cutoff takes
    from the cap date to `end`."""
    return {
        fuel: (
            [(CAP_DATE, THRESHOLDS[fuel])]
            if fuel != "Gasolio"
            else [(d, x) for d, x in _calendar().steps if d <= end]
        )
        for fuel in FUELS
    }


def diesel_calendar(tax: pl.DataFrame) -> _DieselCalendar:
    return _DieselCalendar(threshold_steps(tax))


@cache
def _calendar() -> _DieselCalendar:
    return diesel_calendar(pl.read_parquet(TAX_PARQUET))


def cap_threshold(fuel: str, day: dt.date) -> float:
    """Effective cap threshold for a fuel on a given day."""
    if fuel != "Gasolio" or day < CAP_DATE:
        return THRESHOLDS[fuel]
    level = _calendar()(day)
    return alt_diesel_threshold(day, level) if DIESEL_ALT else level


@cache
def threshold_table() -> pl.DataFrame:
    """(date, fuel, cap_threshold) on every day of the price panel, for a
    join instead of a Python call per row."""
    last = MACRO_TO
    if PRICES_PARQUET.exists():
        last = max(
            last, pl.read_parquet(PRICES_PARQUET, columns=["date"])["date"].max()
        )
    days = pl.date_range(SERIES_FROM, last, "1d", eager=True).alias("date").to_frame()
    fuels = pl.DataFrame({"fuel": list(FUELS)})
    return days.join(fuels, how="cross").with_columns(
        pl.struct("fuel", "date")
        .map_elements(
            lambda s: cap_threshold(s["fuel"], s["date"]), return_dtype=pl.Float64
        )
        .alias("cap_threshold")
    )


def with_cap_threshold(df: pl.DataFrame) -> pl.DataFrame:
    """Adds the column `cap_threshold` (EUR per litre) by (date, fuel)."""
    return df.join(threshold_table(), on=["date", "fuel"], how="left")


# ---------------------------------------------------------------- #
# Inputs (repo root cache; ../data relative to adoption/)
# ---------------------------------------------------------------- #
_REPO_ROOT = ADOPTION_DIR.parent
# Full-2026 price panel: H1 MIMIT archives (build_archive_prices.py) joined
# with the H2 MongoDB cache. Built by `make_prices_full.py`; the raw H2-only
# extract stays at data/prices_raw.parquet for the src/ descriptive layer.
# One row per (extract date, station, fuel, service type): is_self is True
# for the self-service price of a station.
PRICES_PARQUET = _REPO_ROOT / "data" / "prices_full_2026.parquet"
PRICES_ARCHIVE = _REPO_ROOT / "data" / "prices_archive.parquet"  # H1 (Jan-Jun)
PRICES_RAW = _REPO_ROOT / "data" / "prices_raw.parquet"  # H2 (Jul-Nov cache)
STATIONS_PARQUET = _REPO_ROOT / "data" / "stations.parquet"  # weekly anagrafica
TAX_PARQUET = _REPO_ROOT / "data" / "tax.parquet"  # excise calendar
EXTERNAL_DIR = _REPO_ROOT / "data" / "external"  # committed raw downloads
ANAGRAFICA_CSV = DATA_DIR / "anagrafica_impianti_attivi.csv"  # MIMIT, has Comune
GRID_CSV = DATA_DIR / "istat_grid" / "GrigliaPop2021_Ind_ITA_CSV.txt"
# NOTE: the 2026 zip extracts WITHOUT a top-level folder (unlike earlier
# vintages) — the four layer dirs sit directly in istat_borders/.
BORDERS_DIR = DATA_DIR / "istat_borders"

# ---------------------------------------------------------------- #
# Outputs
# ---------------------------------------------------------------- #
STATION_DAY = OUT_DIR / "tables" / "station_day_prices.parquet"
OIL_FX_CSV = OUT_DIR / "tables" / "oil_fx_daily.csv"  # business days
OIL_FX_FFILL_CSV = OUT_DIR / "tables" / "oil_fx_daily_ffill.csv"  # calendar days
FUEL_DAILY_CSV = OUT_DIR / "tables" / "fuel_daily_prices.csv"
FUEL_DAILY_BAND_CSV = OUT_DIR / "tables" / "fuel_daily_band.csv"  # +-25% band variant
EXCISE_DAILY_CSV = (
    OUT_DIR / "tables" / "excise_daily.csv"
)  # excise in force per day and fuel
COUNTERFACTUAL_CSV = OUT_DIR / "tables" / "counterfactual_daily.csv"
BACKTEST_CSV = OUT_DIR / "tables" / "backtest_daily.csv"
INFLATION_DAYS_CSV = OUT_DIR / "tables" / "inflation_days.csv"
INFLATION_SUMMARY_CSV = OUT_DIR / "tables" / "inflation_summary.csv"
STATION_STATIC = OUT_DIR / "tables" / "station_covariates.parquet"
DISTANCES = OUT_DIR / "tables" / "station_day_distances.parquet"
EXPOSURE = OUT_DIR / "tables" / "station_exposure.parquet"
ADOPTION_PANEL = OUT_DIR / "tables" / "adoption_panel.parquet"
SURVIVAL_INPUT = OUT_DIR / "tables" / "survival_input.csv"
PROV_DISPERSION = OUT_DIR / "tables" / "province_dispersion.csv"
COMPETITIVENESS = OUT_DIR / "tables" / "nonadopter_competitiveness.csv"
# (end date, suffix) of the station-level windows; the compat build has the
# first only. The files of the second window carry the suffix in their name.
MICRO_WINDOWS = ((MICRO_TO, ""), (MICRO_TO_EXTENDED, "_extended"))
if COMPAT:
    MICRO_WINDOWS = MICRO_WINDOWS[:1]
