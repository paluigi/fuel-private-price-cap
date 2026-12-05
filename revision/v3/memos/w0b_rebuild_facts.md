# W0b facts memo — the rebuilt dataset

Date: 2026-12-05. Source: `FUEL_OUTPUT=output/rebuild uv run python -I
adoption/w0b_rebuild_facts.py` on the data built with the default
settings (every station, both service types, 1 January–30 November 2026).
Tables: `revision/v3/facts/w0b/w0b_*.csv`; console output:
`revision/v3/facts/w0b/rebuild/w0b_rebuild_facts_output.txt`. Descriptive
only: no counterfactual is estimated before D13 is signed. Euro per litre
throughout; a difference is in cents per litre (c/l).

## 1. What the data hold

- 22,684,082 price rows: 13,440,018 self-service and 9,244,064 served, 332
  extract days (no extract on 16–17 October), 22,888 stations.
- 410 of the 22,888 stations are in no weekly snapshot of the registry
  and are left out of every series; 198 of them report from the cap date
  on.
- 22,780,573 station-days of effective prices. On an average day of
  October 34,064 petrol and 34,043 diesel prices are in force: 20,26x
  self-service and 13,8xx served, of which 835 petrol and 913 diesel on
  motorways.
- Stations. The registry lists 551 motorway and 24,222 roadside stations
  (latest weekly snapshot; 24,773 stations over its 35 snapshots). Of the
  21,398 stations that report from the cap date on and are listed, 13,016
  report both service types, 918 self-service only and 7,464 served only.
  209 of them have no row in the anagrafica the static attributes are
  read from: they enter the daily series with the type of their weekly
  snapshot, have no province, and the band variant keeps their prices.
- Ceilings. Petrol 2.000 throughout. Diesel: 2.200 (28 Sep–5 Oct), 2.261
  (6–27 Oct), 2.212 (28 Oct–7 Nov), 2.261 (8–9 Nov), 2.212 (10–23 Nov),
  2.261 (from 24 Nov). The steps are read from the tax table; the last one
  (24 November) arrived with the refresh of 5 December.

## 2. Prices by series on key days

Petrol, gross:

| Day | Every price | Self-service | Served | Roadside, self-service | Motorway, self-service | Prices in force (self / served) |
|---|---|---|---|---|---|---|
| 27 Sep | 2.2148 | 2.1599 | 2.2952 | 2.1578 | 2.2511 | 20,280 / 13,839 |
| 28 Sep | 2.1820 | 2.1278 | 2.2615 | 2.1266 | 2.1815 | 20,280 / 13,839 |
| 1 Oct | 2.1265 | 2.0688 | 2.2110 | 2.0682 | 2.0925 | 20,273 / 13,836 |
| 11 Oct | 2.0908 | 2.0349 | 2.1727 | 2.0346 | 2.0477 | 20,285 / 13,834 |
| 21 Oct | 2.0795 | 2.0235 | 2.1619 | 2.0229 | 2.0468 | 20,249 / 13,787 |
| 31 Oct | 2.0650 | 2.0098 | 2.1460 | 2.0092 | 2.0368 | 20,257 / 13,784 |
| 30 Nov | 1.9735 | 1.9181 | 2.0549 | 1.9174 | 1.9498 | 20,141 / 13,683 |

Diesel, gross:

| Day | Every price | Self-service | Served | Roadside, self-service | Motorway, self-service | Prices in force (self / served) |
|---|---|---|---|---|---|---|
| 27 Sep | 2.4302 | 2.3762 | 2.5094 | 2.3741 | 2.4548 | 20,287 / 13,812 |
| 28 Sep | 2.3906 | 2.3370 | 2.4692 | 2.3357 | 2.3832 | 20,287 / 13,812 |
| 1 Oct | 2.3244 | 2.2668 | 2.4090 | 2.2659 | 2.3000 | 20,280 / 13,808 |
| 11 Oct | 2.3051 | 2.2506 | 2.3853 | 2.2500 | 2.2720 | 20,293 / 13,806 |
| 21 Oct | 2.3141 | 2.2590 | 2.3952 | 2.2580 | 2.2992 | 20,258 / 13,759 |
| 31 Oct | 2.2965 | 2.2403 | 2.3793 | 2.2391 | 2.2871 | 20,265 / 13,755 |
| 30 Nov | 2.2399 | 2.1852 | 2.3207 | 2.1841 | 2.2253 | 20,118 / 13,635 |

Changes between the eve of the cap and 31 October (c/l):

| Series | Petrol | Diesel |
|---|---|---|
| Every price | −15.0 | −13.4 |
| Self-service | −15.0 | −13.6 |
| Served | −14.9 | −13.0 |
| Roadside, self-service | −14.9 | −13.5 |
| Motorway, self-service | −21.4 | −16.8 |

