"""Unit tests for the price/tax/threshold arithmetic (Step 04), the dataset
rebuild (service type, station type, effective prices, daily series, band
variant) and the number plumbing of the paper: the registry
(paper_numbers.py), the helpers of the numeric gate
(revision/check_numbers.py) and the boundary table.

Run: cd adoption && uv run python -I tests/test_price_arithmetic.py
Exit code 0 = all assertions pass.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402

VAT = 1.22


def test_threshold_steps() -> None:
    assert config.cap_threshold("Benzina", dt.date(2026, 9, 27)) == 2.000
    assert config.cap_threshold("Benzina", dt.date(2026, 9, 28)) == 2.000
    assert config.cap_threshold("Benzina", dt.date(2026, 10, 31)) == 2.000
    assert config.cap_threshold("Gasolio", dt.date(2026, 9, 27)) == 2.200
    assert config.cap_threshold("Gasolio", dt.date(2026, 9, 28)) == 2.200
    assert config.cap_threshold("Gasolio", dt.date(2026, 10, 5)) == 2.200
    assert config.cap_threshold("Gasolio", dt.date(2026, 10, 6)) == 2.261
    assert config.cap_threshold("Gasolio", dt.date(2026, 10, 27)) == 2.261
    assert config.cap_threshold("Gasolio", dt.date(2026, 10, 28)) == 2.212
    assert config.cap_threshold("Gasolio", dt.date(2026, 10, 31)) == 2.212
    # mechanical translation identities
    assert abs(2.200 + 0.05 * VAT - 2.261) < 1e-12
    assert abs((2.261 - 0.04 * VAT) - 2.2122) < 1e-12  # -> 2.212 on 3-dp grid


def test_strict_rule_boundaries() -> None:
    for thr in (2.000, 2.200, 2.261, 2.212):
        assert round(thr - 0.001, 3) < thr  # highest compliant price
        assert not (thr < thr)  # exact ceiling NOT compliant
    assert 1.999 < 2.000 and not (2.000 < 2.000)
    assert 2.199 < 2.200 and not (2.200 < 2.200)
    assert 2.260 < 2.261 and not (2.261 < 2.261)
    assert 2.211 < 2.212 and not (2.212 < 2.212)


def test_tax_calendar() -> None:
    import polars as pl

    tax = pl.read_parquet(config.TAX_PARQUET).sort("application_date")
    cal = (
        pl.date_range(dt.date(2026, 1, 1), dt.date(2026, 11, 5), "1d", eager=True)
        .alias("date")
        .to_frame()
        .join_asof(
            tax, left_on="date", right_on="application_date", strategy="backward"
        )
    )

    def at(month_day: tuple[int, int], column: str) -> float:
        """The calendar's value of a date of 2026, in euro per litre."""
        return (
            cal.filter(pl.col("date") == dt.date(2026, *month_day))[column][0] / 1000.0
        )

    assert abs(at((1, 1), "gasolio_tax") - 0.6729) < 1e-9
    assert abs(at((3, 18), "gasolio_tax") - 0.6729) < 1e-9  # day before spring cut
    assert abs(at((3, 19), "gasolio_tax") - 0.4729) < 1e-9  # -20 c/l spring cut
    assert abs(at((7, 3), "benzina_tax") - 0.6229) < 1e-9
    assert abs(at((7, 4), "benzina_tax") - 0.6729) < 1e-9  # +5 both fuels
    assert abs(at((7, 28), "gasolio_tax") - 0.5329) < 1e-9  # diesel discount
    assert abs(at((10, 5), "gasolio_tax") - 0.6229) < 1e-9
    assert abs(at((10, 6), "gasolio_tax") - 0.6729) < 1e-9  # post-event step 1
    assert abs(at((10, 27), "benzina_tax") - 0.6729) < 1e-9
    assert abs(at((10, 28), "gasolio_tax") - 0.6329) < 1e-9  # post-event step 2
    # NO petrol change in the outcome period
    petrol = cal.filter(pl.col("date") >= dt.date(2026, 9, 28))["benzina_tax"]
    assert petrol.n_unique() == 1 and abs(petrol[0] / 1000.0 - 0.6729) < 1e-9


