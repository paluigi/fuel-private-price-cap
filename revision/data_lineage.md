# Data lineage — from MIMIT source files to analysis series

## Source layers

| Layer | Content | Coverage | Path |
|---|---|---|---|
| MIMIT official archives | daily `prezzo_alle_8-YYYYMMDD.csv`, pipe-separated, one row per station × fuel × service type, Benzina and Gasolio kept | 2026-01-01 → 2026-06-30 (181 files, no gaps; 12,360,823 rows) | `data/mimit_archives/extracted/2026_{1,2}_*/` (from the tars) → `data/prices_archive.parquet` (`adoption/build_archive_prices.py`) |
| MongoDB `fuels.prices` cache | the same MIMIT rows, Benzina and Gasolio, both service types | 2026-07-01 → 2026-11-30 (151 extract days; 10,323,259 rows, 22,044 stations) | `data/prices_raw.parquet` (`adoption/mongo_refresh_incremental.py`) |
| Combined panel | archive + cache, identical schema: `id_impianto, date, fuel, is_self, prezzo, dt_comu` | 2026-01-01 → 2026-11-30, 22,684,082 rows, 332 extract days, 22,888 stations | `data/prices_full_2026.parquet` (`adoption/make_prices_full.py`) |
| Weekly anagrafica snapshots | gestore/bandiera/tipo_impianto/provincia/lat-lon per station per week | 2026-03-10 → 2026-11-02 (35 snapshots, 24,773 stations; 551 motorway, 24,222 roadside on the last one) | `data/stations.parquet` |
| Excise calendar | application_date + EUR/1000 l rates | 2005-02-21 → 2026-11-24 (63 changes) | `data/tax.parquet` (`adoption/refresh_tax.py`, from `fuels.tax`); origin of the rates: the national excise rates published by the customs agency (`https://www.adm.gov.it/portale/aliquote-accisa-nazionali`), parsed for the earlier periods (D17) |
| Brent + USD/EUR | FRED `DCOILBRENTEU`, `DEXUSEU` → `brent_eur = USD/bbl ÷ USD/EUR`, calendar-day forward-fill | 1987-05-20 → 2026-12-01 (Brent), 1999-01-04 → 2026-11-23 (USD/EUR); the days after the last quote carry it | `data/external/*.csv` → `output/tables/oil_fx_daily_ffill.csv` (`adoption/build_oil_series.py`) |
| Weekly Oil Bulletin | pump prices with and without taxes by country and week, excise duties and VAT | Mondays 2005-01-03 → 2026-11-30 | `data/external/Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx` → `output/tables/wob_weekly.csv`, `wob_taxes.csv` (`adoption/build_wob_series.py`) |
| Maximum prices of Belgium and Luxembourg | gross maximum pump price in force on every day of 2026 (Belgium: the FPS Economy official rate, E10 petrol and B7 diesel; Luxembourg: the maxima recorded by STATEC) | 2026-01-01 → 2026-11-30, no day without a price | `data/external/product_cost/*.csv` → `output/tables/product_cost_daily.csv` (`adoption/build_product_cost.py`) |
| Eurostat HICP | item weights (flow `prc_hicp_iw`) and monthly index and rates of change (flow `prc_hicp_minr`) for ECOICOP v2 class CP0722 + children, plus the all-items index (COICOP CP00, coded `TOTAL`, item `all`) used to move the December weights to the reference month | weights 2026; monthly 2025-01 → 2026-10, all-items to 2026-11 (I25, RCH_A, RCH_M only) | `data/external/eurostat_prc_hicp_{iw,minr}_IT.json` → `eurostat_hicp_weights_2026.csv`, `eurostat_hicp_monthly.csv` (`adoption/download_hicp.py`) |

`is_self` is `True` for the self-service price of a station and `False` for
the served one. The two price extracts share one convention by construction:
the archive builder drops placeholder prices (null, ≤ 0 or > 5 EUR/l: 143
rows, 5 stations, e.g. the 8.888 test rows) and fails on a schema mismatch
against the cache, which holds none. 96.2 per cent of the archive's stations
also report in the cache (620 stations of the cache do not appear in the
archive). The cache was re-extracted on 5 December 2026; its self-service rows to
5 November coincide, row for row, with those of the extract built
incrementally until 6 November (5,115,727 rows:
`revision/v3/facts/w0b/validate_reextract.txt`).

## Timing semantics (the core measurement point)

- Each MIMIT file dated D is published on D and refers to prices **in force at
  08:00 on D−1**; a row's `dtComu` field is the operator's communication
  timestamp (when the price was last set).
- A raw extract therefore mixes prices communicated at very different times;
  on high-churn days (cap day, post-excise days, 1 Oct) the extract mean is
  biased relative to prices actually in force on any given day.
