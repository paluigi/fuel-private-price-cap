# W2 — The extended window to 30 November

*Phase 4 of the revision plan (`revision/v3/`). Results prepared for Gate D;
none of this is in the paper. Dating: A1 is the primary in every table and A2
is beside it, as the hierarchy stands (D14.2: the choice between them is
yours). Every table below is generated from the outputs by
`revision/v3/w2_tables.R` into `revision/v3/facts/w2_memo_tables.md`; no
number in this memo is typed by hand.*

## 0. Summary

1. **October does not move.** The numbers signed at Gate C come from the cells
   fitted on the headline window; nothing in this phase recomputes them.
2. **The effect on the November inflation rate is small.** With the primary
   cell of the main-text panel: −0.087 points of the all-items index, month on
   month (petrol +0.014, diesel −0.101). The cumulative effect from September
   to November is −0.089 points. The official all-items rate of November,
   −0.3 per cent, would have been −0.21 per cent without the cap.
3. **The ceiling stopped binding during November.** Petrol: Eni held 1.990
   with 97 per cent of its roadside stations at the ceiling until the week of
   2 November, cut to 1.940 in the week of 9 November and to 1.900 by 30
   November; 74 per cent of all roadside stations were at the ceiling in the
   week of 2 November and 3 per cent in the last week, when every brand group
   priced between 1.91 and 1.93. Diesel: every group between 2.18 and 2.20 in
   the last week, against a ceiling of 2.261.
4. **After the fall of the oil price, Italy's prices fell far less than the
   donors'.** Brent lost 29 per cent between 26 October and 9 November. Over
   the five weeks to 30 November the donors' net petrol price fell by
   19.2 cents per litre and Italy's by 6.4 (diesel: 14.4 and 4.7). In the five
   comparable falls since 2010, Italy's net petrol price had stayed within
   +1.0 to +8.9 cents of the donors' after five weeks (six falls for diesel:
   −9.4 to +4.4).
5. **So the gaps of the second half of November are not the effect of a
   binding ceiling.** For petrol the gap turns positive (+4.8 cents per litre
   on 21 November, +5.1 on 30 November): Italian prices were above the
   no-cap path once the ceiling had ceased to bind. How the paper presents
   November is your decision; §7 sets out the options.

## 1. Definitions, written before the estimates

Recorded in the decision log (implementation notes of 6 December, item 11)
before the first computation:

- November price: the mean of the registry prices of 1, 11 and 21 November.
- No-cap November price: the actual price minus the mean gap of the three
  reference days, from the cell fitted on the extended window
  (28 September to 30 November).
- Weights of November: the weights of the consumer price basket, moved with
  the official indices of October (petrol 2.63 per cent, diesel 2.67).
- November effect: weight × (actual − no-cap growth from October to
  November), in points of the all-items rate. Cumulative effect: weight ×
  gap of November over the September price.
- No annual effect for November: the official fuel index of November is not
  published.

## 2. The extended window

| Panel | Estimator | Dating | Petrol, 28 Sep-31 Oct | Diesel | Petrol, first 4 weeks | Diesel | Petrol, 28 Sep-30 Nov | Diesel |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All countries | DiD | A1 | -8.03 | -14.56 | -8.68 | -14.48 | -3.08 | -11.67 |
| All countries | DiD | A2 | -9.63 | -16.24 | -8.93 | -14.51 | -5.43 | -14.31 |
| All countries | Synthetic DiD | A1 | -10.35 | -13.96 | -10.86 | -13.89 | -6.08 | -11.57 |
| All countries | Synthetic DiD | A2 | -11.61 | -16.76 | -10.68 | -15.04 | -7.73 | -14.94 |
| Selected countries | DiD | A1 | -5.16 | -13.87 | -6.14 | -14.03 | 1.23 | -10.14 |
| Selected countries | DiD | A2 | -7.30 | -15.46 | -7.24 | -13.82 | -1.46 | -12.68 |
| Selected countries | Synthetic DiD | A1 | -5.99 | -15.68 | -6.95 | -15.88 | 0.25 | -12.08 |
| Selected countries | Synthetic DiD | A2 | -8.81 | -18.97 | -8.64 | -17.32 | -3.09 | -16.26 |

