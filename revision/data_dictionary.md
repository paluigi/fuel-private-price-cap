# Data dictionary — variable names and translations

The paper keeps raw identifiers out of the narrative; this table is the
single mapping between prose terms, code names and definitions. Every
file named here without a folder is in the results folder
(`adoption/output/tables/`); the facts of the revision are in
`revision/v3/facts/`.

## Price panel (station × fuel × service type × day)

| Code name | Paper term | Definition |
|---|---|---|
| `id_impianto` | station | MIMIT plant identifier |
| `fuel` (`Benzina`/`Gasolio`) | petrol / diesel | |
| `is_self` | service type | `True` for the self-service price of a station, `False` for the served price; a station reports one of each per fuel, each with its own communications |
| `prezzo` | pump (gross) price | EUR/l, three decimals, VAT included |
| `dt_comu` / `dtComu` | communication timestamp | when the operator last set the price (`%d/%m/%Y %H:%M:%S`) |
| `date` | day | the day whose price in force is observed |
| effective price | price in force on day D | last communication with communication date ≤ D, for the station, the fuel and the service type |
| `net_price` | net price | `prezzo / 1.22 − excise(fuel, day)`, the excise being that in force on the day, from the statutory calendar — **not** a retail margin |
| `cap_threshold` | cutoff | petrol 2.000 throughout; diesel 2.200, moved by 1.22 times every change of the excise from its level on the cap date (622.90 EUR per 1,000 l): 2.261 (6 Oct), 2.212 (28 Oct), 2.261 (8 Nov), 2.212 (10 Nov), 2.261 (24 Nov) |
| alternative cutoff | cutoff of 2.250 | with `FUEL_DIESEL_ALT=1`: 2.250 on every day from 23 October on which the rule gives 2.261; built in `output/alt_diesel_250/` (appendix) |
| `compliance_at_cap` / `at_cap` | priced below the cutoff | `prezzo < cap_threshold` (strict), from 28 Sep |
| extract mean | snapshot mean | mean of the raw extract rows (what an 8am-cut collector records) |

Windows: the headline window runs from the cap date, 28 September, to
31 October; the extended window runs to 30 November and is estimated on
its own data. The station-level layer is built over both windows; the
files of the second one carry `_extended`.

## Station covariates (from the registry of stations and the ISTAT grid)

| Code name | Paper term | Definition |
|---|---|---|
| `tipo_impianto` | station type | Stradale (roadside) or Autostradale (motorway). The means of the prices cover both types; the station-level models are estimated on the self-service prices of the roadside stations |
| `gestore` | operator | the company that runs the station, which may differ from the company whose banner it carries; the cluster of the standard errors |
| `bandiera` | banner | MIMIT brand flag (`Agip Eni` is the banner the paper calls Eni) |
| `brand` | brand group | `Eni`, `Q8`, `Api-Ip`, `Tamoil`, `Esso`, `Other brands`, `White pumps`; the first four are the announcing brands (`station_definitions.csv`) |
| `white_pump` | white pump | a station without a banner (`Pompe Bianche`) |
| `nn_dist_km` | distance to the nearest other station | km to the nearest other station with a self-service price (same fuel, same day), EPSG:3035 |
| `cap_dist_km_d0` | distance on the first day to the nearest station below the cutoff | distance on 28 September to the closest other station priced below the cutoff of that day |
| `pre_gap_vs_cap` (`pre_gap_10c`) | gap to the cutoff before the cap | mean self-service price over 21–27 Sep minus the cutoff at the cap date (2.000/2.200), per 10 c/l in the models |
| `pop_density_cell` (`pop_1000`) | population of the cell | population of the ISTAT 2021 1-km grid cell of the station, in thousands |
| `n_stations_gestore` (`chain_10`) | stations of the operator | number of stations under the same operator, in tens |
| unit | unit | a roadside station and a fuel, on its self-service price |
| adoption | adoption | the first day from 28 September with a price strictly below the cutoff of the day; a unit without one by the end of the window is right-censored |

