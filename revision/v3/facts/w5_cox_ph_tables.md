## 1. The units of the station-level models

| Units (a station and a fuel) | 28 September to 31 October - units (share of the file); events | 28 September to 30 November - units (share of the file); events |
| --- | --- | --- |
| Units in the input file | 40,400 (100.00%); 33,680 events | 40,408 (100.00%); 39,210 events |
| Not in the station groups (left out by every model) | 0 (0.00%); 0 events | 0 (0.00%); 0 events |
| Without a region (left out by every model) | 49 (0.12%); 29 events | 49 (0.12%); 37 events |
| With a null covariate, any of the model's variables (left out by every model) | 97 (0.24%); 78 events | 105 (0.26%); 93 events |
| Of the units with a region: no price in the week before the cap | 89 (0.22%); 78 events | 97 (0.24%); 93 events |
| Of the units with a region: no distance to the nearest other station | 0 (0.00%); 0 events | 0 (0.00%); 0 events |
| Of the units with a region: no station below the cutoff within 50 km on day 0 | 97 (0.24%); 78 events | 105 (0.26%); 93 events |
| Of the units with a region: no population of the cell | 0 (0.00%); 0 events | 0 (0.00%); 0 events |
| Of the units with a region: no count of the operator's stations | 0 (0.00%); 0 events | 0 (0.00%); 0 events |
| Of the units with a region: no station type | 0 (0.00%); 0 events | 0 (0.00%); 0 events |
| Of the units with a region: no brand group | 0 (0.00%); 0 events | 0 (0.00%); 0 events |
| Of the units with a region: no pre-cap gap and no day-0 station | 89 (0.22%); 78 events | 97 (0.24%); 93 events |
| Of the units with a region: no pre-cap gap only | 0 (0.00%); 0 events | 0 (0.00%); 0 events |
| Of the units with a region: no day-0 station only | 8 (0.02%); 0 events | 8 (0.02%); 0 events |

The three models (Cox, discrete-time hazard, linear probability model) use the same units: those with a region and every covariate of the models. The rows after the first three are counted among the units with a region and overlap: a unit without a pre-cap gap usually has no day-0 station either.

## 2. Test of the proportional-hazards assumption of the Cox model (p-values)

| Window | Sample | Gap to the cutoff before the cap (per 10 c/l) | Distance to the nearest other station (km) | Distance on day 0 to the nearest station below the cutoff (km) | Population of the cell (per 1,000) | Stations of the operator (per 10) | Motorway station | Fuel | All covariates together |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 28 September to 31 October | All stations | 7.6e-24 | 5.0e-09 | 1.8e-33 | 0.01372 | 4.3e-229 | 9.3e-56 | 0.00021 | < 1e-300 |
| 28 September to 31 October | Outside the announcing brands | 1.1e-101 | 0.12737 | 5.0e-18 | 0.12997 | 1.7e-21 | 4.5e-56 | 1.4e-13 | 1.1e-182 |
| 28 September to 31 October | White pumps | 9.1e-24 | 0.00346 | 0.32411 | 0.38907 | 0.61090 | 0.00424 | 8.5e-38 | 6.1e-71 |
| 28 September to 30 November | All stations | 1.5e-06 | 0.03616 | 3.7e-07 | 0.68616 | 3.4e-201 | 4.2e-103 | 7.2e-32 | < 1e-300 |
| 28 September to 30 November | Outside the announcing brands | 4.6e-35 | 1.1e-05 | 0.00188 | 0.00138 | 3.7e-09 | 6.0e-68 | 2.2e-46 | 1.2e-150 |
| 28 September to 30 November | White pumps | 0.00409 | 0.00271 | 3.2e-07 | 0.95457 | 1.0e-12 | 6.4e-05 | 8.0e-36 | 3.8e-56 |

cox.zph on the Cox model without brand fixed effects, standard errors clustered by operator. A small p-value rejects the assumption that a covariate multiplies the hazard by the same factor on every day of the window. With tens of thousands of events the test rejects small departures too; the size of the departures is in the next table.

## 3. Every covariate with one coefficient per period

Discrete-time logit hazard with day and region fixed effects, standard errors clustered by operator: estimate (standard error). The first column is the same model with one coefficient per covariate (the model of the W5 memo); the others let every covariate have its own coefficient in each period. Log-odds of adopting on a day: the gap per 10 c/l, distances in km, population per 1,000, stations of the operator per 10, motorway against roadside.

### 28 September to 31 October; All stations

| Covariate | One coefficient | 28 Sep to 04 Oct | 05 Oct to 11 Oct | 12 Oct to 19 Oct | 20 Oct to 31 Oct |
| --- | --- | --- | --- | --- | --- |
| Units at risk in the period / events in it |  | 40,351 / 21,567 | 18,784 / 6,803 | 11,979 / 2,635 | 9,319 / 2,646 |
| Gap to the cutoff before the cap (per 10 c/l) | -0.71 (0.05) | -0.71 (0.07) | -0.94 (0.10) | -0.54 (0.08) | -0.56 (0.06) |
| Distance to the nearest other station (km) | -0.11 (0.01) | -0.10 (0.02) | -0.11 (0.02) | -0.11 (0.03) | -0.14 (0.02) |
| Distance on day 0 to the nearest station below the cutoff (km) | -0.03 (0.00) | -0.02 (0.01) | -0.04 (0.01) | -0.07 (0.01) | -0.05 (0.01) |
| Population of the cell (per 1,000) | 0.01 (0.00) | 0.02 (0.00) | 0.00 (0.01) | 0.00 (0.01) | -0.01 (0.01) |
| Stations of the operator (per 10) | 0.01 (0.00) | 0.01 (0.00) | 0.01 (0.00) | 0.00 (0.01) | 0.01 (0.00) |
| Motorway station | 0.36 (0.18) | 0.94 (0.22) | -0.37 (0.34) | -1.77 (0.52) | -2.52 (0.34) |