Cells fitted on the extended window, so their first column differs slightly
from the headline cells of the main text (petrol −8.03 against −8.10, diesel
−14.56 against −14.61): the fit now includes November.

| Panel | Fuel | Dating | 1 Nov | 11 Nov | 21 Nov | 30 Nov | Mean of the three reference days | Average, 28 Sep-30 Nov |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All countries | Diesel | A1 | -12.75 | -9.26 | -4.18 | -6.75 | -8.73 | -11.67 |
| All countries | Diesel | A2 | -15.62 | -12.93 | -8.50 | -8.11 | -12.35 | -14.31 |
| All countries | Petrol | A1 | -3.25 | +1.75 | +4.80 | +5.07 | +1.10 | -3.08 |
| All countries | Petrol | A2 | -6.79 | -1.73 | +1.55 | +4.46 | -2.33 | -5.43 |
| Selected countries | Diesel | A1 | -10.64 | -7.99 | -0.68 | -4.14 | -6.44 | -10.14 |
| Selected countries | Diesel | A2 | -13.81 | -10.59 | -5.22 | -5.29 | -9.88 | -12.68 |
| Selected countries | Petrol | A1 | +2.22 | +6.88 | +11.41 | +10.67 | +6.84 | +1.23 |
| Selected countries | Petrol | A2 | -2.41 | +4.40 | +7.95 | +10.05 | +3.31 | -1.46 |

Reading: the gap narrows through November for diesel under every panel and
dating; for petrol it crosses zero between 1 and 11 November under A1 and
between 11 and 21 November under A2 on the main-text panel (earlier on the
selected panel), and stays positive. The average over the whole extended window (last
column) mixes a period in which the ceiling bound with one in which it did
not.

## 3. Inflation

| Variant | Petrol | Diesel | Both fuels | Cumulative Sep-Nov | All-items rate, official | Without the cap | Effect on the all-items rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DiD, all countries | +0.014 | -0.101 | -0.087 | -0.089 | -0.3 | -0.213 | -0.087 |
| DiD, all countries, Monday dating | -0.029 | -0.142 | -0.171 | -0.173 | -0.3 | -0.129 | -0.171 |
| Synthetic DiD, all countries | -0.033 | -0.103 | -0.136 | -0.137 | -0.3 | -0.164 | -0.136 |
| Synthetic DiD, all countries, Monday dating | -0.063 | -0.151 | -0.213 | -0.214 | -0.3 | -0.087 | -0.213 |
| DiD, all countries, band variant | +0.013 | -0.100 | -0.087 | -0.089 | -0.3 | -0.213 | -0.087 |
| DiD, selected countries | +0.086 | -0.074 | +0.011 | +0.008 | -0.3 | -0.311 | +0.011 |
| DiD, selected countries, Monday dating | +0.041 | -0.114 | -0.072 | -0.075 | -0.3 | -0.228 | -0.072 |
| Synthetic DiD, selected countries | +0.071 | -0.097 | -0.026 | -0.029 | -0.3 | -0.274 | -0.026 |
| Synthetic DiD, selected countries, Monday dating | +0.019 | -0.156 | -0.136 | -0.139 | -0.3 | -0.164 | -0.136 |
| DiD, selected countries, band variant | +0.085 | -0.074 | +0.011 | +0.008 | -0.3 | -0.311 | +0.011 |
**Range over the cells that form the grid of each panel on the extended window (the base set, twelve cells)**

| Panel | Cells | Lowest effect | Highest effect | Lowest cumulative | Highest cumulative |
| --- | --- | --- | --- | --- | --- |
| All countries | 12 | -0.224 | -0.059 | -0.225 | -0.061 |
| Selected countries | 12 | -0.142 | +0.048 | -0.145 | +0.045 |

The October range of the selected panel ran over 24 cells (two donor sets);
on the extended window only the base set is estimated (D13 keeps the second
donor set for the headline window), so the November range covers 12 cells on
each panel.

