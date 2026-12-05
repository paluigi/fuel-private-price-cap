# frozen_gate_b — the tree of the Gate B regression

`Rscript revision/v3/gate_b_regression.R` (repository root) runs here and
nowhere else. The tree holds the code that reproduces the second version
of the paper from the re-extracted data, copied from the working tree on
5 December 2026 after the Gate B fixes of the author:

- `adoption/config.py`, `crs.py` and the eight builders: with
  `FUEL_COMPAT=1` they produce the slice of the second version (the
  self-service prices of roadside stations, extracts to 5 November 2026,
  its file layout) from the rebuilt extracts;
- `adoption/R/*.R`: the estimators of the second version, byte-identical
  to commit `85cc1ee`;
- the Python decomposition, the registry and the table and figure
  generators of the second version.

The scripts under `adoption/` in the repository may change from 5
December 2026 on; nothing here does. `SHA256SUMS` is verified before
every run, and the run stops when a file differs.

The tree is not a checkout of a commit: the builders are the working
tree's of 5 December 2026, which are not committed at that date. It
reads the repository's `data/` through one link, created by the driver,
and writes under `adoption/output/` and `revision/` here; all three are
kept out of git (`.gitignore`). The outputs are compared with
`revision/v3/baseline_v2/` by `revision/v3/compare_baseline.py
--live-root`.