def test_net_price_roundtrip() -> None:
    # net = gross/1.22 - excise  =>  gross = (net + excise) * 1.22
    for gross, excise in ((2.000, 0.6729), (2.199, 0.6729), (1.999, 0.6729)):
        net = gross / VAT - excise
        assert abs((net + excise) * VAT - gross) < 1e-12
    # the 6 Oct ceiling translation: +5 c/l excise -> +6.1 c/l gross
    assert abs(0.05 * VAT - 0.061) < 1e-12


# ------------------------------------------------------ number plumbing
def test_number_formatting() -> None:
    import paper_numbers as pn

    assert pn.fmt(2.675, 2) == "2.68"  # half-up on the shortest repr,
    assert pn.fmt(0.125, 2) == "0.13"  # not the banker's rounding of floats
    assert pn.fmt(21.509, 1) == "21.5"
    assert pn.signed(-0.369, 2) == "$-0.37$"
    assert pn.signed(5.28, 1) == "$+5.3$"
    assert pn.unsigned(-22.4167, 1) == "22.4"
    assert pn.tex_int(39425) == "39{,}425"
    assert pn.tex_int(7) == "7"
    assert (pn.word(5), pn.word(70), pn.word(21), pn.word(0)) == (
        "five",
        "seventy",
        "twenty-one",
        "zero",
    )


def test_row_lookup() -> None:
    import paper_numbers as pn
    import polars as pl

    df = pl.DataFrame(
        {"fuel": ["Benzina", "Benzina", "Gasolio"], "gap": [-1.0, -2.0, -3.0]}
    )
    assert pn.one(df, fuel="Gasolio")["gap"] == -3.0
    for missing in ({"fuel": "Diesel"}, {"fuel": "Benzina"}):
        try:
            pn.one(df, **missing)
        except ValueError as err:
            assert "found" in str(err)
        else:
            raise AssertionError("a lookup must return exactly one row")


def test_literal_scan() -> None:
    import paper_numbers as pn

    pattern = pn.literal_pattern(pn.Number("gapMeanPetrol", "17.4", "x", "cl"))
    assert pattern.search("lies 17.4~\\cl{} (petrol)")
    assert pattern.search("a gap of $-17.4$~\\cl.")
    assert pattern.search("lies 17.4\n\\cl{} across a line break".replace("\n", " "))
    assert not pattern.search("117.4~\\cl")
    assert not pattern.search("17.45~\\cl")
    # a whole number of one or two characters is also a typed constant elsewhere
    assert pn.literal_pattern(pn.Number("vat", "22", "x", "pct")) is None
    # three characters are searched for, with their unit
    assert pn.literal_pattern(pn.Number("share", "2.0", "x", "pct")) is not None
    # no unit (a count, a date), no scan
    assert pn.literal_pattern(pn.Number("nFit", "261", "x")) is None
    assert (
        pn.literal_pattern(pn.Number("gapMeanPetrol", "17.4", "x", "cl", scan=False))
        is None
    )


