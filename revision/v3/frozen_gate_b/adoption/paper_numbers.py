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
import math
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import polars as pl

import config

TAB = config.OUT_DIR / "tables"
REV = config._REPO_ROOT / "revision"
EXT = config.EXTERNAL_DIR
VAT = 1.22
PET, DIE = "Benzina", "Gasolio"
WINDOW = (config.CAP_DATE, config.OCTOBER_TO)
SEP_REF = (dt.date(2026, 9, 1), dt.date(2026, 9, 11), dt.date(2026, 9, 21))
OCT_REF = (dt.date(2026, 10, 1), dt.date(2026, 10, 11), dt.date(2026, 10, 21))
AUG_REF = (dt.date(2026, 8, 1), dt.date(2026, 8, 11), dt.date(2026, 8, 21))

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
    return f"${Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP):+.{d}f}$"


def unsigned(x: float, d: int) -> str:
    return fmt(abs(float(x)), d)


def round_half_up(x: float) -> int:
    return int(Decimal(repr(float(x))).quantize(Decimal(1), rounding=ROUND_HALF_UP))


_TENS = {0: "zero", 1: "ten", 2: "twenty", 3: "thirty", 4: "forty", 5: "fifty",
         6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}
_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
         "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
         "sixteen", "seventeen", "eighteen", "nineteen"]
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
    """CSV with date columns parsed, so that date keys compare as dates."""
    return pl.read_csv(path, try_parse_dates=True)


def one(df: pl.DataFrame, **eq) -> dict:
    """The single row of `df` where each column equals the given value."""
    for k, v in eq.items():
        df = df.filter(pl.col(k) == v)
    if df.height != 1:
        raise ValueError(f"expected one row for {eq}, found {df.height}")
    return df.row(0, named=True)


def cox_fit(log: Path) -> dict[str, tuple[int, int]]:
    """Sample -> (units fitted, events) from the Cox log: `n` is the sample
    after listwise deletion of units with a missing covariate, which is
    smaller than the input file."""
    txt = log.read_text()
    out = {}
    for m in re.finditer(r"SAMPLE: (S\w+)\s.*?n=\s*(\d+),\s*number of events=\s*(\d+)", txt, re.S):
        out.setdefault(m.group(1), (int(m.group(2)), int(m.group(3))))
    if not out:
        raise ValueError(f"no Cox fit lines in {log}")
    return out


def cox_coef(log: Path, sample: str, term: str) -> float:
    """Coefficient of `term` in the first (pooled, without brand effects)
    Cox model of `sample`."""
    txt = log.read_text()
    j = txt.find(f"SAMPLE: {sample}")
    seg = txt[j: txt.find("Signif. codes", j)]
    m = re.search(rf"^{re.escape(term)}\s+(-?[\d.]+e[+-]?\d+)", seg, re.M)
    if not m:
        raise ValueError(f"{term} not found for {sample} in {log}")
    return float(m.group(1))


def persistence(log: Path, fuel: str) -> float:
    """Sum of the own-lag coefficients of the selected ARDL model."""
    txt = log.read_text()
    j = txt.find(f"===== {fuel} =====")
    seg = txt[j: txt.find("Signif. codes", j)]
    coefs = [float(m.group(1)) for m in re.finditer(r"^yl\d+\s+(-?[\d.]+)\s", seg, re.M)]
    if not coefs:
        raise ValueError(f"no own lags for {fuel} in {log}")
    return sum(coefs)


