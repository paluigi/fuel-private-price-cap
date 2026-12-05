"""Compare regenerated outputs with the frozen v2 baseline (Gate A / Gate B aid).

Usage (repo root):
    uv run python -I revision/v3/compare_baseline.py [FILE ...]

The optional arguments are baseline-relative paths that are allowed to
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

Text files are compared byte for byte; CSV files first byte for byte and,
when they differ, numerically column by column (maximum absolute difference
over common numeric columns, row counts). Exit status is non-zero when a
file differs beyond the tolerances below and is not on the allowed list.
"""

from __future__ import annotations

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


def live_path(rel: Path) -> Path:
    if rel.parts[0] == "revision":
        return ROOT / rel
    if rel.parts[0] == "tex":
        return ROOT / "adoption" / rel.name
    if rel.suffix == ".csv":
        return ROOT / "adoption" / "output" / "tables" / rel.name
    return ROOT / "adoption" / "output" / rel.name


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
        for row_a, row_b in zip(ra, rb):
            n_a += 1
            n_b += 1
            if len(row_a) != len(row_b):
                return "ROW WIDTH DIFFERS", None
            for x, y in zip(row_a, row_b):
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
    allowed = {Path(a).as_posix() for a in argv}
    files = sorted(
        p for p in BASE.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS" and p.suffix != ".pdf"
        and p.relative_to(BASE).as_posix() not in RECORDS
    )
    unknown = allowed - {p.relative_to(BASE).as_posix() for p in files}
    if unknown:
        print(f"not in the baseline: {sorted(unknown)}")
        return 2
    bad = 0
    differing: set[str] = set()
    print(f"{'status':<28}{'max abs diff':>14}  file")
    for p in files:
        rel = p.relative_to(BASE)
        live = live_path(rel)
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
    print(f"\n{len(files)} files compared, {bad} differ unexpectedly, "
          f"{len(differing & allowed)} as listed")
    return 1 if bad or stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