def test_registry_renders_as_valid_macros() -> None:
    import re

    import paper_numbers as pn

    nums = pn.numbers()
    rendered = pn.render(nums)
    definitions = re.findall(
        r"^\\newcommand\{\\pn([A-Za-z]+)\}\{(.*)\}$", rendered, re.M
    )
    # a TeX control word is letters only: a digit would cut the macro name
    assert len(definitions) == len(nums)
    assert len({name for name, _ in definitions}) == len(nums)
    assert {name.lower() for name, _ in definitions} == {key.lower() for key in nums}
    for name, value in definitions:
        assert value == nums[name[0].lower() + name[1:]].value
        assert not re.search(r"[\d]", name)

    def number(key: str) -> float:
        """A macro as a number: the delimiters of math mode and the groups of
        the thousands go, a leading sign stays."""
        return float(nums[key].value.strip("$").replace("{,}", ""))

    # the reductions of the two fuels add up to the one of the two together
    assert (
        abs(
            number("reductionPetrolOctober")
            + number("reductionDieselOctober")
            - number("reductionOctober")
        )
        < 0.0011
    )
    # the point estimates lie inside the ranges quoted beside them
    for tag in ("Petrol", "Diesel"):
        assert (
            number(f"gapRange{tag}Low")
            <= number(f"gapMean{tag}")
            <= number(f"gapRange{tag}High")
        )
    assert (
        number("effectRangeLow")
        <= number("reductionOctober")
        <= number("effectRangeHigh")
    )
    # the no-cap price is above the actual one by the mean gap
    assert (
        abs(
            number("nocapPricePetrol")
            - number("actPricePetrol")
            - number("gapMeanPetrol") / 100
        )
        < 0.06
    )
    # the fit on the extended window barely moves the October gap; the
    # whole window, which adds a month without a binding ceiling, is closer
    # to zero than the October of the same fit
    for tag in ("Petrol", "Diesel"):
        # the headline gap is quoted as a size, the extended one with its sign
        assert (
            abs(abs(number(f"gapExtendedOctober{tag}")) - number(f"gapMean{tag}")) < 0.2
        )
        assert abs(number(f"gapExtendedWhole{tag}")) < abs(
            number(f"gapExtendedOctober{tag}")
        )
    # the gap of the reference days is the mean of the three days
    days = ("First", "Second", "Third")
    for tag, prefix, mean in (
        ("Petrol", "gapRef", "gapReferencePetrol"),
        ("Diesel", "gapRef", "gapReferenceDiesel"),
        ("Petrol", "gapNovRef", "gapNovemberReferencePetrol"),
        ("Diesel", "gapNovRef", "gapNovemberReferenceDiesel"),
    ):
        average = sum(number(f"{prefix}{day}{tag}") for day in days) / len(days)
        # the gap of October is quoted as a size, the one of November with its sign
        assert abs(abs(average) - abs(number(mean))) < 0.12
        if prefix == "gapNovRef":
            assert average * number(mean) > 0
    # Italy's lag is the donors' fall minus Italy's
    for tag in ("Petrol", "Diesel"):
        assert (
            abs(
                number(f"fallDonors{tag}")
                - number(f"fallItaly{tag}")
                - number(f"fallLag{tag}")
            )
            < 0.11
        )
    # the counts of the station-level models
    assert (
        number("adoptedByOctober")
        <= number("adoptedByNovember")
        < number("unitsModels")
    )
    assert number("unitsModels") + number("unitsMotorway") < number("unitsFile")
    # the share of the end of October lies between those of the two fuels
    petrol, diesel = number("shareBelowEndOctoberPetrol"), number(
        "shareBelowEndOctoberDiesel"
    )
    assert min(petrol, diesel) <= number("shareBelowEndOctober") <= max(petrol, diesel)
    assert nums["placeboDates"].value == "22"
    assert nums["donors"].value == "19"


def test_gate_helpers() -> None:
    import importlib.util

    import paper_numbers as pn

    spec = importlib.util.spec_from_file_location(
        "check_numbers", config._REPO_ROOT / "revision" / "check_numbers.py"
    )
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    assert gate.normalise("a\n% a comment line\nb   c\nd") == "a b c d"
    assert gate.macro("gapMeanPetrol") == "\\pnGapMeanPetrol"
    used = gate.used_macros(
        "\\pnGapMeanPetrol~\\cl{} and \\pnGapMeanPetrol{} again, \\pnNFit"
    )
    assert used["\\pnGapMeanPetrol"] == 2 and used["\\pnNFit"] == 1
    # a longer name is another macro: it is not counted as a use of the shorter one
    assert "\\pnGapMeanPetrol" not in gate.used_macros("\\pnGapMeanPetrolX")
    numbers = {
        "gapMeanPetrol": pn.Number("gapMeanPetrol", "17.4", "x", "cl"),
        "vat": pn.Number("vat", "22", "x", "pct"),
    }
    text = "lies 17.4~\n\\cl{} and VAT is 22\\%"
    hits = gate.find_literals(numbers, {"paper.tex": text})
    assert hits == [
        ("paper.tex", "\\pnGapMeanPetrol", "17.4~ \\cl")
    ]  # the break became a space


