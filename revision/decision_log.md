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
   is also computed with the 18 countries in place of P: the grid has 12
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
