# Changes from the second version to the third

Branch `revision/v3-reviews`. The second version is the paper at commit
`030a4fa` (`adoption/paper.tex`, `paper_numbers.tex` and the generated
tables `paper_v2_*.tex`, `paper_tables*.tex`); the third version is the
paper of the working tree, after the three reviews (two referee reports
and the counterfactual note of the Weekly Oil Bulletin) and the author's
decisions D13 to D17 of `revision/decision_log.md`.

The paper, its tables, its captions, its abstract and `adoption/README.md`
describe the third version only. What changed is recorded here, in
`revision/claim_ledger.csv` and in the decision log.

## Headline numbers

| Quantity | Second version | Third version |
|---|---|---|
| Mean gap of October, petrol | 17.4 c/l | 8.1 c/l |
| Mean gap of October, diesel | 21.1 c/l | 14.6 c/l |
| Range over the specification grid, petrol | 11.4 to 19.7 c/l | 7.2 to 12.8 c/l |
| Range over the specification grid, diesel | 18.0 to 26.1 c/l | 13.2 to 17.0 c/l |
| Effect on the October rate, month on month | −0.37 points (−0.30 to −0.42) | −0.279 points (−0.25 to −0.36) |
| Weight of petrol in the basket | 2.339 per cent | 2.73 per cent (price-updated) |
| Units of the station-level models | 39,425 | 39,281 |
| Window | 28 September to 31 October | October first; extended window to 30 November |

The ranges of the second version are the macros `\pnGapRange...` of its
`paper_numbers.tex` (the specification range of its section 5); those of
the third version run over the twelve cells that form the all-countries
panel (estimator, pre-period, timing of the Bulletin).

## Design

| Item | Second version | Third version | Decision |
|---|---|---|---|
| Stations and prices | self-service prices of the roadside stations | every price: both service types, roadside and motorway stations; the station-level models on the self-service prices of the roadside stations | author, 1 December; D15 point 2 |
| Counterfactual | autoregressive distributed-lag model of the net price on Brent | difference-in-differences on net prices against the Weekly Oil Bulletin; synthetic difference-in-differences; the Brent model in an appendix box | D13 |
| Estimators | selected lag floors, the best backtest origin quoted | a grid of cells fixed in writing before the estimates; one primary cell whatever its size | D13 |
| Donors | none | 19 countries (all countries), 5 selected countries (with and without Ireland) as the validation | D13, D14 |
| Dating of the Bulletin | not applicable | the week's average (primary) and the Monday's price (validation) | D13 |
| Inflation | weights of December 2025 applied to a change from September; a regularity variant | weights price-updated to the month; the ±25 per cent band variant; no provincial aggregation | author, 1 December |
| Windows | to 31 October | October (headline); to 30 November (extended, kept apart) | author, 4 December; D15 point 3 |
| Announcing brands | Eni, Q8, Api-Ip | Eni, Q8, Api-Ip, Tamoil | D15 point 5 |
| Diesel ceiling | the rule of D4 (2.261) | the rule of D4 in the text; the models with 2.250 in the appendix | D15 point 6 |
| Main-text station-level model | Cox model | discrete-time hazard with day and region fixed effects; one coefficient per covariate and one for October, one for November | D15 point 2 |
| Framing | a voluntary, firm-initiated ceiling | a government's persuasion and the companies' answer | author, 4 December |
| Euro transfer | proposed in review | not estimated: no reliable source of volumes | author, 4 December |
| References | 17 entries; ten with a wrong volume, issue, pages or year (first referee report) | 39 entries checked against Crossref, DataCite or by resolution (18 after the audit of 7 December, 21 added later that day); every passage that cites an entry read against the work | `revision/v3/facts/crossref_report.csv`, `revision/v3/facts/w6_references.md` sections 6 and 7; D16, D17 |
| Excise calendar | "obtained from the historical tax registry" | the calendar published by the customs agency (section 3.3) | D17 |
| France | not mentioned | the cap of TotalEnergies since 2023, told with dates (section 2.5); the case of 2022, in the third version until D17, is gone | D17 |

## Text

- New title: "Persuasion at the pump: Italy's voluntary fuel price cap of
  2026".
- The introduction states one question in four parts and four findings.
- Section 2 recounts the government's statements and the companies'
  announcements with dated sources (press and company sources listed in a
  footnote), the ceilings and the rule for diesel, the companies, the
  competition authority's decision of September 2025 in one sentence,
  the cap of TotalEnergies in France since 2023, told with dates (the case
  of 2022 left the paper on 7 December, D17), and the statistical office.
- Section 3.3 names the source of the excise calendar: the customs agency
  (D17).
- Sections 4 (prices) and 7 (the stations) no longer overlap: timing is in
  section 4.1, the models and the exposure regressions in section 7.