def test_boundary_table() -> None:
    import analysis_decomposition as ad
    import polars as pl

    cap = config.CAP_DATE
    day = lambda k: cap + dt.timedelta(days=k)  # noqa: E731
    # day 0: two at 1.999, one at 2.000, one at 1.998, one at 2.001 (petrol)
    #        one at 2.199 (diesel, ceiling 2.200)
    # day 8 (6 Oct): one diesel at 2.260, i.e. 2.26 as the float 2.26
    # day 30 (28 Oct): one diesel at 2.211
    panel = pl.DataFrame(
        {
            "date": [day(0)] * 6 + [day(8), day(30)],
            "fuel": ["Benzina"] * 5 + ["Gasolio"] * 3,
            "prezzo": [1.999, 1.999, 2.000, 1.998, 2.001, 2.199, 2.26, 2.211],
        }
    )
    table = ad.boundary_table(panel)

    def row(fuel, price):
        return table.filter((pl.col("fuel") == fuel) & (pl.col("price") == price)).row(
            0, named=True
        )

    assert row("Benzina", "1.999")["n_obs"] == 2
    assert row("Benzina", "1.999")["share_pct"] == 40.0
    assert row("Benzina", "2.000")["n_obs"] == 1
    assert row("Benzina", "2.001")["n_obs"] == 1
    # four rows per segment: two tenths below, one tenth below, at, one tenth above
    assert sorted(table.filter(pl.col("fuel") == "Benzina")["price"].to_list()) == [
        "1.998",
        "1.999",
        "2.000",
        "2.001",
    ]
    assert row("Gasolio", "2.199")["n_obs"] == 1
    assert row("Gasolio", "2.260")["n_obs"] == 1  # integer thousandths: no float noise
    assert row("Gasolio", "2.211")["n_obs"] == 1
    # the diesel segments follow the excise calendar, the petrol one does not step
    segments = {
        r["threshold"]: (r["date_from"], r["date_to"])
        for r in table.filter(pl.col("fuel") == "Gasolio")
        .unique(["threshold", "date_from", "date_to"])
        .iter_rows(named=True)
    }
    assert segments == {
        "2.200": ("2026-09-28", "2026-10-05"),
        "2.261": ("2026-10-06", "2026-10-27"),
        "2.212": ("2026-10-28", "2026-10-31"),
    }
    petrol = (
        table.filter(pl.col("fuel") == "Benzina")
        .select("date_from", "date_to")
        .unique()
        .to_dicts()
    )
    assert petrol == [{"date_from": "2026-09-28", "date_to": "2026-10-31"}]
    # four rows per segment (two below, at, one above), shares within the segment
    assert table.height == 16
    assert (
        table.group_by("fuel", "threshold")
        .agg(pl.col("segment_obs").n_unique().alias("n"))["n"]
        .max()
        == 1
    )


# ------------------------------------------------------ dataset rebuild
def test_diesel_ceiling_follows_the_excise() -> None:
    import polars as pl

    cap = dt.date(2026, 9, 28)
    assert config.diesel_threshold(622.9) == 2.2
    assert config.diesel_threshold(672.9) == 2.261
    assert config.diesel_threshold(632.9) == 2.212
    tax = pl.DataFrame(
        {
            "application_date": [
                dt.date(2026, 10, 6),
                dt.date(2026, 10, 28),
                dt.date(2026, 11, 8),
                dt.date(2026, 11, 10),
                dt.date(2026, 11, 24),
            ],
            "gasolio_tax": [672.9, 632.9, 672.9, 632.9, 672.9],
        }
    )
    steps = [
        (cap, 2.2),
        (dt.date(2026, 10, 6), 2.261),
        (dt.date(2026, 10, 28), 2.212),
        (dt.date(2026, 11, 8), 2.261),
        (dt.date(2026, 11, 10), 2.212),
        (dt.date(2026, 11, 24), 2.261),
    ]
    assert config.threshold_steps(tax) == steps
    calendar = config.diesel_calendar(tax)
    november = (
        dt.date(2026, 11, 7),
        dt.date(2026, 11, 8),
        dt.date(2026, 11, 10),
        dt.date(2026, 11, 23),
        dt.date(2026, 11, 24),
        dt.date(2026, 11, 30),
    )
    assert [calendar(d) for d in november] == [2.212, 2.261, 2.212, 2.212, 2.261, 2.261]
    # an excise change before the cap, or a row repeating the level in force, is no step
    earlier = pl.DataFrame(
        {"application_date": [dt.date(2026, 9, 18)], "gasolio_tax": [572.9]}
    )
    assert config.threshold_steps(tax.vstack(earlier)) == steps
    assert config.threshold_steps(tax.vstack(tax.tail(1))) == steps
    # the cached calendar gives the same steps; the window of the table can be cut
    by_date = config.threshold_by_date(config.OCTOBER_TO)["Gasolio"]
    assert by_date == steps[:3]
    assert config.threshold_by_date(config.MACRO_TO)["Gasolio"] == steps
    assert config.threshold_by_date(config.MACRO_TO)["Benzina"] == [(cap, 2.0)]


