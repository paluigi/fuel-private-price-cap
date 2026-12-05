# Reproduction instructions — revised paper (v3)

Branch `revision/v3-reviews`. Seed 20260928. R packages in `~/Rlibs`
(survival, data.table, fixest, sandwich, lmtest, zoo, ARDL). Python via
`uv` (locked environment; `fastexcel` reads the Weekly Oil Bulletin
workbook). Data sources: MIMIT archives in `data/mimit_archives/` (tars),
the MongoDB `fuels` database (`prices`, `stations`, `tax`; `MONGO_URI` in
`.env`), FRED CSVs, the Weekly Oil Bulletin workbook and the Belgian and
Luxembourg maximum prices in `data/external/`.

**Results folders.** `adoption/output/` holds the outputs of the paper of
record, built by the frozen code of `revision/v3/frozen_gate_b/` (next
section but one). Every script of the new design is run with
`FUEL_OUTPUT=output/rebuild` and writes to `adoption/output/rebuild/`,
which is not committed (about 3 GB; kept out of git in `.git/info/exclude`)
and is rebuilt by the chain below. A relative path is taken from
`adoption/`.

## Design in one line

Every station and both service types (`is_self`: self-service and served),
Benzina and Gasolio, 1 January–30 November 2026. The daily series are means
over the prices of a `series` (`all`, `self`, `served`, `road`, `motorway`
and the four crossed). The headline window is 28 September–31 October; the
station-level panel is on self-service prices, 1 July–31 October. The
diesel ceiling follows the excise (`adoption/config.py`).

## One-off inputs

```bash
# 1. July-November prices from MongoDB (both service types), then the
#    January-June archives, then the two in one panel
uv run python -I adoption/mongo_refresh_incremental.py \
    --from 2026-07-01 --to 2026-11-30 --replace     # data/prices_raw.parquet
# optional check of the cache against a copy of an earlier extract:
#   uv run python -I revision/v3/facts/w0b/validate_reextract.py <copy> data/prices_raw.parquet
tar -xzf data/mimit_archives/2026_1_tr.tar.gz -C <empty dir>   # then point
tar -xzf data/mimit_archives/2026_2_tr.tar.gz -C <empty dir>   # --archive-root
uv run python -I adoption/build_archive_prices.py \
    --archive-root data/mimit_archives/extracted \
    --reference data/prices_raw.parquet --out data/prices_archive.parquet
uv run python -I adoption/make_prices_full.py          # data/prices_full_2026.parquet

# 2. excise calendar from MongoDB (cached rows are verified unchanged)
uv run python -I adoption/refresh_tax.py

# 3. Eurostat HICP weights + monthly data (ECOICOP v2 CP0722 family and
#    the all-items index)
uv run python -I adoption/download_hicp.py

# 4. Brent and USD/EUR from FRED (committed CSVs; --refresh re-downloads).
#    Brent to 1 Dec 2026, USD/EUR to 23 Nov 2026; the days after the last
#    quote carry it
FUEL_OUTPUT=output/rebuild uv run python adoption/build_oil_series.py --refresh

# 5. Weekly Oil Bulletin history -> wob_weekly.csv, wob_taxes.csv in the
#    results folder, then the tax screen of the donors
FUEL_OUTPUT=output/rebuild uv run python -I adoption/build_wob_series.py
FUEL_OUTPUT=output/rebuild uv run python -I adoption/wob_tax_screen.py

# 6. daily maximum prices of Belgium and Luxembourg (raw downloads cached
#    in data/external/product_cost/; --refresh re-downloads) and the test
#    of D13 §5 on them; reads 5.
FUEL_OUTPUT=output/rebuild uv run python -I adoption/build_product_cost.py
```

## Full chain (from repository root)

```bash
# data builders (every station, both service types)
FUEL_OUTPUT=output/rebuild uv run python adoption/build_station_day.py     # effective-day panel
FUEL_OUTPUT=output/rebuild uv run python adoption/build_station_covariates.py  # all stations, tipo_impianto
FUEL_OUTPUT=output/rebuild uv run python adoption/build_fuel_daily.py      # daily series, band variant, excise_daily.csv
FUEL_OUTPUT=output/rebuild uv run python adoption/build_distances.py       # station-level window
FUEL_OUTPUT=output/rebuild uv run python adoption/build_panel.py           # adoption panel, survival input
FUEL_OUTPUT=output/rebuild uv run python adoption/build_definitions_series.py  # mechanism series
FUEL_OUTPUT=output/rebuild uv run python adoption/build_person_period.py   # hazard model input
FUEL_OUTPUT=output/rebuild uv run python -I adoption/w0b_rebuild_facts.py  # coverage tables
uv run python -I adoption/tests/test_price_arithmetic.py
```

