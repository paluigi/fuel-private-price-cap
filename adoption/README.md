# adoption/ — the paper's pipeline

Station-level study of the price cap that Agip Eni announced on 25 September
2026, in force from 28 September (petrol 1.99 and diesel 2.19 euro per
litre): who followed and how fast, what pump prices would have been without
the cap, and the contribution to measured inflation. Feeds `paper.tex` →
`paper.pdf`.

The run book is `revision/reproduction_instructions.md`. Variable
definitions are in `revision/data_dictionary.md`, the data lineage in
`revision/data_lineage.md`.

## Data

- **Prices.** One row per extract date, station, fuel and service type
  (`is_self`: self-service or served), petrol and diesel, 1 January–30
  November 2026. January–June come from the MIMIT archives, July–November
  from the MongoDB cache; both service types are in both.
- **Effective price.** The price in force of a station, fuel and service
  type on day D is its last communication (`dtComu`) on or before D. The
  analysis is on effective prices; extract means are kept as a measurement
  comparison.
- **Daily series** (`output/tables/fuel_daily_prices.csv`). One row per
  day, fuel and `series`: `all` (every price, weighed by the number of
  prices), `self`, `served`, `road`, `motorway`, and the four crossed.
  `fuel_daily_band.csv` holds the band variant (prices further than 25 per
  cent from their province × fuel × service × day mean left out).
- **Ceilings.** Petrol 2.000 throughout; diesel 2.200, moved by 1.22 times
  every change of the excise from its level on the cap date (622.90 euro
  per 1,000 litres). Compliance is strict: a price below the ceiling.
- **Windows.** Headline window 28 September–31 October; data to 30
  November (extended analysis); station-level panel on self-service prices
  of every station, roadside and motorway, 1 July–31 October and, in
  files with the suffix `_extended`, 1 July–30 November.
- **External inputs** (`data/external/`). Brent and USD/EUR (FRED), the
  Weekly Oil Bulletin history (prices and taxes by country and week), the
  daily maximum prices of Belgium and Luxembourg (FPS Economy via Statbel;
  STATEC), Eurostat HICP weights and indices.
- **Counterfactual.** Italy's pooled net price against the euro-area
  countries of the Weekly Oil Bulletin: difference-in-differences on net
  prices as the point estimate, synthetic difference-in-differences over
  the same grid, on two panels (the five selected countries, with and
  without Ireland; all nineteen other countries). The Brent model of the
  appendix box is an ARDL on the pooled series with a backtest before the
  cap. The inflation contribution is a price-updated weight times the gap
  on the reference days 1, 11 and 21 of the month.

## Chain

Run from the repository root unless stated; the complete command list with
the one-off inputs is in `revision/reproduction_instructions.md`.

```
uv run python adoption/build_station_day.py          # effective prices
uv run python adoption/build_station_covariates.py   # geography, chain size
uv run python adoption/build_fuel_daily.py           # daily series, band variant, excise by day
uv run python adoption/build_distances.py            # distances to competitors
uv run python adoption/build_panel.py                # panel, survival input
uv run python adoption/build_definitions_series.py   # mechanism series
uv run python adoption/build_person_period.py        # hazard model input
Rscript adoption/R/*.R                               # cwd: see the run book
(cd adoption && Rscript R/wob_counterfactual.R)      # counterfactual: grid, paths, inference
(cd adoption && Rscript R/inflation_tables.R)        # monthly, annual, November effects
(cd adoption && Rscript R/brent_box.R)               # Brent model, appendix box
uv run python adoption/make_fig_cf_paths.py          # the no-cap paths, one figure
uv run python adoption/build_brand_series.py         # prices by brand group, day and week
(cd adoption && Rscript R/persistence_november.R)    # persistence, excise pass-through, timing
uv run python adoption/make_fig_persistence.py       # the persistence figure
uv run python adoption/build_exposure.py             # local exposure, shared definitions
(cd adoption && Rscript R/exposure_prices.R)         # exposure regressions
(cd adoption && Rscript R/station_models.R)          # duration models, price level
uv run python adoption/analysis_decomposition.py     # revision/*.csv tables
uv run python adoption/make_*.py                     # figures and tables
(cd adoption && pdflatex -interaction=nonstopmode paper && biber paper \
    && pdflatex -interaction=nonstopmode paper && pdflatex -interaction=nonstopmode paper)
```