def test_alternative_diesel_ceiling() -> None:
    """D15, point 6: 2.250 from 23 October on every day the rule gives 2.261."""
    rule = {
        dt.date(2026, 10, 5): 2.2,
        dt.date(2026, 10, 22): 2.261,
        dt.date(2026, 10, 23): 2.261,
        dt.date(2026, 10, 27): 2.261,
        dt.date(2026, 10, 28): 2.212,
        dt.date(2026, 11, 8): 2.261,
        dt.date(2026, 11, 10): 2.212,
        dt.date(2026, 11, 24): 2.261,
        dt.date(2026, 11, 30): 2.261,
    }
    expected = {
        dt.date(2026, 10, 5): 2.2,
        dt.date(2026, 10, 22): 2.261,
        dt.date(2026, 10, 23): 2.25,
        dt.date(2026, 10, 27): 2.25,
        dt.date(2026, 10, 28): 2.212,
        dt.date(2026, 11, 8): 2.25,
        dt.date(2026, 11, 10): 2.212,
        dt.date(2026, 11, 24): 2.25,
        dt.date(2026, 11, 30): 2.25,
    }
    assert {
        day: config.alt_diesel_threshold(day, level) for day, level in rule.items()
    } == expected
    # a level other than 2.261 stays, on either side of the date
    assert config.alt_diesel_threshold(dt.date(2026, 10, 23), 2.212) == 2.212
    assert config.alt_diesel_threshold(dt.date(2026, 10, 30), 2.212) == 2.212
    # without the switch the ceiling of the config is the rule
    assert not config.DIESEL_ALT
    assert config.cap_threshold("Gasolio", dt.date(2026, 11, 24)) == 2.261


def test_ceiling_rule_mirrored_in_src() -> None:
    import polars as pl

    sys.path.insert(0, str(config._REPO_ROOT / "src"))
    from fuel_price_cap import config as src

    first, last = dt.date(2026, 9, 28), dt.date(2026, 11, 30)
    for i in range((last - first).days + 1):
        day = first + dt.timedelta(days=i)
        assert src.cap_threshold("Gasolio", day) == config.cap_threshold(
            "Gasolio", day
        ), day
        assert src.cap_threshold("Benzina", day) == config.cap_threshold(
            "Benzina", day
        ), day
    frame = pl.DataFrame(
        {
            "fuel": ["Gasolio"] * 4,
            "date": [
                dt.date(2026, 10, 5),
                dt.date(2026, 10, 6),
                dt.date(2026, 10, 28),
                dt.date(2026, 11, 24),
            ],
        }
    )
    assert frame.select(src.threshold_expr().alias("threshold"))[
        "threshold"
    ].to_list() == [2.2, 2.261, 2.212, 2.261]


def test_window_ends() -> None:
    # the station-level layer has two windows, kept apart: their files differ
    # by the suffix
    assert config.MICRO_WINDOWS[0] == (config.OCTOBER_TO, "")
    if not config.COMPAT:
        assert config.MICRO_WINDOWS[1] == (config.MACRO_TO, "_extended")
    assert dt.date(2026, 10, 31) == config.OCTOBER_TO
    assert dt.date(2026, 11, 30) == config.MACRO_TO
    # day 0 is the cap date and day 33 is 31 October: 34 days in the grid
    assert (config.MICRO_TO - config.CAP_DATE).days == 33
    assert (config.OCTOBER_TO if config.COMPAT else config.MACRO_TO) == config.DATA_TO


