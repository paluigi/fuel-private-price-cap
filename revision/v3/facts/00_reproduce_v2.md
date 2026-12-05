# 00 — Reproduction of v2 (W0.1)

Date: 2026-12-05. Branch `revision/v3-reviews`, created from `main` at
`2e8a038` (Add Eurostat HICP replication inputs). Environment: uv 0.13.8,
Python 3.12.3, polars 1.44.2, pyarrow 25.0.1, scipy 1.18.1, R 4.4.1.

## Procedure

1. **Baseline frozen before anything was re-run.** The result files present
   in the working tree (produced on 11–13 November) were copied to
   `revision/v3/baseline_v2/`: all small CSV tables of
   `adoption/output/tables/` (the 1 GB `adoption_panel.csv` and the 77 MB
   `adoption_person_period.csv` excluded), the R logs in `adoption/output/`,
   the CSV outputs of `revision/`, the generated LaTeX tables and the PDF.
   Checksums: `baseline_v2/SHA256SUMS` (54 files, 15 MB).
2. **Full chain re-run** from `revision/reproduction_instructions.md`,
   without the three one-off input steps (archive extraction,
   `refresh_tax.py`, `download_hicp.py`), so that the cached inputs were the
   ones of 13 November. Every step exited 0; logs in `reproduce_logs/`.
3. **Comparison** with `uv run python -I revision/v3/compare_baseline.py`.

## Result: v2 reproduces exactly

52 result files compared, **0 differ**:

- 44 byte-identical, among them `counterfactual_daily.csv`,
  `inflation_summary.csv`, `ardl_summary.csv`, `backtest_origins.csv`,
  `cf_bands_bootstrap.csv`, `survival_input.csv`, all R logs and all
  generated LaTeX tables;
- 7 equal within floating-point noise (largest difference 2.8e-13):
  `fuel_daily_prices.csv`, `hazard_discrete.csv`, `nonadopter_competitiveness.csv`,
  `province_dispersion.csv`, `definitions_daily_series.csv`,
  `group_decomposition.csv`, `spec_range.csv`;
- 1 with the same rows in a different order: `price_endings_pre.csv`, where
  two diesel endings tie at 0.977 per cent. The sort in
  `adoption/analysis_decomposition.py::endings()` had no tie-break (polars
  sorts are not stable); one was added, and the regenerated file now matches
  the deterministic order.

The PDF builds to 19 pages with no undefined reference. The existing gate
`revision/check_numbers.py` passes all its checks, including
`contains eleven of sixteen`, which the computed count contradicts (below).

## Headline v2 numbers, read from the baseline files

| Quantity | Petrol | Diesel |
|---|---|---|
| Mean gap 28 Sep–31 Oct, gross c/l (actual minus no-cap) | −17.45 | −21.13 |
| Gap on 31 Oct | −22.4 | −20.5 |
| Gaps on 1 / 11 / 21 Oct | −9.5 / −19.3 / −18.9 | −11.2 / −27.8 / −21.7 |
| Sep→Oct change, actual / no-cap (per cent) | −2.33 / +5.28 | +1.58 / +10.68 |
| HICP contribution, pp | −0.178 | −0.191 |
| Combined HICP contribution, pp | −0.369 | |
| ARDL order (p, q); long-run elasticity | (2, 8); 0.723 | (1, 8); 0.096 |
| Placebo backtest RMSE, model / random walk (c/l) | 0.45 / 3.68 | 0.85 / 5.07 |
| Expanding-origin backtests: model better than random walk | **10 of 16 scored cells** | |

The backtest file has 20 rows; the 28-day windows from the 31 August and
13 September origins run past the fit end and are not scored.

Adoption panel: 39,425 station–fuel units, 32,974 ever below the ceiling
(petrol 19,747 units, 84.4 per cent; diesel 19,678 units, 82.8 per cent).

## Running times of the chain (whole chain about 5 minutes)

| Step | Seconds |
|---|---|
| oil series; station-day panel; daily series; station covariates | 0.3; 15.4; 18.5; 2.9 |
| distances; adoption panel; definitions series; person-period | 16.0; 8.1; 0.7; 0.6 |
| survival; event study; sample regressions | 16.8; 16.9; 30.2 |
| ARDL; specification grid; uncertainty; bounds; discrete hazard | 26.8; 9.0; 45.5; 4.4; 6.0 |
| tests; decomposition; figures; tables; PDF; gate | all under 1 minute each |

## Helpers written for this step