## 4. Persistence by brand group

**Mean self-service price** (EUR per litre)

| Week | Fuel | Eni | Q8 | Api-Ip | Tamoil | Esso | White pumps | Other brands |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 Sep | Diesel | 2.3496 | 2.3583 | 2.3560 | 2.3483 | 2.3607 | 2.3168 | 2.3477 |
| 28 Sep | Diesel | 2.1935 | 2.2907 | 2.2913 | 2.3024 | 2.3180 | 2.2935 | 2.3124 |
| 02 Nov | Diesel | 2.1955 | 2.2147 | 2.2216 | 2.2227 | 2.2314 | 2.2635 | 2.2488 |
| 09 Nov | Diesel | 2.2074 | 2.2130 | 2.2159 | 2.2093 | 2.2141 | 2.2280 | 2.2232 |
| 16 Nov | Diesel | 2.1995 | 2.1968 | 2.2021 | 2.1895 | 2.1968 | 2.2003 | 2.2009 |
| 23 Nov | Diesel | 2.1969 | 2.1909 | 2.1947 | 2.1790 | 2.1838 | 2.1812 | 2.1866 |
| 30 Nov | Diesel | 2.1900 | 2.1875 | 2.1919 | 2.1761 | 2.1786 | 2.1752 | 2.1810 |
| 21 Sep | Petrol | 2.1449 | 2.1619 | 2.1704 | 2.1494 | 2.1633 | 2.1413 | 2.1550 |
| 28 Sep | Petrol | 1.9942 | 2.0831 | 2.0850 | 2.0905 | 2.1092 | 2.1164 | 2.1147 |
| 02 Nov | Petrol | 1.9904 | 1.9944 | 2.0060 | 2.0024 | 2.0020 | 2.0183 | 2.0065 |
| 09 Nov | Petrol | 1.9640 | 1.9693 | 1.9778 | 1.9753 | 1.9789 | 1.9852 | 1.9790 |
| 16 Nov | Petrol | 1.9424 | 1.9424 | 1.9528 | 1.9375 | 1.9458 | 1.9513 | 1.9467 |
| 23 Nov | Petrol | 1.9270 | 1.9268 | 1.9387 | 1.9186 | 1.9239 | 1.9265 | 1.9229 |
| 30 Nov | Petrol | 1.9137 | 1.9169 | 1.9303 | 1.9128 | 1.9139 | 1.9180 | 1.9133 |

**Share of the stations within one cent below the cutoff** (per cent)

| Week | Fuel | Eni | Q8 | Api-Ip | Tamoil | Esso | White pumps | Other brands |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 Sep | Diesel |  |  |  |  |  |  |  |
| 28 Sep | Diesel | 95% | 29% | 30% | 35% | 12% | 7% | 11% |
| 02 Nov | Diesel | 10% | 50% | 4% | 1% | 5% | 2% | 3% |
| 09 Nov | Diesel | 17% | 25% | 9% | 1% | 6% | 3% | 4% |
| 16 Nov | Diesel | 28% | 4% | 9% | 1% | 4% | 2% | 2% |
| 23 Nov | Diesel | 4% | 1% | 2% | 0% | 1% | 1% | 1% |
| 30 Nov | Diesel | 0% | 1% | 1% | 1% | 0% | 1% | 1% |
| 21 Sep | Petrol |  |  |  |  |  |  |  |
| 28 Sep | Petrol | 95% | 47% | 31% | 36% | 14% | 9% | 14% |
| 02 Nov | Petrol | 97% | 96% | 79% | 83% | 78% | 35% | 53% |
| 09 Nov | Petrol | 45% | 53% | 34% | 39% | 47% | 27% | 30% |
| 16 Nov | Petrol | 3% | 6% | 7% | 5% | 9% | 13% | 9% |
| 23 Nov | Petrol | 2% | 3% | 4% | 3% | 3% | 7% | 4% |
| 30 Nov | Petrol | 2% | 3% | 3% | 3% | 2% | 6% | 4% |

**Share of the stations priced below the cutoff** (per cent)