## Daily series and the Weekly Oil Bulletin

| Code/output | Paper term | Definition |
|---|---|---|
| `fuel_daily_prices.csv` | mean of every price | long: one row per day, fuel and `series`, 1 Jan–30 Nov; `mean_gross` and `mean_net` are means over the station-price observations of the series, `n` their number; `extract_n` and `extract_mean_gross` the same over the extract rows |
| `series` | | `all`: every price, self-service and served, roadside and motorway, weighed by the number of prices; `self`, `served`; `road`, `motorway`; and the four crossed (`self_road`, `self_motorway`, `served_road`, `served_motorway`) |
| `fuel_daily_band.csv` | band variant | the same series after leaving out every price further than 25 per cent from the mean of its province, fuel, service type and day (appendix B) |
| `excise_daily.csv` | excise in force | excise of each fuel on each day, from the statutory calendar |
| `oil_fx_daily_ffill.csv` (`brent_eur`) | Brent in euro | FRED Brent USD/bbl ÷ USD/EUR, forward-filled to calendar days |
| `wob_weekly.csv` | the Bulletin | one row per Monday and country: `price_with_tax_*`, `price_wo_tax_*` for `euro95` and `diesel` |
| `wob_taxes.csv` | taxes of the Bulletin | `since`, `excise_euro95`, `excise_diesel`, `vat_euro95`, `vat_diesel` by country |
| dating A1, A2 | the week's average, the Monday's price | A1: the value dated on a Monday is the average of the seven days before, matched with Italy's mean over the same days and placed on the Thursday; A2: it is the price of the Monday |

## Counterfactual (D13)

| Code/output | Paper term | Definition |
|---|---|---|
| cell | cell of the grid | one estimator (`E1` difference-in-differences, `E2` synthetic difference-in-differences), one pre-period (`P1` eight weeks, `P2` eleven, `P3` five), one dating (`A1`, `A2`) and one set of donors (`ALL` all countries, `P` five selected countries, `P+IE` with Ireland, `W` eight countries) |
| `cf_grid.csv` | every cell | one row per cell, window (`headline`, `extended`), fuel and Italian series: `gap0` (the pre-cap difference of Italy to the donors), `pre_rmse`, `H1` (the mean of the gap over October, in either window), `H2` (the mean of the first four complete weeks), `H3` (the mean over the whole extended window), the gaps on the reference days |
| `cf_daily.csv` | daily path | `actual_gross`, `nocap_gross`, `gap` by day |
| `cf_weekly.csv` | weekly prices and gaps | `italy_net`, `donor_net`, `gap_net`, `net_gap` (the gap net of tax), `gross_gap` |
| `cf_inference.csv` | inference | `method` = `leave-one-out`, `placebo countries`, `placebo dates`; the effect of each |
| `cf_range.csv` | range of a panel | `range_min`, `range_max` over the cells |
| `gap` | gap | actual price minus no-cap price, cents per litre; a negative gap is a price below the path without a cap |

## Contribution to inflation

| Code/output | Paper term | Definition |
|---|---|---|
| `inflation_days.csv` | prices of the reference days | the 1st, 11th and 21st of a month: `gross`, `nocap_gross`, `gap` |
| `inflation_summary.csv` | October | `weight_oct` (the weight of the fuel moved from December 2025 to September with the official indices), `mom_actual`, `mom_nocap`, `effect`, `yoy_actual`, `yoy_nocap`, `effect_yoy`; one row per `variant` (a cell of the grid) and fuel |
| `inflation_all_items.csv` | all-items rate | `official`, `nocap`, `effect` by variant and rate |
| `inflation_range.csv`, `inflation_range_november.csv` | range of the effect | the effect of every cell of the two panels, one row per fuel; `in_panel` marks the cells of the all-countries panel, twelve of them, over which the range runs (the two fuels are summed cell by cell) |
| `inflation_november.csv` | November | `mom_actual`, `mom_nocap`, `effect`, `effect_cumulative` (since September) |
| `inflation_validation.csv` | validation | the registry's monthly rate against the official rate, February to October |

