# W1 — The counterfactual and the inflation contribution: results for Gate C

Date: 2026-12-05. Estimates of the pre-specification memo D13, as accepted at
Gate B (`revision/v3/memos/D13_counterfactual_prereg.md`) and with its
implementation notes (`revision/decision_log.md`, written before the first
estimate). Results folder: `adoption/output/rebuild/` (the paper of record is
still built from `adoption/output/`). A gap is the actual price minus the
no-cap price, in cents per litre (c/l): a negative gap is a price below the
no-cap path. Scripts: `adoption/R/wob_counterfactual.R`, `R/wob_sdid.R`,
`R/inflation_tables.R`, `R/brent_box.R`, `adoption/wob_dating_check.py`;
tables `tables/cf_*.csv` and `tables/inflation_*.csv`; figure
`figures/fig_cf_paths.png`.

## 0. What was checked before these numbers

- The synthetic difference-in-differences of our own code agrees with the
  authors' package (installed in a library of its own, outside the
  repository) on 19 panels: largest absolute difference 7 × 10⁻¹⁵
  (`tables/wob_sdid_check.csv`). The package's default sparsification round,
  which is not part of Algorithm 1, moves the primary cell of diesel by
  0.04 c/l and petrol not at all (`tables/cf_sdid_sparsified.csv`).
- The primary cell was recomputed with a separate code (Python, written for
  the check): H1, H2 and the gaps of the reference days agree to the fourth
  decimal for both fuels; the October inflation contribution agrees to the
  fifth.
- The paper of record still reproduces in the frozen tree after the FRED
  refresh (`Rscript revision/v3/gate_b_regression.R`: 45 files compared,
  0 differ unexpectedly, 8 as listed, 6 not produced by the chain;
  `revision/v3/facts/w0b/compat/gate_b_regression_run.txt`).

## 1. October: the numbers to sign

| Quantity (c/l unless stated) | Petrol | Diesel |
|---|---|---|
| **H1**: mean gap, 28 Sep–31 Oct (point estimate) | −5.26 | −13.92 |
| H2: four complete weeks, 28 Sep–25 Oct | −6.14 | −14.03 |
| Gap on 1 October | −4.99 | −9.91 |
| Gap on 11 October | −8.09 | −16.20 |
| Gap on 21 October | −5.05 | −16.21 |
| Synthetic DiD, same specification: H1 | −6.32 | −13.28 |
| Synthetic DiD: H2 | −7.18 | −13.46 |
| Same cell with the Monday dating (A2): H1 | −7.61 | −15.50 |
| Range over the 24 cells: smallest H1 | −10.70 | −20.61 |
| Range over the 24 cells: largest H1 | −3.92 | −12.14 |
| Band variant (±25 per cent), primary cell: H1 | −5.28 | −13.84 |
| W set (sensitivity, outside the range): H1 | −7.08 | −13.91 |
| All-countries panel, 12 cells: smallest to largest H1 | −12.79 to −7.16 | −17.00 to −13.21 |
| Contribution to October inflation, month on month (points of the all-items rate) | −0.077 | −0.164 |
| Same, year on year (points) | −0.094 | −0.223 |
| Brent model (appendix box): H1 | −17.39 | −21.20 |

Both fuels together: **−0.241 points** of the month-on-month all-items rate
(official 1.2 per cent; 1.44 per cent without the cap) and **−0.317 points**
of the year-on-year rate (official 5.6 per cent; 5.92 per cent without the
cap). The range of the contribution over the 24 cells is −0.203 to −0.378
points.

Levels behind H1, primary cell (euro per litre, means over 28 Sep–31 Oct):
petrol 2.0936 actual against 2.1462 on the no-cap path; diesel 2.3149
against 2.4541.

## 2. Every cell of the grid (H1, c/l; reference days in `tables/cf_grid.csv`)

Selected panel. Rows: estimator, pre-period; columns: dating and donor set.