| Week | Fuel | Eni | Q8 | Api-Ip | Tamoil | Esso | White pumps | Other brands |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 21 Sep | Diesel |  |  |  |  |  |  |  |
| 28 Sep | Diesel | 97% | 48% | 31% | 36% | 15% | 18% | 19% |
| 02 Nov | Diesel | 99% | 89% | 70% | 60% | 56% | 31% | 42% |
| 09 Nov | Diesel | 86% | 86% | 76% | 84% | 75% | 53% | 66% |
| 16 Nov | Diesel | 98% | 96% | 85% | 93% | 88% | 70% | 83% |
| 23 Nov | Diesel | 100% | 99% | 95% | 97% | 97% | 87% | 94% |
| 30 Nov | Diesel | 100% | 99% | 97% | 98% | 98% | 90% | 96% |
| 21 Sep | Petrol |  |  |  |  |  |  |  |
| 28 Sep | Petrol | 96% | 47% | 31% | 36% | 15% | 15% | 18% |
| 02 Nov | Petrol | 99% | 97% | 85% | 89% | 87% | 67% | 82% |
| 09 Nov | Petrol | 99% | 98% | 91% | 95% | 94% | 81% | 91% |
| 16 Nov | Petrol | 100% | 99% | 96% | 98% | 97% | 89% | 95% |
| 23 Nov | Petrol | 100% | 99% | 97% | 98% | 98% | 92% | 97% |
| 30 Nov | Petrol | 100% | 99% | 97% | 99% | 98% | 93% | 97% |

- Petrol. Before the cap the groups priced between 2.141 and 2.170. Eni went
  to 1.990 in the first week (modal at 84 per cent of its stations, 95 per
  cent within one cent of the ceiling). Q8 followed within a week (1.994);
  Api-Ip, Tamoil and Esso converged on 1.999 over October (78 to 83 per cent
  at the ceiling in the week of 2 November, against 31, 36 and 14 in the
  first week). The white pumps came last (35 per cent at the ceiling, mean
  2.018, in the week of 2 November). From the week of 9 November all groups
  moved below the ceiling: Eni to 1.940, then 1.920 and 1.900; in the last
  week the groups are within two cents of one another.
- Diesel. Eni priced at 2.194 in the first week (95 per cent at the 2.200
  ceiling) while the other groups were at 2.29 to 2.32. When the excise step
  of 6 October moved the ceiling to 2.261, Q8 and Tamoil moved up to it
  (modal 2.254 and 2.259) and Eni stayed at 2.190. From the week of 16
  November every group is at 2.18 to 2.20, below the 2.212 ceiling, and the
  return of the ceiling to 2.261 on 24 November moved nobody.
- Motorway stations (in `tables/persistence_weekly.csv`, not in the tables
  above): Eni priced its motorway stations at the ceiling too (1.992 for
  petrol from the first week).

The figure is `figures/fig_persistence.png` (daily mean price by group with
the cutoff, and the weekly share at the ceiling).

## 5. Pass-through of the excise steps

**Ratio of the change of the mean self-service price since the day before the step to the gross change of the excise, all stations**

| Step | Fuel | Gross change (c/l) | Cap | Day 0 | Day 1 | Day 3 | Day 7 | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 04 Jul | Diesel | +6.10 | before | 0.59 | 0.63 | 0.89 | 1.67 |  |
| 06 Oct | Diesel | +6.10 | in force | 0.37 | 0.39 | 0.24 | 0.20 |  |
| 08 Nov | Diesel | +4.88 | in force | 0.08 | 0.31 | -0.07 | -0.29 | next step within the week |
| 10 Nov | Diesel | -4.88 | in force | 0.22 | 0.37 | 0.57 | 0.69 |  |
| 18 Sep | Diesel | +4.88 | before | 1.03 | 1.18 | 1.29 | 1.35 |  |
| 24 Nov | Diesel | +4.88 | in force | -0.02 | -0.07 | -0.16 |  |  |
| 26 Sep | Diesel | +6.10 | before | 0.50 | 0.55 | -0.35 | -1.61 | cap two days later |
| 28 Jul | Diesel | -17.08 | before | 0.55 | 0.73 | 0.59 | 0.53 |  |
| 28 Oct | Diesel | -4.88 | in force | 0.02 | 0.24 | 0.41 | 0.59 |  |
| 04 Jul | Petrol | +6.10 | before | 0.56 | 0.59 | 0.79 | 1.18 |  |

