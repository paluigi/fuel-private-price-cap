"""Numeric gate of the paper.

Four checks, all read-only; exit 0 when every one passes.

1. Currency. `adoption/paper_numbers.tex` must equal a fresh rendering of
   the registry (`adoption/paper_numbers.py`): every number the paper
   quotes is recomputed from the pipeline outputs.
2. Independent recomputation. A second route, with the standard-library
   csv module and formulas written here rather than in the registry,
   recomputes the headline numbers and compares them with their macros:
   the October gap and the gaps of the reference days, the inflation
   effect, the counts of stations and of units, the fall of the donors'
   net price, the fall of Brent, the exposure range, Eni's diesel price by
   day and a few identities of the model files.
3. Macro discipline. Every \\pn... macro used in the paper or in the
   generated tables is defined; every macro defined is quoted somewhere;
   no registered number survives as a typed literal (a value followed by
   its unit) in the hand-written source of the paper.
4. Structure. Every input file, figure and cross-reference label that the
   paper relies on exists.

Usage (repository root): uv run python -I revision/check_numbers.py
"""

from __future__ import annotations

import csv
import datetime as dt
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "adoption"))
import paper_numbers as pn  # noqa: E402

ADOPTION = ROOT / "adoption"
TAB = ADOPTION / "output" / "tables"
FACTS = ROOT / "revision" / "v3" / "facts"
EXTERNAL = ROOT / "data" / "external"
PAPER = ADOPTION / "paper.tex"
NUMBERS_TEX = ADOPTION / "paper_numbers.tex"
GENERATED = [
    ADOPTION / f
    for f in (
        "paper_tables_main.tex",
        "paper_tables_app_a.tex",
        "paper_tables_app_f.tex",
        "paper_tables_app_g.tex",
    )
]
CAP = dt.date(2026, 9, 28)
REFERENCE_DAYS = (dt.date(2026, 10, 1), dt.date(2026, 10, 11), dt.date(2026, 10, 21))
PRIMARY = {
    "panel": "all",
    "estimator": "E1",
    "pre": "P1",
    "dating": "A1",
    "donors": "ALL",
    "series": "all",
}
PRIMARY_VARIANT = "DiD, all countries"
ANNOUNCING = ("Eni", "Q8", "Api-Ip", "Tamoil")
ROADSIDE = "Stradale"

failures: list[str] = []


def report(ok: bool, name: str, detail: str = "") -> None:
    """Print one check; a failing check is remembered for the exit code."""
    if not ok:
        failures.append(name)
    print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail else ''}")


def normalise(tex: str) -> str:
    """Text without comment lines, whitespace collapsed: LaTeX breaks and
    wraps lines, a literal can straddle two source lines."""
    kept = [line for line in tex.split("\n") if not line.lstrip().startswith("%")]
    return re.sub(r"\s+", " ", "\n".join(kept))


def macro(key: str) -> str:
    return "\\pn" + key[0].upper() + key[1:]


def used_macros(tex: str) -> Counter:
    return Counter(m.group(0) for m in pn.MACRO.finditer(normalise(tex)))


def find_literals(
    nums: dict[str, pn.Number], texts: dict[str, str]
) -> list[tuple[str, str, str]]:
    """(file, macro, literal) for every registered value still typed in the
    texts, matched as a value followed by its unit."""
    hits = []
    for key, n in nums.items():
        pattern = pn.literal_pattern(n)
        if pattern is None:
            continue
        for name, tex in texts.items():
            for m in pattern.finditer(normalise(tex)):
                hits.append((name, macro(key), m.group(0)))
    return hits