def test_flags_survive_joins() -> None:
    import polars as pl

    days = [
        dt.date(2026, 9, 27),
        dt.date(2026, 10, 5),
        dt.date(2026, 10, 6),
        dt.date(2026, 10, 27),
        dt.date(2026, 10, 28),
        dt.date(2026, 11, 7),
        dt.date(2026, 11, 8),
        dt.date(2026, 11, 10),
        dt.date(2026, 11, 23),
        dt.date(2026, 11, 24),
        dt.date(2026, 11, 30),
    ]
    frame = pl.DataFrame(
        {
            "date": days + days,
            "fuel": ["Gasolio"] * len(days) + ["Benzina"] * len(days),
            "id_impianto": list(range(len(days))) * 2,
            "is_self": [i % 2 == 0 for i in range(len(days))] * 2,
            "prezzo": [2.199] * (2 * len(days)),
        }
    )
    out = config.with_cap_threshold(frame)
    diesel = [2.2, 2.2, 2.261, 2.261, 2.212, 2.212, 2.261, 2.212, 2.212, 2.261, 2.261]
    assert out.height == frame.height
    assert (
        out.filter(pl.col("fuel") == "Gasolio").sort("date")["cap_threshold"].to_list()
        == diesel
    )
    assert out.filter(pl.col("fuel") == "Benzina")["cap_threshold"].to_list() == [
        2.0
    ] * len(days)
    # the service type and the row order survive the join
    assert out["is_self"].to_list() == frame["is_self"].to_list()
    # a price one tenth below a cutoff complies there, the cutoff itself does not
    diesel_days = out.filter(pl.col("fuel") == "Gasolio").sort("date")
    at_212 = [False, False, True, True, False, False, True, False, False, True, True]
    at_211 = [x > 2.211 for x in diesel]  # below 2.212 and 2.261, not below 2.200
    for price, expected in (
        (2.212, at_212),
        (2.211, at_211),
        (2.199, [True] * len(days)),
        (2.261, [False] * len(days)),
    ):
        ok = diesel_days.with_columns(prezzo=price).with_columns(
            ok=pl.col("prezzo") < pl.col("cap_threshold")
        )
        assert ok["ok"].to_list() == expected, price


def test_station_layer_windows() -> None:
    # the grid of the hazard model ends on the last day of its window: day
    # 33 is 31 October, day 63 is 30 November
    assert (config.MICRO_TO - config.CAP_DATE).days == 33
    assert (config.MICRO_TO_EXTENDED - config.CAP_DATE).days == 63


def test_effective_panel() -> None:
    import polars as pl
    from build_station_day import KEY, effective_panel, finish, keep_listed

    d = dt.date
    schema = {
        "id_impianto": pl.Int64,
        "date": pl.Date,
        "fuel": pl.String,
        "is_self": pl.Boolean,
        "prezzo": pl.Float64,
        "dt_comu": pl.String,
    }

    def rows(station, is_self, price, comu, extracts):
        return [
            (
                station,
                day,
                "Benzina",
                is_self,
                price,
                comu.strftime("%d/%m/%Y %H:%M:%S"),
            )
            for day in extracts
        ]

    prices = pl.DataFrame(
        rows(
            1,
            True,
            2.100,
            dt.datetime(2026, 9, 28, 10),
            [d(2026, 9, 28), d(2026, 9, 29), d(2026, 9, 30)],
        )
        + rows(
            1,
            True,
            1.999,
            dt.datetime(2026, 10, 1, 8),
            [d(2026, 10, 1), d(2026, 10, 2)],
        )
        # the served price stops being reported after 30 September
        + rows(
            1,
            False,
            2.300,
            dt.datetime(2026, 9, 28, 10),
            [d(2026, 9, 28), d(2026, 9, 29), d(2026, 9, 30)],
        )
        # a first extract on 29 September of a communication of 20 September
        + rows(
            2,
            True,
            2.050,
            dt.datetime(2026, 9, 20, 9),
            [d(2026, 9, 29), d(2026, 9, 30), d(2026, 10, 1), d(2026, 10, 2)],
        ),
        schema=schema,
        orient="row",
    )
    panel = finish(effective_panel(prices, d(2026, 9, 28), d(2026, 10, 2), KEY))
    got = {(r["id_impianto"], r["is_self"]): [] for r in panel.iter_rows(named=True)}
    for r in panel.sort("date").iter_rows(named=True):
        got[(r["id_impianto"], r["is_self"])].append(
            (r["prezzo"], r["cap_threshold"], r["compliance_at_cap"])
        )
    assert got == {
        (1, True): [(2.1, 2.0, False)] * 3 + [(1.999, 2.0, True)] * 2,
        (1, False): [(2.3, 2.0, False)] * 3,
        (2, True): [(2.05, 2.0, False)] * 4,
    }
    # the calendar is clipped at the data end
    short = effective_panel(prices, d(2026, 9, 28), d(2026, 9, 29), KEY)
    assert short.height == 5 and short["date"].max() == d(
        2026, 9, 29
    )  # station 2 starts on the 29th
    # the compat layout: self-service prices only, no service-type column
    compat = effective_panel(
        prices.filter(pl.col("is_self")).drop("is_self"),
        d(2026, 9, 28),
        d(2026, 10, 2),
        KEY[:-1],
    )
    assert "is_self" not in compat.columns and compat.height == 9
    # a station the registry does not list is left out with all its rows
    listed = keep_listed(prices, pl.DataFrame({"id_impianto": [2]}))
    assert listed.height == 4 and listed["id_impianto"].unique().to_list() == [2]
    none = pl.DataFrame(schema={"id_impianto": pl.Int64})
    assert keep_listed(prices, none).height == 0