| Estimator | Pre-period | A1, P | A1, P+IE | A2, P | A2, P+IE |
|---|---|---|---|---|---|
| **Petrol** | | | | | |
| DiD | 3 Aug–27 Sep (8 weeks) | −5.26 | −6.23 | −7.61 | −8.36 |
| DiD | 13 Jul–27 Sep (11 weeks) | −3.94 | −5.20 | −6.24 | −7.31 |
| DiD | 24 Aug–27 Sep (5 weeks) | −3.92 | −5.31 | −7.09 | −8.16 |
| Synthetic DiD | 3 Aug–27 Sep (8 weeks) | −6.32 | −9.14 | −9.22 | −10.53 |
| Synthetic DiD | 13 Jul–27 Sep (11 weeks) | −6.33 | −9.21 | −9.32 | −10.70 |
| Synthetic DiD | 24 Aug–27 Sep (5 weeks) | −6.37 | −8.16 | −9.32 | −10.57 |
| **Diesel** | | | | | |
| DiD | 3 Aug–27 Sep (8 weeks) | −13.92 | −15.38 | −15.50 | −17.11 |
| DiD | 13 Jul–27 Sep (11 weeks) | −12.14 | −13.98 | −14.08 | −15.89 |
| DiD | 24 Aug–27 Sep (5 weeks) | −12.94 | −14.57 | −15.14 | −16.91 |
| Synthetic DiD | 3 Aug–27 Sep (8 weeks) | −13.28 | −20.02 | −18.01 | −20.52 |
| Synthetic DiD | 13 Jul–27 Sep (11 weeks) | −13.47 | −20.40 | −18.11 | −20.61 |
| Synthetic DiD | 24 Aug–27 Sep (5 weeks) | −13.32 | −20.10 | −18.01 | −20.53 |

All-countries panel (19 countries, no screen; robustness, outside the range).

| Estimator | Pre-period | A1 | A2 |
|---|---|---|---|
| **Petrol** | | | |
| DiD | 3 Aug–27 Sep | −8.10 | −9.85 |
| DiD | 13 Jul–27 Sep | −7.16 | −8.98 |
| DiD | 24 Aug–27 Sep | −7.47 | −9.93 |
| Synthetic DiD | 3 Aug–27 Sep | −10.63 | −12.28 |
| Synthetic DiD | 13 Jul–27 Sep | −10.97 | −12.79 |
| Synthetic DiD | 24 Aug–27 Sep | −10.17 | −12.19 |
| **Diesel** | | | |
| DiD | 3 Aug–27 Sep | −14.61 | −16.21 |
| DiD | 13 Jul–27 Sep | −13.21 | −14.93 |
| DiD | 24 Aug–27 Sep | −14.05 | −16.32 |
| Synthetic DiD | 3 Aug–27 Sep | −13.55 | −16.75 |
| Synthetic DiD | 13 Jul–27 Sep | −14.18 | −17.00 |
| Synthetic DiD | 24 Aug–27 Sep | −13.58 | −16.59 |

What moves the estimate. The dating: A2 gives 2.3 c/l more for petrol and
1.6 for diesel in the primary cell. Ireland: 1.0 and 1.5 more. The
estimator when Ireland is a donor: with P+IE synthetic DiD gives 2.2 to 4.0
more for petrol and 3.4 to 6.4 more for diesel than DiD (over the
pre-periods and datings); with P it gives 1.1 to 2.4 more for petrol and
is within 1.3 of DiD for diesel. Its weights on the pre-period weeks are
not pinned down with five donors and eight weeks (0.92 on one week for
petrol, 0.51 and 0.39 on two weeks for diesel; `tables/cf_sdid_weights.csv`).
The pre-period changes little: with the donors P and A1 the three cells of
each estimator give petrol −3.9 to −6.4 and diesel −12.1 to −13.9. The all-countries panel gives more for
petrol (−7.2 to −12.8 against −3.9 to −10.7 on the selected panel) and lies
inside the selected panel's range for diesel (−13.2 to −17.0 against −12.1
to −20.6).

## 3. Inference (`tables/cf_inference.csv`, `tables/cf_ranks.csv`)

**Leave-one-out** (primary cell without each donor; H1 on weekly prices, c/l):

| Panel | Estimator | Petrol | Diesel |
|---|---|---|---|
| Selected countries (five) | DiD | NL −6.35, LU −5.34, BE −5.04, FI −4.48, LT −4.14 | NL −14.89, LU −13.78, BE −13.59, FI −13.57, LT −13.28 |
| Selected countries (five) | Synthetic DiD | LU −6.28, FI −6.11, BE −5.55, LT −5.55, NL −5.49 | LU −17.87, NL −14.19, BE −13.71, FI −12.19, LT −12.14 |
| All countries (nineteen) | DiD | from NL −8.46 to ES −7.71 | from MT −15.04 to IE −14.09 |
| All countries (nineteen) | Synthetic DiD | from MT −10.83 to CY −10.26 | from MT −14.11 to IE −12.95 |

