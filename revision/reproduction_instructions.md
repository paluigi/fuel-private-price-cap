# Reproduction instructions — revised paper (v3)

Branch `revision/v3-reviews`. Seed 20260928. R packages in `~/Rlibs`
(survival, data.table, fixest, sandwich, lmtest, zoo, ARDL). Python via
`uv` (locked environment; `fastexcel` reads the Weekly Oil Bulletin
workbook). Data sources: MIMIT archives in `data/mimit_archives/` (tars),
the MongoDB `fuels` database (`prices`, `stations`, `tax`; `MONGO_URI` in
`.env`), FRED CSVs, the Weekly Oil Bulletin workbook, the methodological
note of each country and the Belgian and Luxembourg maximum prices in
`data/external/`.

**Results folder.** `adoption/output/` is the results folder: every
script of the chain writes there (about 3 GB; the tables, the reports and
the figures that the paper quotes are committed, the derived panels are
ignored by `adoption/.gitignore`). It is rebuilt by the chain below. The
station-level layer is built a second time, under the alternative diesel
cutoff of the appendix, in `adoption/output/alt_diesel_250/` (about 3 GB,
regenerable; its small tables are committed).

The decisions that fix the design are in `revision/decision_log.md`
(D13 to D17); the pre-specification of the counterfactual is
`revision/v3/memos/D13_counterfactual_prereg.md`.

## Design in one line

Every station and both service types (`is_self`: self-service and served),
Benzina and Gasolio, 1 January–30 November 2026. The daily series are means
over the prices of a `series` (`all`, `self`, `served`, `road`, `motorway`
and the four crossed); `all` is the Italian series of the counterfactual
and of the prices. The headline window is 28 September–31 October; the
extended window runs to 30 November and is estimated on its own data. The
station-level layer is built on self-service prices, 1 July–31 October and
to 30 November; its models are estimated on the roadside stations. The
cutoffs follow the excise (`adoption/config.py`).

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

# 2. excise calendar from MongoDB (cached rows are verified unchanged). Its
#    origin is the customs agency, which publishes the national rates
#    (https://www.adm.gov.it/portale/aliquote-accisa-nazionali); the
#    calendar is not compared with the tables of the agency (D17)
uv run python -I adoption/refresh_tax.py

# 3. Eurostat HICP weights + monthly data (ECOICOP v2 CP0722 family and
#    the all-items index)
uv run python -I adoption/download_hicp.py

# 4. Brent and USD/EUR from FRED (committed CSVs; --refresh re-downloads).
#    Brent to 1 Dec 2026, USD/EUR to 23 Nov 2026; the days after the last
#    quote carry it
uv run python adoption/build_oil_series.py --refresh

# 5. Weekly Oil Bulletin history -> wob_weekly.csv, wob_taxes.csv in the
#    results folder, then the tax screen of the donors
uv run python -I adoption/build_wob_series.py
uv run python -I adoption/wob_tax_screen.py

