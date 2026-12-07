## 1. The units of the station-level models: units (share of the input file); units adopted by the end of the window

| Units (a station and a fuel) | 28 September to 31 October | 28 September to 30 November |
| --- | --- | --- |
| Units in the input file (roadside and motorway stations) | 40,400 (100.00%); 33,680 adopted | 40,408 (100.00%); 39,210 adopted |
| Motorway stations, left out by the models | 973 (2.41%); 704 adopted | 973 (2.41%); 858 adopted |
| Roadside stations without a region, left out by the models | 49 (0.12%); 29 adopted | 49 (0.12%); 37 adopted |
| Roadside stations with a null covariate, left out by the models | 97 (0.24%); 78 adopted | 105 (0.26%); 93 adopted |
| Of which: no price in the week before the cap | 89 (0.22%); 78 adopted | 97 (0.24%); 93 adopted |
| Of which: no station below the cutoff within 50 km on the first day | 97 (0.24%); 78 adopted | 105 (0.26%); 93 adopted |
| Units the models use | 39,281 (97.23%); 32,869 adopted | 39,281 (97.21%); 38,222 adopted |

The models use the roadside stations with a region and every covariate. The last two rows are counted among the roadside stations with a region and overlap.

## 2. Test of the proportional-hazards assumption of the Cox model (p-values; GLOBAL: all covariates together)

| Window | Sample | pre_gap_10c | nn_dist_km | cap_dist_km_d0 | pop_1000 | chain_10 | fuel | GLOBAL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 28 September to 30 November (extended) | All roadside stations | 0.10346 | 0.97234 | 4.1e-09 | 0.03027 | 4.6e-222 | 4.7e-31 | 1.1e-257 |
| 28 September to 30 November (extended) | Outside the announcing brands | 2.0e-23 | 0.23572 | 3.0e-06 | 0.00058 | 0.01469 | 6.5e-39 | 3.2e-73 |
| 28 September to 30 November (extended) | White pumps | 0.00315 | 0.00318 | 3.8e-07 | 0.92643 | 8.4e-13 | 7.2e-36 | 1.3e-53 |
| 28 September to 31 October (headline) | All roadside stations | 8.9e-15 | 2.3e-13 | 4.0e-37 | 0.23014 | 1.2e-236 | 0.00027 | 4.5e-265 |
| 28 September to 31 October (headline) | Outside the announcing brands | 1.3e-89 | 1.1e-06 | 9.6e-26 | 0.22905 | 7.6e-07 | 1.4e-07 | 5.7e-119 |
| 28 September to 31 October (headline) | White pumps | 2.0e-23 | 0.00301 | 0.31253 | 0.36827 | 0.59868 | 7.3e-38 | 4.6e-70 |

cox.zph on the Cox model without brand fixed effects, standard errors clustered by operator. A small p-value rejects the assumption that a covariate multiplies the hazard by the same factor on every day of the window.

