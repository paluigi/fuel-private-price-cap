"""Compare regenerated outputs with the frozen v2 baseline (Gate A / Gate B aid).

Usage (repo root):
    uv run python -I revision/v3/compare_baseline.py [--live-root DIR] [FILE ...]

`--live-root` names the tree whose outputs are compared (default: the
repository root); revision/v3/gate_b_regression.R passes its frozen tree.
The other arguments are baseline-relative paths that are allowed to
differ because a producer was added or corrected (each one is listed with
its reason in revision/v3/facts/00_reproduce_v2.md). A differing file
that is not listed fails the comparison; a listed file that no longer
differs also fails it, so the list cannot go stale. At Gate B the list is
to be empty.

Baseline layout (revision/v3/baseline_v2/):
    *.csv            -> adoption/output/tables/<name>
    *.txt            -> adoption/output/<name>
    revision/*.csv   -> revision/<name>
    tex/*            -> adoption/<name>

Six files of the baseline are results of the first version that no script
of the chain writes and nothing reads (UNPRODUCED below); they are listed
and left out of the count.

Text files are compared byte for byte; CSV files first byte for byte and,
when they differ, numerically column by column (maximum absolute difference
over common numeric columns, row counts). Exit status is non-zero when a
file differs beyond the tolerances below and is not on the allowed list.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "revision" / "v3" / "baseline_v2"
ATOL = 5e-7  # CSV round-trip noise; anything larger is a real difference
# records kept next to the outputs, written by hand: not results
RECORDS = {"revision/claim_ledger.csv"}
# results of the first version: no script of the chain writes them and
# nothing reads them (revision/v3/facts/00_reproduce_v2.md). They were
# copied into the baseline at Gate A because they sat in the folders.
UNPRODUCED = {
    "revision/policy_thresholds.csv",
    "revision/tax_calendar.csv",
    "survival_results.txt",
    "tex/paper_appendix_ardl.tex",
    "tex/paper_tables_cf.tex",
    "tex/paper_tables_infl.tex",
}


def live_path(rel: Path, live_root: Path) -> Path:
    """The file of the live tree that corresponds to a baseline file."""
    if rel.parts[0] == "revision":
        return live_root / rel
    if rel.parts[0] == "tex":
        return live_root / "adoption" / rel.name
    if rel.suffix == ".csv":
        return live_root / "adoption" / "output" / "tables" / rel.name
    return live_root / "adoption" / "output" / rel.name


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def csv_rows(path: Path) -> list[tuple[str, ...]]:
    with path.open(newline="") as fh:
        return [tuple(row) for row in csv.reader(fh)]


def csv_diff(a: Path, b: Path) -> tuple[str, float | None]:
    """Numeric comparison of two CSVs; returns (verdict, max abs difference)."""
    if sorted(csv_rows(a)) == sorted(csv_rows(b)):
        return "same rows, different order", 0.0
    with a.open(newline="") as fa, b.open(newline="") as fb:
        ra, rb = csv.reader(fa), csv.reader(fb)
        ha, hb = next(ra, []), next(rb, [])
        if ha != hb:
            return "HEADER DIFFERS", None
        max_diff = 0.0
        n_a = n_b = 0
        for row_a, row_b in zip(ra, rb, strict=False):
            n_a += 1
            n_b += 1
            if len(row_a) != len(row_b):
                return "ROW WIDTH DIFFERS", None
            for x, y in zip(row_a, row_b, strict=True):
                if x == y:
                    continue
                try:
                    d = abs(float(x) - float(y))
                except ValueError:
                    return "TEXT CELL DIFFERS", None
                if math.isnan(d):
                    return "NAN MISMATCH", None
                max_diff = max(max_diff, d)
        n_a += sum(1 for _ in ra)
        n_b += sum(1 for _ in rb)
        if n_a != n_b:
            return f"ROW COUNT DIFFERS ({n_a} vs {n_b})", None
        if max_diff > ATOL:
            return "NUMERIC DIFFERENCE", max_diff
        return "same (rounding)", max_diff


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Compare outputs with the v2 baseline."
    )
    parser.add_argument("--live-root", type=Path, default=ROOT)
    parser.add_argument("files", nargs="*")
    args = parser.parse_args(argv)
    live_root = args.live_root.resolve()
    allowed = {Path(a).as_posix() for a in args.files}
    in_baseline = sorted(
        p
        for p in BASE.rglob("*")
        if p.is_file()
        and p.name != "SHA256SUMS"
        and p.suffix != ".pdf"
        and p.relative_to(BASE).as_posix() not in RECORDS
    )
    if not {p.relative_to(BASE).as_posix() for p in in_baseline} >= UNPRODUCED:
        print("UNPRODUCED names a file that is not in the baseline")
        return 2
    files = [p for p in in_baseline if p.relative_to(BASE).as_posix() not in UNPRODUCED]
    unknown = allowed - {p.relative_to(BASE).as_posix() for p in files}
    if unknown:
        print(f"not in the baseline: {sorted(unknown)}")
        return 2
    bad = 0
    differing: set[str] = set()
    print(f"{'status':<28}{'max abs diff':>14}  file")
    for p in files:
        rel = p.relative_to(BASE)
        live = live_path(rel, live_root)
        if not live.exists():
            print(f"{'MISSING':<28}{'':>14}  {rel}")
            bad += 1
            continue
        if sha256(p) == sha256(live):
            print(f"{'identical':<28}{'':>14}  {rel}")
            continue
        rel_text = rel.as_posix()
        if p.suffix == ".csv":
            verdict, diff = csv_diff(p, live)
            shown = "" if diff is None else f"{diff:.2e}"
            same = verdict.startswith("same")
        else:
            verdict, shown, same = "DIFFERS", "", False
        if same:
            status = verdict
        elif rel_text in allowed:
            status, verdict = "differs (expected)", verdict
        else:
            status, bad = verdict, bad + 1
        if not same:
            differing.add(rel_text)
        print(f"{status:<28}{shown:>14}  {rel}")
    stale = allowed - differing
    for rel_text in sorted(stale):
        print(f"{'listed, but identical':<28}{'':>14}  {rel_text}")
    for rel_text in sorted(UNPRODUCED):
        print(f"{'not produced by the chain':<28}{'':>14}  {rel_text}")
    print(
        f"\n{len(files)} files compared, {bad} differ unexpectedly, "
        f"{len(differing & allowed)} as listed, "
        f"{len(UNPRODUCED)} not produced by the chain"
    )
    return 1 if bad or stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