# 6. daily maximum prices of Belgium and Luxembourg (raw downloads cached
#    in data/external/product_cost/; --refresh re-downloads) and the test
#    of D13 §5 on them; reads 5.
uv run python -I adoption/build_product_cost.py
```

The methodological notes of the Bulletin, one per country, are stored as
downloaded in `data/external/wob_methods/` and transcribed in
`revision/v3/sources/wob_reference_period.csv`
(`revision/v3/sources/wob_methodology.md`). The dated sources of the
institutional section are in `revision/v3/sources/announcements.md`.

## Full chain: the data layers (from repository root)

```bash
# data builders (every station, both service types)
uv run python adoption/build_station_day.py          # effective-day panel, cutoffs
uv run python adoption/build_station_covariates.py  # all stations, tipo_impianto
uv run python adoption/build_fuel_daily.py           # daily series, band variant, excise_daily.csv
uv run python adoption/build_distances.py            # distances to the other stations
uv run python adoption/build_panel.py                # adoption panel, survival input
uv run python adoption/build_person_period.py        # hazard model input
uv run python -I adoption/w0b_rebuild_facts.py       # coverage tables
uv run python -I adoption/tests/test_price_arithmetic.py
```

## Counterfactual of D13, inflation contribution, Brent box

`revision/v3/memos/D13_counterfactual_prereg.md` fixes the design; the
estimators are run in `adoption/` after the full chain and the one-off
inputs 4 to 6. The outputs are `tables/cf_*.csv`, `tables/inflation_*.csv`,
`tables/brent_box_*.csv`, `figures/fig_cf_paths.png` and three `.txt`
reports in the results folder.

```bash
uv run python -I adoption/wob_dating_check.py   # dating of the Bulletin: evidence
(cd adoption && Rscript R/wob_counterfactual.R)     # about a minute
(cd adoption && Rscript R/inflation_tables.R)
(cd adoption && Rscript R/brent_box.R)
uv run python adoption/make_fig_cf_paths.py
(cd adoption && Rscript ../revision/v3/w1_note_groups.R)
#   the donor groups of the Weekly Oil Bulletin note through the same
#   estimators -> revision/v3/facts/w0b/w1_note_groups.csv
# optional, a check on the solver of the synthetic DiD: the authors'
#   package is not a dependency of the paper. Installed in a library of
#   its own (outside the repository), the script compares both on 19
#   panels; without the package it exits with status 3 and prints that
#   the check was not run:
#   mkdir -p /tmp/Rlib_check
#   R_LIBS=$HOME/Rlibs R CMD INSTALL -l /tmp/Rlib_check <synthdid_*.tar.gz>
#   (cd adoption && Rscript R/wob_sdid_check.R)   # exit 0: agreement
```

`wob_dating_check.py` also writes `revision/v3/facts/w0b/w1_dating_evidence.csv`;
`build_product_cost.py` writes `revision/v3/facts/w0b/d13_product_criterion.csv`.

## Extended window to 30 November (W2)

`R/inflation_tables.R` above already writes the November effect and the
cumulative effect (`tables/inflation_november.csv`,
`tables/inflation_range_november.csv`). The persistence by brand group, the
pass-through of the excise steps, the fall of the net price under the cap
and the figures of sections 4 and 8 follow:

```bash
uv run python adoption/build_brand_series.py                # about two minutes
(cd adoption && Rscript R/persistence_november.R)
uv run python adoption/make_fig_persistence.py
uv run python adoption/make_fig_prices.py                   # Figure 1
(cd adoption && Rscript ../revision/v3/w2_crash_lag.R)
#   Italy against the donors in past falls of the net price, and the
#   paths of the falls for the figure
#   -> revision/v3/facts/w2_crash_lag*.csv, w2_fall_paths.csv
uv run python adoption/make_fig_fall.py
(cd adoption && Rscript ../revision/v3/w2_tables.R)
#   the tables of the memo, printed from the outputs
#   -> revision/v3/facts/w2_memo_tables.md
```

Outputs in the results folder: `tables/brand_day_prices.csv`,
`tables/brand_week_prices.csv`, `tables/persistence_weekly.csv`,
`tables/excise_steps.csv`, `tables/pass_through_steps.csv`,
`tables/company_timing.csv`, `persistence_november.txt`,
`figures/fig_persistence.png`, `figures/fig_prices.png`,
`figures/fig_fall.png`.

## Station level (W5, W6)

The station-level layer of the full chain (`tables/adoption_panel*.parquet`,
`tables/survival_input*.csv`, `tables/adoption_person_period*.csv`) is the
input. The definitions the R scripts share are written with the exposure;
`R/station_data.R` keeps the roadside stations for the models.

```bash
uv run python adoption/build_exposure.py       # exposure, regression inputs, shared definitions
(cd adoption && Rscript R/exposure_prices.R)   # exposure regressions, both windows: about a minute
(cd adoption && Rscript R/station_models.R)    # Cox model, discrete-time hazard, price level: about a minute
(cd adoption && Rscript R/hazard_periods.R)    # the model of the main text: about a minute
(cd adoption && Rscript ../revision/v3/w6_station_checks.R)
#   the units of the models and the test of the proportional-hazards assumption
#   -> revision/v3/facts/w6_units.csv, w6_cox_ph.csv, w6_station_checks.md
uv run python adoption/appendix_station_facts.py   # about a minute
#   -> tables/hist_brand.csv, event_study.csv, pass_through_interval.csv,
#      diesel_mode_by_brand.csv, appendix_station_facts.txt
uv run python adoption/make_fig_appendix.py     # the three figures of appendix E
(cd adoption && Rscript ../revision/v3/w5_appendix_facts.R)
#   operator proxy, served minus self-service, read by the paper (section 4.1,
#   Table 22, Table 23) -> revision/v3/facts/w5_operator_proxy.csv, w5_served_margin.csv
```

The alternative diesel cutoff of the appendix (D15 point 6: 2.250, instead
of 2.261, on every day from 23 October on which the rule gives 2.261) is
built on a results folder of its own, on the station-level layer and the
exposure only, then compared:

```bash
cd adoption
for s in build_station_day.py build_station_covariates.py build_distances.py \
         build_panel.py build_person_period.py build_exposure.py; do
  FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 uv run python $s