- **Effective-day reconstruction** (`build_station_day.py`): dedup
  communications on (station, fuel, service type, dtComu) keeping the first
  extract date; for every station × fuel × service type × day D, the
  effective price is the last communication with `comu_date ≤ D` (backward
  `join_asof`). A unit is kept from its first in-window communication to the
  last extract date on which it reports, so a station that closes or stops
  reporting is not carried forward for ever — and a station that reports
  again later is carried across the interval in between.
- The analysis uses effective prices throughout; extract means are kept
  only as a measurement comparison.

Worked example (station 3464, petrol, self-service, cap week):

| extract date | price in file | dtComu (communication) |
|---|---|---|
| 2026-09-28 | 2.309 | 2026-09-25 20:00 |
| 2026-09-29 | 2.309 | 2026-09-28 10:02 |
| 2026-09-30 | **2.049** | 2026-09-29 20:30 |
| 2026-10-01 | 2.049 | 2026-09-29 20:30 |
| 2026-10-02 | **1.990** | 2026-10-01 20:00 |

The cap-day extract still carries the pre-cap price; the cuts arrive via the
29 Sep and 1 Oct evening communications. Extract against effective means on
1 October, every price pooled: petrol 2.1646 against 2.1265 (3.8 c/l),
diesel 2.3690 against 2.3245 (4.5 c/l) — the reference-day measurement
correction.

## Coverage (documented, never interpolated)

- **16–17 October 2026**: no MIMIT extract exists (the only gap in 334
  calendar days). The effective panel has every calendar day, because a
  price in force is reconstructed from the communications around a missing
  download; only a change communicated and superseded entirely inside the
  gap is lost.
- Station type comes from the station's **latest** weekly snapshot (first
  snapshot: 2026-03-10). A station the registry lists in no snapshot is
  left out of every analysis: 410 of the 22,888 stations of the price file,
  198 of the 21,596 that report from the cap date on.
- Province and the other static attributes are read from the anagrafica
  CSV, which holds 23,780 stations. 209 of the 21,398 listed stations that
  report from the cap date on have no row there: they enter the daily
  series with the type of their weekly snapshot, without a province, so
  the band variant keeps their prices; the station-level layer, which
  needs the static attributes, does not hold them.
- The panel is stable: on an average day 33,941 petrol prices are in force
  in January, 34,064 in October and 33,932 in November (self-service and
  served pooled).
- The price in force is at most one day old on half of the station-days;
  0.25–0.70 per cent are older than 30 days and at most 0.05 per cent
  older than 90 (`revision/v3/facts/w0b/w0b_price_age_by_month.csv`).

## Windows and ceilings

- Daily series from 1 January to 30 November 2026 (`SERIES_FROM`,
  `MACRO_TO`); the headline window is 28 September–31 October (`CAP_DATE`,
  `OCTOBER_TO`); the station-level layer runs from 1 July to 31 October
  and, in separate files, to 30 November (`MICRO_FROM`, `MICRO_WINDOWS`).
- The diesel ceiling follows the excise from its level on the cap date
  (`adoption/config.py`, `diesel_threshold`): 2.200, 2.261 (6 Oct), 2.212
  (28 Oct), 2.261 (8 Nov), 2.212 (10 Nov), 2.261 (24 Nov). The alternative
  cutoff of the appendix (`FUEL_DIESEL_ALT=1`, `alt_diesel_threshold`) is
  2.250 on every day from 23 October on which the rule gives 2.261; it is
  built with another `FUEL_OUTPUT` (`output/alt_diesel_250/`), on the
  station-level layer and the exposure only.