def hazard_counts(log: Path) -> tuple[int, int, int]:
    """(unit-days at risk, events, units) of the discrete-time hazard."""
    m = re.search(r"person-period rows:\s*(\d+)\s+events:\s*(\d+)\s+units:\s*(\d+)", log.read_text())
    if not m:
        raise ValueError(f"no person-period header in {log}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


# ------------------------------------------------------------------ registry
def numbers() -> dict[str, Number]:
    """Compute every registered number from the pipeline outputs."""
    out: dict[str, Number] = {}

    def add(name: str, value, source: str, unit: str | None = None, scan: bool = True) -> None:
        if name in out:
            raise ValueError(f"duplicate number {name}")
        out[name] = Number(name, str(value), source, unit, scan)

    cap_from, cap_to = WINDOW

    # ---------------------------------------------------------- data
    tot = (
        pl.scan_parquet(config.PRICES_PARQUET)
        .select(pl.col("date"), pl.col("id_impianto"))
        .select(pl.len().alias("rows"), pl.col("id_impianto").n_unique().alias("stations"),
                pl.col("date").n_unique().alias("days"), pl.col("date").min().alias("first"),
                pl.col("date").max().alias("last"))
        .collect(engine="streaming")
        .row(0, named=True)
    )
    add("rowsMillion", fmt(tot["rows"] / 1e6, 1), "prices_full_2026.parquet", "million")
    add("stationsReporting", tex_int(tot["stations"]), "prices_full_2026.parquet")
    add("extractDays", str(tot["days"]), "prices_full_2026.parquet")
    add("firstExtract", long_date(tot["first"]), "prices_full_2026.parquet")
    add("lastExtract", long_date(tot["last"]), "prices_full_2026.parquet")

    st = (
        pl.read_parquet(config.STATIONS_PARQUET, columns=["id_impianto", "date", "tipo_impianto"])
        .sort("date").group_by("id_impianto").last()
    )
    add("stationsMotorway", tex_int(st.filter(pl.col("tipo_impianto") == "Autostradale").height),
        "stations.parquet (latest weekly snapshot)")

    oil = read(config.OIL_FX_CSV).drop_nulls("brent_eur")
    add("brentStart", str(round_half_up(oil["brent_eur"][0])), config.OIL_FX_CSV.name, scan=False)
    add("brentEnd", str(round_half_up(oil.filter(pl.col("date") <= cap_to)["brent_eur"][-1])),
        config.OIL_FX_CSV.name, scan=False)

    # ------------------------------------------------- daily price series
    fd = read(config.FUEL_DAILY_CSV)
    eve = cap_from - dt.timedelta(days=1)  # last day before the cap
    pre_cap = {f: one(fd, date=eve, fuel=f) for f in (PET, DIE)}
    end = {f: one(fd, date=cap_to, fuel=f) for f in (PET, DIE)}
    add("priceSepPetrol", fmt(pre_cap[PET]["eff_mean_gross"], 3), "fuel_daily_prices.csv")
    add("priceSepDiesel", fmt(pre_cap[DIE]["eff_mean_gross"], 3), "fuel_daily_prices.csv")
    add("priceEndPetrol", fmt(end[PET]["eff_mean_gross"], 3), "fuel_daily_prices.csv")
    add("priceEndDiesel", fmt(end[DIE]["eff_mean_gross"], 3), "fuel_daily_prices.csv")
    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        add(f"fall{tag}", unsigned(100 * (end[f]["eff_mean_gross"] - pre_cap[f]["eff_mean_gross"]), 1),
            "fuel_daily_prices.csv", "cl")
        add(f"netFall{tag}", unsigned(100 * (end[f]["eff_mean_net"] - pre_cap[f]["eff_mean_net"]), 1),
            "fuel_daily_prices.csv", "cl")
        # announced levels (1.99, 2.19) are one cent below the operational cutoffs
        add(f"capDiscount{tag}", round_half_up(100 * (pre_cap[f]["eff_mean_gross"] - (config.THRESHOLDS[f] - 0.01))),
            "fuel_daily_prices.csv")
    oct1 = {f: one(fd, date=OCT_REF[0], fuel=f) for f in (PET, DIE)}
    add("snapshotBiasPetrol", fmt(100 * (oct1[PET]["naive_mean_gross"] - oct1[PET]["eff_mean_gross"]), 1),
        "fuel_daily_prices.csv", "cl")
    add("snapshotBiasDiesel", fmt(100 * (oct1[DIE]["naive_mean_gross"] - oct1[DIE]["eff_mean_gross"]), 1),
        "fuel_daily_prices.csv", "cl")
    bias = fd.with_columns(b=100 * (pl.col("naive_mean_gross") - pl.col("eff_mean_gross")))
    ref_days = pl.Series(SEP_REF + OCT_REF, dtype=pl.Date)
    add("snapshotBiasRefMax", fmt(bias.filter(pl.col("date").is_in(ref_days))["b"].abs().max(), 1),
        "fuel_daily_prices.csv", "cl")
    est = fd.filter(pl.col("date").is_between(config.SERIES_FROM + dt.timedelta(days=1), eve))
    add("stationsPerFuelDay", tex_int(100 * round(est["eff_n"].mean() / 100)), "fuel_daily_prices.csv")
    js = fd.filter(pl.col("date").is_between(config.COMPAT_REG_WINDOW[0], config.COMPAT_REG_WINDOW[1]))
    add("regularitySharePct", fmt(100 * js["reg_n"].sum() / js["eff_n"].sum(), 1), "fuel_daily_prices.csv", "pct")

    # August -> September reference-day changes, ours and official
    def ref_mean(dates):
        days = pl.Series(dates, dtype=pl.Date)
        return fd.filter(pl.col("date").is_in(days)).group_by("fuel").agg(m=pl.col("eff_mean_gross").mean())

    aug, sep = ref_mean(AUG_REF), ref_mean(SEP_REF)
    hicp = read(EXT / "eurostat_hicp_monthly.csv")

    def official(item: str, month: str) -> float:
        return one(hicp, item=item, unit="RCH_M", month=month)["value"]

    for f, tag, item in ((PET, "Petrol", "petrol"), (DIE, "Diesel", "diesel")):
        ours = 100 * (one(sep, fuel=f)["m"] / one(aug, fuel=f)["m"] - 1)
        add(f"augSepOur{tag}", fmt(ours, 1), "fuel_daily_prices.csv", "pct")
        add(f"augSepOfficial{tag}", fmt(official(item, "2026-09"), 1), "eurostat_hicp_monthly.csv", "pct")

    # ------------------------------------------------------------ tax steps
    tax = pl.read_parquet(config.TAX_PARQUET).sort("application_date")

    def tax_at(d: dt.date, fuel: str) -> float:
        col = "benzina_tax" if fuel == PET else "gasolio_tax"
        return float(tax.filter(pl.col("application_date") <= d)[col][-1])

    up = VAT * (tax_at(config.GASOLIO_TAX_BACK, DIE) - tax_at(config.GASOLIO_TAX_BACK - dt.timedelta(days=1), DIE)) / 1000
    down = VAT * (tax_at(config.GASOLIO_TAX_CUT, DIE) - tax_at(config.GASOLIO_TAX_CUT - dt.timedelta(days=1), DIE)) / 1000
    add("exciseStepUp", fmt(100 * up, 1), "tax.parquet", "cl")
    add("exciseStepDown", fmt(-100 * down, 1), "tax.parquet", "cl")
    add("mechAdjustment", fmt(-100 * down, 2), "tax.parquet", "cl")

    # ---------------------------------------------------------- adoption
    sv = read(config.SURVIVAL_INPUT)
    add("unitsMicro", tex_int(sv.height), "survival_input.csv")
    add("unitsAdopting", tex_int(int(sv["event"].sum())), "survival_input.csv")
    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        r = one(sv.group_by("fuel").agg(pl.len().alias("n"), pl.col("event").sum().alias("ev")), fuel=f)
        add(f"everShare{tag}Pct", fmt(100 * r["ev"] / r["n"], 1), "survival_input.csv", "pct")
    adopters = sv.filter(pl.col("event") == 1)
    if adopters["days_to_adopt"].min() != 0:
        raise ValueError("days_to_adopt is not measured from the first cap day")
    med = int(adopters["days_to_adopt"].median())
    add("medianFirstDate", long_date(cap_from + dt.timedelta(days=med)), "survival_input.csv")

    panel = pl.read_parquet(config.ADOPTION_PANEL,
                            columns=["date", "fuel", "at_cap", "id_impianto", "provincia_istat"])
    add("stationDaysWindowMillion", fmt(panel.filter(pl.col("date").is_between(cap_from, cap_to)).height / 1e6, 1),
        "adoption_panel.parquet", "million")
    share = (panel.filter(pl.col("date") >= cap_from).group_by("date", "fuel")
             .agg(share=pl.col("at_cap").mean()).sort("fuel", "date"))

    def at(d: dt.date, f: str) -> float:
        return 100 * one(share, date=d, fuel=f)["share"]

    day0 = {f: at(cap_from, f) for f in (PET, DIE)}
    add("dayZeroSharePetrolPct", fmt(day0[PET], 1), "adoption_panel.parquet", "pct")
    add("dayZeroShareDieselPct", fmt(day0[DIE], 1), "adoption_panel.parquet", "pct")
    add("dayZeroShareMin", str(round_half_up(min(day0.values()))), "adoption_panel.parquet", "pct", scan=False)
    half = min(d for d in share["date"].unique().sort()
               if all(at(d, f) >= 50 for f in (PET, DIE)))
    add("halfDate", long_date(half), "adoption_panel.parquet")
    add("halfDaysAfter", str((half - cap_from).days), "adoption_panel.parquet")
    add("sharePetrolEndPct", fmt(at(cap_to, PET), 1), "adoption_panel.parquet", "pct")
    add("shareDieselEndPct", fmt(at(cap_to, DIE), 1), "adoption_panel.parquet", "pct")
    add("shareDieselPreCutPct", fmt(at(config.GASOLIO_TAX_CUT - dt.timedelta(days=1), DIE), 1),
        "adoption_panel.parquet", "pct")
    add("shareDieselCutDayPct", fmt(at(config.GASOLIO_TAX_CUT, DIE), 1), "adoption_panel.parquet", "pct")
    first_week = panel.filter(pl.col("date").is_between(cap_from, cap_from + dt.timedelta(days=6)))
    prov = (first_week.group_by("provincia_istat", "fuel").agg(share=pl.col("at_cap").mean())
            .filter(pl.col("provincia_istat").is_not_null())
            .group_by("fuel").agg(med=100 * pl.col("share").median()))
    add("provMedianPetrolPct", fmt(one(prov, fuel=PET)["med"], 1), "adoption_panel.parquet", "pct")
    add("provMedianDieselPct", fmt(one(prov, fuel=DIE)["med"], 1), "adoption_panel.parquet", "pct")

    # ------------------------------------------------ brand decomposition
    gd = read(REV / "group_decomposition.csv")
    add("eniShareDieselFallPct", str(round_half_up(one(gd, fuel=DIE, group="Eni")["pct_of_move"])),
        "group_decomposition.csv", "pct")
    add("eniObsSharePct", str(round_half_up(100 * one(gd, fuel=DIE, group="Eni")["share"])),
        "group_decomposition.csv", "pct")
    add("whiteShareDieselFallPct", str(round_half_up(one(gd, fuel=DIE, group="White pumps")["pct_of_move"])),
        "group_decomposition.csv", "pct")
    jump = one(read(REV / "decomposition_6oct.csv"), date=dt.date(2026, 10, 6))
    add("jumpInBand", str(round_half_up(jump["in_band"])), "decomposition_6oct.csv")
    add("jumpFresh", str(round_half_up(jump["in_band_fresh"])), "decomposition_6oct.csv")
    add("jumpStale", str(round_half_up(jump["in_band_stale"])), "decomposition_6oct.csv")

    # -------------------------------------------------------- event study
    es = read(TAB / "event_study_coefs.csv")
    leads = es.filter(pl.col("event_time") < 0)["coef"]
    add("esLeadLo", signed(100 * leads.min(), 1), "event_study_coefs.csv", "pp")
    add("esLeadHi", signed(100 * leads.max(), 1), "event_study_coefs.csv", "pp")
    add("esLeadShareLo", signed(leads.min(), 3), "event_study_coefs.csv")
    add("esLeadShareHi", signed(leads.max(), 3), "event_study_coefs.csv")
    add("esJumpShare", signed(one(es, event_time=0)["coef"], 2), "event_study_coefs.csv")
    add("esJumpPp", str(round_half_up(100 * one(es, event_time=0)["coef"])), "event_study_coefs.csv", scan=False)

    # -------------------------------------------------------------- ARDL
    ardl = read(TAB / "ardl_summary.csv")
    rb, rg = one(ardl, fuel=PET), one(ardl, fuel=DIE)
    if rb["n_fit"] != rg["n_fit"]:
        raise ValueError("the two fuels are not fitted on the same number of days")
    add("nFit", str(rb["n_fit"]), "ardl_summary.csv", "obs")
    add("orderPetrol", f"({rb['p']},{rb['q']})", "ardl_summary.csv")
    add("orderDiesel", f"({rg['p']},{rg['q']})", "ardl_summary.csv")
    for r, tag in ((rb, "Petrol"), (rg, "Diesel")):
        add(f"rmse{tag}", fmt(r["backtest_rmse_cpl"], 2), "ardl_summary.csv", "cl")
        add(f"rmseRw{tag}", fmt(r["backtest_rmse_rw_cpl"], 2), "ardl_summary.csv", "cl")

    bt = read(TAB / "backtest_origins.csv")
    scored = bt.filter(pl.col("rmse_ardl_cpl").is_not_null() & pl.col("rmse_rw_cpl").is_not_null())
    lost = scored.filter(pl.col("rmse_ardl_cpl") >= pl.col("rmse_rw_cpl"))
    origins = sorted(scored["origin"].unique().to_list())
    add("backtestOriginsWord", word(len(origins)), "backtest_origins.csv")
    add("backtestFirstOrigin", long_date(origins[0]), "backtest_origins.csv")
    add("backtestLastOrigin", long_date(origins[-1]), "backtest_origins.csv")
    add("backtestWins", str(scored.height - lost.height), "backtest_origins.csv")
    add("backtestCells", str(scored.height), "backtest_origins.csv")
    add("backtestLosses", str(lost.height), "backtest_origins.csv")
    add("backtestLossesFourteen", str(lost.filter(pl.col("horizon") == 14).height), "backtest_origins.csv")
    add("backtestLossesBeforeAugust", str(lost.filter(pl.col("origin") < dt.date(2026, 8, 1)).height),
        "backtest_origins.csv")
    loss_origins = sorted(d for d in lost["origin"].unique().to_list() if d < dt.date(2026, 8, 1))
    add("backtestLossOrigins", " and ".join(long_date(d) for d in loss_origins), "backtest_origins.csv")
    last = scored.filter(pl.col("origin") == origins[-1])
    last_lost = last.filter(pl.col("rmse_ardl_cpl") >= pl.col("rmse_rw_cpl")).height
    add("backtestLastOriginLost", {0: "neither", 1: "one", 2: "both"}.get(last_lost, str(last_lost)),
        "backtest_origins.csv")

    rob = read(TAB / "spec_robustness.csv")
    rng = read(TAB / "spec_range.csv")
    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        add(f"rmseArOnly{tag}", fmt(one(rob, fuel=f, variant="V6_ar_only")["backtest_rmse_cpl"], 2),
            "spec_robustness.csv", "cl")
    floors = rob.filter(pl.col("variant").is_in(pl.Series(["V1_baseline", "V2_minq2", "V3_minq5", "V4_minq7"]).implode()))
    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        lr = floors.filter(pl.col("fuel") == f)["lr_elasticity"]
        add(f"lr{tag}FloorsLo", fmt(lr.min(), 2), "spec_robustness.csv")
        add(f"lr{tag}FloorsHi", fmt(lr.max(), 2), "spec_robustness.csv")
    add("lrDiesel", fmt(rg["lr_elasticity"], 2), "ardl_summary.csv")
    log_ardl = config.OUT_DIR / "ardl_results.txt"
    add("persistencePetrol", fmt(persistence(log_ardl, PET), 3), "ardl_results.txt")
    add("persistenceDiesel", fmt(persistence(log_ardl, DIE), 3), "ardl_results.txt")

    # ----------------------------------------------- the no-cap path
    cf = read(config.COUNTERFACTUAL_CSV).filter(pl.col("date") >= cap_from)
    n_days = cf.filter(pl.col("fuel") == PET).height
    add("windowDays", str(n_days), "counterfactual_daily.csv")

    def gap(f: str) -> pl.Series:
        return cf.filter(pl.col("fuel") == f).sort("date")["gap_cpl"]

    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        g = gap(f)
        add(f"gapMean{tag}", unsigned(g.mean(), 1), "counterfactual_daily.csv", "cl")
        add(f"gapMean{tag}Rounded", str(round_half_up(abs(g.mean()))), "counterfactual_daily.csv", scan=False)
        add(f"gapEnd{tag}", unsigned(g[-1], 1), "counterfactual_daily.csv", "cl")
        add(f"cfEnd{tag}", fmt(cf.filter(pl.col("fuel") == f).sort("date")["cf_gross"][-1], 3),
            "counterfactual_daily.csv")
    add("gapStartPetrol", str(round_half_up(-gap(PET)[0])), "counterfactual_daily.csv", scan=False)
    mean_gap = 0.5 * (abs(gap(PET).mean()) + abs(gap(DIE).mean()))
    add("gapMeanRoundedWord", word(10 * round_half_up(mean_gap / 10)), "counterfactual_daily.csv")
    for i, day in enumerate(OCT_REF):
        for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
            add(f"gapRef{tag}{'ABC'[i]}", signed(one(cf, date=day, fuel=f)["gap_cpl"], 1),
                "counterfactual_daily.csv", "cl")

    bands = read(TAB / "cf_bands_bootstrap.csv")

    def band_edge(kind: str, f: str, which: str) -> float:
        r = one(bands, date=cap_to, fuel=f)
        no_cap = (r[f"net_{which}_{kind}"] + one(cf, date=cap_to, fuel=f)["excise"]) * VAT
        return 100 * (one(cf, date=cap_to, fuel=f)["actual_gross_eff"] - no_cap)

    def dp(x: float) -> int:
        return 1 if abs(x) < 1 else 0

    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        lo, hi = band_edge("reest", f, "lo"), band_edge("reest", f, "hi")
        add(f"bandReest{tag}Lo", signed(lo, dp(lo)), "cf_bands_bootstrap.csv", "cl")
        add(f"bandReest{tag}Hi", signed(hi, dp(hi)), "cf_bands_bootstrap.csv", "cl")

    # specification range: every oil-containing variant, never a selection
    gaps = {f: [] for f in (PET, DIE)}
    for r in rob.filter(pl.col("variant") != "V6_ar_only").iter_rows(named=True):
        gaps[r["fuel"]].append(abs(r["mean_gap_cpl"]))
    for r in rng.iter_rows(named=True):
        gaps[r["fuel"]].append(abs(r["mean_gap_cpl"]))
    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        add(f"gapRange{tag}Lo", fmt(min(gaps[f]), 1), "spec_robustness.csv, spec_range.csv", "cl")
        add(f"gapRange{tag}Hi", fmt(max(gaps[f]), 1), "spec_robustness.csv, spec_range.csv", "cl")
    # the rows are per fuel; a variant's effect on headline inflation is
    # the sum over the two fuels
    def combined(df: pl.DataFrame, key: str) -> list[float]:
        return df.group_by(key).agg(pl.col("cpi_effect_pp").sum())["cpi_effect_pp"].to_list()

    spec_cpi = combined(rob.filter(pl.col("variant") != "V6_ar_only"), "variant") + combined(rng, "variant")
    if max(spec_cpi) >= 0:
        raise ValueError("every admissible specification must lower inflation")
    add("cpiEffectRangeSmall", signed(max(spec_cpi), 2), "spec_robustness.csv, spec_range.csv", "pp")
    add("cpiEffectRangeLarge", signed(min(spec_cpi), 2), "spec_robustness.csv, spec_range.csv", "pp")
    add("cpiArOnly", signed(rob.filter(pl.col("variant") == "V6_ar_only")["cpi_effect_pp"].sum(), 2),
        "spec_robustness.csv", "pp")
    add("gapJulDiesel", unsigned(one(rng, fuel=DIE, variant="fit from Jul (v1 window)")["mean_gap_cpl"], 1),
        "spec_range.csv", "cl")

    # --------------------------------------------------------- inflation
    w = read(EXT / "eurostat_hicp_weights_2026.csv")

    def weight(item: str) -> float:
        return one(w, item=item)["weight_permille"] / 10  # Eurostat gives per mille

    add("weightClassPct", fmt(weight("class"), 3), "eurostat_hicp_weights_2026.csv", "pct")
    add("weightPetrolPct", fmt(weight("petrol"), 3), "eurostat_hicp_weights_2026.csv", "pct")
    add("weightDieselPct", fmt(weight("diesel"), 3), "eurostat_hicp_weights_2026.csv", "pct")
    infl = read(config.INFLATION_SUMMARY_CSV)
    pb, pg, pt = one(infl, fuel=PET), one(infl, fuel=DIE), one(infl, fuel="TOT carburanti")
    add("momActualPetrolPct", unsigned(pb["mom_actual_pct"], 1), "inflation_summary.csv", "pct")
    add("momActualDieselPct", unsigned(pg["mom_actual_pct"], 1), "inflation_summary.csv", "pct")
    add("momCfPetrolPct", signed(pb["mom_cf_pct"], 1), "inflation_summary.csv", "pct")
    add("momCfDieselPct", signed(pg["mom_cf_pct"], 1), "inflation_summary.csv", "pct")
    add("cpiEffect", signed(pt["cpi_effect_pp"], 2), "inflation_summary.csv", "pp")
    add("cpiEffectPetrol", signed(pb["cpi_effect_pp"], 2), "inflation_summary.csv", "pp")
    add("cpiEffectDiesel", signed(pg["cpi_effect_pp"], 2), "inflation_summary.csv", "pp")
    add("cpiEffectRounded", fmt(abs(pt["cpi_effect_pp"]), 1), "inflation_summary.csv", "pp")
    sens = read(TAB / "inflation_sensitivity.csv")

    def scenario(label: str) -> float:
        return sens.filter(pl.col("scenario") == label)["cpi_effect_pp"].sum()

    for key, label in (("EqualSplit", "split 50/50, universe"), ("SplitPetrolLow", "split 45/55, universe"),
                       ("SplitPetrolHigh", "split 55/45, universe"),
                       ("Regularity", "official split, regularity sample")):
        add(f"cpiEffect{key}", signed(scenario(label), 2), "inflation_sensitivity.csv", "pp")

    # ------------------------------------------------------- mechanism
    log_cox = config.OUT_DIR / "revision_cox.txt"
    cox_samples = ("S1_universe", "S2_excl_agip_q8", "S3_pompe_bianche")

    def cox(term: str, per: float = 1.0) -> dict[str, float]:
        return {s: per * cox_coef(log_cox, s, term) for s in cox_samples}

    gap10, nearest, adopter = (cox("pre_gap_vs_cap", 0.1), cox("nn_dist_km"), cox("cap_dist_km_d0"))
    add("coxGapUniverse", signed(gap10["S1_universe"], 2), "revision_cox.txt")
    add("coxGapOtherLo", signed(min(gap10[s] for s in cox_samples[1:]), 2), "revision_cox.txt")
    add("coxGapOtherHi", signed(max(gap10[s] for s in cox_samples[1:]), 2), "revision_cox.txt")
    add("coxNearestKmUniverse", signed(nearest["S1_universe"], 2), "revision_cox.txt")
    add("coxAdopterKmLo", signed(min(adopter.values()), 2), "revision_cox.txt")
    add("coxAdopterKmHi", signed(max(adopter.values()), 2), "revision_cox.txt")
    hz = read(TAB / "hazard_discrete.csv")
    for s, tag in (("S1_universe", "Universe"), ("S3_white_pumps", "White")):
        add(f"hazardOdds{tag}", fmt(math.exp(one(hz, sample=s, variable="pre_gap_10c")["coef"]), 2),
            "hazard_discrete.csv")
    hz_rows, hz_events, _ = hazard_counts(config.OUT_DIR / "hazard_discrete.txt")
    add("hazardRows", tex_int(hz_rows), "hazard_discrete.txt")
    add("hazardEvents", tex_int(hz_events), "hazard_discrete.txt")

    # which gradients hold in which sample: read off the table's own
    # p-values, so that the text cannot claim more than the table shows
    samples = {"S1_universe": "the universe",
               "S2_excl_leaders": "the sample without the two announcing brands",
               "S3_white_pumps": "white pumps"}

    def p_of(sample: str, variable: str) -> float:
        return one(hz, sample=sample, variable=variable)["p"]

    def threshold(p: float) -> str:
        for level, text in ((0.001, "0.1 per cent"), (0.01, "1 per cent"), (0.05, "5 per cent")):
            if p < level:
                return text
        raise ValueError(f"p = {p:g} is not significant at 5 per cent")

    p_max = max(p_of(s, v) for s in samples for v in ("pre_gap_10c", "nn_dist_km", "cap_dist_km_d0"))
    gradients = (f"the three price and distance gradients are significant at {threshold(p_max)} or better "
                 "in every sample")
    chain = [s for s in samples if p_of(s, "chain_10") < 0.05]
    chain_where = ("in " + " and ".join(samples[s] for s in chain) + (" only" if len(chain) == 1 else "")
                   if chain else "in no sample")
    pop_min = min(p_of(s, "pop_1000") for s in samples)
    add("hazardChainWhere", chain_where, "hazard_discrete.csv")
    add("hazardSignificance", f"{gradients}; chain size {chain_where}; population "
        + ("insignificant everywhere" if pop_min >= 0.10 else "significant in at least one sample"),
        "hazard_discrete.csv")
    base = (read(TAB / "hazard_baseline.csv").filter(pl.col("sample") == "S1_universe").sort("day")
            .with_columns(rank=pl.col("hazard").rank(descending=True)))  # 1 = largest
    if base["day"][0] != 0:
        raise ValueError("the baseline hazard is not indexed from the first cap day")
    excise_day = (config.GASOLIO_TAX_BACK - cap_from).days
    if one(base, day=excise_day)["rank"] > 3:
        raise ValueError("the 6 October step is no longer among the three largest baseline hazards")
    peak = base.sort("hazard", descending=True)["day"][0]
    add("hazardPeakDate", long_date(cap_from + dt.timedelta(days=int(peak))), "hazard_baseline.csv")
    add("hazardPeakPct", fmt(100 * base["hazard"].max(), 1), "hazard_baseline.csv", "pct")
    add("hazardExciseDayPct", fmt(100 * base.filter(pl.col("day") == excise_day)["hazard"][0], 1),
        "hazard_baseline.csv", "pct")

    bnd = read(REV / "threshold_boundary_counts.csv")
    add("bunchPetrolPct", fmt(one(bnd, fuel=PET, threshold=2.000, price=1.999)["share_pct"], 1),
        "threshold_boundary_counts.csv", "pct")
    add("bunchDieselOctPct", fmt(one(bnd, fuel=DIE, threshold=2.261, price=2.259)["share_pct"], 1),
        "threshold_boundary_counts.csv", "pct")
    at_ceiling = bnd.filter(pl.col("price") == pl.col("threshold"))
    add("boundaryMaxSharePct", fmt(at_ceiling["share_pct"].max(), 2), "threshold_boundary_counts.csv", "pct")
    n_new = one(bnd, fuel=DIE, threshold=2.212, price=2.211)["n_obs"]
    add("bunchNewPointObs", "no" if n_new == 0 else tex_int(n_new), "threshold_boundary_counts.csv")
    # the most frequent exact prices before and after the cap (Table 9)
    top_petrol_pre = one(read(REV / "price_endings_pre.csv"), fuel=PET, rank=1)
    add("petrolTopPrePct", fmt(top_petrol_pre["pct_of_fuel"], 1), "price_endings_pre.csv", "pct")
    post = read(REV / "price_endings_post.csv")
    top_petrol_post = one(post, fuel=PET, rank=1)
    add("petrolTopPostPrice", fmt(top_petrol_post["prezzo"], 3), "price_endings_post.csv")
    add("petrolTopPostPct", fmt(top_petrol_post["pct_of_fuel"], 1), "price_endings_post.csv", "pct")
    add("dieselTopPostPct", fmt(one(post, fuel=DIE, rank=1)["pct_of_fuel"], 1), "price_endings_post.csv", "pct")

    disp = read(REV / "dispersion_summary.csv")
    PRE_FULL, POST = "pre_full (1-27 Sep)", "post (28 Sep-31 Oct)"
    for f, tag in ((PET, "Petrol"), (DIE, "Diesel")):
        a, b = one(disp, window=PRE_FULL, fuel=f), one(disp, window=POST, fuel=f)
        add(f"spread{tag}Pre", fmt(a["mean_p90p10"], 1), "dispersion_summary.csv", "cl")
        add(f"spread{tag}Post", fmt(b["mean_p90p10"], 1), "dispersion_summary.csv", "cl")
        add(f"adopterGap{tag}", unsigned(b["adopter_minus_non_gap"], 1), "dispersion_summary.csv", "cl")
    a, b = one(disp, window=PRE_FULL, fuel=PET), one(disp, window=POST, fuel=PET)
    add("sdPetrolPre", fmt(a["mean_within_prov_sd"], 1), "dispersion_summary.csv", "cl")
    add("sdPetrolPost", fmt(b["mean_within_prov_sd"], 1), "dispersion_summary.csv", "cl")
    rise = [100 * (one(disp, window=POST, fuel=f)["mean_p90p10"] / one(disp, window=PRE_FULL, fuel=f)["mean_p90p10"] - 1)
            for f in (PET, DIE)]
    add("dispersionRiseWord", word(10 * round_half_up(sum(rise) / len(rise) / 10)), "dispersion_summary.csv")

    cut_eve, cut_day = config.GASOLIO_TAX_CUT - dt.timedelta(days=1), config.GASOLIO_TAX_CUT
    m_eve, m_day = (one(fd, date=d, fuel=DIE)["eff_mean_gross"] for d in (cut_eve, cut_day))
    passed = 100 * (m_eve - end[DIE]["eff_mean_gross"])
    add("dieselCutEve", fmt(m_eve, 3), "fuel_daily_prices.csv")
    add("dieselCutDay", fmt(m_day, 3), "fuel_daily_prices.csv")
    add("passThroughCpl", fmt(passed, 2), "fuel_daily_prices.csv", "cl")
    add("passThroughWord", word(10 * round_half_up(100 * passed / (-100 * down) / 10)), "fuel_daily_prices.csv")

    # the leader's diesel price on the day the excise discount was withdrawn
    step = (
        pl.read_parquet(config.STATION_DAY, columns=["date", "fuel", "id_impianto", "prezzo"])
        .filter((pl.col("date") == config.GASOLIO_TAX_BACK) & (pl.col("fuel") == DIE))
        .join(pl.read_parquet(config.STATION_STATIC, columns=["id_impianto", "bandiera"]), on="id_impianto")
        .filter(pl.col("bandiera") == "Agip Eni")
    )
    step_mode = step.group_by("prezzo").len().sort("len", descending=True)
    add("eniDieselStepMode", fmt(step_mode["prezzo"][0], 3), "station_day_prices.parquet")
    add("eniDieselStepModeSharePct", str(round_half_up(100 * step_mode["len"][0] / step.height)),
        "station_day_prices.parquet", "pct")

    brand = read(REV / "brand_compliance_28oct.csv")

    def b(group: str, col: str) -> float:
        return one(brand, fuel=DIE, group=group)[col]

    add("brandEniDieselEnd", fmt(b("Eni", "p31"), 3), "brand_compliance_28oct.csv")
    # TeX macro names are letters only, hence QEight
    add("brandQEightCut", unsigned(b("Q8", "delta_cpl"), 1), "brand_compliance_28oct.csv", "cl")
    add("brandQEightSharePct", str(round_half_up(100 * b("Q8", "share_below_31"))),
        "brand_compliance_28oct.csv", "pct")
    add("brandApiIpCut", unsigned(b("Api-Ip", "delta_cpl"), 1), "brand_compliance_28oct.csv", "cl")
    add("brandApiIpSharePct", str(round_half_up(100 * b("Api-Ip", "share_below_31"))), "brand_compliance_28oct.csv", "pct")
    lo_cut = min(abs(b(g, "delta_cpl")) for g in ("Esso", "Tamoil"))
    hi_cut = max(abs(b(g, "delta_cpl")) for g in ("Esso", "Tamoil"))
    add("brandEssoTamoilCutLo", fmt(lo_cut, 1), "brand_compliance_28oct.csv", "cl")
    add("brandEssoTamoilCutHi", fmt(hi_cut, 1), "brand_compliance_28oct.csv", "cl")
    sh = [100 * b(g, "share_below_31") for g in ("Esso", "Tamoil")]
    add("brandEssoTamoilShareLo", str(math.floor(min(sh))), "brand_compliance_28oct.csv", "pct")
    add("brandEssoTamoilShareHi", str(math.ceil(max(sh))), "brand_compliance_28oct.csv", "pct")
    add("brandWhiteCut", unsigned(b("White pumps", "delta_cpl"), 1), "brand_compliance_28oct.csv", "cl")
    add("brandWhiteSharePct", str(round_half_up(100 * b("White pumps", "share_below_31"))),
        "brand_compliance_28oct.csv", "pct")

    # ------------------------------------------------------- appendix
    ecm = read(TAB / "ecm_bounds.csv")
    eb, eg = one(ecm, fuel=PET), one(ecm, fuel=DIE)
    add("boundsFPetrol", fmt(eb["F_stat"], 2), "ecm_bounds.csv")
    add("boundsFDiesel", fmt(eg["F_stat"], 2), "ecm_bounds.csv")
    add("boundsCritLo", fmt(eb["F_crit_I0"], 1), "ecm_bounds.csv")
    add("boundsTPetrol", fmt(eb["t_stat"], 2), "ecm_bounds.csv")
    add("boundsTDiesel", fmt(eg["t_stat"], 2), "ecm_bounds.csv")
    add("ectPetrol", fmt(eb["ect_coef"], 3), "ecm_bounds.csv")
    add("ectDiesel", fmt(eg["ect_coef"], 3), "ecm_bounds.csv")
    return out


# ------------------------------------------------------------------ rendering
def render(nums: dict[str, Number]) -> str:
    lines = [
        "% Auto-generated by make_numbers_tex.py from adoption/paper_numbers.py:",
        "% do not edit by hand. One \\newcommand per number quoted in the paper.",
    ]
    for n in nums.values():
        lines.append(f"% {n.source}")
        lines.append(f"\\newcommand{{\\pn{n.name[0].upper() + n.name[1:]}}}{{{n.value}}}")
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
    return re.compile(r"(?<![\d.])(?<![\d])" + re.escape(n.value) + r"(?![\d])" + UNITS[n.unit])
