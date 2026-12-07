# adoption/ — the paper's pipeline

*Persuasion at the pump: Italy's voluntary fuel price cap of 2026.* What the
cap lowered pump prices by, against a counterfactual built from the euro-area
countries of the Weekly Oil Bulletin; what that contributed to measured
inflation; and who moved: the companies' timing, the adoption of the ceiling
by the roadside stations and the role of local competition. Feeds `paper.tex`
→ `paper.pdf`.

The run book is `revision/reproduction_instructions.md`. Variable
definitions are in `revision/data_dictionary.md`, the data lineage in
`revision/data_lineage.md`, the decisions in `revision/decision_log.md`.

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
- **Cutoffs.** Petrol 2.000 throughout; diesel 2.200, moved by 1.22 times
  every change of the excise from its level on the cap date (622.90 euro
  per 1,000 litres). A station is below the cutoff at a price strictly
  lower than it.
- **Windows.** The headline window is 28 September–31 October; the
  extended window adds November, to 30 November, and is estimated on its
  own data. The station-level layer is built over both windows on the
  self-service prices of every station; the files of the extended window
  carry `_extended`. The station-level models are estimated on the roadside
  stations; the motorway stations enter the means of the prices.
- **External inputs** (`data/external/`). Brent and USD/EUR (FRED), the
  Weekly Oil Bulletin history (prices and taxes by country and week, with
  the methodological note of each country), the daily maximum prices of
  Belgium and Luxembourg (FPS Economy via Statbel; STATEC), Eurostat HICP
  weights and indices.
- **Counterfactual.** Italy's mean of every price, net of the excise in
  force on each day, against the net prices of the other euro-area
  countries of the Weekly Oil Bulletin: difference-in-differences on net
  prices as the point estimate, synthetic difference-in-differences over
  the same grid of cells (estimator, pre-period, timing of the Bulletin,
  donors), on two panels (all countries: the main text; five selected
  countries, with and without Ireland, and eight: the appendix). The
  pre-specification is `revision/v3/memos/D13_counterfactual_prereg.md`.
  The Brent model is a box of the appendix: an ARDL on the pooled series
  with a backtest before the cap. The contribution to inflation is a
  price-updated weight times the gap on the reference days 1, 11 and 21 of
  the month: October month on month and year on year, November, and the
  change since September.

## Chain

Run from the repository root unless stated; the complete command list with
the one-off inputs is in `revision/reproduction_instructions.md`.

```
uv run python adoption/build_station_day.py          # effective prices, cutoffs
uv run python adoption/build_station_covariates.py   # geography, chain size
uv run python adoption/build_fuel_daily.py           # daily series, band variant, excise by day
uv run python adoption/build_distances.py            # distances to the other stations
uv run python adoption/build_panel.py                # adoption panel, survival input
uv run python adoption/build_person_period.py        # hazard model input
(cd adoption && Rscript R/wob_counterfactual.R)      # counterfactual: grid, paths, inference
(cd adoption && Rscript R/inflation_tables.R)        # monthly, annual, November effects
(cd adoption && Rscript R/brent_box.R)               # Brent model, appendix box
uv run python adoption/make_fig_cf_paths.py          # the no-cap paths, one figure
uv run python adoption/build_brand_series.py         # prices by brand group, day and week
(cd adoption && Rscript R/persistence_november.R)    # persistence, excise pass-through, timing
uv run python adoption/make_fig_persistence.py       # the persistence figure
(cd adoption && Rscript ../revision/v3/w2_crash_lag.R)  # Italy in the falls of the net price since 2010
uv run python adoption/make_fig_fall.py              # the figure of section 8
uv run python adoption/make_fig_prices.py            # Figure 1
uv run python adoption/build_exposure.py             # local exposure, shared definitions
(cd adoption && Rscript R/exposure_prices.R)         # exposure regressions
(cd adoption && Rscript R/station_models.R)          # the models of the appendix
(cd adoption && Rscript R/hazard_periods.R)          # the model of the main text
(cd adoption && Rscript ../revision/v3/w6_station_checks.R)   # units, proportional hazards
uv run python adoption/appendix_station_facts.py     # histograms, event study, pass-through, modes
uv run python adoption/make_fig_appendix.py          # the three figures of appendix E
(cd adoption && Rscript ../revision/v3/w6_diesel_alternative.R)  # needs the folder below
(cd adoption && uv run python -I make_paper_tables.py)   # the four files of generated tables
(cd adoption && uv run python -I make_numbers_tex.py)    # paper_numbers.tex, from the registry
(cd adoption && pdflatex -interaction=nonstopmode paper && biber paper \
    && pdflatex -interaction=nonstopmode paper && pdflatex -interaction=nonstopmode paper)
```

The alternative diesel cutoff of the appendix (2.250 from 23 October on
every day on which the rule gives 2.261) is built in a results folder of
its own, from `adoption/`, with the station-level layer and the exposure
regressions only:

```
cd adoption
for s in build_station_day.py build_station_covariates.py build_distances.py \
         build_panel.py build_person_period.py build_exposure.py; do
  FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 uv run python $s
done
FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 Rscript R/exposure_prices.R
FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 Rscript R/station_models.R
FUEL_OUTPUT=output/alt_diesel_250 FUEL_DIESEL_ALT=1 Rscript R/hazard_periods.R
Rscript ../revision/v3/w6_diesel_alternative.R
```