**Diesel, selected steps, by brand group**

| Diesel step | Days after | Eni | Q8 | Api-Ip | Tamoil | Esso | White pumps | Other brands | All stations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 18 Sep | 0 | 1.43 | 0.89 | 1.13 | 0.94 | 1.06 | 0.69 | 0.88 | 1.03 |
| 18 Sep | 7 | 1.67 | 1.15 | 1.34 | 0.99 | 1.32 | 1.29 | 1.35 | 1.35 |
| 06 Oct | 0 | 0.84 | 0.68 | 0.44 | -0.01 | 0.12 | 0.05 | 0.15 | 0.37 |
| 06 Oct | 7 | 0.02 | 0.77 | 0.02 | 0.56 | 0.21 | 0.13 | 0.08 | 0.20 |
| 28 Oct | 0 | 0.00 | 0.00 | 0.01 | 0.00 | 0.01 | 0.06 | 0.03 | 0.02 |
| 28 Oct | 7 | 0.01 | 0.88 | 0.65 | 0.89 | 0.78 | 0.69 | 0.64 | 0.59 |
| 10 Nov | 0 | 0.27 | 0.58 | 0.17 | 0.31 | 0.04 | 0.09 | 0.11 | 0.22 |
| 10 Nov | 7 | 0.55 | 1.06 | 0.53 | 0.68 | 0.51 | 0.80 | 0.72 | 0.69 |
| 24 Nov | 0 | 0.00 | 0.00 | -0.01 | -0.04 | -0.04 | -0.04 | -0.05 | -0.02 |

- Before the cap, an excise increase of 6.10 cents per litre (4 July) was
  passed on by about 56 to 59 per cent on the day and by 79 to 89 per cent in
  three days; the 4.88 cent step of 18 September was passed on in full on
  the day.
- After the cap the cutoff moves by the gross amount of the step, and the
  response differs by where a group stands. On 6 October (+6.10, ceiling
  2.200 to 2.261) Q8, then at the old ceiling, passed 68 per cent on the day
  and 77 per cent after a week; Eni passed 84 per cent on the day and then
  returned to 2.190 (2 per cent after a week); the white pumps and the other
  brands, mostly below the ceiling, passed 5 to 15 per cent. Overall: 37
  per cent on the day, 20 per cent after a week.
- The cut of 28 October (ceiling 2.261 to 2.212) was passed on slowly: 2
  per cent on the day, 59 per cent after a week. The cut of 28 July, before
  the cap, was passed on by 55 per cent on the day and 73 the next.