def rows(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def run() -> int:
    # --------------------------------------------------------------- 1. currency
    nums = pn.numbers()
    fresh = pn.render(nums)
    on_disk = NUMBERS_TEX.read_text() if NUMBERS_TEX.exists() else ""
    if on_disk != fresh:
        first = next(
            (
                i
                for i, (a, b) in enumerate(
                    zip(on_disk.split("\n"), fresh.split("\n"), strict=False)
                )
                if a != b
            ),
            None,
        )
        report(
            False,
            "numbers file current",
            f"paper_numbers.tex differs from the registry (first differing line "
            f"{first}); "
            "run: cd adoption && uv run python -I make_numbers_tex.py",
        )
    else:
        report(True, "numbers file current", f"{len(nums)} numbers")

    # --------------------------------------------- 2. independent recomputation
    def same(key: str, value: float, digits: int) -> bool:
        """The macro equals the independently computed value at its precision
        (and carries its sign, when it is written as a signed number)."""
        text = nums[key].value
        if text.startswith("$-") and value >= 0 or text.startswith("$+") and value < 0:
            return False
        return text.strip("$+-").replace("{,}", "") == f"{abs(value):.{digits}f}"

    def count(key: str, value: int) -> bool:
        """The macro is the integer, grouped by three digits as the registry
        writes it."""
        return nums[key].value == pn.tex_int(value)

    # -- the counterfactual: the daily path of the primary cell
    daily = [
        r
        for r in rows(TAB / "cf_daily.csv")
        if all(r[k] == v for k, v in PRIMARY.items())
    ]
    october = {
        f: sorted(
            (
                r
                for r in daily
                if r["fuel"] == f
                and r["window"] == "headline"
                and CAP <= dt.date.fromisoformat(r["date"]) <= dt.date(2026, 10, 31)
            ),
            key=lambda r: r["date"],
        )
        for f in ("petrol", "diesel")
    }
    for fuel, tag in (("petrol", "Petrol"), ("diesel", "Diesel")):
        path = october[fuel]
        gaps = [float(r["gap"]) for r in path]
        report(
            same(f"gapMean{tag}", -sum(gaps) / len(gaps), 1),
            f"recompute gapMean{tag}",
            f"mean of {len(gaps)} daily gaps from {path[0]['date']} to "
            f"{path[-1]['date']}",
        )
        actual = sum(float(r["actual_gross"]) for r in path) / len(path)
        nocap = sum(float(r["nocap_gross"]) for r in path) / len(path)
        report(
            same(f"actPrice{tag}", actual, 3) and same(f"nocapPrice{tag}", nocap, 3),
            f"recompute the prices of October ({fuel})",
            f"{actual:.3f} against {nocap:.3f}",
        )
        for day, name in zip(REFERENCE_DAYS, ("First", "Second", "Third"), strict=True):
            r = next(r for r in path if r["date"] == day.isoformat())
            report(
                same(f"gapRef{name}{tag}", float(r["gap"]), 2),
                f"recompute gapRef{name}{tag}",
                f"gap on {r['date']}",
            )
    # the fit on the extended window: the mean over its October, over the
    # whole window and over the three reference days of November
    extended = {
        f: sorted(
            (r for r in daily if r["fuel"] == f and r["window"] == "extended"),
            key=lambda r: r["date"],
        )
        for f in ("petrol", "diesel")
    }
    november_days = ("2026-11-01", "2026-11-11", "2026-11-21")
    for fuel, tag in (("petrol", "Petrol"), ("diesel", "Diesel")):
        path = extended[fuel]
        report(
            len(path) == 64
            and path[0]["date"] == CAP.isoformat()
            and path[-1]["date"] == "2026-11-30",
            f"the extended path covers the window ({fuel})",
            f"{len(path)} days",
        )
        october_part = [float(r["gap"]) for r in path if r["date"] <= "2026-10-31"]
        report(
            same(f"gapExtendedOctober{tag}", sum(october_part) / len(october_part), 1),
            f"recompute gapExtendedOctober{tag}",
            f"mean of {len(october_part)} daily gaps to 31 October",
        )
        whole = [float(r["gap"]) for r in path]
        report(
            same(f"gapExtendedWhole{tag}", sum(whole) / len(whole), 1),
            f"recompute gapExtendedWhole{tag}",
            f"mean of {len(whole)} daily gaps, 28 September to 30 November",
        )
        reference = [
            float(next(r for r in path if r["date"] == d)["gap"]) for d in november_days
        ]
        report(
            same(f"gapNovemberReference{tag}", sum(reference) / len(reference), 1),
            f"recompute gapNovemberReference{tag}",
            "mean of the gaps of 1, 11 and 21 November",
        )

    # -- the counterfactual on the weekly file: the gap of a week is rebuilt
    #    from Italy's net price and the donors' mean, the donors' mean from
    #    the Bulletin, the four-week statistic from the weekly gaps
    donors_of = {
        r["left_out"]
        for r in rows(TAB / "cf_inference.csv")
        if r["panel"] == "all"
        and r["estimator"] == "E1"
        and r["fuel"] == "petrol"
        and r["method"] == "leave-one-out"
    }
    donors = sorted(donors_of)
    report(
        count("donors", len(donors)),
        "recompute donors",
        f"{len(donors)} countries in the leave-one-out",
    )
    bulletin = rows(TAB / "wob_weekly.csv")
    weekly = [
        r
        for r in rows(TAB / "cf_weekly.csv")
        if all(r[k] == v for k, v in PRIMARY.items()) and r["window"] == "headline"
    ]
    for fuel, column, tag in (
        ("petrol", "price_wo_tax_euro95", "Petrol"),
        ("diesel", "price_wo_tax_diesel", "Diesel"),
    ):
        cell = sorted((r for r in weekly if r["fuel"] == fuel), key=lambda r: r["week"])
        pre = [float(r["gap_net"]) for r in cell if r["post"] == "FALSE"]
        gap0 = sum(pre) / len(pre)
        gross = [
            122 * (float(r["gap_net"]) - gap0) for r in cell
        ]  # net euro per litre to gross cents
        rebuilt = all(
            abs(a - float(r["gross_gap"])) < 1e-9
            for a, r in zip(gross, cell, strict=True)
        )
        largest = max(
            abs(a - float(r["gross_gap"])) for a, r in zip(gross, cell, strict=True)
        )
        report(
            rebuilt and len(pre) == 8,
            f"rebuild the weekly gaps ({fuel})",
            f"{len(pre)} weeks before the cap, {len(cell) - len(pre)} after; "
            f"largest difference {largest:.2e}",
        )
        from_bulletin = []
        for r in cell:
            prices = [
                float(b[column])
                for b in bulletin
                if b["date"][:10] == r["week"] and b["country"] in donors_of
            ]
            from_bulletin.append(abs(sum(prices) / len(prices) - float(r["donor_net"])))
        report(
            len(from_bulletin) == len(cell) and max(from_bulletin) < 1e-9,
            f"the donors' mean is the Bulletin's ({fuel})",
            f"mean of {len(donors)} countries; largest difference "
            f"{max(from_bulletin):.2e}",
        )
        four = [float(r["gross_gap"]) for r in cell if r["post"] == "TRUE"][:4]
        report(
            same(f"gapFourWeek{tag}", -sum(four) / len(four), 1),
            f"recompute gapFourWeek{tag}",
            f"mean of the weekly gaps of the first {len(four)} weeks",
        )
    placebos = {
        r["placebo_date"]
        for r in rows(TAB / "cf_inference.csv")
        if r["panel"] == "all"
        and r["estimator"] == "E1"
        and r["method"] == "placebo dates"
    }
    report(
        count("placeboDates", len(placebos)),
        "recompute placeboDates",
        f"{len(placebos)} Mondays",
    )

    # -- inflation: the rates from the prices of the reference days, the
    #    effect from the rates and the weights
    infl = {
        r["fuel"]: r
        for r in rows(TAB / "inflation_summary.csv")
        if r["variant"] == PRIMARY_VARIANT
    }
    effect = 0.0
    for fuel, tag in (("petrol", "Petrol"), ("diesel", "Diesel")):
        r = infl[fuel]
        actual = 100 * (float(r["oct_price"]) / float(r["sep_price"]) - 1)
        report(
            same(f"rateActual{tag}", actual, 2),
            f"recompute rateActual{tag}",
            f"{actual:+.4f} per cent",
        )
        report(
            same(f"weight{tag}Pct", 100 * float(r["weight_oct"]), 2),
            f"recompute weight{tag}Pct",
            f"{float(r['weight_oct']):.6f} of the basket",
        )
        report(
            same(
                f"reduction{tag}October",
                -float(r["weight_oct"])
                * (float(r["mom_actual"]) - float(r["mom_nocap"])),
                3,
            ),
            f"recompute reduction{tag}October",
            "weight times (actual - no-cap)",
        )
        effect += float(r["weight_oct"]) * (
            float(r["mom_actual"]) - float(r["mom_nocap"])
        )
    report(
        same("reductionOctober", -effect, 3),
        "recompute reductionOctober",
        f"{effect:+.5f} points",
    )
    items = {
        r["rate"]: r
        for r in rows(TAB / "inflation_all_items.csv")
        if r["variant"] == PRIMARY_VARIANT
    }
    gap_official = float(items["month on month"]["nocap"]) - float(
        items["month on month"]["official"]
    )
    report(
        abs(gap_official + float(infl["petrol and diesel"]["effect"])) < 5.1e-3,
        "all-items rate without the cap consistent",
        f"no-cap minus official = {gap_official:+.4f}; the effect of the fuels "
        f"{float(infl['petrol and diesel']['effect']):+.4f}",
    )
    ranges = [
        r
        for r in rows(TAB / "inflation_range.csv")
        if r["panel"] == "all" and r["in_panel"] == "TRUE" and r["fuel"] == "petrol"
    ]
    diesel = {
        (r["estimator"], r["pre"], r["dating"], r["donors"]): float(r["effect"])
        for r in rows(TAB / "inflation_range.csv")
        if r["panel"] == "all" and r["in_panel"] == "TRUE" and r["fuel"] == "diesel"
    }
    sums = [
        float(r["effect"])
        + diesel[(r["estimator"], r["pre"], r["dating"], r["donors"])]
        for r in ranges
    ]
    report(
        same("effectRangeLow", -max(sums), 2)
        and same("effectRangeHigh", -min(sums), 2),
        "recompute the range of the October effect",
        f"{-max(sums):.4f} to {-min(sums):.4f} over {len(sums)} cells",
    )

    # -- stations and units
    groups = rows(TAB / "station_groups.csv")
    roadside = [r for r in groups if r["tipo_impianto"] == ROADSIDE]
    report(
        count("stationsRoadside", len(roadside))
        and count("stationsMotorway", len(groups) - len(roadside)),
        "recompute the stations",
        f"{len(roadside):,} roadside, {len(groups) - len(roadside):,} motorway",
    )
    announcing = sum(r["brand"] in ANNOUNCING for r in roadside)
    report(
        count("stationsAnnouncing", announcing)
        and same("shareAnnouncing", 100 * announcing / len(roadside), 0),
        "recompute stationsAnnouncing",
        f"{announcing:,} of {len(roadside):,}",
    )
    units = {(r["window"], r["reason"]): r for r in rows(FACTS / "w6_units.csv")}
    file_rows = len(rows(TAB / "survival_input.csv"))
    report(
        count("unitsFile", file_rows)
        and count("unitsFile", int(units[("headline", "file")]["units"])),
        "recompute unitsFile",
        f"{file_rows:,} rows of the input file",
    )
    used = int(units[("extended", "file")]["units"]) - sum(
        int(units[("extended", reason)]["units"])
        for reason in ("motorway", "region", "covariate")
    )
    report(
        count("unitsModels", used),
        "recompute unitsModels",
        f"{used:,} units after the three exclusions",
    )
    report(
        count("adoptedByOctober", int(units[("headline", "used")]["adopted"]))
        and same(
            "adoptedShareOctober",
            100
            * int(units[("headline", "used")]["adopted"])
            / int(units[("headline", "used")]["units"]),
            0,
        ),
        "recompute adoptedByOctober",
        f"{int(units[('headline', 'used')]['adopted']):,} units",
    )

    # -- the fall: the donors' net price over the five weeks to 30 November
    for column, tag in (
        ("price_wo_tax_euro95", "Petrol"),
        ("price_wo_tax_diesel", "Diesel"),
    ):
        monday = {
            (r["country"], r["date"][:10]): float(r[column])
            for r in bulletin
            if r[column]
        }
        falls = [
            100 * (monday[(c, "2026-10-26")] - monday[(c, "2026-11-30")])
            for c in donors
        ]
        report(
            same(f"fallDonors{tag}", sum(falls) / len(falls), 1),
            f"recompute fallDonors{tag}",
            f"mean over {len(falls)} donors from 26 October to 30 November",
        )
    under_cap = {
        r["fuel"]: r
        for r in rows(FACTS / "w2_crash_lag_under_cap.csv")
        if r["week"] == "2026-11-30"
    }
    for fuel, tag in (("petrol", "Petrol"), ("diesel", "Diesel")):
        r = under_cap[fuel]
        diff = float(r["Italy_5"]) - float(r["donors_5"])
        report(
            abs(diff - float(r["diff_5"])) < 1e-6
            and same(f"fallLag{tag}", diff, 1)
            and same(f"fallItaly{tag}", -float(r["Italy_5"]), 1),
            f"recompute the lag of {fuel}",
            f"Italy {float(r['Italy_5']):+.4f}, donors {float(r['donors_5']):+.4f}",
        )

    # -- Brent, from the two raw files of the FRED database
    brent = {
        r["observation_date"]: float(r["DCOILBRENTEU"])
        for r in rows(EXTERNAL / "brent_usd_daily.csv")
        if r["DCOILBRENTEU"]
    }
    rate = {
        r["observation_date"]: float(r["DEXUSEU"])
        for r in rows(EXTERNAL / "usd_per_eur_daily.csv")
        if r["DEXUSEU"]
    }

    def last(series: dict, day: dt.date) -> float:
        return series[max(d for d in series if dt.date.fromisoformat(d) <= day)]

    fall = 100 * (
        last(brent, dt.date(2026, 11, 9)) / last(brent, dt.date(2026, 10, 26)) - 1
    )
    report(
        same("brentFall", fall, 0),
        "recompute brentFall",
        f"{fall:+.2f} per cent, in dollars",
    )
    eve = CAP - dt.timedelta(days=1)
    quote = last(brent, eve) / last(
        rate, eve
    )  # dollars per barrel over dollars per euro
    report(
        nums["brentEve"].value == f"{quote:.0f}",
        "recompute brentEve",
        f"{quote:.2f} euro per barrel on the eve",
    )

    # -- the exposure range: the baseline by day, from the first Monday of
    #    October to the first Monday of November
    exposure = [
        r
        for r in rows(TAB / "exposure_results.csv")
        if (
            r["window"],
            r["stations"],
            r["sample"],
            r["model"],
            r["radius"],
            r["cluster"],
            r["brand"],
            r["outcome"],
        )
        == (
            "extended",
            "roadside",
            "non_announcing",
            "base",
            "3",
            "operator",
            "all",
            "change",
        )
        and "2026-10-05" <= r["date"][:10] <= "2026-11-02"
    ]
    sizes = sorted(abs(float(r["estimate"])) for r in exposure)
    report(
        same("exposureLow", sizes[0], 1) and same("exposureHigh", sizes[-1], 1),
        "recompute the exposure range",
        f"{sizes[0]:.4f} to {sizes[-1]:.4f} over {len(sizes)} coefficients",
    )

    # -- identities of the model files
    hazard = [
        r
        for r in rows(TAB / "hazard_periods.csv")
        if r["window"] == "extended" and r["sample"] == "all"
    ]
    odds = math.exp(
        float(
            next(
                r
                for r in hazard
                if (r["spec"], r["covariate"], r["period"])
                == ("oct_nov", "pre_gap_10c", "oct")
            )["estimate"]
        )
    )
    report(
        same("hzGapOddsOctober", odds, 2),
        "recompute hzGapOddsOctober",
        f"exp(-0.744967) = {odds:.4f}",
    )
    models = rows(TAB / "station_models.csv")
    cox = next(
        r
        for r in models
        if (r["window"], r["set"], r["model"], r["sample"], r["term"])
        == ("headline", "duration_cox", "base", "all", "pre_gap_10c")
    )
    report(
        same("coxGapHr", math.exp(float(cox["estimate"])), 2),
        "recompute coxGapHr",
        f"exp({float(cox['estimate']):.4f})",
    )
    lpm = next(
        r
        for r in models
        if (r["window"], r["set"], r["model"], r["sample"], r["term"])
        == ("headline", "price_lpm", "base", "all", "pre_gap_10c")
    )
    report(
        same("lpmGap", -100 * float(lpm["estimate"]), 1),
        "recompute lpmGap",
        f"{-100 * float(lpm['estimate']):.3f} points",
    )
    served = rows(FACTS / "w5_served_margin.csv")
    for fuel, tag in (("petrol", "Petrol"), ("diesel", "Diesel")):
        values = [
            float(r["margin_cl"])
            for r in served
            if r["type"] == "road" and r["fuel"] == fuel
        ]
        report(
            same(f"margin{tag}", sum(values) / len(values), 1),
            f"recompute margin{tag}",
            f"mean of {len(values)} weeks",
        )

    # -- Eni's diesel price around the step of 6 October: the most frequent
    # price of its stations by day, and the day it returned to the price of
    # the end of October
    eni = {
        dt.date.fromisoformat(r["date"]): r
        for r in rows(TAB / "diesel_mode_by_brand.csv")
        if r["brand"] == "Eni"
    }
    step = dt.date(2026, 10, 6)
    last = max(eni)
    end_mode = eni[last]["mode"]
    back = max(day for day, r in eni.items() if r["mode"] != end_mode) + dt.timedelta(
        days=1
    )
    after = [eni[day] for day in sorted(eni) if step < day < back]
    for key, value, digits in (
        ("eniDieselModeStep", float(eni[step]["mode"]), 3),
        ("eniDieselShareStep", 100 * float(eni[step]["share_at_mode"]), 0),
        ("eniDieselModeAfter", float(after[0]["mode"]), 3),
        ("eniDieselModeEnd", float(end_mode), 3),
        ("eniDieselShareEnd", 100 * float(eni[last]["share_at_mode"]), 0),
    ):
        report(same(key, value, digits), f"recompute {key}", f"{value:.{digits}f}")
    report(
        nums["eniDieselBackDay"].value == str(back.day)
        and nums["eniDieselDaysAfter"].value == pn.word(len(after))
        and len({r["mode"] for r in after}) == 1
        and eni[step - dt.timedelta(days=1)]["mode"] == end_mode,
        "recompute eniDieselBackDay, eniDieselDaysAfter",
        f"back on {back}; {len(after)} days after the step at one price",
    )

    # --------------------------------------------------- 3. macro discipline
    texts = {"paper.tex": PAPER.read_text()}
    for path in GENERATED:
        texts[path.name] = path.read_text() if path.exists() else ""
    defined = {macro(k) for k in nums}
    used: Counter = Counter()
    for name, tex in texts.items():
        used_in = used_macros(tex)
        used.update(used_in)
        undefined = sorted(set(used_in) - defined)
        report(
            not undefined,
            f"macros defined ({name})",
            ", ".join(undefined) if undefined else f"{len(used_in)} used",
        )
    unquoted = sorted(defined - set(used))
    report(
        not unquoted,
        "every macro is quoted",
        ", ".join(unquoted) if unquoted else f"{len(defined)} macros",
    )
    # generated tables print values read from the outputs, so only the
    # hand-written source is scanned for typed numbers
    literals = find_literals(nums, {"paper.tex": texts["paper.tex"]})
    for name, m, lit in literals:
        report(False, f"literal left in {name}", f"{lit!r} is typed; use {m}")
    report(True, "no registered number typed as a literal") if not literals else None

    # ------------------------------------------------------------ 4. structure
    tex_all = normalise(PAPER.read_text())
    for name in re.findall(r"\\input\{([^}]+)\}", tex_all):
        report((ADOPTION / f"{name}.tex").exists(), f"input file {name}")
    for name in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex_all):
        report((ADOPTION / name).exists(), f"figure {name}")
    all_tex = normalise(" ".join(t for t in texts.values()))
    labels = set(re.findall(r"\\label\{([^}]+)\}", all_tex))
    # cleveref lists several labels in one reference: \cref{a,b}
    refs = {
        label.strip()
        for group in re.findall(r"\\(?:c|C)?ref\{([^}]+)\}", all_tex)
        for label in group.split(",")
    }
    missing = sorted(refs - labels)
    report(
        not missing,
        "cross-references resolve",
        ", ".join(missing) if missing else f"{len(refs)} references",
    )

    print()
    if failures:
        print(f"{len(failures)} FAILURES: {failures}")
        return 1
    print("numeric gate passed")
    return 0


if __name__ == "__main__":
    sys.exit(run())
