# D13 — Pre-specification of the counterfactual (for signature)

Date: 5 December 2026. Status: **accepted by the author at Gate B on
5 December 2026**, with the addition of §12; recorded as decision D13 in
`revision/decision_log.md`.

## 0. What was known when this was written

Seen before signing: the estimates of the Weekly Oil Bulletin note of 30
November 2026 (petrol about 8 c/l, diesel about 16 c/l below the no-cap
path, computed on another registry series); the estimates of the second
version of the paper (17.4 and 21.1 c/l, Brent model); the descriptive
facts of the rebuilt data (`revision/v3/memos/w0b_rebuild_facts.md`); the
Bulletin's tax tables; the week-to-week changes of the Bulletin prices
over 1 June–21 September 2026 (data quality).

**Not computed, not looked at:** any comparison of Italy with the donors
after 28 September on the rebuilt data.

The author's decisions of 1–4 December 2026 apply: cross-country
difference-in-differences on net prices is the point estimate, synthetic
difference-in-differences gives the range, the Brent model goes to an
appendix box, public sources only, France out of the donors.

## 1. Estimand

For fuel *f* (petrol, diesel) and day *d*: the gross pump price actually in
force in Italy minus the price that would have been in force without the
cap, in cents per litre (c/l). The no-cap price is everything specific to
Italy from 28 September: the estimate is the effect of the cap on top of
the restraint already in place and includes any other Italy-specific
shock of the period. Excise changes are netted out.

## 2. Data

- **Italy:** the registry. Daily mean gross price of every station and
  both service types (`fuel_daily_prices.csv`, `series = all`, effective
  prices), 1 January–30 November 2026. Net price of day *t* =
  gross / 1.22 − excise in force on *t*, from the official calendar
  (`data/tax.parquet`). The Bulletin's Italian series is not used: its
  net price is computed with the tax of one date, and its excise rows for
  Italy do not follow the official calendar of October and November.
- **Donors:** the Weekly Oil Bulletin, sheet "Prices wo taxes", Euro-super
  95 and automotive diesel, one value per country and Monday
  (`output/tables/wob_weekly.csv`); 48 Mondays in 2026 to 30 November, no
  missing value.
- **Taxes:** the Bulletin's sheets "Excise duties" and "VAT"
  (`output/tables/wob_taxes.csv`).

## 3. Screens and donors

A country is admissible when both hold, for petrol and for diesel, from
Monday 3 August to Monday 30 November 2026:

- **S1, taxes.** No change of excise or VAT recorded in the Bulletin's tax
  tables, and no other levy on pump prices changed (sources below).
- **S2, prices.** No price cap, price freeze, margin cap, fixed or
  regulated maximum price, or restraint negotiated with the government in
  force at any point of the period. A maximum price set by a formula that
  keeps moving with product quotations is admissible.

Evidence, as checked on 5 December 2026. "Read" = the page was opened and
the fact read; "summary" = a search result only.