**Placebo countries** (each donor treated on 28 September against the
others; H1 on weekly prices). Selected panel, DiD: petrol +0.17, +2.95,
+4.65, −1.35, −6.41 (Belgium, Finland, Lithuania, Luxembourg, Netherlands)
against Italy's −5.07; diesel +1.17, +1.27, +2.70, +0.21, −5.35 against
−13.82. Synthetic DiD: petrol +2.01, +0.17, +2.28, −0.62, −4.54 against
−6.13; diesel −1.00, +3.32, +1.95, +3.59, −5.86 against −13.17.

| Panel | Estimator | Petrol: rank of Italy (of 6 or 19) | Diesel |
|---|---|---|---|
| selected | DiD | 2 (share 0.20) | 1 (share 0.00) |
| selected | Synthetic DiD | 1 (share 0.00) | 1 (share 0.00) |
| all | DiD | 2 (share 0.05) | 1 (share 0.00) |
| all | Synthetic DiD | 1 (share 0.00) | 1 (share 0.00) |

**Placebo dates** (a placebo cap on every Monday from 2 March to 27 July;
the statistic is the mean of the four weekly gaps after the placebo date,
compared with Italy's H2):

| Panel | Estimator | Petrol: placebo range | Italy's H2 | rank of 22 | Diesel: placebo range | Italy's H2 | rank of 22 |
|---|---|---|---|---|---|---|---|
| selected | DiD | −7.12 to 8.76 | −6.14 | 5 (0.18) | −10.66 to 17.09 | −14.03 | 4 (0.14) |
| selected | Synthetic DiD | −7.11 to 6.47 | −7.18 | 1 (0.00) | −11.98 to 13.73 | −13.46 | 2 (0.05) |
| all | DiD | −4.55 to 6.86 | −8.68 | 1 (0.00) | −8.45 to 13.54 | −14.48 | 1 (0.00) |
| all | Synthetic DiD | −4.01 to 5.51 | −11.08 | 1 (0.00) | −7.41 to 9.77 | −13.44 | 1 (0.00) |

The largest placebo values are in the four weeks after the excise cut of
19 March (diesel +11.0 to +17.1 from the placebo dates of 23 March to
13 April): a tax change that is passed through slowly moves the net price,
and the placebo windows of the spring contain five excise changes of
diesel in Italy between 19 March and 28 July. No jackknife standard error
is reported for synthetic DiD: with one treated unit the authors' procedure
returns none (note 3 of the implementation notes).

## 4. Strata (DiD, primary cell, headline window; H1, c/l)

| Stratum | Petrol H1 | Petrol: 1 / 11 / 21 Oct | Diesel H1 | Diesel: 1 / 11 / 21 Oct | Shares of the prices (petrol / diesel, 1 Oct) |
|---|---|---|---|---|---|
| Roadside, self-service | −5.23 | −5.17 / −8.06 / −5.06 | −13.81 | −10.07 / −16.01 / −16.13 | 58.1% / 58.0% |
| Motorway, self-service | −11.63 | −11.24 / −15.25 / −11.17 | −18.18 | −14.41 / −21.57 / −19.76 | 1.3% / 1.5% |
| Roadside, served | −4.89 | −4.32 / −7.68 / −4.62 | −13.76 | −9.33 / −16.09 / −16.03 | 39.4% / 39.4% |
| Motorway, served | −10.36 | −10.25 / −13.91 / −9.89 | −17.44 | −14.53 / −20.23 / −19.20 | 1.1% / 1.1% |
| Every price (pooled) | −5.26 | −4.99 / −8.09 / −5.05 | −13.92 | −9.91 / −16.20 / −16.21 | 100% |

The four stratum gaps weighed by each stratum's share of the prices differ
from the pooled gap by at most 0.03 c/l on any day (`tables/cf_strata_check.csv`).
Motorway prices fell about twice as much as roadside ones against the
donors' path.

## 5. The inflation contribution of October (`tables/inflation_*.csv`)

Reference days 1, 11 and 21; a month's price is the mean of its three
reference-day prices (every price, weighed by the number of prices); the
gaps are those of the reference days. Weights of October = 2026 weights
moved with the official indices from December 2025 to September 2026:
petrol 2.34 → 2.73 per cent, diesel 2.10 → 2.66 (together 4.44 → 5.39).

| Variant | Petrol: gap | Petrol: rate, actual → no-cap | Petrol: effect (points) | Diesel: gap | Diesel: rate | Diesel: effect | Both: effect, month on month | Both: year on year |
|---|---|---|---|---|---|---|---|---|
| DiD, primary cell (point estimate) | −6.04 | −2.24 → 0.57 | −0.077 | −14.10 | 1.53 → 7.72 | −0.164 | −0.241 | −0.317 |
| Synthetic DiD, primary cell | −7.08 | −2.24 → 1.05 | −0.090 | −13.57 | 1.53 → 7.48 | −0.158 | −0.248 | −0.324 |
| DiD, all countries | −8.56 | −2.24 → 1.74 | −0.109 | −14.62 | 1.53 → 7.94 | −0.170 | −0.279 | −0.364 |
| DiD, primary cell, band variant (±25 per cent) | −6.06 | −2.26 → 0.57 | −0.077 | −14.02 | 1.55 → 7.69 | −0.163 | −0.240 | −0.316 |

Official monthly rates of October (Eurostat, Istat): petrol −2.5, diesel
+1.7, class −0.2, all items +1.2; annual rates 19.4, 37.7, 27.1 and 5.6.
Over the 24 cells of the selected panel the month-on-month effect of the
two fuels together runs from −0.203 points (DiD, 13 Jul–27 Sep, A1, P) to
−0.378 (synthetic DiD, 13 Jul–27 Sep, A2, P+IE). The same cell with the
Monday dating gives −0.286 points.

**Validation** (registry rates from the reference-day prices against the
official monthly rates, in per cent):

| Month | Petrol: registry | Petrol: official | Diesel: registry | Diesel: official |
|---|---|---|---|---|
| February 2026 | 0.12 | 0.2 | 2.20 | 2.2 |
| March 2026 | 4.71 | 4.8 | 12.03 | 11.9 |
| April 2026 | 1.45 | 1.3 | 9.94 | 9.9 |
| May 2026 | 6.85 | 6.9 | −4.35 | −4.4 |
| June 2026 | 0.46 | 0.5 | −1.34 | −1.4 |
| July 2026 | −0.78 | −0.8 | 0.73 | 0.7 |
| August 2026 | 6.02 | 6.3 | 4.89 | 5.2 |
| September 2026 | 4.66 | 4.8 | 5.79 | 6.0 |
| October 2026 | −2.24 | −2.5 | 1.53 | 1.7 |

Largest absolute difference over the nine months: 0.31 points; mean 0.12.

## 6. Brent model (appendix box; `tables/brent_box_*.csv`)

| | Petrol | Diesel |
|---|---|---|
| Order (p, q) selected by BIC | (2, 8) | (1, 8) |
| Long-run elasticity to Brent | 0.686 | 0.251 |
| Backtest over 34 days before the cap (fit to 23 Aug, 24 Aug–26 Sep): RMSE of the model, c/l | 3.56 | 4.80 |
| Same backtest: RMSE of a random walk, c/l | 9.42 | 9.59 |
| Same backtest: mean error, actual minus projected, c/l | 3.39 | −2.73 |
| H1 | −17.39 | −21.20 |
| H1 net of the backtest's mean error | −20.78 | −18.47 |
| H2 | −16.41 | −21.08 |
| Gap on 1 / 11 / 21 October | −9.37 / −19.24 / −18.86 | −10.95 / −27.87 / −21.92 |

On the pooled series the Brent model gives what it gave on the series of
the second version (17.4 and 21.1 c/l): about three times the DiD estimate
for petrol and one and a half times for diesel. Its
error over a horizon equal to the headline window, measured before the
cap, is 3.6 and 4.8 c/l (a random walk: 9.4 and 9.6). Its mean error over
that backtest would widen the difference for petrol (3.4 c/l) and narrow it
by 2.7 c/l for diesel. The box makes the point that a single cost driver
cannot tell what the margins would have done.

## 7. Two tests fixed before estimating, and one on the dating

**Refined-product model: not estimated.** The criterion of D13 §5 is not
met by either country (`revision/v3/facts/w0b/d13_product_criterion.md`):
the daily maximum prices of Belgium and Luxembourg form complete daily
series (no missing working day), but the weekly mean is within 1.0 c/l of
the Bulletin's value in 2 of 48 weeks for Belgium's petrol, 5 for its
diesel, 20 for Luxembourg's petrol and 19 for its diesel (45 required).
Belgium's official rate is a ceiling above the average price that the
Bulletin reports; Luxembourg's maximum price is the Bulletin's own
concept, and the failure there is one of dating.

**Dating of the Bulletin: evidence on the two assumptions**
(`adoption/wob_dating_check.py`, `revision/v3/facts/w0b/w1_dating_evidence.csv`;
45 weeks of 2026 in which every candidate can be computed). The Bulletin's
gross value dated Monday T is set against the daily series of three
countries: Italy (mean of every price of the registry), Belgium and
Luxembourg (maximum price in force). Four candidates: the price of Monday
T (A2), the mean of T−7 to T−1 (A1), the mean of T to T+6, the mean of
T−14 to T−8. Standard deviation of the level difference, petrol / diesel,
in c/l:

| Country | Series | Monday T | Mean of T−7 to T−1 | Mean of T to T+6 | Mean of T−14 to T−8 |
|---|---|---|---|---|---|
| Italy | registry | 2.57 / 2.88 | **0.53 / 0.42** | 3.73 / 4.93 | 4.25 / 5.31 |
| Belgium | maximum | 3.40 / 5.78 | **2.84 / 3.63** | 4.15 / 6.47 | 5.73 / 7.76 |
| Luxembourg | maximum | **0.00 / 1.77** | 2.69 / 4.57 | 3.42 / 5.95 | 6.08 / 10.36 |

- Luxembourg: the Bulletin's value is the maximum price in force on Monday
  T in 45 of 45 weeks for petrol and 44 of 45 for diesel (within 0.5 c/l);
  the weekly changes coincide (0.00 and 2.6 c/l of residual standard
  deviation). Luxembourg follows A2.
- Italy: the Bulletin's series follows the previous week's average (D13
  §4). Italy follows A1.
- Belgium: the Bulletin reports a market price about 6 c/l below the
  maximum, so no equality is expected; the weekly changes of its value
  follow those of the previous week's mean of the maximum (2.4 and 3.3 c/l
  of residual standard deviation) closer than those of the Monday's
  maximum (3.8 and 6.9). Belgium follows A1, on this evidence.
