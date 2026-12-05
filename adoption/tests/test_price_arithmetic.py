"""Unit tests for the price/tax/threshold arithmetic (Step 04) and for the
number plumbing of the paper: the registry (paper_numbers.py), the helpers
of the numeric gate (revision/check_numbers.py) and the boundary table.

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
        assert round(thr - 0.001, 3) < thr          # highest compliant price
        assert not (thr < thr)                       # exact ceiling NOT compliant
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
        .join_asof(tax, left_on="date", right_on="application_date",
                   strategy="backward")
    )
    at = lambda d, c: cal.filter(pl.col("date") == dt.date(2026, *d))[c][0] / 1000.0  # noqa: E731
    assert abs(at((1, 1), "gasolio_tax") - 0.6729) < 1e-9
    assert abs(at((3, 18), "gasolio_tax") - 0.6729) < 1e-9   # day before spring cut
    assert abs(at((3, 19), "gasolio_tax") - 0.4729) < 1e-9   # -20 c/l spring cut
    assert abs(at((7, 3), "benzina_tax") - 0.6229) < 1e-9
    assert abs(at((7, 4), "benzina_tax") - 0.6729) < 1e-9    # +5 both fuels
    assert abs(at((7, 28), "gasolio_tax") - 0.5329) < 1e-9   # diesel discount
    assert abs(at((10, 5), "gasolio_tax") - 0.6229) < 1e-9
    assert abs(at((10, 6), "gasolio_tax") - 0.6729) < 1e-9   # post-event step 1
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

    assert pn.fmt(2.675, 2) == "2.68"        # half-up on the shortest repr,
    assert pn.fmt(0.125, 2) == "0.13"        # not the banker's rounding of floats
    assert pn.fmt(21.509, 1) == "21.5"
    assert pn.signed(-0.369, 2) == "$-0.37$"
    assert pn.signed(5.28, 1) == "$+5.3$"
    assert pn.unsigned(-22.4167, 1) == "22.4"
    assert pn.tex_int(39425) == "39{,}425"
    assert pn.tex_int(7) == "7"
    assert (pn.word(5), pn.word(70), pn.word(21), pn.word(0)) == ("five", "seventy", "twenty-one", "zero")


def test_row_lookup() -> None:
    import polars as pl
    import paper_numbers as pn

    df = pl.DataFrame({"fuel": ["Benzina", "Benzina", "Gasolio"], "gap": [-1.0, -2.0, -3.0]})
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
    assert pn.literal_pattern(pn.Number("gapMeanPetrol", "17.4", "x", "cl", scan=False)) is None


def test_registry_renders_as_valid_macros() -> None:
    import re

    import paper_numbers as pn

    nums = pn.numbers()
    rendered = pn.render(nums)
    definitions = re.findall(r"^\\newcommand\{\\pn([A-Za-z]+)\}\{(.*)\}$", rendered, re.M)
    # a TeX control word is letters only: a digit would cut the macro name
    assert len(definitions) == len(nums)
    assert len({name for name, _ in definitions}) == len(nums)
    assert {name.lower() for name, _ in definitions} == {key.lower() for key in nums}
    for name, value in definitions:
        assert value == nums[name[0].lower() + name[1:]].value
        assert not re.search(r"[\d]", name)
    # wins and losses add up to the scored cells
    assert int(nums["backtestWins"].value) + int(nums["backtestLosses"].value) == int(nums["backtestCells"].value)
    assert float(nums["dayZeroShareMin"].value) <= min(float(nums["dayZeroSharePetrolPct"].value),
                                                        float(nums["dayZeroShareDieselPct"].value))
    # the specification range contains the baseline
    assert float(nums["gapRangePetrolLo"].value) <= float(nums["gapMeanPetrol"].value) <= float(nums["gapRangePetrolHi"].value)
    assert float(nums["gapRangeDieselLo"].value) <= float(nums["gapMeanDiesel"].value) <= float(nums["gapRangeDieselHi"].value)


def test_gate_helpers() -> None:
    import importlib.util

    import paper_numbers as pn

    spec = importlib.util.spec_from_file_location(
        "check_numbers", config._REPO_ROOT / "revision" / "check_numbers.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    assert gate.normalise("a\n% a comment line\nb   c\nd") == "a b c d"
    assert gate.macro("gapMeanPetrol") == "\\pnGapMeanPetrol"
    used = gate.used_macros("\\pnGapMeanPetrol~\\cl{} and \\pnGapMeanPetrol{} again, \\pnNFit")
    assert used["\\pnGapMeanPetrol"] == 2 and used["\\pnNFit"] == 1
    # a longer name is another macro: it is not counted as a use of the shorter one
    assert "\\pnGapMeanPetrol" not in gate.used_macros("\\pnGapMeanPetrolX")
    numbers = {"gapMeanPetrol": pn.Number("gapMeanPetrol", "17.4", "x", "cl"),
               "vat": pn.Number("vat", "22", "x", "pct")}
    text = "lies 17.4~\n\\cl{} and VAT is 22\\%"
    hits = gate.find_literals(numbers, {"paper.tex": text})
    assert hits == [("paper.tex", "\\pnGapMeanPetrol", "17.4~ \\cl")]  # the break became a space


def test_boundary_table() -> None:
    import polars as pl

    import analysis_decomposition as ad

    cap = config.CAP_DATE
    day = lambda k: cap + dt.timedelta(days=k)  # noqa: E731
    # day 0: two at 1.999, one at 2.000, one at 1.998, one at 2.001 (petrol)
    #        one at 2.199 (diesel, ceiling 2.200)
    # day 8 (6 Oct): one diesel at 2.260, i.e. 2.26 as the float 2.26
    # day 30 (28 Oct): one diesel at 2.211
    panel = pl.DataFrame({
        "date": [day(0)] * 6 + [day(8), day(30)],
        "fuel": ["Benzina"] * 5 + ["Gasolio"] * 3,
        "prezzo": [1.999, 1.999, 2.000, 1.998, 2.001, 2.199, 2.26, 2.211],
    })
    table = ad.boundary_table(panel)

    def row(fuel, price):
        return table.filter((pl.col("fuel") == fuel) & (pl.col("price") == price)).row(0, named=True)

    assert row("Benzina", "1.999")["n_obs"] == 2
    assert row("Benzina", "1.999")["share_pct"] == 40.0
    assert row("Benzina", "2.000")["n_obs"] == 1
    assert row("Benzina", "2.001")["n_obs"] == 1
    # four rows per segment: two tenths below, one tenth below, at, one tenth above
    assert sorted(table.filter(pl.col("fuel") == "Benzina")["price"].to_list()) == ["1.998", "1.999", "2.000", "2.001"]
    assert row("Gasolio", "2.199")["n_obs"] == 1
    assert row("Gasolio", "2.260")["n_obs"] == 1          # integer thousandths: no float noise
    assert row("Gasolio", "2.211")["n_obs"] == 1
    # the diesel segments follow the excise calendar, the petrol one does not step
    segments = {r["threshold"]: (r["date_from"], r["date_to"])
                for r in table.filter(pl.col("fuel") == "Gasolio").unique(["threshold", "date_from", "date_to"])
                .iter_rows(named=True)}
    assert segments == {"2.200": ("2026-09-28", "2026-10-05"), "2.261": ("2026-10-06", "2026-10-27"),
                        "2.212": ("2026-10-28", "2026-10-31")}
    petrol = table.filter(pl.col("fuel") == "Benzina").select("date_from", "date_to").unique().to_dicts()
    assert petrol == [{"date_from": "2026-09-28", "date_to": "2026-10-31"}]
    # four rows per segment (two below, at, one above), shares within the segment
    assert table.height == 16
    assert table.group_by("fuel", "threshold").agg(pl.col("segment_obs").n_unique().alias("n"))["n"].max() == 1


if __name__ == "__main__":
    test_threshold_steps()
    test_strict_rule_boundaries()
    test_tax_calendar()
    test_net_price_roundtrip()
    test_number_formatting()
    test_row_lookup()
    test_literal_scan()
    test_registry_renders_as_valid_macros()
    test_gate_helpers()
    test_boundary_table()
    print("all price-arithmetic tests passed")