Every number quoted in the paper is a macro of `paper_numbers.tex`, written
by `make_numbers_tex.py` from the registry (`paper_numbers.py`), which reads
the outputs of the chain. The tables read the same outputs
(`make_paper_tables.py` → `paper_tables_main.tex`, `paper_tables_app_a.tex`,
`paper_tables_app_f.tex`, `paper_tables_app_g.tex`). The numeric gate
(`revision/check_numbers.py`) recomputes the numbers by a second route,
checks that every macro is defined and used and that no registered number
is typed in the text, and that the files and labels the paper relies on
exist. References are checked against Crossref, DataCite or by resolution
(`revision/check_references.py`).

```
uv run python -I revision/check_numbers.py
uv run python -I revision/check_references.py
```

## Layout

- `config.py` — paths, windows, cutoffs, the service and station series.
- `mongo_refresh_incremental.py`, `build_archive_prices.py`,
  `make_prices_full.py`, `refresh_tax.py` — the price and excise inputs.
- `build_oil_series.py` — Brent and USD/EUR, euro per barrel.
- `download_hicp.py` — Eurostat weights and indices.
- `build_wob_series.py` — Weekly Oil Bulletin prices and taxes;
  `wob_tax_screen.py`, `wob_dating_check.py` — the tax screen of the
  donors and the evidence on the days its values cover.
- `build_product_cost.py` — daily maximum prices of Belgium and
  Luxembourg, and the test fixed for them in D13.
- `crs.py` — CRS harmonization (WGS84 storage, EPSG:3035 metric work).
- `build_station_day.py` — the effective station-day panel.
- `build_station_covariates.py`, `build_distances.py`, `build_panel.py`,
  `build_person_period.py` — the station-level layer.
- `build_fuel_daily.py` — daily series, band variant, excise by day.
- `build_brand_series.py` — self-service prices by brand group and station
  type, by day and by week, with the share at the cutoff.
- `build_exposure.py` — the local exposure of a station to the announcing
  brands, the inputs of the exposure regressions, and the station-level
  definitions of `config.py` written for the R scripts.
- `w0b_rebuild_facts.py` — the coverage tables of the rebuilt data.
- `R/` — `wob_sdid.R` (synthetic difference-in-differences, the published
  algorithm in own code; `wob_sdid_check.R` compares it with the authors'
  package when that is installed in a library of its own),
  `wob_counterfactual.R` (the grid of cells, the daily paths, the strata,
  the band variant, leave-one-out, placebo countries, placebo dates),
  `inflation_tables.R` (the contribution to the monthly and annual rate,
  the November and cumulative effects, the official rates as validation),
  `brent_box.R` (the Brent model of the appendix box; it sources the
  machinery of `analysis_ardl.R` without running it),
  `persistence_november.R` (the weekly table by brand group, the excise
  steps and their pass-through, company timing), `exposure_prices.R` (the
  price response of a station to its local exposure to the announcing
  brands), `station_data.R` (the data of the station-level models, sourced
  by the three scripts that estimate and check them), `station_models.R`
  (the Cox model, the discrete-time hazard with day fixed effects and the
  price-level regression of the appendix), `hazard_periods.R` (the model
  of the main text: one coefficient over the window, or one for October
  and one for November).
- `revision/v3/*.R` — the comparison with the donor groups of the Weekly
  Oil Bulletin note, the falls of the net price since 2010, the tables of
  the memos, the units and the test of proportional hazards, the
  alternative diesel cutoff.
- `appendix_station_facts.py` — the stations at each price by brand group,
  the event study, the pass-through of 28 October with its interval, the
  most frequent diesel price by brand group and day.
- `make_fig_*.py` — the figures; `make_paper_tables.py` — the tables;
  `paper_numbers.py`, `make_numbers_tex.py` — the number registry.
- `tests/test_price_arithmetic.py` — the tests.
- `literature/` — `references.bib`.
- `paper.tex`, `paper_numbers.tex`, `paper_tables_main.tex`,
  `paper_tables_app_a.tex`, `paper_tables_app_f.tex`,
  `paper_tables_app_g.tex` — the paper, its numbers and its tables.

Scripts kept in the folder that the paper does not run: in Python,
`analysis_decomposition.py`, `build_definitions_series.py`,
`revision_analysis.py`, `make_counterfactual_figs.py`, `make_fig1_v2.py`,
`make_figs_update.py`, `make_hist.py`, `make_maps.py`, `make_v2_maps.py`,
`make_paper_v2_figs.py`, `make_paper_v2_tables.py`, `make_report_figs.py`,
`make_sec57_figs.py`, `make_tables.py`, `make_tables_cf.py`; in R,
`analysis_hazard_discrete.R`, `analysis_panel.R`, `analysis_survival.R`,
`ecm_bounds.R`, `revision_samples.R`, `spec_robustness.R`,
`uncertainty_ardl.R`. `w0_facts.py` is the record of the verification
sprint and imports `analysis_decomposition.py`.

## Tests

```
cd adoption && uv run python -I tests/test_price_arithmetic.py
```

The price, tax and cutoff arithmetic; the effective-price reconstruction;
the daily series (the pooled mean is the count-weighted mean of the
service types); the band variant; the archive reader; the stack of the two
extracts; the number registry (the relations among the numbers the paper
quotes: the reductions sum over the fuels, the ranges contain the
estimates, a gap is the difference of the prices) and the helpers of the
numeric gate.

## Environment variables

`FUEL_OUTPUT=<folder>` redirects every script that imports `config.py` to
another results folder. `FUEL_DIESEL_ALT=1` selects the alternative diesel
cutoff of the appendix and is run with another `FUEL_OUTPUT`.
`FUEL_COMPAT=1` produces the layout read by
`revision/v3/gate_b_regression.R` only.