- Finland, Lithuania, the Netherlands: no daily series was collected.

So each assumption misaligns one of the three countries with a daily
series, by about four days. The hierarchy of D13 is unchanged here; the
estimates under the other dating are in the grid (petrol −7.6, diesel
−15.5 in the primary cell; contribution −0.286 points). This is put to the
author in section 11.

## 8. November, for the next phase (not part of the numbers to sign)

| Cell | Petrol: H3 | Petrol: 1 / 11 / 21 Nov | Diesel: H3 | Diesel: 1 / 11 / 21 Nov |
|---|---|---|---|---|
| DiD, primary cell | 1.23 | 2.22 / 6.88 / 11.41 | −10.14 | −10.64 / −7.99 / −0.68 |
| Synthetic DiD, primary cell | 0.25 | 1.03 / 5.62 / 10.35 | −12.08 | −12.56 / −10.05 / −2.74 |
| DiD, all countries | −3.08 | −3.25 / 1.75 / 4.80 | −11.67 | −12.75 / −9.26 / −4.18 |
| Synthetic DiD, all countries | −6.08 | −6.86 / −2.15 / 1.10 | −11.57 | −12.49 / −9.48 / −4.92 |

The gap closes in November and changes sign for petrol: on the weekly
path of the primary cell the donors' net price falls by 27.7 c/l from the
week of 28 September to that of 30 November and Italy's by 18.8. Under A1
the last post week is 23 to 29 November and 30 November carries its
anchor's value. This is the object of the extended analysis; it is
reported here only so that the choice of the headline window is not read
as hiding it.