- The steps of 8 and 10 November cancel within two days; the last step, on
  24 November, was not passed on at all (the ceiling was 6 to 9 cents above
  every group's mean price).

## 6. The fall of November and Italy's lag

**Falls before the cap** (first Monday of each: the donors' net price fell by at least 8 c/l over four weeks)

| Monday | Fuel | Donors, 4 weeks | Italy, 4 weeks | Donors, 5 weeks | Italy, 5 weeks | Italy minus donors, 4 weeks | 5 weeks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 23 Mar 2020 | Petrol | -11.4 | -5.6 | -11.0 | -5.7 | +5.8 | +5.3 |
| 26 Sep 2022 | Petrol | -8.8 | -8.6 | -8.7 | -7.6 | +0.1 | +1.0 |
| 22 Jun 2026 | Petrol | -10.1 | -9.3 | -8.4 | -7.1 | +0.7 | +1.3 |
| 18 Jul 2022 | Petrol | -8.4 | -6.1 | -8.4 | -2.1 | +2.3 | +6.3 |
| 05 Dec 2022 | Petrol | -8.4 | +0.1 | -7.9 | +1.0 | +8.6 | +8.9 |
| 06 Jul 2026 | Diesel | -9.4 | -12.8 | -11.5 | -20.8 | -3.4 | -9.4 |
| 11 May 2026 | Diesel | -10.1 | -10.9 | -10.3 | -5.9 | -0.8 | +4.4 |
| 23 Mar 2020 | Diesel | -9.8 | -5.8 | -9.7 | -6.0 | +4.0 | +3.8 |
| 25 Jul 2022 | Diesel | -11.7 | -11.4 | -9.2 | -9.1 | +0.3 | +0.0 |
| 21 Nov 2022 | Diesel | -10.1 | -5.8 | -8.4 | -6.0 | +4.4 | +2.5 |
| 27 Feb 2023 | Diesel | -8.0 | -7.4 | -7.0 | -4.4 | +0.6 | +2.6 |

**Every Monday since the cap**

| Monday | Fuel | Donors, 4 weeks | Italy, 4 weeks | Donors, 5 weeks | Italy, 5 weeks | Italy minus donors, 4 weeks | 5 weeks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 28 Sep 2026 | Petrol | +10.6 | +11.4 | +11.7 | +12.6 | +0.8 | +0.8 |
| 05 Oct 2026 | Petrol | +5.3 | +3.1 | +10.2 | +4.6 | -2.2 | -5.6 |
| 12 Oct 2026 | Petrol | +3.8 | -5.2 | +5.5 | -1.1 | -9.0 | -6.6 |
| 19 Oct 2026 | Petrol | +0.4 | -10.3 | +3.1 | -5.6 | -10.7 | -8.7 |
| 26 Oct 2026 | Petrol | -3.7 | -12.3 | -2.4 | -11.1 | -8.6 | -8.7 |
| 02 Nov 2026 | Petrol | -6.2 | -5.9 | -6.6 | -12.8 | +0.2 | -6.2 |
| 09 Nov 2026 | Petrol | -11.0 | -2.1 | -10.8 | -6.3 | +8.9 | +4.4 |
| 16 Nov 2026 | Petrol | -14.4 | -3.8 | -15.1 | -4.2 | +10.6 | +10.9 |
| 23 Nov 2026 | Petrol | -16.1 | -5.3 | -18.9 | -6.1 | +10.9 | +12.9 |
| 30 Nov 2026 | Petrol | -16.3 | -6.0 | -19.2 | -6.4 | +10.3 | +12.8 |
| 28 Sep 2026 | Diesel | +15.1 | +14.6 | +14.2 | +15.3 | -0.5 | +1.2 |
| 05 Oct 2026 | Diesel | +8.5 | +1.8 | +13.2 | +3.3 | -6.7 | -9.9 |
| 12 Oct 2026 | Diesel | +2.2 | -9.9 | +6.5 | -5.9 | -12.1 | -12.4 |
| 19 Oct 2026 | Diesel | -2.4 | -13.0 | +2.4 | -9.6 | -10.6 | -12.0 |
| 26 Oct 2026 | Diesel | -2.7 | -18.5 | -1.5 | -12.8 | -15.8 | -11.4 |
| 02 Nov 2026 | Diesel | -0.3 | -3.9 | -2.3 | -15.2 | -3.6 | -12.9 |
| 09 Nov 2026 | Diesel | -1.4 | -1.8 | -3.4 | -9.5 | -0.4 | -6.2 |
| 16 Nov 2026 | Diesel | -5.0 | +1.2 | -4.7 | +1.5 | +6.2 | +6.2 |
| 23 Nov 2026 | Diesel | -10.4 | -0.2 | -9.4 | 0.0 | +10.1 | +9.4 |
| 30 Nov 2026 | Diesel | -14.8 | -8.0 | -14.4 | -4.7 | +6.8 | +9.7 |

The check uses the Bulletin's own series for Italy (weekly, all stations) and
for the donors; it is not an estimate of the cap. It says whether Italy
typically lags the donors when prices fall fast, which is what the DiD
assumes it does not.

## 7. For the author

**How to present November.** The estimates are what they are; the question is
what the paper calls them.

- *(a) Report the November and cumulative effects as computed* (−0.087 and
  −0.089 points), stating in the same breath that the ceiling stopped binding
  during November and that the gaps of its second half measure the distance
  to the donors' path, not a cap. My reading: this is the honest presentation
  and the inflation numbers are the quantity a reader wants.
- *(b) End the causal window when the ceiling stopped binding* (around 8
  November for petrol) and treat 9 to 30 November as an aftermath described
  by the persistence and pass-through tables. Cleaner identification, at the
  cost of a choice of date that the data suggest but do not fix.
- *(c) Quote the average over the whole extended window* (petrol −3.1, diesel
  −11.7). I would not: it averages a binding and a non-binding period, and
  for petrol a negative and a positive gap.

I recommend (a), with the lag described in one paragraph and the comparison
with past falls kept short (five and six episodes). A referee will see that
the petrol gap turns positive; the paper should say it first.

**What can and cannot be said of the lag.** That Italian prices fell by 6
cents when the donors' fell by 19 is a fact. That the cap caused the lag is
not established: it is one episode, and the historical range is wide. The
safe sentence is that the cap coincided with an unusually slow fall.

**Dating.** November adds a reason to settle it. In a month when the donors'
net price fell by about four cents a week, the dating moves the no-cap path
by several cents: the November effect is −0.087 under A1 and −0.171 under A2,
the petrol gap of 21 November +4.8 under A1 and +1.6 under A2. The Bulletin's
documented conventions (12 of the 19 donors report the Monday price) point
to A2. The hierarchy stays as you set it until you decide.

## 8. Checks

- The rows of the grid, the daily path, the inference and the ranks computed
  at Gate C are unchanged by this phase.
- Every station with a self-service price has a brand group and a station
  type (the builder stops otherwise): 19,695 roadside and 446 motorway
  stations on the last day.
- The pass-through table was rebuilt twice after two errors of mine, both
  caught before any number was used: the all-stations mean (a name clash in
  the summary) and the horizons (counted from the day before the step).
- The comparison with past falls was rebuilt twice as well: the lag was first
  taken in the wrong direction, then the petrol rows took the diesel values
  (a data-mask precedence in `dplyr`). The corrected table reproduces the
  Bulletin's values by hand (Austria: 92.9 to 72.9 cents per litre).
- Registry: 118 entries, the new ones computed from the outputs; the tests
  pass in the default and the compat mode.
- Two bugs of the table script were found on inspection: a column order in
  the table of the reference days, and dates printed in the system's
  locale; both fixed.

## 9. Limits

- The comparison with past falls is coarse: weekly data, five and six
  episodes, and Italian excise changes inside some of them (the Bulletin's
  net price is computed with the excise in force, so a step shows for a
  week as a fall of the net price).
- The share at the ceiling counts a station as at the ceiling when its price
  is within one cent below the cutoff; a handful of stations priced between
  the cutoff and one cent above it are counted as above.
- The pass-through of a step measures the change of a mean price since the
  day before; other movements of the week are inside the three- and
  seven-day horizons (the seven-day ratios above one before the cap).
- No inference is computed for November: the placebo dates and countries,
  the leave-one-out and the range of October are not repeated for the
  extended window.

## 10. Files

- Scripts: `adoption/build_brand_series.py`,
  `adoption/R/persistence_november.R`, `adoption/make_fig_persistence.py`,
  `revision/v3/w2_crash_lag.R`, `revision/v3/w2_tables.R`.
- Outputs: `tables/brand_day_prices.csv`, `tables/brand_week_prices.csv`,
  `tables/persistence_weekly.csv`, `tables/excise_steps.csv`,
  `tables/pass_through_steps.csv`, `persistence_november.txt`,
  `figures/fig_persistence.png`, `tables/inflation_november.csv`,
  `tables/inflation_range_november.csv`.
- Facts: `revision/v3/facts/w2_crash_lag.csv`,
  `w2_crash_lag_under_cap.csv`, `w2_crash_lag_summary.csv`,
  `w2_memo_tables.md`.