Every number quoted in the paper comes from `paper_numbers.tex`, written
by `make_numbers_tex.py` from the pipeline outputs; the numeric gate
(`revision/check_numbers.py`) recomputes them by a second route and rejects
a typed literal. References are checked against Crossref
(`revision/check_references.py`).

## Layout

- `config.py` — paths, windows, ceilings, the service and station series.
- `mongo_refresh_incremental.py`, `build_archive_prices.py`,
  `make_prices_full.py`, `refresh_tax.py` — the price and excise inputs.
- `build_oil_series.py` — Brent and USD/EUR, euro per barrel.
- `build_wob_series.py` — Weekly Oil Bulletin prices and taxes.
- `build_product_cost.py` — daily maximum prices of Belgium and Luxembourg.
- `wob_dating_check.py` — which days the Bulletin's weekly values cover.
- `crs.py` — CRS harmonization (WGS84 storage, EPSG:3035 metric work).
- `build_station_day.py` — the effective station-day panel.
- `build_station_covariates.py`, `build_distances.py`, `build_panel.py`,
  `build_person_period.py` — the station-level layer.
- `build_fuel_daily.py`, `build_definitions_series.py` — daily series.
- `build_brand_series.py` — self-service prices by brand group and station
  type, by day and by week, with the share at the ceiling.
- `build_exposure.py` — the local exposure of a station to the announcing
  brands, the inputs of the exposure regressions, and the station-level
  definitions of `config.py` written for the R scripts.
- `w0b_rebuild_facts.py`, `wob_tax_screen.py` — coverage tables, tax screen.
- `R/` — `wob_sdid.R` (synthetic difference-in-differences, the published
  algorithm in own code; `wob_sdid_check.R` compares it with the authors'
  package when that is installed in a library of its own),
  `wob_counterfactual.R` (the grid of cells, the daily paths, the strata,
  the band variant, leave-one-out, placebo countries, placebo dates),
  `inflation_tables.R` (the contribution to the monthly and annual rate,
  the November and cumulative effects, the official rates as validation),
  `brent_box.R` (the Brent model of the appendix box),
  `persistence_november.R` (the weekly table by brand group, the excise
  steps and their pass-through, company timing), `exposure_prices.R` (the
  price response of a station to its local exposure to the announcing
  brands), `station_models.R` (the duration models and the price-level
  regression on both windows), `analysis_survival.R` (Cox models),
  `analysis_panel.R` (event study), `revision_samples.R` (Cox and LPM by sample),
  `analysis_ardl.R` (Brent model, backtest, inflation table), `spec_robustness.R`,
  `uncertainty_ardl.R` (origins, bootstrap bands), `ecm_bounds.R`,
  `analysis_hazard_discrete.R`.
- `revision_analysis.py`, `analysis_decomposition.py`, `make_*.py` —
  exhibits and their inputs.
- `paper_numbers.py`, `make_numbers_tex.py` — the number registry.
- `tests/test_price_arithmetic.py` — the tests.
- `literature/` — `references.bib`.
- `paper.tex`, `paper_v2_*.tex`, `paper_tables*.tex` — the paper and its
  generated tables.

## Tests

```
cd adoption && uv run python -I tests/test_price_arithmetic.py
```

The price, tax and ceiling arithmetic; the effective-price reconstruction;
the daily series (the pooled mean is the count-weighted mean of the
service types; a station without a registry row); the band variant; the
archive reader; the stack of the two extracts; the number registry and the
helpers of the numeric gate.

## Environment variables

`FUEL_OUTPUT=<folder>` redirects every script that imports `config.py` to
another results folder. `FUEL_COMPAT=1` produces the layout read by
`revision/v3/gate_b_regression.R` only.