def test_series_means() -> None:
    import polars as pl
    from build_fuel_daily import SERIES, series_means

    day = dt.date(2026, 10, 1)
    # (service type, station type, price): counts differ between the groups,
    # so an unweighted average of the two service types would not do
    cells = [
        (True, "Stradale", 1.999),
        (True, "Stradale", 1.989),
        (True, "Stradale", 2.099),
        (True, "Autostradale", 2.049),
        (False, "Stradale", 2.199),
        (False, "Autostradale", 2.399),
    ]
    panel = pl.DataFrame(
        {
            "date": [day] * len(cells) + [dt.date(2026, 10, 2)] * 3,
            "fuel": ["Benzina"] * (len(cells) + 3),
            "is_self": [c[0] for c in cells] + [True, False, True],
            "tipo_impianto": [c[1] for c in cells]
            + ["Stradale", "Autostradale", "Stradale"],
            "prezzo": [c[2] for c in cells] + [1.999, 2.299, 2.000],
            "net_price": [c[2] / 1.22 - 0.6729 for c in cells]
            + [1.999 / 1.22 - 0.6729] * 3,
        }
    )
    out = series_means(panel)

    def cell(series, date=day):
        rows = out.filter((pl.col("series") == series) & (pl.col("date") == date))
        assert rows.height == 1
        return rows.row(0, named=True)

    pooled, self_, served = cell("all"), cell("self"), cell("served")
    assert (pooled["n"], self_["n"], served["n"]) == (6, 4, 2)
    assert (
        abs(
            pooled["mean_gross"]
            - (self_["mean_gross"] * 4 + served["mean_gross"] * 2) / 6
        )
        < 1e-12
    )
    assert (
        abs(pooled["mean_net"] - (self_["mean_net"] * 4 + served["mean_net"] * 2) / 6)
        < 1e-12
    )
    # the two station types add up to the whole
    road, motorway = cell("road"), cell("motorway")
    assert (road["n"], motorway["n"]) == (4, 2)
    assert road["n"] + motorway["n"] == pooled["n"]
    for mask in ("self_road", "self_motorway", "served_road", "served_motorway"):
        assert (
            cell(mask)["n"]
            == panel.filter(SERIES[mask]).filter(pl.col("date") == day).height
        )
    assert (
        sum(
            cell(m)["n"]
            for m in ("self_road", "self_motorway", "served_road", "served_motorway")
        )
        == 6
    )
    assert cell("self_road")["mean_gross"] == pl.Series([1.999, 1.989, 2.099]).mean()
    # every series is there for every day
    assert out.group_by("date").len()["len"].unique().to_list() == [len(SERIES)]