### 28 September to 31 October; Outside the announcing brands

| Covariate | One coefficient | 28 Sep to 04 Oct | 05 Oct to 11 Oct | 12 Oct to 19 Oct | 20 Oct to 31 Oct |
| --- | --- | --- | --- | --- | --- |
| Units at risk in the period / events in it |  | 28,022 / 13,963 | 14,059 / 4,588 | 9,471 / 1,642 | 7,811 / 2,193 |
| Gap to the cutoff before the cap (per 10 c/l) | -0.89 (0.06) | -0.88 (0.08) | -1.16 (0.16) | -1.05 (0.09) | -0.60 (0.07) |
| Distance to the nearest other station (km) | -0.13 (0.01) | -0.13 (0.02) | -0.13 (0.02) | -0.10 (0.03) | -0.14 (0.02) |
| Distance on day 0 to the nearest station below the cutoff (km) | -0.03 (0.00) | -0.01 (0.01) | -0.05 (0.01) | -0.07 (0.01) | -0.05 (0.01) |
| Population of the cell (per 1,000) | 0.01 (0.00) | 0.02 (0.01) | 0.01 (0.01) | -0.01 (0.01) | 0.00 (0.01) |
| Stations of the operator (per 10) | 0.01 (0.01) | 0.02 (0.01) | 0.01 (0.01) | -0.01 (0.01) | 0.01 (0.00) |
| Motorway station | -0.07 (0.18) | 0.65 (0.21) | -1.67 (0.36) | -2.33 (0.71) | -2.48 (0.33) |

### 28 September to 30 November; All stations

| Covariate | One coefficient | 28 Sep to 04 Oct | 05 Oct to 11 Oct | 12 Oct to 19 Oct | 20 Oct to 31 Oct | 01 Nov to 14 Nov | 15 Nov to 30 Nov |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Units at risk in the period / events in it |  | 40,359 / 21,567 | 18,792 / 6,803 | 11,987 / 2,635 | 9,327 / 2,646 | 6,655 / 3,704 | 2,901 / 1,818 |
| Gap to the cutoff before the cap (per 10 c/l) | -0.64 (0.04) | -0.72 (0.07) | -0.95 (0.10) | -0.55 (0.08) | -0.57 (0.06) | -0.34 (0.05) | -0.36 (0.05) |
| Distance to the nearest other station (km) | -0.09 (0.01) | -0.10 (0.02) | -0.11 (0.02) | -0.11 (0.03) | -0.14 (0.02) | -0.06 (0.01) | -0.06 (0.02) |
| Distance on day 0 to the nearest station below the cutoff (km) | -0.03 (0.00) | -0.02 (0.01) | -0.04 (0.01) | -0.07 (0.01) | -0.05 (0.01) | -0.04 (0.01) | -0.02 (0.01) |
| Population of the cell (per 1,000) | 0.01 (0.00) | 0.02 (0.00) | 0.00 (0.01) | 0.00 (0.01) | -0.01 (0.01) | -0.01 (0.01) | -0.02 (0.01) |
| Stations of the operator (per 10) | 0.01 (0.00) | 0.01 (0.00) | 0.01 (0.00) | 0.00 (0.01) | 0.01 (0.00) | 0.02 (0.01) | 0.00 (0.00) |
| Motorway station | -0.01 (0.17) | 0.95 (0.22) | -0.35 (0.34) | -1.75 (0.52) | -2.50 (0.34) | -1.66 (0.36) | -0.58 (0.16) |

### 28 September to 30 November; Outside the announcing brands

| Covariate | One coefficient | 28 Sep to 04 Oct | 05 Oct to 11 Oct | 12 Oct to 19 Oct | 20 Oct to 31 Oct | 01 Nov to 14 Nov | 15 Nov to 30 Nov |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Units at risk in the period / events in it |  | 28,028 / 13,963 | 14,065 / 4,588 | 9,477 / 1,642 | 7,817 / 2,193 | 5,601 / 3,071 | 2,489 / 1,595 |
| Gap to the cutoff before the cap (per 10 c/l) | -0.75 (0.05) | -0.89 (0.08) | -1.17 (0.16) | -1.06 (0.09) | -0.61 (0.07) | -0.40 (0.06) | -0.39 (0.06) |
| Distance to the nearest other station (km) | -0.11 (0.01) | -0.13 (0.02) | -0.13 (0.02) | -0.09 (0.03) | -0.14 (0.02) | -0.07 (0.02) | -0.07 (0.02) |
| Distance on day 0 to the nearest station below the cutoff (km) | -0.03 (0.00) | -0.01 (0.01) | -0.05 (0.01) | -0.07 (0.01) | -0.05 (0.01) | -0.04 (0.01) | -0.02 (0.01) |
| Population of the cell (per 1,000) | 0.01 (0.00) | 0.02 (0.01) | 0.01 (0.01) | -0.01 (0.01) | 0.00 (0.01) | 0.00 (0.01) | -0.01 (0.01) |
| Stations of the operator (per 10) | 0.01 (0.01) | 0.02 (0.01) | 0.01 (0.01) | -0.01 (0.01) | 0.01 (0.00) | 0.03 (0.00) | 0.00 (0.00) |
| Motorway station | -0.47 (0.15) | 0.67 (0.21) | -1.63 (0.36) | -2.29 (0.71) | -2.45 (0.34) | -1.82 (0.37) | -0.71 (0.16) |