## 9. Next to the Bulletin note of 30 November

The note's statistic is the mean of 28 September to 25 October, which is
H2 here; its gaps are counted positive when Italy is below the path.

| | Bulletin note | Here (H2 unless stated) |
|---|---|---|
| DiD, main specification | 7.6 / 15.4, range 6.0–9.8 / 13.4–18.0 | 6.14 / 14.03 (primary cell) |
| Synthetic DiD, main specification | 10.3 / 19.4, range 9.4–11.6 / 13.7–20.7 | 7.18 / 13.46 (primary cell); range of H1 6.3–10.7 / 13.3–20.6 |
| All 19 countries, all versions | 7.3–12.5 / 12.5–16.2 | H1 7.2–12.8 / 13.2–17.0 |
| Contribution to the October rate | about −0.30 points | −0.241 points (range −0.203 to −0.378) |

Petrol / diesel, c/l. The diesel estimate sits at the bottom of the note's
DiD range; the petrol estimate is below it.

**Where the difference comes from** (`revision/v3/w1_note_groups.R`,
`revision/v3/facts/w0b/w1_note_groups.csv`). The note's donor groups were
run through the code of this memo. With the note's main group (Estonia,
Finland, Ireland, Lithuania, the Netherlands, Belgium, Luxembourg) and the
primary specification otherwise (8 pre weeks, dating A1), H2 is:

| Donors | DiD | Synthetic DiD |
|---|---|---|
| Note's main group | 7.44 / 15.38 (the note: 7.6 / 15.4) | 10.21 / 19.69 (the note: 10.3 / 19.4) |
| The same without Ireland | 6.88 / 14.06 | 6.32 / 14.09 |
| The same without Estonia (P+IE) | 6.91 / 15.58 | 9.63 / 20.33 |
| P (the primary set) | 6.14 / 14.03 | 7.18 / 13.46 |

The code and the registry series reproduce the note. The primary cell is
lower because the screens of D13 keep two countries out of P: Ireland,
whose levy rises on 1 November (+0.8 and +1.6 c/l on H2 of petrol and
diesel), and Estonia, excluded for a petrol excise change on 5 October
(+0.7 and 0.0), whose petrol net price rose by 3.6 c/l against the P
donors between the pre-period and October. On the all-countries panel
(group E) the same code gives DiD 7.7–9.0 / 13.1–14.6 and synthetic DiD
10.7–11.5 / 13.4–15.3 over the pre-periods and datings (the note:
7.3–12.5 / 12.5–16.2 over all its versions).

## 10. Limits to state with the result

- **Five donors**, of three sizes, and a dating that the Bulletin does not
  document: of the three countries with a daily series, two follow the
  primary assumption and one the alternative (section 7).
- **The fit of the pre-period is loose on the selected panel.** The root
  mean square of the weekly gap around its pre-period mean is 3.2 c/l for
  petrol and 3.7 for diesel over the eight weeks of the primary cell (1.9
  and 1.8 on the all-countries panel), and the weekly gap of petrol swings
  by 7.9 c/l between two adjacent pre weeks (0.7 above its pre-period mean
  in the week of 31 August, 7.2 below in the week of 7 September).
- **Placebo dates.** On the selected panel Italy's four-week effect is the
  5th (petrol) and the 4th (diesel) largest of 22 in absolute value with
  DiD (shares 0.18 and 0.14), the 1st and the 2nd with synthetic DiD; on
  the all-countries panel it is the 1st throughout.
- **Slow pass-through of the diesel excise.** The excise of diesel rose by
  5 c/l on 26 September and by 5 c/l again on 6 October, inside the window;
  each 10 per cent of the two increases not passed through lowers the
  diesel effect by about 1 c/l (D13 §10), about 0.01 points of the rate.
- **Size against the other two estimators.** The estimate for petrol is
  below the range of the Bulletin note for DiD and far from the Brent model
  (17.4); diesel is at the bottom of the note's range and two thirds of
  the Brent model (21.1). Section 9 shows that the difference to the note
  is the two screened donors, Ireland and Estonia, and not the code.
- The station-level layer does not depend on these estimates and is not
  part of this gate.

## 11. For the author at Gate C

1. **The October numbers** of section 1: H1 −5.26 and −13.92 c/l, the
   ranges, and the inflation contribution −0.241 points month on month and
   −0.317 year on year (−0.203 to −0.378 over the cells).
2. **Dating.** D13 makes the previous-week average the primary assumption
   and the Monday price a cell of the grid; the evidence of section 7 says
   that two of the three countries with a daily series follow the first and
   one the second. Two choices:
   (a) keep the hierarchy as signed and state the evidence next to the
   estimate, with the Monday cell −7.6 / −15.5 c/l and −0.286 points.
   **What I recommend**: the dating of three donors is unknown, each
   assumption misaligns one known country, and a primary chosen after the
   estimates were seen would be a different pre-specification;
   (b) make the Monday price the primary and the weekly average a cell of
   the grid (point estimate −7.6 / −15.5 c/l; contribution −0.286 points).