- `revision/v3/compare_baseline.py`: maps every baseline file to its live
  path, compares bytes, then numerically, then as a row multiset. The
  paths given on the command line are those allowed to differ (listed in
  the table below); a differing file that is not listed fails, and so
  does a listed file that no longer differs. Without a list, exit 1 if
  anything differs beyond 5e-7. To be re-used at Gate B, with an empty
  list, against the self-service roadside slice of the rebuilt data.
  `revision/claim_ledger.csv` is a record, not a result, and is skipped.
- `revision/v3/headline_numbers.py <folder>`: prints the gaps, the inflation
  table, the backtest win count and the adoption counts of a result folder.

## Differences from the baseline after the verification sprint (5 Dec 2026)

`compare_baseline.py` compares the baseline with the live outputs; the
files that now differ, and why:

| File | Why it differs |
|---|---|
| `revision/threshold_boundary_counts.csv` | had no producer; `boundary_counts()` was written and the table regenerated (1.999: 112,979 of 669,523; the committed table said 108,281 of 648,904) |
| `event_study_coefs.csv` | its producer (`revision_analysis.py`) was not in the reproduction chain, and the committed CSV did not match the R log it is parsed from (day −6: −0.002142 against −0.002765). Regenerated; the parser now keeps the stars of p-values printed as "< 2.2e-16" |
| generated tables (`tex/paper_v2_*.tex`, `tex/paper_tables.tex`) | notes and Table 1 use the number macros; Table 4 prints the units the Cox models fit; Table 5 carries the restored stars; the brand table's header reads 27 Oct → 31 Oct |

The two producers were added to `revision/reproduction_instructions.md`,
together with `make_numbers_tex.py` and `check_references.py`. Three
figures re-rendered by `revision_analysis.py` differ as PNG files only.

## Second end-to-end run with the updated chain (5 Dec 2026)

The whole chain of `revision/reproduction_instructions.md` was run again
after the sprint, in 4 minutes 50 seconds; logs in
`reproduce_logs_final/`. Every step exited 0, the PDF builds (19 pages,
no error, no undefined reference), the numeric gate and the tests pass.
Against the baseline:

```
uv run python -I revision/v3/compare_baseline.py \
    event_study_coefs.csv revision/threshold_boundary_counts.csv \
    tex/paper_tables.tex tex/paper_v2_appendix.tex \
    tex/paper_v2_extra.tex tex/paper_v2_tables.tex
51 files compared, 0 differ unexpectedly, 6 as listed
```

Every estimate is the v2 estimate: the other result files are identical or
equal within floating-point noise. The tables of the R outputs printed
with 15 significant digits change in their last digits from run to run,
which is why `git status` lists them as modified.

A second gap in the chain: `revision/claim_ledger.csv` row B-03 had an
unquoted comma (9 fields); repaired.

## Numbers corrected in the text (see claim ledger W-01 to W-23)

Typed in v2, computed from the outputs:

| Quantity | v2 text | Output |
|---|---|---|
| Gap on 31 October, petrol / diesel (c/l) | 22.2 / 20.4 | 22.4 / 20.5 |
| Backtest wins | eleven of sixteen | 10 of 16 scored cells |
| Petrol observations at exactly 1.999 | 17.9 per cent | 16.9 per cent |
| Motorway stations | some 2,000 | 551 |
| Station-days, 28 Sep–31 Oct | 4.8 million | 1.3 million |
| HICP class weight | 4.703 per mille | 4.703 per cent |
| Day-zero shares, petrol / diesel | 20.9 / 21.4 per cent | 21.0 / 21.5 |
| Random-walk RMSE, petrol | 3.69 | 3.68 |
| Petrol spread pre / post; diesel post; diesel adopter gap | 14.0; 15.9; 11.7 | 13.9; 15.8; 11.6 |
| Regularity sample, July–September | 57.5 per cent | 58.7 per cent |
| Cox pre-gap log-hazard outside the leaders | −0.61 to −0.66 | −0.62 to −0.67 |
| Diesel long-run elasticity across floors | 0.81 to 0.86 | 0.10 to 0.86 |
| Specification range, petrol / diesel gap | 15–19 / 21–24 | 11.4–19.7 / 18.0–26.1 |
| Specification range, HICP effect | −0.37 to −0.41 | −0.30 to −0.42 |
| Mean diesel price 27 / 28 October; pass-through | 2.258 / 2.258; 1.96 | 2.259 / 2.258; 1.99 |
| Cox table N / events | 39,425 / 32,974 | 39,279 / 32,867 (units fitted) |
| Hazard unit-days / events | 463,594 / 32,974 | 462,693 / 32,945 |

