# Decision log — v2 revision (branch revision/v2-rewrite)

Working contract: `.zcode/FUEL_CAP_REVISED_REVIEW_AND_AGENT_INSTRUCTIONS_v2.md`
(16-step pack in `.zcode/fuel_cap_agent_pack_v2/`). Original paper frozen at
git tag `paper-v1-2026-11-08` (8 Nov 2026 draft, adoption/paper.tex, 31 pp).

## D1 — Gate cadence (11 Nov 2026, author)
16 per-step STOP gates consolidated into 4 gates: (1) after Steps 01-06,
(2) after Steps 07-09, (3) at Step 12 outline, (4) final Step 16 delivery.
Steps 06 and 12 remain genuine author sign-offs.

## D2 — Workspace (11 Nov 2026, author)
New branch `revision/v2-rewrite` off `feat/counterfactual-brent-ardl` HEAD
(5e6ea5e). Rewrite `adoption/paper.tex` in place; `revision/` holds ledgers,
logs, step reports and memos only. Original tagged, not copied.

## D3 — Boundary rule: strict < (11 Nov 2026, author)
Compliance becomes `prezzo < threshold` (petrol < 2.000; diesel < 2.200 /
< 2.261 / < 2.212). Previously inclusive `<=` (build_station_day.py:113,
build_panel.py:38, src/analysis.py:188). Historical adoption statistics
recomputed under the strict rule; boundary counts (exact 2.000 / 2.200 /
2.261 / 2.221 rows) reported at Gate 1 before any paper number is finalised.

## D4 — Diesel ceiling steps (11 Nov 2026, author)
Operational gross ceiling: 2.200 from 28 Sep; 2.261 from 6 Oct
(2.200 + 0.05 × 1.22); **2.212 from 28 Oct** (2.261 − 0.04 × 1.22 = 2.2122,
rounded to 3 dp), reflecting the 28 Oct diesel excise cut (672.90 → 632.90
EUR/1000 l). Third step added to THRESHOLD_BY_DATE in adoption/config.py and
src/fuel_price_cap/config.py. Note: pre-6-Oct value 2.20 and post-6-Oct
2.261 are "rounded-up operational cutoffs" over the announced nominal
1.99/2.19; the 28-Oct step follows the same mechanical translation rule the
author applies, in the opposite direction.