## Brent model (appendix C)

| Code/output | Paper term | Definition |
|---|---|---|
| ARDL(p, q) | Brent model | log net price of the series `all` on own lags (p) and lags of the log of Brent in euro (q), 1 January–27 September, order by BIC with at least seven oil lags, projected over the path of Brent |
| `brent_box_backtest.csv` | backtest | fit to 23 August, 34 days projected from 24 August to 26 September: `err_cpl` = actual minus projected price, `err_rw_cpl` the same for a random walk |
| `brent_box_summary.csv` | the box | `backtest_rmse`, `backtest_rmse_rw`, `backtest_bias` (the mean of `err_cpl`), `H1`, `H1_bias_adjusted` (`H1` minus the bias), `long_run_elasticity` |

## Station level

| Code/output | Paper term | Definition |
|---|---|---|
| `station_groups.csv` | brand group and type | `id_impianto`, `bandiera`, `tipo_impianto`, `brand`, `white_pump`, `independent` |
| `hazard_periods.csv` | the model of the main text | discrete-time logit hazard with day and region fixed effects: `spec` = `one` (one coefficient over the window), `oct_nov` (one for October, one for November), `weekly`; `covariate`, `period`, `estimate` (a log-odd), `std_error` |
| `hazard_periods_tests.csv` | the differences | `difference` of the October and November coefficients, its standard error and p-value, by covariate and jointly |
| `station_models.csv` | the models of the appendix | `set` = `duration_cox`, `duration_hazard`, `price_lpm`; `model` = `base`, `brand` (brand-group fixed effects); `sample` = `all`, `non_announcing`, `excluding_eni`, `white_pumps` |
| `exposure_results.csv` | exposure regressions | the change of the price since the eve (`outcome` = `change`; `gap` is the distance to the cutoff) on the share of announcing-brand banners among the other stations within a `radius` (1, 3, 5 km); `stations` = `roadside`, `all`; `model` = `base`, `brand_fe`, `by_brand`; `cluster` = `operator`, `brand` |
| `revision/v3/facts/w6_units.csv` | the units | units of the file, left out (motorway, no region, a null covariate), used, adopted |
| `revision/v3/facts/w6_cox_ph.csv` | proportional hazards | p-values of `cox.zph` |
| `revision/v3/facts/w6_diesel_alternative.csv` | the alternative cutoff | the models under the cutoff of 2.250 beside those under the rule |

## Prices by brand group

| Code/output | Paper term | Definition |
|---|---|---|
| `company_timing.csv` | timing | share of the roadside stations of a brand group below the cutoff on days 0, 1, 3, 7, 14 and 28, and the days to half and to ninety per cent |
| `persistence_weekly.csv` | by week | `mean`, `modal_price`, `share_modal`, `share_at_ceiling` (within one cent below the cutoff) |
| `excise_steps.csv`, `pass_through_steps.csv` | the excise steps | the change of the excise and the pass-through of the mean price at horizons after it |
| `pass_through_interval.csv` | the step of 28 October | the mean change of the price since the eve at days 0, 1, 3 and 7, with a 95 per cent interval and the pass-through |
| `hist_brand.csv` | histograms | stations of a brand group at each price (`offset_cl`: cents below the cutoff, in bins of half a cent) on 29 Sep, 6 Oct and 27 Oct |
| `event_study.csv` | event study | change since the eve of the share of the units below the cutoff, by day |
| `diesel_mode_by_brand.csv` | the most frequent diesel price | by brand group and day of October: `mode`, `stations_at_mode`, `stations`, `share_at_mode` |
| `revision/v3/facts/w2_crash_lag_under_cap.csv` | the fall under the cap | Italy against the donors in the five weeks to 30 November and in the comparable falls since 2010 |
