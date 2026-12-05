# Data dictionary — variable names and translations

The paper keeps raw identifiers out of the narrative; this table is the
single mapping between prose terms, code names and definitions.

## Price panel (station × fuel × service type × day)

| Code name | Paper term | Definition |
|---|---|---|
| `id_impianto` | station | MIMIT plant identifier |
| `fuel` (`Benzina`/`Gasolio`) | petrol / diesel | |
| `is_self` | service type | `True` for the self-service price of a station, `False` for the served price; a station reports one of each per fuel, each with its own communications |
| `prezzo` | pump (gross) price | EUR/l, three decimals, VAT included |
| `dt_comu` / `dtComu` | communication timestamp | when the operator last set the price (`%d/%m/%Y %H:%M:%S`) |
| `date` | extract date | publication day of the MIMIT file (refers to 08:00 of the previous day) |
| effective price | price in force on day D | last communication with communication date ≤ D, for the station, the fuel and the service type |
| `net_price` | net-of-tax pump price | `prezzo / 1.22 − excise(fuel, day)`; strips VAT and excise — **not** a retail margin |
| `cap_threshold` | operational ceiling | petrol 2.000 throughout; diesel 2.200, moved by 1.22 times every change of the excise from its level on the cap date (622.90 EUR per 1,000 l): 2.261 (6 Oct), 2.212 (28 Oct), 2.261 (8 Nov), 2.212 (10 Nov), 2.261 (24 Nov) |
| `compliance_at_cap` / `at_cap` | priced below the ceiling | `prezzo < cap_threshold` (strict, D3), defined from 28 Sep |
| extract mean | snapshot mean | mean of the raw extract rows (what an 8am-cut collector records) |

Windows: the headline window runs from the cap date, 28 September, to
31 October; the data run to 30 November (extended analysis). The
station-level layer is built over both windows; the files of the second
one carry `_extended`, and its analysis is kept apart from the
October-only one.

## Station covariates (from anagrafica + ISTAT grid)

| Code name | Paper term | Definition |
|---|---|---|
| `tipo_impianto` | station type | Stradale (roadside) or Autostradale (motorway); the station-level models are estimated on the self-service prices of both types |
| `nn_dist_km` | distance to the nearest competitor | km to the nearest other station with a self-service price (same fuel, same day), EPSG:3035 |
| `cap_dist_km` | distance to the nearest station below the ceiling | same-day distance to the closest station priced below the ceiling of the day; `cap_dist_km_d0` = value on 28 Sep |
| `pre_gap_vs_cap` | pre-cap price gap | mean self-service price over 21–27 Sep minus the ceiling at the cap date (2.000/2.200) |
| `pop_density_cell` (pop_cell) | local population density | ISTAT 2021 1-km grid cell population at the station's location |
| `n_stations_gestore` | chain size | number of stations under the same operator (gestore), of either type |
| `bandiera` | brand | MIMIT brand flag ("Agip Eni" = the cap initiator); "Pompe Bianche" = unbranded independents |

## Daily series

| Code/output | Paper term | Definition |
|---|---|---|
| `fuel_daily_prices.csv` | national daily price | long: one row per day, fuel and `series`, 1 Jan–30 Nov; `mean_gross` and `mean_net` are means over the station-price observations of the series, `n` their number; `extract_n` and `extract_mean_gross` the same over the extract rows |
| `series` | | `all`: every price, self-service and served, roadside and motorway, weighed by the number of prices; `self`, `served`; `road`, `motorway`; and the four crossed (`self_road`, `self_motorway`, `served_road`, `served_motorway`). Only stations the weekly registry lists enter the series |
| `fuel_daily_band.csv` | band variant | the same series after leaving out every price further than 25 per cent from the mean of its province, fuel, service type and day (appendix) |
| `oil_fx_daily_ffill.csv` (`brent_eur`) | Brent in euro | FRED Brent USD/bbl ÷ USD/EUR, forward-filled to calendar days |
| ARDL(p, q) | oil pass-through model | log net price on own lags (p) and Brent lags (q), pre-cap window, BIC-selected, q ≥ 7 |
| `counterfactual_daily.csv` (`cf_gross`) | conditional no-cap price | recursive ARDL forecast re-taxified with the statutory calendar |
| `gap_cpl` | estimated price gap | actual minus counterfactual, cents per litre |
| `inflation_days.csv` | reference-day prices | 1/11/21 Sep vs Oct effective means |
| `cpi_effect_pp` | estimated NIC contribution | 4.5219% (ECOICOP 07.2.x weight, xlsx-verified) × fuel-weighted actual-vs-no-cap October change |