From 31 October to 30 November every series falls by a further 5.5–9.2
c/l (petrol −9.2, diesel −5.7 on every price).

## 3. Margins

Monthly means, c/l, gross:

| Margin | Petrol Sep / Oct / Nov | Diesel Sep / Oct / Nov |
|---|---|---|
| Served minus self-service, all stations | 13.4 / 13.8 / 13.6 | 13.4 / 13.6 / 13.7 |
| Roadside: served minus self-service | 13.0 / 13.4 / 13.2 | 13.1 / 13.3 / 13.3 |
| Motorway: served minus self-service | 25.1 / 26.5 / 26.8 | 25.9 / 26.4 / 26.1 |
| Motorway minus roadside, all prices | 15.0 / 8.8 / 10.3 | 13.3 / 9.2 / 11.2 |

The served price is a stable 13–14 c/l above the self-service price in
every month. The motorway premium halves in October: motorway prices
followed the ceiling and fell more than roadside ones, and part of the
fall was reversed in November.

## 4. The band variant

Prices further than 25 per cent from the mean of their province, fuel,
service type and day: 29,278 of 22,780,573 prices (0.129 per cent) over
the eleven months. Share left out by month:

| Series | Sep | Oct | Nov |
|---|---|---|---|
| Every price | 0.15 | 0.18 | 0.17 |
| Self-service | 0.19 | 0.22 | 0.19 |
| Served | 0.09 | 0.14 | 0.15 |
| Motorway, self-service | 0.24 | 0.51 | 0.71 |

Effect on the daily mean (mean without those prices minus mean with
them), c/l: at most 0.08 for petrol (every price, 30 Nov) and 0.33 for
diesel (roadside self-service, 27 Sep, before the cap); on the key days
of October at most 0.24 for diesel (roadside self-service, 1 Oct) and
0.15 on every price. The band leaves out low petrol prices (the mean
rises) and high diesel prices (the mean falls).

## 5. Stale prices

The price in force is at most one day old on half of the station-days.
Share older than a week: 0.6–1.9 per cent; older than 30 days: 0.25–0.70
per cent; older than 90 days: at most 0.05 per cent; the oldest price in
force is 348 days old.

**The horizon of the data leaves a trace on earlier days.** A unit is
alive until the last date it reports, so a station that stops reporting
and reports again later is carried at its old price across the interval.
With extracts to 5 November, 12,318,927 station-days exist to 31 October;
with extracts to 30 November, 696 more do (19 station–fuel units in
October; one station carries a February price from April to October).
Seventeen of the 39,425 roadside units have a later last-seen day and two
more of them are below a ceiling on some day by 31 October. The effect is
small; it is a property of the reconstruction, stated in
`revision/data_lineage.md`. A cap on the carry-forward (a unit is alive
only within N days of its last extract) would remove it at the price of
a new rule for every number. Recommendation: keep the rule and state it.

## 6. Station-level panel (self-service prices, every station, 1 Jul–31 Oct)

4,942,657 station-days; 40,400 station–fuel units: 39,427 roadside and
973 motorway. Below a ceiling on at least one day by 31 October: 33,680
(83.4 per cent) — 32,976 of 39,427 roadside (83.6 per cent), 704 of 973
motorway (72.4 per cent).

The same layer to 30 November, in separate files with the suffix
`_extended`: 6,144,951 station-days; 40,408 station–fuel units; 39,210
below a ceiling on at least one day (97.0 per cent) — 38,352 of 39,435
roadside (97.3 per cent), 858 of 973 motorway (88.2 per cent). Table:
`revision/v3/facts/w0b/w0b_station_units_by_window.csv`.

## 7. The Weekly Oil Bulletin

The workbook holds Mondays from 3 January 2005 to 30 November 2026, 29
countries (`output/tables/wob_weekly.csv`), and the tax tables
(`wob_taxes.csv`). Two facts for D13:

- The Bulletin's excise rows for Italy do not follow the official
  calendar of October and November (they show diesel at 572.90 from 26
  October and 622.90 from 28 October; no 672.90 after 6 October). Italy's
  net price must be computed from the registry with the official tax
  table, as the Bulletin note does.
- The tax screen of the donor candidates is
  `revision/v3/facts/w0b/d13_tax_screen.csv` (`adoption/wob_tax_screen.py`).

## 8. What this changes in the revision

- The pooled series (`all`) is the Italian series of the cross-country
  comparison; the four strata enter as separate estimates (D13).
- The served-minus-self margin and the fall of the motorway premium are
  results to report.
- Table 1 of the paper is to be generated from these data with the
  re-estimation.
- FRED (Brent, USD/EUR) still ends on 3 November: `build_oil_series.py
  --refresh` is needed before the Brent model runs to 30 November.