3. **When the live folder switches.** `adoption/output/` still holds the
   paper of record; the new design is in `adoption/output/rebuild/`. The
   registry (`paper_numbers.py`), the exhibits and the PDF move to the new
   design together, which I propose to do at the start of the next phase,
   after a checkpoint commit. Until then the PDF is the second version's
   and the gate checks its numbers; the numbers of section 1 are in this
   memo and in the tables of the results folder, not yet in the registry.
4. **Housekeeping** (nothing is committed since `85cc1ee`): the work of
   this phase is uncommitted; `revision/review/` stays out of git;
   `adoption/output/rebuild/` is kept out of git locally
   (`.git/info/exclude`) and is rebuilt by the scripts, never committed;
   `revision/review/` is now also in `.git/info/exclude`, so that no
   `git add -A` can stage it;
   six files of the first version are written by no script of the chain
   and read by nothing in the pipeline (`adoption/paper_tables_cf.tex`,
   `adoption/paper_tables_infl.tex`, `adoption/paper_appendix_ardl.tex`,
   `adoption/output/survival_results.txt`, `revision/policy_thresholds.csv`,
   `revision/tax_calendar.csv`), and the script that wrote three of them,
   `adoption/make_tables_cf.py`, is not in the chain either: all seven
   could go at the rewrite;
   `data/v2_backup/` and `/tmp/v2_output_backup/` are no longer needed;
   the repository's Python files were never formatted with black (3 of 35
   at `main`); the seven new files of this phase now are, the older ones
   are left as they are unless the author wants a formatting commit.

## 12. Author's decisions at Gate C (6 December 2026)

Recorded as D14 in `revision/decision_log.md`.

1. **Panels:** the all-countries panel is in the main text, the selected
   panel in the appendix as robustness (`revision/decision_log.md`, D14:
   a decision taken after the estimates of section 1 to 4 were reported).
   The numbers of the all-countries panel for the text are in sections 2
   to 5 above; the point estimate is its DiD cell of 3 August–27 September
   under A1: H1 −8.10 / −14.61 c/l, contribution −0.279 / −0.364 points.
2. **Dating:** the hierarchy of D13 stands (A1 primary, A2 in the grid);
   the three donors without evidence are checked against the
   methodological notes of the Bulletin's website.

## 13. Amendment of 6 December: the documented conventions

The author asked at Gate C for the three donors without evidence to be
checked against the Bulletin website. The website publishes a
methodological note per country with the row "Date of data collection or
reference period" (`revision/v3/sources/wob_methodology.md`, notes stored
in `data/external/wob_methods/`). Result:

- Finland, Lithuania and the Netherlands: "Consumer prices on Monday",
  "Consumer prices on Monday", "Consumer prices effective on Monday".
- Belgium is documented as "Monday prices". The inference of section 7
  that Belgium follows A1 is withdrawn: it rested on the co-movement of
  the Bulletin's value with the series of maximum prices, which says how
  the average market price follows the maximum, not which day it refers
  to.
- Luxembourg is documented as a weekly average of the maximum prices; the
  data say the Monday's maximum (45 of 45 and 44 of 45 weeks).
- Of the 19 countries of the all-countries panel, 12 are documented as
  Monday (Austria, Belgium, Cyprus, Germany, Estonia, Finland, Greece,
  Croatia, Lithuania, Latvia, the Netherlands, Portugal), two as the
  previous Friday (France, Slovakia), one as Tuesday to Monday (Spain),
  three as a weekly average (Ireland, Luxembourg, Slovenia), and Malta
  does not state a day.

So the primary dating A1 is four days off for 4 of the 5 selected donors
by documentation and for 12 of the 19 countries of the all-countries
panel; A2 is exact for them. The recommendation of section 11 to keep A1
rested on the evidence of Italy and Belgium alone and does not hold. On
the all-countries panel the primary cell of DiD gives under A2
−9.85 / −16.21 c/l against −8.10 / −14.61 under A1. The hierarchy of D13
is unchanged until the author decides (`revision/decision_log.md`, D14.2).

**Results folder from 6 December 2026.** The new design's outputs are in
`adoption/output/`; the paths `output/rebuild/` above are those of 5
December. The strata, the band variant and the range are now computed on
both panels (`R/wob_counterfactual.R`), and the inflation variants cover
both panels, both datings and the band on each.

**Correction of 6 December (count).** The all-countries panel has 19
donors, the other euro-area members; several passages above said 18. The
lists and every computation always had 19 (placebo countries: 19).
