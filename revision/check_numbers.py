"""Numeric gate of the paper.

Four checks, all read-only; exit 0 when every one passes.

1. Currency. `adoption/paper_numbers.tex` must equal a fresh rendering of
   the registry (`adoption/paper_numbers.py`): every number the paper
   quotes is recomputed from the pipeline outputs.
2. Independent recomputation. A second route, with the standard-library
   csv module and formulas written here rather than in the registry,
   recomputes the headline numbers and compares them with their macros.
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
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "adoption"))
import paper_numbers as pn  # noqa: E402

ADOPTION = ROOT / "adoption"
TAB = ADOPTION / "output" / "tables"
PAPER = ADOPTION / "paper.tex"
NUMBERS_TEX = ADOPTION / "paper_numbers.tex"
GENERATED = [ADOPTION / f for f in ("paper_v2_tables.tex", "paper_v2_appendix.tex", "paper_v2_extra.tex",
                                    "paper_tables.tex", "paper_tables_s6.tex", "paper_appendix_lpm.tex")]
REF_DAYS = (dt.date(2026, 10, 1), dt.date(2026, 10, 11), dt.date(2026, 10, 21))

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


def find_literals(nums: dict[str, pn.Number], texts: dict[str, str]) -> list[tuple[str, str, str]]:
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


def run() -> int:
    # --------------------------------------------------------------- 1. currency
    nums = pn.numbers()
    fresh = pn.render(nums)
    on_disk = NUMBERS_TEX.read_text() if NUMBERS_TEX.exists() else ""
    if on_disk != fresh:
        first = next((i for i, (a, b) in enumerate(zip(on_disk.split("\n"), fresh.split("\n"))) if a != b), None)
        report(False, "numbers file current",
               f"paper_numbers.tex differs from the registry (first differing line {first}); "
               "run: cd adoption && uv run python -I make_numbers_tex.py")
    else:
        report(True, "numbers file current", f"{len(nums)} numbers")


    # --------------------------------------------- 2. independent recomputation
    def rows(path: Path) -> list[dict]:
        with open(path, newline="") as fh:
            return list(csv.DictReader(fh))


    def same(key: str, value: float, digits: int) -> bool:
        """The macro equals the independently computed value at its precision
        (and carries its sign, when it is written as a signed number)."""
        text = nums[key].value
        if text.startswith("$-") and value >= 0 or text.startswith("$+") and value < 0:
            return False
        return text.strip("$+-").replace("{,}", "") == f"{abs(value):.{digits}f}"


    cf = [r for r in rows(TAB / "counterfactual_daily.csv") if r["date"] >= "2026-09-28"]
    for fuel, key in (("Benzina", "gapMeanPetrol"), ("Gasolio", "gapMeanDiesel")):
        gaps = [-float(r["gap_cpl"]) for r in cf if r["fuel"] == fuel]
        report(same(key, sum(gaps) / len(gaps), 1), f"recompute {key}", f"mean of {len(gaps)} daily gaps")
    for fuel, key in (("Benzina", "gapEndPetrol"), ("Gasolio", "gapEndDiesel")):
        last = [r for r in cf if r["fuel"] == fuel][-1]
        report(same(key, -float(last["gap_cpl"]), 1), f"recompute {key}", f"gap on {last['date']}")
    for day, letter in zip(REF_DAYS, "ABC"):
        for fuel, tag in (("Benzina", "Petrol"), ("Gasolio", "Diesel")):
            r = next(r for r in cf if r["fuel"] == fuel and r["date"] == day.isoformat())
            key = f"gapRef{tag}{letter}"
            report(nums[key].value == f"${float(r['gap_cpl']):+.1f}$", f"recompute {key}", f"gap on {r['date']}")

    sv = rows(TAB / "survival_input.csv")
    report(same("unitsMicro", len(sv), 0), "recompute unitsMicro", f"{len(sv):,} rows")
    report(same("unitsAdopting", sum(int(float(r["event"])) for r in sv), 0), "recompute unitsAdopting")

    weights = {r["item"]: float(r["weight_permille"]) for r in rows(ROOT / "data" / "external" / "eurostat_hicp_weights_2026.csv")}
    infl = {r["fuel"]: r for r in rows(TAB / "inflation_summary.csv")}
    effect = sum(weights[item] / 1000 * (float(infl[f]["mom_actual_pct"]) - float(infl[f]["mom_cf_pct"]))
                 for f, item in (("Benzina", "petrol"), ("Gasolio", "diesel")))
    # weights are per mille, rates are per cent: per mille / 1000 x per cent = percentage points
    report(same("cpiEffect", effect, 2), "recompute cpiEffect",
           f"weights x (actual - no-cap) = {effect:+.4f}; TOT row {float(infl['TOT carburanti']['cpi_effect_pp']):+.4f}")
    report(abs(effect - float(infl["TOT carburanti"]["cpi_effect_pp"])) < 5e-4, "inflation file internally consistent",
           "petrol and diesel effects add up to the combined row")
    for key, item in (("weightClassPct", "class"), ("weightPetrolPct", "petrol"), ("weightDieselPct", "diesel")):
        report(same(key, weights[item] / 10, 3), f"recompute {key}", f"{weights[item]} per mille")

    bt = [r for r in rows(TAB / "backtest_origins.csv") if r["rmse_ardl_cpl"] and r["rmse_rw_cpl"]]
    wins = sum(float(r["rmse_ardl_cpl"]) < float(r["rmse_rw_cpl"]) for r in bt)
    report(same("backtestWins", wins, 0) and same("backtestCells", len(bt), 0), "recompute backtest wins",
           f"{wins} of {len(bt)} scored cells")

    bnd = rows(ROOT / "revision" / "threshold_boundary_counts.csv")
    r999 = next(r for r in bnd if r["fuel"] == "Benzina" and r["price"] == "1.999")
    report(same("bunchPetrolPct", 100 * int(r999["n_obs"]) / int(r999["segment_obs"]), 1), "recompute bunchPetrolPct",
           f"{int(r999['n_obs']):,} of {int(r999['segment_obs']):,}")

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
        report(not undefined, f"macros defined ({name})", ", ".join(undefined) if undefined else f"{len(used_in)} used")
    unquoted = sorted(defined - set(used))
    report(not unquoted, "every macro is quoted", ", ".join(unquoted) if unquoted else f"{len(defined)} macros")
    # generated tables print values read from the outputs, so only the
    # hand-written source is scanned for typed numbers
    literals = find_literals(nums, {"paper.tex": texts["paper.tex"]})
    for name, m, lit in literals:
        report(False, f"literal left in {name}", f"{lit!r} is typed; use {m}")
    report(True, "no registered number typed as a literal") if not literals else None

    # ------------------------------------------------------------ 4. structure
    tex_all = normalise(PAPER.read_text())
    inputs = re.findall(r"\\input\{([^}]+)\}", tex_all)
    for name in inputs:
        report((ADOPTION / f"{name}.tex").exists(), f"input file {name}")
    for name in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex_all):
        report((ADOPTION / name).exists(), f"figure {name}")
    all_tex = normalise(" ".join(t for t in texts.values()))
    labels = set(re.findall(r"\\label\{([^}]+)\}", all_tex))
    # cleveref lists several labels in one reference: \cref{a,b}
    refs = {label.strip() for group in re.findall(r"\\(?:c|C)?ref\{([^}]+)\}", all_tex)
            for label in group.split(",")}
    missing = sorted(refs - labels)
    report(not missing, "cross-references resolve", ", ".join(missing) if missing else f"{len(refs)} references")


    print()
    if failures:
        print(f"{len(failures)} FAILURES: {failures}")
        return 1
    print("numeric gate passed")
    return 0


if __name__ == "__main__":
    sys.exit(run())