## D5 — Duration framing (11 Nov 2026, author)
The hard commitment on the cap level ran through 31 October 2026 (author's
institutional knowledge); oil-company communications after 31 Oct are less
clear about continued commitment. Paper therefore: drop the "two months"
claim; state the initial 30-day announcement (25 Sep, Eni) and treat
1 Jul–31 Oct as the analysis window. Web-verify the press release (record
only; the author's statement governs framing).

## D6 — Extended data (11 Nov 2026, author)
`data/mimit_archives/2026_1_tr.tar.gz` + `2026_2_tr.tar.gz` (MIMIT price
archives from 1 Jan 2026) joined to the cached Jul–Oct parquets. Longer
pre-cap window used for ARDL estimation; max lag order raised 10 → 21
(grid p ∈ [0,21], q ∈ [7,21], BIC; oil-lag floors 2/5/7 retained as
sensitivity). Price data otherwise cache-only; MongoDB queried only for
`fuels.tax` (2005 onwards) to refresh data/tax.parquet with full statutory
coverage from January.

## Environment / reproduction premises
- R scripts use `~/Rlibs`; seed 20260928 (analysis_ardl.R:66).
- v1 reproduction must complete from cache BEFORE the D3/D4 config switch.

## D7 — Missing 16–17 October downloads (12 Nov 2026, author)
The two missing MIMIT *extracts* do not create missing *days*: effective
prices are assigned by communication date, so 16–17 October are recovered
from the communications carried by surrounding extracts. The station-day
calendar is therefore built over all calendar days between a pair's first
and last extract appearance (previously: extract dates only). Only a price
change communicated and fully superseded within the two-day gap would be
lost — immaterial, disclosed in a §3.2 footnote. All averages now cover
the full 34 post-cap days (headline numbers essentially unchanged:
gaps 17.45/21.13 c/l, CPI −0.378 pp).

## D8 — Brand compliance at the 28 October ceiling (12 Nov 2026, author)
Author requested an Eni-vs-others compliance check after the excise cut.
Added `brand_compliance_28oct` to `analysis_decomposition.py`, appendix
Table `tab:brand-28oct`, and a §7 paragraph. Finding: Eni ends October at
2.190 €/l (99% compliant, already at the nominal); followers' cuts range
3.8 c/l (Q8, 78%) to 1.8 c/l (white pumps, 15%) — the aggregate
incomplete pass-through is entirely a follower phenomenon.

## D9 — ECM/bounds-test appendix (12 Nov 2026, author)
Added `R/ecm_bounds.R` and appendix Section "Levels relationship: bounds
tests" with Table `tab:ecm-bounds`. Pesaran–Shin–Smith bounds tests
(case 3, same window): F = 1.40 (petrol) / 0.92 (diesel) vs I(0) bound
≈4.92; t = −1.63 / −0.60; ECT insignificant. No levels relationship over
2026 → long-run elasticities not identified; formalizes the paper's
range-reporting + forecast-validation stance.

## D10 — January window confirmed (12 Nov 2026, author)
Author confirmed the January fit as the baseline (item 1 of the memo);
July remains the shown sensitivity. Title reorder and map pair also
confirmed.

## D11 — Additions round (13 Nov 2026, author)
Author instructions: include the discrete-time hazard model (placement
decided on results) and keep one province-map pair in the appendix;
November data dropped from scope. Outcome: hazard model confirmatory
(every Cox gradient intact; baseline spikes at the 1 Oct wave and the
6 Oct excise step) -> appendix table tab:hazard-dt + one section-7
sentence. Maps restyled (make_v2_maps.py, sequential blues, common
scale); old amap_* files retained on disk for the audit trail but no
longer referenced.

## D12a — Author copy edits on paper.tex (13 Nov 2026, uncommitted hand edits)
Recorded verbatim-relevant points so regenerated prose never reverts them:
16-17 October is OUR data-acquisition failure (not MIMIT non-publication);
communication duty since mid 2023; motorway stations "generally follow
different dynamics" (not regulated higher); net-of-tax "is a price received
along the supply chain" (dropped the 'not a retail margin' clause);
ECOICOP class named in English with a lubricant/other-fuels footnote;
spec table labels "fit from Jul" (no 'v1 window'); intro sentence trimmed.

## D12 — Final adjustment round (13 Nov 2026, author)
Seven author-requested changes, all implemented:
1. **No-region stations dropped** from hazard + LPM (prep() filter in
   revision_samples.R; build_person_period.py): 49 of 39,425 units
   (0.12%). "(no region)" rows gone from LPM tables; hazard fixed effects
   now 20 regions.
2. **NIC → HICP.** New adoption/download_hicp.py fetches Eurostat
   `prc_hicp_iw` (weights) and `prc_hicp_minr` (monthly index/rates) for
   ECOICOP v2 class CP0722 + children CP07221 (diesel) / CP07222
   (petrol), geo IT, cached in data/external/. 2026 item weights (per
   mille): class 47.03, petrol 23.39, diesel 20.99, other fuels 2.22,
   lubricants 0.43. The published petrol/diesel weights REPLACE the 50/50
   assumption (equal/45-55/55-45 splits remain sensitivities). New
   headline: CPI effect −0.369 pp (petrol −0.178, diesel −0.191);
   sensitivities −0.39/−0.40/−0.39/−0.40; spec range −0.37…−0.41;
   AR-only −0.29. Validation: our Aug–Sep reference-day MoM (+4.79/+5.96%)
   vs official HICP September rates (+4.8/+6.0%) — within 0.1 pp. October
   fuel items unpublished at writing time.
3. **Abstract rewritten** to main messages (3 magnitudes: ~20 c/l, 0.4 pp,
   measurement correction clause).
4. **Conclusion close rewritten** macro-coherent (measurability of a
   voluntary cap's inflation effect via public registry + transparent
   projection); operational registry details removed.
5. **Maps zoomed** to tight Italy bounds (6.7–18.6E, 36.4–47.15N; Pelagie
   cut, Sicily+Sardinia kept), portrait aspect, caption notes islands.
6. **Euro symbol out of prose** (spelled "euro per litre/barrel"; ~9
   sites); tables untouched except the one note rewritten.
7. **Appendix E (data dictionary) dropped** — replication package lives in
   the GitHub repo; appendix now ends at D.

## W0 — Verification sprint (5 Dec 2026, v3 review round; a record, not a decision)

Branch `revision/v3-reviews`. v2 reproduces exactly (52 result files,
record in `revision/v3/facts/00_reproduce_v2.md`). The sprint compared
every number typed in the text with the outputs and corrected those the
outputs do not support: 23 entries, W-01 to W-23 in
`revision/claim_ledger.csv`, each with the output that decides it. No
estimate, sample or ceiling changed; the design stays as of D12a until
D13. From here on a number reaches the paper only as a macro generated
from the outputs (`adoption/paper_numbers.py` renders
`adoption/paper_numbers.tex`), and `revision/check_numbers.py` fails when
the file is stale, when a number is typed, or when a macro is defined and
not quoted. Facts the reviews left open are in
`revision/v3/memos/w0_facts.md`.

## W0b — Dataset rebuild (5 Dec 2026, v3 review round)

Branch `revision/v3-reviews`. The author's answers of 1–4 December 2026
are applied; items marked "agent" are my reading of them and are put to
the author at Gate B.

**Inputs.** The July–November cache was re-extracted from MongoDB with
both service types (10,323,259 rows to 30 November); its self-service rows
to 5 November coincide, row for row, with the 5,115,727 rows of the cache
built incrementally until 6 November. The January–June archives were read
again in the same layout (12,360,823 rows); the panel has 22,684,082 rows
and 332 extract days. The excise calendar was refreshed (63 changes to
24 November 2026; no cached row changed). Record:
`revision/00_reproduction_manifest.md`.

**Design as built.**

1. Every station and both service types; one row per extract date,
   station, fuel and service type (`is_self`).
2. Daily series by `series`: `all` (every price, self-service and served
   weighed by the number of prices), `self`, `served`, `road`, `motorway`
   and the four crossed. The pooled series is the Italian series of the
   cross-country comparison.
3. Station type from the station's latest weekly registry snapshot. A
   station the registry does not list has no type and enters `all`,
   `self` and `served` only (0.3 per cent of the station-days). (agent)
4. Band variant, appendix: a price further than 25 per cent from the mean
   of its province, fuel, service type and day is left out; the mean is
   taken before any drop, a day-cell of fewer than two prices and a
   station without a province keep their prices. (author: the band and
   the mean; the cell definition is the agent's)
5. Station-level layer on self-service prices of every station, roadside
   and motorway, 1 July–31 October (`MICRO_TO = OCTOBER_TO`). (agent)
6. Diesel ceiling from the excise (author, 5 December): from the cap date,
   2.200 plus 1.22 times the change of the excise from 622.90 EUR per
   1,000 l, on the three-decimal grid; the steps are read from the tax
   table (6 Oct 2.261, 28 Oct 2.212, 8 Nov 2.261, 10 Nov 2.212, 24 Nov
   2.261). Days before the cap carry the announced level, as the
   at-ceiling flag of the pre period is a descriptive column only.
7. Windows: `OCTOBER_TO` (31 October, headline) and `MACRO_TO` (30
   November, end of the data) replace the single end date.
8. The effective-price rule is kept (a unit is alive until the last date
   it reports). With the longer data, a station that reports again later
   is carried at its old price across the interval: 696 station-days to
   31 October, 17 units with a later last-seen day, two more units below
   a ceiling by 31 October. Recommendation: keep the rule and state it
   (`revision/v3/memos/w0b_rebuild_facts.md`, section 5).
9. The rebuilt panels have a fixed row order, so that repeated builds give
   the same file.

**Regression (Gate B).** `Rscript revision/v3/gate_b_regression.R` runs
the builders and the estimators on the slice and in the layout of the
second version (`FUEL_COMPAT=1`, extracts to 5 November) and compares
every output with `revision/v3/baseline_v2/`: 51 files, none differs
unexpectedly, 8 differ for the reasons recorded at Gate A. Amended the
same evening: 6 of the 51 are results of the first version that no script
of the chain writes and nothing reads (`UNPRODUCED` in
`compare_baseline.py`); 45 files are regenerated, 19 byte-identical, 18
equal within rounding, 8 as listed. The code that reproduces the second
version is frozen in `revision/v3/frozen_gate_b/` and the regression runs
there (`revision/v3/facts/00_reproduce_v2.md`).

**Plumbing.** `FUEL_OUTPUT` redirects a run to another results folder;
`fastexcel` was added to the project to read the Weekly Oil Bulletin
workbook; `build_wob_series.py` and `wob_tax_screen.py` read it;
`w0b_rebuild_facts.py` writes the coverage tables.

**Not done at this gate.** The Brent and USD/EUR series still end on 3
November (`build_oil_series.py --refresh`); Table 1 of the paper is still
generated from the outputs of the second version; the estimators run on
the rebuilt series only after D13 is signed.

## D13 — Pre-specification of the counterfactual (5 Dec 2026, author)

`revision/v3/memos/D13_counterfactual_prereg.md` is accepted as written,
with two additions made at Gate B:

1. Every estimate is reported on two donor panels: the selected countries
   of the memo (primary) and all the other euro-area countries of the
   Bulletin with no screen (robustness, outside the range).
2. The station-level layer is also analysed over the extended window to
   30 November, in files and analyses kept apart from the October-only
   ones.

Also decided at Gate B: the band cell as proposed (province × fuel ×
service type × day); stations the weekly registry does not list are left
out of every analysis (they were: 198 of the 21,596 stations reporting
from the cap date on).

**W0b, amended the same day.** Items 3 and 5 of the W0b record are
replaced by the two decisions above: only listed stations enter the daily
series; the station-level layer has two windows (`config.MICRO_WINDOWS`),
the second with files carrying `_extended`.


## D13 — implementation notes (5 Dec 2026, written before the first estimate)

Fixed by the agent to make the memo operable; none changes a choice of
the memo or of the author. No comparison of Italy with a donor after 28
September had been computed when this was written.

1. **Weeks and anchors.** Under A1 the Bulletin value dated T is matched
   with Italy's mean over Monday T−7 to Sunday T−1 and placed on Thursday
   T−4; under A2 it is matched with Italy's price of Monday T and placed
   on T. The pre weeks are the *k* Bulletin dates before the cap (the
   last is 28 September under A1, 21 September under A2). The post weeks
   of a window are the Bulletin dates whose anchor day falls inside it:
   five in the headline window under both datings (A1: 5 October to
   2 November, anchors 1 to 29 October; A2: 28 September to 26 October),
   nine under A1 and ten under A2 in the extended window. H2 is the mean
   of the weekly gross gaps of the four weeks of 28 September to
   25 October (A1: T = 5, 12, 19, 26 October; A2: T = 28 September, 5,
   12, 19 October).
2. **Synthetic DiD** is Algorithm 1 of Arkhangelsky, Athey, Hirshberg,
   Imbens and Wager (2021): the noise level from the donors' first
   differences, ζ = T₁^{1/4} σ̂ on the donors' weights and 10⁻⁶ σ̂ on the
   weeks' weights, an intercept in both, solved over the simplex as in
   the authors' package (`synthdid`: Frank-Wolfe), without the package's
   optional sparsification round, which is not part of the algorithm.
   Own code, checked against the package in a temporary library if it
   installs. The weights use the mean of the post weeks, so the estimator
   is fitted on the post weeks of the headline window and, separately,
   on those of the extended window.
3. **Jackknife.** The jackknife of Algorithm 3 is defined for more than
   one treated unit; the authors' code returns none with one. Italy is
   one, so no jackknife standard error is reported for E2 and its
   inference is the three placebo procedures of section 9. The package's
   default sparsification round is computed once next to the primary E2
   cell, as a check on the solver; it is not a cell of the range.
4. **Placebo dates.** Under A1 a placebo cap on Monday *m* uses the eight
   weeks T = *m*, …, *m*−49 and the four weeks T = *m*+7, …, *m*+28;
   under A2 the eight Mondays before *m* and *m*, *m*+7, *m*+14, *m*+21.
5. **All-countries panel.** Every item of the memo that names a donor set
   is also computed with the 19 countries in place of P: the grid has 12
   cells on that panel, and leave-one-out, placebo countries, placebo
   dates, the strata and the band variant are computed on it as well. It
   is not part of the range.
6. **Extended window.** P+IE is a cell of the headline window only (the
   Irish levy rises on 1 November); H3 and the November reference days
   are computed for P and for the all-countries panel.
7. **Sign.** A gap is the actual price minus the no-cap price: a negative
   gap is a price below the no-cap path.
8. **Solver file.** `adoption/R/wob_sdid.R` holds the estimator;
   `adoption/R/wob_counterfactual.R` the grid, the paths and the
   inference of D13; both write to the results folder of `FUEL_OUTPUT`.
   The own estimator was checked against the authors' package, installed
   in a library of its own outside the repository, before the first
   estimate: 19 panels, largest absolute difference 7 × 10⁻¹⁵
   (`R/wob_sdid_check.R`).
9. **Placebo countries.** A donor has no daily series, so the placebo
   statistic named H1 is the mean of the weekly gross gaps over the post
   weeks of the headline window; Italy's value of the same weekly
   statistic gives the rank, and the interpolated H1 is reported next to
   it. The rank is that of the absolute value: 1 is the largest.
10. **P+IE under A1.** The post week dated 2 November contains 1
    November, the day the Irish levy rises; at the levy change of
    1 c/l passed on the day it would move H1 of that cell by about
    0.02 c/l. The cell is kept as specified.

## W1 — The counterfactual and the inflation contribution (5 Dec 2026, v3 review round; a record, not a decision)

Branch `revision/v3-reviews`. D13 is estimated as signed: no deviation
from the memo and no change of the primary specification. Results in
`revision/v3/memos/w1_counterfactual_results.md`; results folder
`adoption/output/rebuild/` (not committed, rebuilt by the chain of
`revision/reproduction_instructions.md`).

**Inputs.** FRED refreshed (Brent to 1 December 2026, USD/EUR to 23
November; no earlier value revised; the days after the last quote carry
it). The all-items index added to the Eurostat inputs, and the fuel
indices of October 2026. The excise in force on every day is exported by
`build_fuel_daily.py` (`excise_daily.csv`). The daily maximum prices of
Belgium and Luxembourg are downloaded (`build_product_cost.py`). The
frozen regression ran again after the FRED refresh: 45 files compared,
0 differ unexpectedly, 8 as listed, 6 not produced by the chain.

**Tests fixed before the estimates.** The own synthetic DiD agrees with
the authors' package on 19 panels (largest absolute difference 7 × 10⁻¹⁵).
The criterion of D13 §5 on the refined-product model is not met (2 to 20
weeks of 48 within 1.0 c/l): that model is not estimated.

**Scripts.** `R/wob_sdid.R`, `R/wob_counterfactual.R`,
`R/inflation_tables.R`, `R/brent_box.R`, `R/wob_sdid_check.R` (optional),
`build_product_cost.py`, `wob_dating_check.py`, `make_fig_cf_paths.py`,
`revision/v3/w1_note_groups.R`.

**Results (October, headline window).** Primary cell (DiD, 3 August–27
September, dating A1, donors P): H1 −5.26 c/l for petrol and −13.92 for
diesel; H2 −6.14 and −14.03. Range over the 24 cells: −10.70 to −3.92 and
−20.61 to −12.14. Synthetic DiD in the primary cell: −6.32 and −13.28.
All-countries panel: −12.79 to −7.16 and −17.00 to −13.21. Band variant:
−5.28 and −13.84. Contribution of the two fuels to the October rate:
−0.241 points month on month (official rate 1.2 per cent) and −0.317 year
on year (official 5.6 per cent); over the cells −0.203 to −0.378; band
−0.240 and −0.316. Brent model (appendix box): −17.39 and −21.20, with a
backtest error of 3.6 and 4.8 c/l over 34 days before the cap.

**Checks.** The primary cell, the gaps of the reference days and the
October contribution were recomputed with a separate code: agreement to
the fourth decimal (fifth for the contribution).

**Findings put to the author at Gate C.**

1. **Dating of the Bulletin.** Italy and Belgium follow A1 (the previous
   week's average); Luxembourg follows A2 (the maximum price of the Monday
   itself, in 45 of 45 and 44 of 45 weeks). No daily series was collected
   for Finland, Lithuania and the Netherlands. The hierarchy of D13 is
   kept. With A2 the primary cell gives −7.61 and −15.50, and the
   contribution −0.286 points.
2. **Against the Bulletin note of 30 November.** Its donor groups, run
   through the same estimators, reproduce its figures (DiD 7.4 / 15.4
   against its 7.6 / 15.4). The primary cell is lower by the two donors
   the screens of D13 leave out, Ireland and Estonia.
3. **Inference.** Leave-one-out: −4.14 to −6.35 (petrol) and −13.28 to
   −14.89 (diesel). Placebo countries: Italy ranks 2nd of 6 for petrol with
   DiD and 1st otherwise. Placebo dates: Italy's four-week effect ranks
   5th and 4th of 22 with DiD on the selected panel, 1st and 2nd with
   synthetic DiD, 1st throughout on the all-countries panel.
4. **November, for the next phase.** The gap closes and changes sign for
   petrol (H3 +1.23 with DiD, +0.25 with synthetic DiD); diesel H3 −10.14
   and −12.08.

**Not done at this gate.** The registry, the exhibits and the PDF still
carry the numbers of the paper of record; the station-level layer is not
re-estimated; the extended analysis to 30 November is the next phase.

## D14 — Two panels in the text; dating kept (6 Dec 2026, author)

Answer given at Gate C, after the estimates of both panels had been
reported (`revision/v3/memos/w1_counterfactual_results.md`, 5 December).

1. **Panels.** The all-countries panel is in the main text and the
   selected panel goes to the appendix as robustness. The author's words:
   "Put the all-countries panel in the main text, the selected panel as
   robustness in the appendix. We aim to position the results in a more
   appealing way."
   - This replaces the hierarchy of D13 §5 and §6 (point estimate on the
     selected panel; all-countries panel a robustness outside the range).
     It is a decision taken after the estimates were seen, and it moves
     the headline estimate: H1 of the primary specification (DiD, 8 pre
     weeks, dating A1) from −5.26 / −13.92 c/l on the selected panel to
     −8.10 / −14.61 on the all-countries panel, and the October
     contribution from −0.241 to −0.279 points.
   - What does not change (agent's reading, put to the author at Gate D):
     every cell of both panels is reported, the selected panel complete
     with its range in the appendix; the paper describes the two panels
     by their properties (the all-countries panel has no screen, so no
     judgement enters its donor list, and its pre-period fit is closer:
     root mean square 1.9 against 3.2 c/l for petrol) and describes
     neither as pre-specified.
2. **Dating.** The hierarchy of D13 stands: A1 (the previous week's
   average) primary, A2 (the Monday price) in the grid. The other three
   donors (Finland, Lithuania, the Netherlands) are to be checked against
   the methodological notes of the Bulletin's website.
3. **Checkpoint and next phase.** A checkpoint commit is made, and Phase
   4 (the extended analysis to 30 November) starts.

**D14.2, the check made (6 December 2026).** The Bulletin website
publishes a methodological note per country
(`revision/v3/sources/wob_methodology.md`). Finland, Lithuania and the
Netherlands document the price of Monday; so do Belgium and, on the
all-countries panel, Austria, Cyprus, Germany, Estonia, Greece, Croatia,
Latvia and Portugal (12 of 19); France and Slovakia the previous Friday,
Spain a Tuesday-to-Monday average, Ireland, Luxembourg and Slovenia a
weekly average, Malta none. The primary dating A1 is therefore four days
off for four of the five selected donors by documentation, and A2 is
exact for them. The agent withdraws its recommendation to keep A1 and
puts the choice to the author: keep A1 (D14.2 stands) or make A2 the
primary on the documented conventions. Until the author decides, A1 is
the primary in every table and A2 stands next to it.

## D13 — implementation notes, extended window (6 Dec 2026, written before the first estimate of November)

The counterfactual of the extended window (H3, the November reference
days) was computed with the grid on 5 December and is reported in the W1
memo, section 8. The two effects below had not been computed when this was
written.

11. **November and the cumulative effect** (D13 §7).
    (a) The cells are those of the grid fitted on the post weeks to 30
        November; P+IE has no extended window (note 6). A gap of a
        November day is the gap of that cell.
    (b) A month's price is the mean of the registry prices of its three
        reference days (every price; the band series for the band cells).
        The no-cap price of November is the actual price minus the mean
        gap of 1, 11 and 21 November.
    (c) The weights of November are the 2026 weights moved from December
        2025 to October 2026 with the official indices, the last
        published for the fuels: w = w2026 × (I_Oct / I_Dec) / (T_Oct / T_Dec).
    (d) **November effect, month on month:** w_Nov × (g_actual − g_nocap)
        × 100 points of the all-items rate, with g = P_Nov / P_Oct − 1 on
        registry prices. It is negative when the cap lowered the rate.
        The official all-items rate of November is printed next to it.
        The fuel items have no official index for November, so there is
        no validation of the registry rates for November and no annual
        effect.
    (e) **Cumulative effect, September to November:** w_Nov ×
        (P_Nov_actual − P_Nov_nocap) / P_Sep × 100 points of the all-items
        level with September = 100. Since the no-cap price is the actual
        one minus the gap, it is w_Nov × gap_Nov / P_Sep: the November gap
        times the November weights, relative to the September price.
        (Wording corrected on 6 December, after the first computation and
        before any number was reported: the first version of this item
        said it equals the October effect plus the November effect, which
        holds only gap by gap and weight by weight, not for the two
        published monthly effects.)
    (f) The variants are those of October: both panels, both estimators,
        both datings and the band on both panels.

## W2 — The extended window to 30 November (6 Dec 2026, v3 review round; a record, not a decision)

Phase 4 of the plan. No decision of the author is involved; the definitions
of the two November effects are item 11 above, written before they were
computed. Results in `revision/v3/memos/w2_extended_window.md`, to be
signed at Gate D with the station-level results. Results folder:
`adoption/output/` (the live folder of the new design since 6 December;
the outputs are rebuilt by the chain of `revision/reproduction_instructions.md`).

**Scripts.** `adoption/build_brand_series.py` (self-service prices by
brand group, stratum, fuel and day or week), `adoption/R/persistence_november.R`
(weekly table, excise steps, pass-through), `adoption/make_fig_persistence.py`,
`revision/v3/w2_crash_lag.R` (Italy against the donors in past falls),
`revision/v3/w2_tables.R` (the tables of the memo, printed from the
outputs).

**Definitions used, written with the scripts.** "At the ceiling": a price
from one cent to just below the cutoff. "Pass-through": the change of a
group's mean price from the day before an excise step, at 0, 1, 3 and 7
days, over 1.22 times the change of the excise. "A fall": the donors'
mean net price down by at least 8 c/l over four weeks, the first Monday of
each, eight weeks apart, since 2010.

**Results (main-text panel, dating A1).**

- November effect on the all-items rate, month on month: −0.087 points
  (petrol +0.014, diesel −0.101); cumulative September to November:
  −0.089 points; official all-items rate of November −0.3 per cent, −0.21
  without the cap. Monday dating: −0.171 and −0.173. Synthetic DiD: −0.136.
  Selected panel: +0.011.
- Gaps on the reference days of November: petrol −3.25, +1.75, +4.80 c/l;
  diesel −12.75, −9.26, −4.18. Average over 28 September to 30 November
  (cells fitted on the extended window): petrol −3.08, diesel −11.67.
- Persistence (roadside self-service stations, petrol): Eni at 1.990 from
  the first week, 97 per cent of its stations at the ceiling until the week
  of 2 November, 1.940 from the week of 9 November, 1.900 on 30 November;
  all stations at the ceiling: 38 per cent in the first week, 74 in the
  week of 2 November, 3 in the last.
- Pass-through of a +6.10 c/l step: 0.56 on the day and 1.18 after a week
  before the cap (4 July, petrol); 0.37 and 0.20 under the cap (6 October,
  diesel). The step of 24 November was not passed on (−0.02 on the day).
- The fall of November: Brent −29 per cent from 26 October to 9 November;
  net price over the five weeks to 30 November: donors −19.2 c/l, Italy
  −6.4 (petrol); −14.4 and −4.7 (diesel). In the falls of the same size
  before the cap (five for petrol, six for diesel), Italy's difference to
  the donors after five weeks lay between +1.0 and +8.9 (petrol) and −9.4
  and +4.4 (diesel); it is +12.8 and +9.7 in November 2026.

**Findings put to the author at Gate D.**

1. **The ceiling stopped binding in November.** The gaps of the second
   half of the month are not the effect of a binding ceiling; for petrol
   the gap is positive from 11 November (+5.1 c/l on 30 November). The memo
   lists three ways of presenting November and recommends reporting the
   November and cumulative effects as computed, with that statement.
2. **The dating matters more in November** (a fall of about four cents a
   week in the donors' net price): the November effect doubles from A1 to
   A2. Added to D14.2; the hierarchy is unchanged until the author decides.
3. **Count corrected.** The all-countries panel has 19 donors, the other
   euro-area members; "18" in the W1 record, in D14.2 and in the memos was
   a slip of the agent (see the correction notes in the two files).

**Checks.** The rows of the grid, of the daily path, of the inference and
of the ranks computed at Gate C are unchanged. Two errors in the
pass-through script and two in the comparison with past falls were found
by the agent's checks before any number was reported; both scripts were
rebuilt and their tables reproduce the source values by hand. The registry
has 118 entries; the tests pass in the default and the compat mode.

**Not done at this gate.** No inference for November; no station-level
estimate on the extended window (Phase 5); the exhibits of the paper still
carry the numbers of the paper of record.

## W5 — implementation notes, station level (6 Dec 2026, written before the estimates of Phase 5)

The author chooses the main-text station-level model at Gate D, after both
sets of results (duration models, price-level regressions) have been shown;
no selection criterion is fixed beforehand (D14 of 5 December, point 2).
These notes fix what is computed, not what is preferred.

1. **Units and adoption.** A unit is a station and a fuel, on self-service
   prices, roadside and motorway stations alike. A unit adopts on the first
   day from 28 September on which its price is strictly below the cutoff of
   the day; a unit that does not adopt by the end of the window is
   censored there. Two windows: 28 September to 31 October (the headline
   window) and 28 September to 30 November (the extended window); every
   model is estimated on both.
2. **Brand groups** are those of the brand series: Eni, Q8, Api-Ip, Tamoil,
   Esso, the white pumps (the registry's `Pompe Bianche`: an unbranded
   station), and every other bandiera together.
3. **One definition each.** A white pump is a station whose bandiera is
   `Pompe Bianche`; an independent operator is one with fewer than ten
   stations (`INDEPENDENT_MAX_STATIONS`). Both live in `adoption/config.py`
   and no script selects on the literal string.
4. **Announcing brands**: Eni, Q8 and Api-Ip (`ANNOUNCING_BRANDS`), the
   three networks at the ceiling in the first week (W2). To be checked
   against the dated sources of `revision/v3/sources/announcements.md`; a
   sample excluding Eni alone is estimated next to the sample excluding
   the three.
5. **Exposure of a station**: on the eve of the cap (27 September), among
   the other stations with a self-service price of the same fuel within R
   kilometres, the share that carry the banner of an announcing brand.
   R = 3 kilometres is the baseline, 1 and 5 are the alternatives. A
   station without another station within R has no exposure value. The
   positions are those of the station-level layer (the 1-km grid cell of
   the station, EPSG:3035), the banner is the one of the station's static
   attributes.
6. **Outcomes of the exposure regressions**: the change of the price since
   the eve, in cents per litre, and the gap to the cutoff of the day, on
   28 and 29 September and on the Mondays to 26 October (to 30 November on
   the extended window).
7. **Exposure models**: least squares of an outcome on the exposure with
   a motorway indicator, the price of the eve, the logarithm of the
   population of the cell, the distance to the nearest other station and
   region fixed effects; standard errors clustered by operator, and by
   brand as the alternative. A second version adds brand-group fixed
   effects; a third interacts the exposure with the brand group.
8. **Duration models**: Cox with Efron ties on the covariates of the
   station-level layer (distance to the nearest other station, distance on
   the first day to the nearest station below the cutoff, population per
   cell, gap to the cutoff before the cap, number of stations of the
   operator, fuel, brand group), standard errors clustered by operator;
   the discrete-time logit hazard with day fixed effects on the same
   covariates. **Price-level regressions**: a linear probability model of
   adoption by the end of the window on the same covariates and region
   fixed effects. The number of units each fit uses is printed from the
   fit.
9. **Operator proxy** (appendix only): for a brand group, the operator
   with the most stations under the banner marks the company-owned
   stations; the other operators of the banner are dealers.

## W4 — Sources for the framing (6 Dec 2026, v3 review round; a record, not a decision)

`revision/v3/sources/announcements.md`: dated public sources for the
institutional section, collected in a separate run with web access (told
not to read `revision/review/` or any `.env` file and to list a source
only if fetched), then verified by the agent: eight key pages fetched
again, all carrying the facts quoted; one correction on the re-fetch (the
diesel level at the extension of 23 October is 2.25 in Il Post as in the
other reports; the run had read 2.19). Nothing is written in the paper.

**What the sources establish.**

- The government's role: Q8 acts "accogliendo l'invito del governo
  italiano"; Palazzo Chigi, the Prime Minister and the Minister of
  Enterprises are on the record before and after the announcements; Q8
  extends to 31 December after the Prime Minister's visit to Kuwait.
- The companies that fixed a level: Eni (25 September, from the 28th,
  1.99 and 2.19 euro per litre, thirty days, "correlato all'agevolazione
  fiscale sulle accise in vigore"), IP (26 to 27 September, progressive,
  no figure), Q8 (29 September, from 1 October). Tamoil announced
  measures without a figure on 1 October, to 31 October. Esso announced
  nothing: Esso Italiana sold its fuels business to Italiana Petroli in
  October 2023. IP has been controlled by Socar since 8 May.
- The fixed ceiling ended on 31 October for IP and Tamoil; Eni and Q8 kept
  levels they call mobile.
- No act of the competition authority on the cap. Its decision of 25
  September 2025 (case I864, 936.7 million euro on Eni, Q8, IP, Esso,
  Tamoil and Saras) is the antitrust background; the independents
  announced a complaint.
- Istat: the manual is reachable and its section 6.2 states the reference
  days (1st, 11th and 21st of the month) and the products with and without
  service at the pump. No other Istat material was collected.

**Put to the author at Gate D (W5 memo, section 7).** The diesel level
communicated after 23 October is 2.25; the cutoff the paper computes from
the excise is 2.261 (rule D4): keep the rule and footnote the difference,
or revisit it. The announcing brands are Eni, Q8 and IP, with Tamoil
announcing measures without a figure.

## W5 — The station level (6 Dec 2026, v3 review round; a record, not a decision)

Phase 5 of the plan, estimated as the W5 notes above fix it. Results in
`revision/v3/memos/w5_station_level.md` with the outline; the main-text
model is the author's choice at Gate D.

**Scripts.** `adoption/build_exposure.py` (the exposure of a station,
the inputs of the exposure regressions, and the shared definitions
written for the R scripts), `adoption/R/exposure_prices.R`,
`adoption/R/station_models.R` (both sets of models on both windows),
`adoption/R/persistence_november.R` (company timing, added),
`revision/v3/w5_appendix_facts.R` (operator proxy, served minus
self-service), `revision/v3/w5_tables.R`. The definitions live in
`adoption/config.py`: `WHITE_PUMP`, `INDEPENDENT_MAX_STATIONS`,
`ANNOUNCING_BRANDS`, `EXPOSURE_RADII_KM`.

**Results (headline window unless stated).**

- Units: 40,254 station-fuel units, 33,573 adopted by 31 October, 39,080
  by 30 November. **Corrected on 6 December, after the Gate D report**:
  this line first said that no unit is dropped for a missing covariate;
  that was wrong. The units without a region and those without a complete
  set of the model's covariates are left out of all three models, as in
  the second version (W0 facts, section 7); under half a per cent of the
  units. The counts by window are generated in
  `revision/v3/facts/w5_cox_ph_tables.md`, section 1.
- Cox, all stations: the gap to the cutoff before the cap −0.437 per
  10 c/l (0.031); the distance to the nearest other station −0.101 per
  km (0.010); the stations of the operator +0.006 per 10 (0.001); the
  motorway indicator +0.195 (0.170). Discrete-time hazard: −0.715 (0.046)
  and −0.109 (0.010). Price level: −0.086 (0.017) and −0.032 (0.003).
- Brand groups in the price-level model, against Eni: Q8 −0.015, Api-Ip
  −0.107, Tamoil −0.158, Esso −0.167, the other brands −0.235, the white
  pumps −0.393.
- Exposure (stations outside the announcing brands, 3 km, by operator): no
  effect on the first day; −1.78 c/l (0.28) for petrol and −1.49 (0.31)
  for diesel on 5 October; −1.66 (0.24) and −1.98 (0.25) on 26 October;
  the same order at 1 and 5 km, with brand fixed effects, with clustering
  by brand and in the other samples.
- Timing (roadside): Eni has 91 per cent of its stations below the cutoff
  on the first day; Q8 nine in ten by day 7; Tamoil a half within one day
  and Api-Ip within nine (petrol) or four (diesel); the white pumps a half
  in 15 days (petrol) and 20 (diesel).
- Operator proxy: Q8's company-owned stations have adopted at 97 per cent
  by day 3, its dealers at 43 per cent (92 per cent by day 14). The served
  minus self-service margin stays between 13.1 and 13.4 c/l.

**Not done.** The histograms by brand, the event study to the window end
and the pass-through of 28 October with uncertainty; the registry entries
of the station level; the text of the paper.

**Addendum of 6 December, after the Gate D report (W5).** The author asked
what the issue with the Cox model is and whether it is present on October
alone. The proportional-hazards assumption had not been tested on the new
data when the report was written; the memo cited the rejection found in
the second version. `revision/v3/w5_ph_check.R` now runs three checks on
both windows (tables in `revision/v3/facts/w5_cox_ph_tables.md`; nothing
is in the paper):

1. The units each window holds and the few the models leave out, with
   their events (the correction above).
2. The test of the proportional-hazards assumption of the Cox model
   (`cox.zph`): rejected on the October window alone, for every sample,
   and on the extended window. Among the stations outside the announcing
   brands two covariates pass on October: the distance to the nearest
   competitor and the population of the cell.
3. The discrete-time hazard in which every covariate has one coefficient
   per period (weekly to 31 October, two halves of November). The gap to
   the cutoff before the cap and the distance to the nearest competitor
   delay adoption in every period of both windows; the gap's effect fades
   late in October among the stations outside the announcing brands and is
   roughly halved in November; the motorway indicator changes sign (motorway
   stations adopt faster in the first week, more slowly afterwards), so its
   single coefficient is not a "no difference".

Consequences. (a) The memo's section 7, point 2 is corrected: the
recommendation for the main text is now the discrete-time hazard with one
coefficient per period, the same model with one coefficient per covariate
beside it, the Cox model and the price-level regression in the appendix;
the choice stays with the author. (b) A model with one coefficient per
covariate, Cox or discrete-time, is an average over periods whose effects
differ; this is to be said in the paper wherever such a coefficient is
quoted. (c) The units the models leave out are to be stated in the paper
from the generated table.

## D15 — Gate D: the outline and the eight decisions (6 Dec 2026, author)

Answer given at Gate D, after the author's questions of 6 December on the
Cox model, the dating and the comparison with past falls (W5 memo,
addendum). The author's words:

> OK, now I understand. My decisions:
> 1. OK for the outline
> 2. Cox, discrete time-hazard, and price-level models should exclude
> motorway stations. Those follow completely different competitive
> dynamics, and should not be in this analysis. What you showed me about
> the Cox model with one variable per period in October is highly
> meaningful (both as one coefficient and one coefficient per period). I
> would include this in the main text, with two specifications: a) one
> single coefficient per covariate for the extended window; b) one
> coefficient for october and another one for november for each
> covariate. If we can show that certain variables had an impact in
> October, but no longer in November is a very interesting result.
> 3. Ok for the way to present November. However remember to also present
> all results also for Ocotber only
> 4. OK for A1 as primary, but also present A2 as validation
> 5. Also add Tamoil
> 6. keep the rule, use 2.261 for the diesel. In the appendix you can
> present the alternative results when using 2.25 (I expect no big
> difference)
> 7. Dedicate just a sentence or a footnote to the cartel decision, it's
> not a focus
> 8. Put one paragraph in the paper, and possibly also a graph that shows
> that the fall of prices in Italy in November was less strong than
> comparable countries. While it is hard to prove anything, it is an hint
> that the cap compressed the prices in October, therefore there was less
> room to fall in November.
>
> Please take note of my decision, commit the work, and move ahead with
> the next phanse

**Decisions.**

1. The outline of W5 section 6 is signed.
2. The three station-level models (Cox, discrete-time hazard, linear
   probability model) are estimated on roadside stations only. The main
   text carries the model with one coefficient per covariate and the
   model with one coefficient per period, in two specifications:
   (a) one coefficient per covariate over the extended window;
   (b) one coefficient for October and one for November for every
   covariate.
3. November is presented as computed, with the statement that the ceiling
   stopped binding (W2, section 7, option a). Every result is presented
   for October only as well as for the extended window.
4. A1 is the primary dating; A2 is presented as a validation.
5. The announcing brands are Eni, Q8, Api-Ip and Tamoil.
6. The rule of D4 stays (2.261). The appendix presents the results with
   2.25.
7. The competition authority's cartel decision gets a sentence or a
   footnote.
8. One paragraph and a figure in the paper on the slower fall of Italian
   prices in November.

**Implementation notes (the agent's readings, written before the
estimates; each is put to the author at Gate E).**

- Point 2, the model. The table shown to the author is the discrete-time
  hazard with one coefficient per period (W5 memo, addendum, table 3);
  the author's message calls it "the Cox model with one variable per
  period". The main-text model is therefore the discrete-time hazard, with
  day and region fixed effects. The Cox model and the price-level
  regression go to the appendix, on the same sample and windows.
- Point 2, specification (b). The extended window is cut at the end of
  October: 28 September to 31 October, and 1 to 30 November. Every
  covariate has one coefficient in each; the day fixed effects stay; for
  every covariate the difference of its two coefficients is tested (Wald
  test on the clustered standard errors). "No longer an impact in
  November" is read off the November coefficient with its standard error
  and the result of that test; no threshold is fixed beforehand.
- Point 2, the sample. A station is roadside or motorway by the type of
  its latest registry snapshot. The motorway indicator leaves the
  covariates. The exposure regressions were not named in the decision:
  they are estimated on roadside stations and on every station, and the
  draft uses the roadside version, since the author's reason (different
  competitive dynamics) holds for them too.
- Point 3. "October only" is the headline window estimated on that window
  alone (units at risk and events stop on 31 October), as in W5; the
  extended window is estimated on its own data.
- Point 5. `ANNOUNCING_BRANDS` gains Tamoil; the exposure of a station,
  the sample of the stations outside the announcing brands and the
  regressions by brand group are computed again.
- Point 6. Alternative ceiling: from 23 October, the day the 2.25 level
  was communicated, the diesel ceiling is 2.250 on every day on which the
  rule of D4 gives 2.261; the other steps of D4 stay (2.200 to 5 October,
  2.261 from 6 to 22 October, 2.212 on the days of the excise cuts). It
  is built on a separate results folder (`FUEL_DIESEL_ALT=1`) for the
  station-level models and the exposure regressions, the only results
  the ceiling enters. The counterfactual and the inflation contribution
  do not use the ceiling and are not recomputed.
- Point 7. One sentence in the institutional section, citing the
  authority's decision of 25 September 2025, and that it issued no act on
  the cap.
- Point 8. The figure shows the change of the net price from the Monday
  before the fall, Italy against the donors, for November 2026 and for
  the comparable falls since 2010. The author's reading (the cap pressed
  prices down in October, so there was less room to fall) is presented as
  an interpretation, with the limits stated in W2, section 7.
- Point 4. The validation under A2 reports the same quantities as the
  main text (the gaps, the range, the October and November contributions)
  in one table of the appendix and in a line of the main text.