- The station-level models are estimated on the roadside stations
  (`tipo_impianto` of the station's latest weekly snapshot); the motorway
  stations enter the daily series and the means of the prices.

## The cross-country comparison

- **Italy** enters with the pooled daily series (`fuel_daily_prices.csv`,
  `series = all`: every price, self-service and served, weighed by the
  number of prices), net of the excise in force on the day
  (`excise_daily.csv`, written by `build_fuel_daily.py` from
  `data/tax.parquet`). Under the dating A1 of D13, Italy's weekly
  observation for the Bulletin date T is its mean net price over Monday
  T−7 to Sunday T−1; under A2 it is its price of Monday T.
- **Donors** enter with the Bulletin's net prices as published
  (`wob_weekly.csv`): the Bulletin nets its own taxes out, so no tax table
  of the project touches a donor. The tax screen of the donors
  (`adoption/wob_tax_screen.py`) lists, from the Bulletin's tax sheet, the
  excise and VAT of every country at the start of the pre-period, on the
  eve of the cap and at the end of the data, and the dates of every change
  in between (`revision/v3/facts/w0b/d13_tax_screen.csv`). A country with
  a change over the pre-period and the window, or with a measure on its
  prices, is out of the selected panel and stays in the panel of all
  countries (D13 section 3, D14).
- **Dating of the Bulletin.** It is dated on Mondays. The methodological
  note that each country publishes with the Bulletin states the day its
  value refers to (`revision/v3/sources/wob_methodology.md`, transcribed in
  `revision/v3/sources/wob_reference_period.csv`; the notes are stored as
  downloaded in `data/external/wob_methods/`): the Monday for 12 of the 19
  donors, the previous Friday for 2, an average from Tuesday to Monday for
  1, a weekly average for 3, no day stated for 1. `adoption/wob_dating_check.py`
  compares the values with the daily series of Italy, Belgium and
  Luxembourg (`output/tables/wob_dating_check.csv`,
  `revision/v3/facts/w0b/w1_dating_evidence.csv`): Italy's own series is a
  weekly average, and Luxembourg's documented weekly average equals, in
  the data, the maximum price of the Monday. Neither assumption fits every
  country; both are estimated, A1 is the primary and A2 the validation
  (D13, D15 point 4).
- **Maximum prices of Belgium and Luxembourg** serve two tests fixed in
  D13 before any estimate. (1) The refined-product model of the appendix is
  estimated only if their weekly mean is within 1.0 c/l of the Bulletin's
  value in at least 45 of 48 weeks: it is not (2 to 20 weeks;
  `revision/v3/facts/w0b/d13_product_criterion.md`), so the model is not
  estimated. (2) The dating, above.

## Prices by brand group

- `adoption/build_brand_series.py` aggregates the self-service prices of the
  effective station-day panel by brand group and station type, by day and
  by week (`output/tables/brand_day_prices.csv`,
  `output/tables/brand_week_prices.csv`). The brand group (Eni, Q8, Api-Ip,
  Tamoil, Esso, the white pumps, every other bandiera together) and the
  station type (road, motorway) are those of the station's static
  attributes; a station without them takes those of its latest weekly
  registry snapshot.
- A station is **at the ceiling** when its price lies from one cent to just
  below the cutoff of the day (petrol 2.000; diesel from the excise), and
  **below the cutoff** when the price is strictly lower than the cutoff
  (the panel's compliance flag). Both are null before the cap date.
- `adoption/R/persistence_november.R` prints the weekly table from the
  week before the cap and the pass-through of every change of the excise
  in force from 1 July 2026 on (`output/tables/persistence_weekly.csv`,
  `output/tables/excise_steps.csv`, `output/tables/pass_through_steps.csv`,
  `output/persistence_november.txt`). The pass-through is the change of a
  group's mean self-service price since the day before the step, at 0, 1, 3
  and 7 days, over 1.22 times the change of the excise.

## Station level: exposure and shared definitions

- `adoption/build_exposure.py` reads the station-day panel on the eve of
  the cap (27 September 2026) and the static attributes
  (`output/tables/station_covariates.parquet`). The exposure of a station
  is the share of the other stations with a self-service price of the same
  fuel within 3 kilometres (1 and 5 in the alternatives) that carry the
  banner of an announcing brand (`ANNOUNCING_BRANDS` of `config.py`: Agip
  Eni, Q8, Api-Ip, Tamoil), on the positions of the station layer (the centre of
  the 1-km cell, EPSG:3035): `output/tables/station_exposure.parquet`.
- The same script writes the inputs of the exposure regressions
  (`output/tables/exposure_prices.csv`, `_extended.csv`: one row per
  station, fuel and day) and the definitions of `config.py` for the R
  scripts (`output/tables/station_definitions.csv`), with the brand group,
  the white-pump and independent flags and the station type of every
  station (`output/tables/station_groups.csv`).
- `adoption/R/station_data.R` reads the survival input and the
  person-period file of each window with the station groups, keeps the
  roadside stations and fixes the covariates; it is sourced by
  `adoption/R/station_models.R` (the models of the appendix),
  `adoption/R/hazard_periods.R` (the model of the main text) and
  `revision/v3/w6_station_checks.R`. `adoption/appendix_station_facts.py`
  reads the effective panel on selected days for the histograms, the event
  study, the pass-through of 28 October with its interval and the most
  frequent diesel price by brand group and day. The alternative cutoff
  runs the same chain in `output/alt_diesel_250/`, and
  `revision/v3/w6_diesel_alternative.R` compares the two folders.

## The fall of November 2026

- `revision/v3/w2_crash_lag.R` reads the Bulletin's own history
  (`output/tables/wob_weekly.csv`, from 2005) and compares Italy's change
  of the net price with the mean change of the 19 donor countries at 4, 5
  and 8 weeks, for every Monday since 2010 whose donors' change over four
  weeks is a fall of at least 8 c/l (the first Monday of each, eight weeks
  apart) and for every Monday since the cap
  (`revision/v3/facts/w2_crash_lag*.csv`). It is a check on the gaps of the
  extended window, not an estimate of the cap.
- `revision/v3/w2_tables.R` prints the tables of
  `revision/v3/memos/w2_extended_window.md` from the outputs
  (`revision/v3/facts/w2_memo_tables.md`).

## Reproducibility anchors

- Seed 20260928 for all bootstrap simulation; R packages in `~/Rlibs`.
- One command chain: `revision/reproduction_instructions.md`.
- Records of earlier reproductions: `revision/00_reproduction_manifest.md`.