done
FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 Rscript R/exposure_prices.R
FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 Rscript R/station_models.R
FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 Rscript R/hazard_periods.R
Rscript ../revision/v3/w6_diesel_alternative.R
#   -> revision/v3/facts/w6_diesel_alternative.csv, w6_diesel_alternative.md
```

The tables of the Gate D memo, not read by the paper:

```bash
(cd adoption && Rscript ../revision/v3/w5_tables.R)
#   the tables of the W5 memo -> revision/v3/facts/w5_memo_tables.md
(cd adoption && Rscript ../revision/v3/w5_ph_check.R)
#   units, proportional hazards, one coefficient per period, on every
#   station (the check made before the models were moved to the roadside
#   stations) -> revision/v3/facts/w5_cox_ph_tables.md
```

Outputs in the results folder: `tables/station_definitions.csv`,
`tables/station_groups.csv`, `tables/station_exposure.parquet`,
`tables/exposure_prices*.csv`, `tables/exposure_results.csv`,
`tables/station_models.csv`, `tables/hazard_periods.csv`,
`tables/hazard_periods_tests.csv`, `tables/hist_brand.csv`,
`tables/event_study.csv`, `tables/pass_through_interval.csv`,
`tables/diesel_mode_by_brand.csv`, `exposure_prices.txt`,
`station_models.txt`, `hazard_periods.txt`, `appendix_station_facts.txt`.

## The paper: tables, numbers, PDF, checks

```bash
cd adoption
uv run python -I make_paper_tables.py    # paper_tables_main.tex, paper_tables_app_{a,f,g}.tex
uv run python -I make_numbers_tex.py     # paper_numbers.tex: one macro per number
rm -f paper.aux paper.bcf paper.run.xml
pdflatex -interaction=nonstopmode paper && biber paper \
    && pdflatex -interaction=nonstopmode paper && pdflatex -interaction=nonstopmode paper
cd .. && uv run python -I revision/check_numbers.py      # numeric gate, exit 0
uv run python -I revision/check_references.py            # Crossref, DataCite, cached
```

`make_paper_tables.py` and `make_numbers_tex.py` read the registry
`adoption/paper_numbers.py`; nothing quoted in the paper is typed by hand.
`revision/check_references.py` also counts the entries cited: every entry
of `adoption/literature/references.bib` is cited in `paper.tex`.
The scripts of the figures are run without `-I`, from the repository root,
as above. The gate recomputes the headline numbers by a second route,
compares the file of numbers with the registry, checks that every macro is
defined and used, that no registered number is typed in the text and that
the files and labels the paper relies on exist; the reference check
compares every entry with a DOI with Crossref or DataCite, or checks that
the DOI resolves (`revision/v3/facts/crossref_report.csv`).

State on 7 December 2026, after D17: 41 pages, the main text to page 20;
the numeric gate passes (265 numbers); the reference check passes
(39 entries, 29 with a DOI, all cited); ruff and black are clean on
the scripts of the exhibits, the registry, the gate and the reference
check; all price-arithmetic tests pass (last run 6 December; the
scripts they cover have not changed since). The chain was not run again
from a clean checkout on 7 December: only the text, the bibliography and
the records changed that day.

## Regression of the second version (a record)

Every number of the second version is reproduced from the rebuilt extracts
by the estimators of the second version run on their own slice
(self-service, roadside, extracts to 5 November; `FUEL_COMPAT=1`). That
code is frozen in `revision/v3/frozen_gate_b/` (README there) and the
regression runs in that tree, on links to the `data/` folders of the
repository; its outputs stay in that tree. In the working tree the
generated tables of the second version are kept as they were committed
(`030a4fa`); `adoption/paper_numbers.tex` is regenerated by the registry
of the third version and no longer serves them. The regression was last
run on 5 December 2026:

```bash
Rscript revision/v3/gate_b_regression.R
#   verifies revision/v3/frozen_gate_b/SHA256SUMS, runs the builders and
#   estimators of that design there, then the comparison with
#   revision/v3/baseline_v2/: "45 files compared, 0 differ unexpectedly,
#   8 as listed, 6 not produced by the chain" (revision/v3/facts/00_reproduce_v2.md;
#   run record revision/v3/facts/w0b/compat/gate_b_regression_run.txt)
```

## Redirected and compat runs

`FUEL_OUTPUT=<folder>` sends the output of every script that imports
`adoption/config.py` to that folder (a relative path is taken from
`adoption/`): the builders, the estimators and the exhibit generators read
and write there. The scripts of the chain need neither variable.

`FUEL_DIESEL_ALT=1` selects the alternative diesel cutoff of the appendix;
it is run with another `FUEL_OUTPUT` (the station-level layer and the
exposure are the only results the cutoff enters).

`FUEL_COMPAT=1` makes the builders produce the second version's slice in
its file layout. It exists for `gate_b_regression.R`, which runs it on the
frozen copy of `revision/v3/frozen_gate_b/`; it is not an analysis option.

## Tests

`cd adoption && uv run python -I tests/test_price_arithmetic.py`: the price,
tax and cutoff arithmetic; the effective-price reconstruction; the daily
series (the pooled mean is the count-weighted mean of the service types);
the band variant; the archive reader; the stack of the two extracts; the
number registry (the relations among the numbers the paper quotes) and the
helpers of the numeric gate.