## Counterfactual of D13, inflation contribution, Brent box

`revision/v3/memos/D13_counterfactual_prereg.md` fixes the design; the
estimators are run in `adoption/` after the full chain and the one-off
inputs 4 to 6. The outputs are `tables/cf_*.csv`, `tables/inflation_*.csv`,
`tables/brent_box_*.csv`, `figures/fig_cf_paths.png` and three `.txt`
reports in the results folder.

```bash
OUT=output/rebuild
FUEL_OUTPUT=$OUT uv run python -I adoption/wob_dating_check.py   # dating of the Bulletin: evidence
(cd adoption && env -u FUEL_COMPAT FUEL_OUTPUT=$OUT Rscript R/wob_counterfactual.R)  # about a minute
(cd adoption && env -u FUEL_COMPAT FUEL_OUTPUT=$OUT Rscript R/inflation_tables.R)
(cd adoption && env -u FUEL_COMPAT FUEL_OUTPUT=$OUT Rscript R/brent_box.R)
FUEL_OUTPUT=$OUT uv run python adoption/make_fig_cf_paths.py
(cd adoption && env -u FUEL_COMPAT FUEL_OUTPUT=$OUT Rscript ../revision/v3/w1_note_groups.R)
#   the donor groups of the Weekly Oil Bulletin note through the same
#   estimators -> revision/v3/facts/w0b/w1_note_groups.csv
# optional, a check on the solver of the synthetic DiD: the authors'
#   package is not a dependency of the paper. Installed in a library of
#   its own (outside the repository), the script compares both on 19
#   panels; without the package it exits with status 3 and prints that
#   the check was not run:
#   mkdir -p /tmp/Rlib_check
#   R_LIBS=$HOME/Rlibs R CMD INSTALL -l /tmp/Rlib_check <synthdid_*.tar.gz>
#   (cd adoption && FUEL_OUTPUT=$OUT Rscript R/wob_sdid_check.R)   # exit 0: agreement
```

`wob_dating_check.py` also writes `revision/v3/facts/w0b/w1_dating_evidence.csv`;
`build_product_cost.py` writes `revision/v3/facts/w0b/d13_product_criterion.csv`.

## Paper of record until the exhibits are moved to the new results folder

Every number in the current PDF is the second version's, reproduced from the
rebuilt extracts by the estimators of the second version run on their
own slice (self-service, roadside, extracts to 5 November; `FUEL_COMPAT=1`).
That code is frozen in `revision/v3/frozen_gate_b/` (README there) and the
regression runs in that tree, on links to the `data/` folders of the
repository; its outputs stay in that tree. The PDF is built from
`adoption/output/`, which holds the outputs of the same design. The
regression was last run on 5 December 2026, after the FRED refresh:

```bash
Rscript revision/v3/gate_b_regression.R
#   verifies revision/v3/frozen_gate_b/SHA256SUMS, runs the builders and
#   estimators of that design there, then the comparison with
#   revision/v3/baseline_v2/: "45 files compared, 0 differ unexpectedly,
#   8 as listed, 6 not produced by the chain" (revision/v3/facts/00_reproduce_v2.md;
#   run record revision/v3/facts/w0b/compat/gate_b_regression_run.txt)

cd adoption && pdflatex -interaction=nonstopmode paper && biber paper \
    && pdflatex -interaction=nonstopmode paper && pdflatex -interaction=nonstopmode paper
cd .. && uv run python -I revision/check_numbers.py      # numeric gate, exit 0
uv run python -I revision/check_references.py            # Crossref, cached
```

## Redirected and compat runs

`FUEL_OUTPUT=<folder>` sends the output of every script that imports
`adoption/config.py` to that folder (a relative path is taken from
`adoption/`): the builders, the exhibit generators and the number registry
read and write there. `analysis_decomposition.py` and
`build_definitions_series.py` write to `revision/` in any case.

`FUEL_COMPAT=1` makes the builders produce the second version's slice in
its file layout. It exists for `gate_b_regression.R`, which runs it on the
frozen copy of `revision/v3/frozen_gate_b/`; it is not an analysis option.

## Tests

`cd adoption && uv run python -I tests/test_price_arithmetic.py`: the price,
tax and ceiling arithmetic; the effective-price reconstruction; the daily
series (the pooled mean is the count-weighted mean of the service types);
the band variant; the archive reader; the stack of the two extracts; the
number registry and the helpers of the numeric gate.