Four were rounded down instead of to the nearest unit (20.97 to 20.9,
21.51 to 21.4, −0.620 to −0.61, −0.666 to −0.66); the others were values
of an earlier run, of another window, or of another file.

## After Gate A (5 Dec 2026): Table 9 on exact three-decimal prices

The author decided at Gate A that Table 9 lists the most frequent exact
prices. `endings()` in `adoption/analysis_decomposition.py` was rewritten
and now writes `revision/price_endings_{pre,post}.csv` (the ten most
frequent three-decimal prices per fuel, 1–27 September and 28 September–31
October, share within the fuel). Both files are new producers' outputs and
differ from the baseline by design; the command is now:

```
uv run python -I revision/v3/compare_baseline.py \
    event_study_coefs.csv revision/threshold_boundary_counts.csv \
    revision/price_endings_pre.csv revision/price_endings_post.csv \
    tex/paper_tables.tex tex/paper_v2_appendix.tex \
    tex/paper_v2_extra.tex tex/paper_v2_tables.tex
51 files compared, 0 differ unexpectedly, 8 as listed
```

## Gate B (5 Dec 2026): the second version on the rebuilt data

The inputs were rebuilt for the new design (both service types, every
station, extracts to 30 November). `Rscript revision/v3/gate_b_regression.R`
then ran the builders and the estimators of the second version on its own
slice of the rebuilt data (self-service, roadside, extracts to 5 November,
its file layout) and compared every output with the baseline:

```
51 files compared, 0 differ unexpectedly, 8 as listed
```

The eight are the same files as above (the producer of the boundary table,
the event-study parser, Table 9, the four generated tables). Of the other
43, 25 were byte-identical and 18 differ by at most 4.2 × 10⁻⁹
(`spec_block_tests.csv`; every other file by at most 2 × 10⁻¹²); six of
the 25 are files the chain does not produce (next section). Logs of that
run, in the live tree before it was frozen:
`revision/v3/facts/w0b/compat/gate_b_regression_live_tree_run.txt`.

The numeric gate, the tests and the PDF build pass on these outputs.

## Frozen tree (5 Dec 2026): the regression made durable, and six files the chain does not produce

Before any estimator changes for the new design, the code that reproduces
the second version was copied to `revision/v3/frozen_gate_b/` (README
there: the builders with `FUEL_COMPAT=1`, the R estimators byte-identical
to commit `85cc1ee`, the decomposition, the registry and the generators),
and `revision/v3/gate_b_regression.R` now runs there, verifying
`SHA256SUMS` first. The live run's record is kept as
`revision/v3/facts/w0b/compat/gate_b_regression_live_tree_run.txt`.

The first run in the frozen tree failed on six files that had passed as
"identical" in the live tree only because they sat there:

| File | Origin |
|---|---|
| `revision/policy_thresholds.csv`, `revision/tax_calendar.csv` | written on 11 November 2026 by a script that is no longer in the tree; nothing reads them |
| `adoption/output/survival_results.txt` | first version (15 October 2026); nothing reads it |
| `adoption/paper_appendix_ardl.tex`, `adoption/paper_tables_cf.tex`, `adoption/paper_tables_infl.tex` | first version; `adoption/make_tables_cf.py` writes them from the ARDL outputs and is not in the chain; the paper does not read them |

They are now `UNPRODUCED` in `compare_baseline.py`: printed apart and left
out of the count. **The counts of the sections above are corrected
accordingly**: at Gate A 46 files were regenerated (38 byte-identical, 7
within noise, 1 with the same rows in another order), not 52; after the
sprint 45, of which 6 listed; at Gate B 45, of which 8 listed (19
byte-identical, 18 equal within rounding). The conclusion does not change:
every result the chain produces is the second version's.

The frozen tree, compared with the baseline:

```
uv run python -I revision/v3/compare_baseline.py --live-root revision/v3/frozen_gate_b \
    event_study_coefs.csv revision/threshold_boundary_counts.csv \
    revision/price_endings_pre.csv revision/price_endings_post.csv \
    tex/paper_tables.tex tex/paper_v2_appendix.tex \
    tex/paper_v2_extra.tex tex/paper_v2_tables.tex
45 files compared, 0 differ unexpectedly, 8 as listed, 6 not produced by the chain
```

Logs: `revision/v3/facts/w0b/compat/` (`gate_b_regression_run.txt`,
`compare_baseline.txt`, one log per step under `r/`).