def test_inside_band() -> None:
    import polars as pl
    from build_fuel_daily import inside_band

    day = dt.date(2026, 10, 1)
    # (province, service type, price)
    cells = [
        ("SI", True, 1.900),
        ("SI", True, 1.950),
        ("SI", True, 1.990),
        ("SI", True, 3.500),
        ("SI", False, 2.300),  # another service type: another cell
        ("AR", True, 2.100),  # a cell of one price
        (None, True, 0.400),
    ]  # no province
    panel = pl.DataFrame(
        {
            "date": [day] * len(cells),
            "fuel": ["Benzina"] * len(cells),
            "is_self": [c[1] for c in cells],
            "provincia_istat": [c[0] for c in cells],
            "prezzo": [c[2] for c in cells],
        }
    )
    out = inside_band(panel).sort("prezzo")
    # mean of the SI self-service cell 2.335: the band is [1.751, 2.919]
    assert out["band_kept"].to_list() == [True, True, True, True, True, True, False]
    assert out.height == panel.height
    # the cell is the day too
    next_day = panel.filter(pl.col("provincia_istat") == "SI").with_columns(
        date=dt.date(2026, 10, 2),
        is_self=True,
        prezzo=pl.lit(1.999),
    )
    both = (
        inside_band(panel.vstack(next_day)).filter(pl.col("date") == day).sort("prezzo")
    )
    assert both["band_kept"].to_list() == out["band_kept"].to_list()
    # a tighter band drops more
    tight = inside_band(panel, band=0.05).sort("prezzo")
    assert tight["band_kept"].to_list() == [
        True,
        False,
        False,
        False,
        True,
        True,
        False,
    ]


def test_archive_reader() -> None:
    import tempfile

    import polars as pl
    from build_archive_prices import read_one

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "prezzo_alle_8-20260101.csv"
        path.write_text(
            "Estrazione del "
            "2026-01-01\nidImpianto|descCarburante|prezzo|isSelf|dtComu\n"
            "3464|Benzina|2.169|0|30/12/2025 21:00:09\n"
            "3464|Benzina|2.149|1|30/12/2025 21:00:09\n"
            "3464|GPL|0.799|1|30/12/2025 21:00:09\n",
            encoding="utf-8",
        )
        day = read_one(path, dt.date(2026, 1, 1))
    assert day.columns == [
        "id_impianto",
        "date",
        "fuel",
        "is_self",
        "prezzo",
        "dt_comu",
    ]
    assert day.height == 2  # GPL is not kept
    served = day.filter(~pl.col("is_self")).row(0)
    own = day.filter(pl.col("is_self")).row(0)
    assert served[:5] == (3464, dt.date(2026, 1, 1), "Benzina", False, 2.169)
    assert own[:5] == (3464, dt.date(2026, 1, 1), "Benzina", True, 2.149)


def test_stack_rejects_bad_inputs() -> None:
    import polars as pl
    from make_prices_full import stack

    one = pl.DataFrame(
        {
            "id_impianto": [1],
            "date": [dt.date(2026, 1, 1)],
            "fuel": ["Benzina"],
            "is_self": [True],
            "prezzo": [1.5],
            "dt_comu": ["x"],
        }
    )

    def rejects(first, second):
        try:
            stack(first, second)
        except ValueError:
            return True
        return False

    later = one.with_columns(date=dt.date(2026, 7, 1))
    assert stack(one, later).height == 2
    assert rejects(one, one)  # overlapping dates
    assert rejects(one, later.vstack(later))  # duplicate key
    assert rejects(one, later.drop("is_self"))  # another layout
    # the same station, fuel and day in both service types is not a duplicate
    assert stack(one, later.vstack(later.with_columns(is_self=False))).height == 3


if __name__ == "__main__":
    test_threshold_steps()
    test_strict_rule_boundaries()
    test_tax_calendar()
    test_net_price_roundtrip()
    test_diesel_ceiling_follows_the_excise()
    test_ceiling_rule_mirrored_in_src()
    test_window_ends()
    test_flags_survive_joins()
    test_effective_panel()
    test_station_layer_windows()
    test_series_means()
    test_inside_band()
    test_archive_reader()
    test_stack_rejects_bad_inputs()
    test_number_formatting()
    test_row_lookup()
    test_literal_scan()
    test_registry_renders_as_valid_macros()
    test_gate_helpers()
    test_boundary_table()
    print("all price-arithmetic tests passed")