| Country | S1 taxes | S2 prices | Result |
|---|---|---|---|
| Belgium | pass: no petrol or diesel change in the Bulletin since 2023 | pass: maximum price by formula; a freeze exists only as a bill ([prix-carburant.eu](https://prix-carburant.eu/en/article/belgium-maximum-fuel-prices-programme-contract), 19 Nov 2026, read) | **admissible** |
| Finland | pass: no change in the Bulletin; rate table 1.4–31.12.2026 (vero.fi, read, partial) | pass: no measure; the October package is on income ([prix-carburant.eu](https://prix-carburant.eu/en/article/finland-60-million-fuel-package-distribution-obligation), 19 Nov 2026, read) | **admissible** |
| Lithuania | pass: last change 22 June | no measure found ([LRT](https://www.lrt.lt/en/news-in-english/19/3028178/lithuania-rules-out-fuel-vat-cut-despite-rising-oil-prices), 21 Aug 2026, read) | **admissible** |
| Luxembourg | pass: change of 1 July, before the period | maximum price adjusted weekly; no freeze found (summaries) | **admissible** |
| Netherlands | pass: no change in the Bulletin in 2026 after 1 January | no cap found (summaries) | **admissible** |
| Estonia | diesel pass; petrol 593 → 591 per 1,000 l on 5 Oct in the Bulletin (−0.2 c/l) | no cap found; excise-cut bills rejected 28 Oct ([ERR](https://news.err.ee/1610190451), 30 Oct 2026, read) | not admissible (petrol) |
| Ireland | excise unchanged; the reduced road-fuel levy ends 31 Oct, so the levy rises on 1 Nov ([Irish Examiner](https://www.irishexaminer.com/news/politics/arid-+41903707.html), 28 Aug 2026, read) | none found | headline window only |
| Cyprus | Bulletin: 26 Oct, petrol 429 → 359, diesel 400 → 330 | reduced rates extended inside the period (summaries) | no |
| Greece | pass | margin cap reinstated 1 Oct (5 c/l wholesale, 12 c/l retail) and subsidies (iefimerida.gr, 19 Sep 2026, read by the research pass, not re-checked) | no |
| Slovakia | pass | margin cap of 10 c/l from 1 Oct ([AFP via Connaissance des Énergies](https://www.connaissancedesenergies.org/afp/flambee-des-prix-du-carburant-la-slovaquie-plafonne-les-marges-des-distributeurs-260923), 23 Sep 2026, read) | no |
| Germany, Spain, Austria, Latvia | tax cuts inside the period, recorded by the Bulletin on 1 Oct (Germany, Latvia), 5 Oct (Austria), 7 Sep and 12 Oct (Spain); Austria also a margin cap (summaries) | — | no |
| Portugal | excise revised weekly (Bulletin) | — | no |
| Croatia | changes in September–November (Bulletin) | maximum prices set by decree (summaries) | no |
| Malta | pass | fixed, subsidised prices (summaries) | no |
| Slovenia | pass | regulated margins and maximum prices to 15 Dec (summaries) | no |
| France | pass | TotalEnergies cap | no (author's decision: a box) |

Donor sets:

- **P (primary): Belgium, Finland, Lithuania, Luxembourg, Netherlands.**
  The same set serves the headline window and the extended window.
- **P+IE:** P and Ireland, for the headline window to 31 October only.
- **W (sensitivity, outside the range):** P and Cyprus, Greece, Slovakia.

If a source later shows that a country of P failed a screen, it is
removed, the estimate is recomputed and both are reported.

## 4. Dating of the Bulletin

The Bulletin is dated on Mondays; for the other countries it is not
documented which days the price covers.

- **A1 (primary): previous-week average.** The value dated T is the
  average of Monday T−7 to Sunday T−1. Italy's matching observation is
  the mean of its daily prices over the same seven days. The Bulletin's
  own Italian series is closer to that average than to the Monday itself
  (standard deviation 0.5 against 2.7 c/l for petrol; Bulletin note §3).
- **A2: Monday price.** The value dated T is the price of Monday T.
  Italy's matching observation is its daily price on T.

## 5. Estimators

Weekly net prices: Y_IT(w) for Italy, Y_c(w) for donor c.

- **E1, difference-in-differences.** D(w) = simple mean of the donors.
  g(w) = Y_IT(w) − D(w). gap0 = mean of g over the pre-period weeks.
  Net gap of week w: g(w) − gap0.
- **E2, synthetic difference-in-differences** (Arkhangelsky, Athey,
  Hirshberg, Imbens and Wager, 2021). Weights on donors and on pre-period
  weeks chosen by the published procedure, with the regularization of the
  paper; intercept and time weights included. Computed in our own code
  from the formulas; the authors' package, if it installs, as a check.
- **Hierarchy (fixed).** The point estimate is E1 in the primary
  specification. The range is the smallest and the largest headline
  estimate over the grid of §6.
- **Brent model** (appendix box). The ARDL of the paper on the pooled
  series, with the 34-day backtest from an origin of 24 August and its
  bias; reported to show the error of a single cost driver.
- **Refined-product model** (appendix, conditional). Only if the daily
  maximum prices of Belgium and Luxembourg form a clean daily series: no
  missing working day in 2026, and a weekly mean within 1.0 c/l of the
  Bulletin's value in at least 45 of the 48 weeks. The criterion is fixed
  here; the test is made before any estimate.

## 6. Grid

| Dimension | Values |
|---|---|
| estimator | E1, E2 |
| pre-period | P1 = 3 Aug–27 Sep (8 weeks, primary); P2 = 13 Jul–27 Sep (11 weeks); P3 = 24 Aug–27 Sep (5 weeks) |
| dating | A1 (primary), A2 |
| donors | P (primary), P+IE |

24 cells. The primary specification is E1 / P1 / A1 / P. P2 starts on
13 July and not on 6 July: under A1 the anchor of 6 July covers the week
that straddles Luxembourg's excise change of 1 July.

## 7. From weeks to days: windows and statistics

A net gap of x c/l is a gross gap of 1.22 x (VAT 22 per cent).

- **No-cap daily path.** The weekly net gaps are placed on the Thursday of
  their week (A1) or on the Monday (A2) and interpolated linearly; the
  path is constant before the first and after the last anchor. No-cap
  gross price of day d = (net path(d) + excise(d)) × 1.22.
- **H1, headline window: 28 Sep–31 Oct.** Mean over the 34 days of the
  actual daily price minus the no-cap daily price.
- **H2, four weeks: 28 Sep–25 Oct.** Mean of the weekly gross gaps of the
  four complete weeks (no interpolation).
- **H3, extended window: 28 Sep–30 Nov.** As H1 to 30 November; the weekly
  path is reported complete weeks to 29 November.
- **Reference days:** 1, 11 and 21 October for the headline; 1, 11 and 21
  November for the extended window (registry prices; no official index).
- **Inflation.** October month-on-month contribution with the
  price-updated weights and the band of the plan; annual rate;
  September→November cumulative. The gaps are those of the reference
  days; the weights are moved from December to the reference month with
  the official indices.

## 8. Strata and the band variant

- Strata: roadside self-service, motorway self-service, roadside served,
  motorway served. For each, E1 with Italy's series replaced by the
  stratum's series (same donors, own pre-period gap). Reported next to
  the pooled estimate, with the sum of the stratum gaps weighed by each
  stratum's share of the prices on the reference days.
- Band variant: E1 on the band variant of the pooled series
  (`fuel_daily_band.csv`), appendix.

## 9. Inference

With five donors no asymptotic standard error is reported.

1. **Leave-one-out:** E1 with each donor of P removed (five estimates).
2. **Placebo countries:** each donor of P treated in turn on 28 Sep
   against the other four (E1, P1, A1): the placebo distribution of H1
   and H2, and Italy's rank. The smallest attainable share is 1/6.
3. **Placebo dates:** every Monday from 2 March 2026 (the first with
   eight weeks of registry data before it) to 27 July 2026 (the last with
   four weeks after it before the cap), Italy against P (E1, P1, A1): the
   distribution of the placebo four-week effect, and the rank of the
   actual one.
4. The same three for E2; the jackknife standard error of synthetic
   difference-in-differences where it is defined.

## 10. Reporting rules

- Every cell of the grid is reported. The primary specification stays the
  point estimate whatever its size or sign.
- Any deviation is written to `revision/decision_log.md` before the
  estimates are shown, with the estimates that motivated it.
- The limits are stated with the result: five donors; the dating; the
  slow pass-through of the two diesel excise increases (each 10 per cent
  not passed through lowers the diesel effect by about 1 c/l); the
  estimate is known to be close to the Bulletin note's.

## 11. For the author at signature

| # | Point | Proposed |
|---|---|---|
| 1 | Primary donor set | P (five countries), the same for both fuels and all windows; Ireland in the range for the headline window |
| 2 | Estonia | out: the Bulletin records a petrol excise change on 5 Oct |
| 3 | Dating | A1 primary, A2 in the grid |
| 4 | Headline statistic | H1 on interpolated weeks; H2 alongside |
| 5 | Pre-period | P1 primary |
| 6 | refined-product model | appendix only if the criterion of §5 is met |

Signature: ______________________  date: __________

## 12. Author's decisions at Gate B (5 December 2026)

1. **Accepted.** §1 to §11 stand as written.
2. **Two donor panels** (author). Every estimate is computed and reported
   on two panels:
   - **selected countries** (§3): P is the primary set; P+IE and W as
     there;
   - **all countries**: every other euro-area country of the Bulletin
     (AT, BE, CY, DE, EE, ES, FI, FR, GR, HR, IE, LT, LU, LV, MT, NL, PT,
     SI, SK), no screen applied. It is a robustness panel: it shows what
     the screens are worth, and it is not part of the range of §5.
3. **Station-level layer** (author): it is built and analysed over the
   extended window to 30 November as well; that analysis is kept apart
   from the October-only one.
4. **Band cell** (author): accepted as proposed.
5. **Stations the weekly registry does not list** (author): left out of
   every analysis.