- Section 8 is new: November, when the ceiling stopped binding.
- The defensive prose is gone.
- Six tables and four figures are in the main text; the other 21 tables
  and three figures are in appendices A to F.
- Every number quoted in the prose is a macro of `paper_numbers.tex`,
  written from the outputs (265 numbers).
- Every passage that cites a work says what the work finds; the
  attributions were checked against the works on 7 December (D16). The
  works the reviews suggest are cited in section 1 (four paragraphs in the
  place of one), in sections 4.3, 6.1, 7.5 and 8.3, where their text
  supports the sentence (D17).
- The institutional facts of section 2 carry their sources in
  footnotes (communiqués of the Council of Ministers, dated press
  and company sources, the communiqués of TotalEnergies and the dated
  press for the cap in France).
- `gestore`, `stradale` and `Pompe Bianche` are translated (operator,
  roadside, white pumps) and named once.

## Tables and figures

| Second version | Third version |
|---|---|
| Table 1 (stations and prices), Table 2 (gaps) | Table 1 (the data on the eve), Table 3 (the gaps) |
| Table 3 (inflation), Table 6 (range of the Brent model) | Table 4 (inflation), Table 7 (every cell), Table 9 (the Brent model) |
| Table 4 (Cox model), Table 12 (discrete-time hazard) | Table 5 (the model of the main text), Table 14 (Cox model, price level) |
| Tables 8, 9 (price endings), Figure 4 | Table 2 (timing), Figures 5 and 6 (histograms by brand group), Figure 7 (event study) |
| Figure 3 (the Brent paths) | Figure 3 (the no-cap paths of the two estimators, the Brent model beside them) |
| Appendix C (bounds tests) | Appendix C (the Brent model, a box) |

## Code

- New: `adoption/build_wob_series.py`, `R/wob_counterfactual.R`,
  `R/wob_sdid.R`, `R/inflation_tables.R`, `R/brent_box.R`,
  `R/persistence_november.R`, `R/exposure_prices.R`, `R/station_data.R`,
  `R/hazard_periods.R`, `R/station_models.R`, `appendix_station_facts.py`,
  `make_fig_cf_paths.py`, `make_fig_fall.py`, `make_fig_prices.py`,
  `make_fig_appendix.py`, `make_paper_tables.py`, `make_numbers_tex.py`,
  `paper_numbers.py`, `revision/check_numbers.py`,
  `revision/check_references.py`, `revision/v3/*.R`.
- Removed from the chain of the paper: `R/uncertainty_ardl.R`,
  `R/spec_robustness.R`, `R/ecm_bounds.R`, `R/analysis_survival.R`,
  `R/analysis_panel.R`, `R/analysis_hazard_discrete.R`,
  `R/revision_samples.R`, the generators of its tables and figures
  (`make_tables.py`, `make_tables_cf.py`, `make_paper_v2_tables.py`,
  `make_paper_v2_figs.py`, `make_fig1_v2.py`, `make_figs_update.py`,
  `make_hist.py`, `make_maps.py`, `make_v2_maps.py`,
  `make_counterfactual_figs.py`, `make_report_figs.py`,
  `make_sec57_figs.py`, `revision_analysis.py`,
  `build_definitions_series.py`) and `analysis_decomposition.py`, which
  the record script `w0_facts.py` imports. They are still in the tree for
  the author to retire. `R/analysis_ardl.R` stays in the chain: the Brent
  box of the appendix sources its machinery without running it.
- New output of the station facts (`appendix_station_facts.py`, fourth
  item): `tables/diesel_mode_by_brand.csv`, the most frequent diesel price
  of each brand group on every day of October.
- The generated tables of the second version (`paper_v2_*.tex`,
  `paper_tables.tex`, `paper_tables_cf.tex`, `paper_tables_infl.tex`,
  `paper_tables_s6.tex`, `paper_appendix_*.tex`) are still in the tree for
  the author to retire; the third version inputs
  `paper_tables_main.tex`, `paper_tables_app_a.tex`,
  `paper_tables_app_f.tex` and `paper_tables_app_g.tex`.

## Checks

- `revision/check_numbers.py`: the independent recomputation now covers
  the gaps of October and of the reference days of both months, the
  extended window, the weekly gaps rebuilt from the Bulletin, the
  inflation effect and its range, the counts of stations and units, the
  fall of the donors' net price, Brent, the exposure range, Eni's diesel
  price by day and identities of the model files.
- `revision/check_references.py`: DataCite and the resolution of a DOI
  are added for the DOIs outside Crossref; a rate limit of the service is
  retried.
- `adoption/tests/test_price_arithmetic.py`: the relations among the
  macros are those of the third version.
