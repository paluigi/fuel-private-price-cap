# W5 — The station level, the exposure regressions and the outline

*Phase 5 of the revision plan. Material for Gate D; none of it is in the
paper. The definitions were written before the estimates (decision log, W5
implementation notes, 6 December). Every table below is generated from the
outputs by `revision/v3/w5_tables.R` into
`revision/v3/facts/w5_memo_tables.md`; no number is typed by hand. The
extended window of the counterfactual is in
`revision/v3/memos/w2_extended_window.md`.*

## 0. Summary

1. **Both sets of station-level models are estimated on both windows and
   they agree.** A station that started further above the ceiling adopted
   later (10 cents per litre more: a Cox hazard ratio of 0.65 among all
   stations and 0.54 among the white pumps, and a 9 to 10 point lower
   probability of having adopted by 31 October); a station farther from
   its nearest competitor adopted later (each kilometre: a hazard ratio of
   0.90, 3 points); stations of a larger operator adopted earlier;
   motorway stations adopted no slower but are the ones still above the
   ceiling at the end. These are averages over the window; the first two
   hold in every period of October and of November, the motorway indicator
   changes sign and the effect of the operator's size is small and not
   stable (addendum, section 12).
2. **The brand groups absorb most of it.** With brand fixed effects, Q8 is
   within 1.5 points of Eni, Api-Ip 11 points behind, Tamoil and Esso 16 to
   17, the other brands 24 and the white pumps 39.
3. **Local exposure to the announcing brands has a small, precise effect.**
   A station outside the announcing brands whose neighbours within 3 km are
   all announcing-brand stations cut its price by 1.5 to 2.0 cents per
   litre more over October than one with no such neighbour (standard errors
   0.22 to 0.31). The order of magnitude holds at 1 and 5 km, with brand
   fixed effects, with clustering by brand, and in every sample.
4. **Timing is a company matter.** Eni had 91 per cent of its roadside
   stations below the cutoff on the first day and Q8's company-owned
   stations moved on the third, while Q8's dealers took two weeks to reach
   nine in ten; the white pumps needed 15 days (petrol) and 20 (diesel) to
   reach one half.
5. **Decisions for Gate D** are listed in section 7: the outline (section
   6), the main-text station-level model, the presentation of November
   (W2, section 7), the dating (D14.2, W2).

## 1. What was estimated

- **Units**: a station and a fuel, self-service prices, roadside and
  motorway; adoption is the first day with a price strictly below the
  cutoff; censoring at the end of the window. 40,254 units; 33,573 have
  adopted by 31 October, 39,080 by 30 November. The units a window holds
  and the few the models leave out (no region, a null covariate) are
  counted in `revision/v3/facts/w5_cox_ph_tables.md`, section 1.
- **Duration models**: Cox (Efron ties, standard errors clustered by
  operator) and a discrete-time logit hazard with day fixed effects
  (person-period). **Price-level regression**: a linear probability model
  of adoption by the end of the window with region fixed effects.
- **Covariates**: the gap to the cutoff before the cap (the week to 27
  September), the distance to the nearest other station, the distance on
  the first day to the nearest station below the cutoff, the population of
  the cell, the number of stations of the operator, a motorway indicator,
  the fuel; the brand group in a second version of each.
- **Samples**: every station; outside the announcing brands (Eni, Q8,
  Api-Ip); outside Eni; the white pumps.
- **Exposure**: on the eve of the cap, the share of the stations within 3
  km that carry the banner of an announcing brand; outcomes: the change of
  the price since the eve and the gap to the cutoff, by day.

| Window | Set | Sample | Units | Events |
| --- | --- | --- | --- | --- |
| extended | Cox | All stations | 40,254 | 39,080 |
| extended | Cox | Outside Eni | 32,532 | 31,382 |
| extended | Cox | Outside the announcing brands | 27,933 | 26,969 |
| extended | Cox | White pumps |  5,164 |  4,744 |
| extended | Hazard | All stations | 40,254 | 39,080 |
| extended | Hazard | Outside Eni | 32,532 | 31,382 |
| extended | Hazard | Outside the announcing brands | 27,933 | 26,969 |
| extended | Hazard | White pumps |  5,164 |  4,744 |
| extended | LPM | All stations | 40,254 | 39,080 |
| extended | LPM | Outside Eni | 32,532 | 31,382 |
| extended | LPM | Outside the announcing brands | 27,933 | 26,969 |
| extended | LPM | White pumps |  5,164 |  4,744 |
| headline | Cox | All stations | 40,254 | 33,573 |
| headline | Cox | Outside Eni | 32,532 | 25,901 |
| headline | Cox | Outside the announcing brands | 27,933 | 22,316 |
| headline | Cox | White pumps |  5,164 |  3,015 |
| headline | Hazard | All stations | 40,254 | 33,573 |
| headline | Hazard | Outside Eni | 32,532 | 25,901 |
| headline | Hazard | Outside the announcing brands | 27,933 | 22,316 |
| headline | Hazard | White pumps |  5,164 |  3,015 |
| headline | LPM | All stations | 40,254 | 33,573 |
| headline | LPM | Outside Eni | 32,532 | 25,901 |
| headline | LPM | Outside the announcing brands | 27,933 | 22,316 |
| headline | LPM | White pumps |  5,164 |  3,015 |

Cox: log hazard ratio. Hazard: discrete-time logit hazard with day fixed effects. LPM: probability of adoption by 31 October.

| Covariate | All stations, Cox | Outside the announcing brands, Cox | White pumps, Cox | All stations, Hazard | Outside the announcing brands, Hazard | White pumps, Hazard | All stations, LPM | Outside the announcing brands, LPM | White pumps, LPM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Gap to the cutoff before the cap (per 10 c/l) | -0.437 (0.031) | -0.417 (0.045) | -0.620 (0.072) | -0.715 (0.046) | -0.894 (0.059) | -1.546 (0.112) | -0.086 (0.017) | -0.102 (0.026) | -0.104 (0.026) |
| Distance to the nearest other station (km) | -0.101 (0.010) | -0.121 (0.010) | -0.142 (0.024) | -0.109 (0.010) | -0.128 (0.011) | -0.160 (0.025) | -0.032 (0.003) | -0.036 (0.004) | -0.029 (0.009) |
| Distance on day 0 to the nearest station below the cutoff (km) | -0.032 (0.005) | -0.030 (0.005) | -0.064 (0.010) | -0.032 (0.005) | -0.027 (0.005) | -0.051 (0.012) | -0.012 (0.001) | -0.012 (0.002) | -0.016 (0.003) |
| Population of the cell (per 1,000) | 0.008 (0.003) | 0.011 (0.003) | -0.000 (0.010) | 0.009 (0.003) | 0.014 (0.004) | 0.006 (0.009) | 0.001 (0.001) | 0.002 (0.001) | 0.002 (0.003) |
| Stations of the operator (per 10) | 0.006 (0.001) | 0.013 (0.008) | 0.052 (0.012) | 0.007 (0.002) | 0.013 (0.010) | 0.058 (0.034) | 0.001 (0.000) | 0.002 (0.001) | 0.003 (0.004) |
| Motorway station | 0.195 (0.170) | -0.308 (0.180) | 0.157 (1.394) | 0.358 (0.181) | -0.069 (0.184) | 0.733 (1.696) | -0.065 (0.037) | -0.198 (0.063) | 0.025 (0.377) |

| Covariate | All stations, Cox | Outside the announcing brands, Cox | All stations, Hazard | Outside the announcing brands, Hazard | All stations, LPM | Outside the announcing brands, LPM |
| --- | --- | --- | --- | --- | --- | --- |
| Gap to the cutoff before the cap (per 10 c/l) | -0.430 (0.028) | -0.417 (0.043) | -0.636 (0.037) | -0.753 (0.045) | -0.029 (0.007) | -0.032 (0.010) |
| Distance to the nearest other station (km) | -0.085 (0.008) | -0.101 (0.009) | -0.091 (0.008) | -0.107 (0.010) | -0.011 (0.002) | -0.013 (0.002) |
| Distance on day 0 to the nearest station below the cutoff (km) | -0.031 (0.004) | -0.030 (0.005) | -0.031 (0.004) | -0.027 (0.004) | -0.005 (0.001) | -0.005 (0.001) |
| Population of the cell (per 1,000) | 0.007 (0.002) | 0.010 (0.003) | 0.008 (0.003) | 0.013 (0.003) | -0.001 (0.000) | -0.001 (0.000) |
| Stations of the operator (per 10) | 0.006 (0.001) | 0.014 (0.007) | 0.007 (0.002) | 0.014 (0.009) | 0.000 (0.000) | 0.000 (0.000) |
| Motorway station | -0.097 (0.157) | -0.587 (0.142) | -0.010 (0.166) | -0.466 (0.147) | -0.079 (0.022) | -0.149 (0.043) |

Reading. The three models give the same signs and ranking on the headline
window, and the covariates keep their size on the extended window in the
two duration models. The price-level model shrinks on the extended window
because 97 per cent of the units have adopted by 30 November: what is left
to explain is mostly the motorway stations (15 points less likely to have
adopted, outside the announcing brands).

| Brand group | Difference in the probability of adoption by 31 October |
| --- | --- |
| Eni | reference |
| Q8 | -0.015 (0.015) |
| Api-Ip | -0.107 (0.016) |
| Tamoil | -0.158 (0.016) |
| Esso | -0.167 (0.018) |
| White pumps | -0.393 (0.013) |
| Other brands | -0.235 (0.019) |

| Day | Petrol | Diesel |
| --- | --- | --- |
| 28 Sep | -0.11 (0.09) | -0.06 (0.13) |
| 29 Sep | -0.57 (0.22) | -0.53 (0.29) |
| 05 Oct | -1.78 (0.28) | -1.49 (0.31) |
| 12 Oct | -1.99 (0.26) | -1.30 (0.22) |
| 19 Oct | -1.98 (0.27) | -1.65 (0.26) |
| 26 Oct | -1.66 (0.24) | -1.98 (0.25) |

| Specification on 26 October | Petrol | Diesel |
| --- | --- | --- |
| base, 1 km, clustered by brand | -0.86 (0.17) | -1.37 (0.14) |
| base, 1 km, clustered by operator | -0.86 (0.19) | -1.37 (0.20) |
| base, 3 km, clustered by brand | -1.66 (0.13) | -1.98 (0.25) |
| base, 3 km, clustered by operator | -1.66 (0.24) | -1.98 (0.25) |
| base, 5 km, clustered by brand | -2.53 (0.16) | -2.90 (0.33) |
| base, 5 km, clustered by operator | -2.53 (0.32) | -2.90 (0.32) |
| brand_fe, 3 km, clustered by operator | -1.49 (0.23) | -1.65 (0.23) |

| Brand group on 26 October (3 km, by operator) | Petrol | Diesel |
| --- | --- | --- |
| Tamoil | -1.23 (0.39) | -0.99 (0.42) |
| Esso | -1.65 (0.44) | -1.38 (0.43) |
| White pumps | -1.61 (0.54) | -2.02 (0.52) |
| Other brands | -1.85 (0.35) | -1.88 (0.38) |

Reading. The coefficient is the difference in cents per litre between a
station whose neighbours are all announcing-brand stations and one with
none. It is zero on the first day, appears on the second and settles
between 1.5 and 2.0 from the first Monday. On the extended window it
narrows from 9 November (0.6 to 2.5 cents; `tables/exposure_results.csv`).
The two outcomes give the same coefficient because the price of the eve is
a control: the gap to the cutoff is the change plus the gap of the eve.

| Petrol, roadside: brand group | Days to a half | Days to 9 in 10 | Day 0 | Day 1 | Day 3 | Day 7 | Day 14 | Day 28 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Eni | 0 | 0 | 91% | 95% | 98% | 99% | 98% | 99% |
| Q8 | 1 | 4 | 1% | 2% | 72% | 90% | 94% | 96% |
| Api-Ip | 9 | 22 | 10% | 21% | 35% | 40% | 30% | 78% |
| Tamoil | 1 | 19 | 1% | 1% | 59% | 64% | 52% | 69% |
| Esso | 10 | 20 | 1% | 9% | 15% | 29% | 35% | 65% |
| White pumps | 15 | 26 | 7% | 10% | 16% | 22% | 21% | 47% |
| Other brands | 10 | 22 | 3% | 8% | 22% | 31% | 31% | 66% |

| Diesel, roadside: brand group | Days to a half | Days to 9 in 10 | Day 0 | Day 1 | Day 3 | Day 7 | Day 14 | Day 28 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Eni | 0 | 0 | 91% | 95% | 98% | 98% | 99% | 99% |
| Q8 | 1 | 3 | 1% | 2% | 73% | 90% | 95% | 95% |
| Api-Ip | 4 | 28 | 11% | 21% | 36% | 41% | 76% | 76% |
| Tamoil | 1 | 20 | 1% | 2% | 59% | 64% | 68% | 58% |
| Esso | 4 | 26 | 2% | 9% | 16% | 28% | 49% | 53% |
| White pumps | 20 | 30 | 8% | 11% | 19% | 28% | 43% | 25% |
| Other brands | 4 | 28 | 4% | 9% | 23% | 32% | 50% | 44% |

| Brand group | Operator | Stations (petrol) | Day 0 | Day 3 | Day 7 | Day 14 | Day 28 | Stations (diesel) | Day 0 | Day 3 | Day 7 | Day 14 | Day 28 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Eni | company-owned | 778 | 99% | 99% | 99% | 100% | 100% | 778 | 99% | 99% | 99% | 100% | 100% |
| Eni | dealer | 3094 | 89% | 97% | 98% | 99% | 99% | 3099 | 89% | 98% | 99% | 99% | 99% |
| Q8 | company-owned | 1440 | 1% | 97% | 100% | 100% | 100% | 1440 | 1% | 97% | 100% | 100% | 100% |
| Q8 | dealer | 1228 | 1% | 43% | 79% | 89% | 95% | 1243 | 1% | 43% | 79% | 92% | 95% |
| Api-Ip | company-owned | 745 | 44% | 48% | 59% | 90% | 98% | 745 | 44% | 48% | 52% | 99% | 99% |
| Api-Ip | dealer | 2754 | 1% | 34% | 40% | 46% | 78% | 2752 | 2% | 35% | 42% | 77% | 84% |
| Tamoil | company-owned | 627 | 1% | 65% | 66% | 71% | 88% | 606 | 1% | 65% | 66% | 71% | 71% |
| Tamoil | dealer | 826 | 1% | 52% | 62% | 70% | 79% | 822 | 1% | 51% | 61% | 79% | 81% |
| Esso | company-owned | 145 | 0% | 1% | 14% | 48% | 90% | 145 | 0% | 2% | 16% | 83% | 96% |
| Esso | dealer | 1818 | 2% | 16% | 30% | 48% | 74% | 1824 | 2% | 16% | 29% | 72% | 79% |
| White pumps | company-owned | 123 | 66% | 67% | 78% | 79% | 80% | 123 | 67% | 68% | 77% | 96% | 96% |
| White pumps | dealer | 2482 | 5% | 13% | 20% | 26% | 50% | 2474 | 5% | 16% | 26% | 52% | 55% |
| Other brands | company-owned | 152 | 0% | 0% | 1% | 57% | 57% | 151 | 0% | 0% | 1% | 70% | 72% |
| Other brands | dealer | 3987 | 3% | 23% | 33% | 42% | 70% | 4007 | 4% | 24% | 35% | 63% | 71% |

The operator with the most stations under a banner stands for the
company-owned network (Enimov for Eni, Servizi e Gestioni Italia for Q8, IP
Services for Api-Ip, TDM for Tamoil, Pad Multienergy for Esso, Spazio for
the white pumps). It is a proxy: the largest operator of the white pumps
runs 123 of 2,600 unbranded stations.

| Week (roadside stations) | Petrol | Diesel |
| --- | --- | --- |
| 21 Sep | 13.1 | 13.2 |
| 28 Sep | 13.3 | 13.2 |
| 05 Oct | 13.4 | 13.1 |
| 12 Oct | 13.4 | 13.1 |
| 19 Oct | 13.4 | 13.2 |
| 26 Oct | 13.3 | 13.4 |
| 02 Nov | 13.1 | 13.4 |
| 09 Nov | 13.3 | 13.3 |
| 16 Nov | 13.3 | 13.2 |
| 23 Nov | 13.3 | 13.2 |
| 30 Nov | 13.3 | 13.2 |

The served minus self-service margin did not move: the service fee was not
used to recover the cut.

## 6. Outline of the paper (for signature)

One paper of about 9,000 words for an applied energy journal. Proposed
title: *Persuasion at the pump: Italy's voluntary fuel price cap of 2026*.

1. **Introduction** (about 900 words). The episode; one question (what did
   the government's public persuasion of the fuel companies achieve, on
   prices, on the inflation rate and on who paid, and what does a
   voluntary ceiling do once it stops binding); the three findings;
   contribution to the literature on price caps, fair pricing and retail
   fuel pass-through; roadmap.
2. **The government's persuasion and the companies' commitments** (about
   1,300 words). The run-up; the government's public statements, dated and
   quoted as written; the companies' announcements; the ceilings and how
   the diesel ceiling follows the excise; the ownership of the networks;
   the competition authority; the French precedent in a paragraph; the
   paragraph on the statistical office (the public manual).
3. **Data** (about 700 words). The price registry (every station, both
   service types, daily); the Weekly Oil Bulletin; Brent; the harmonic
   index. Table 1: summary statistics.
4. **Prices under the ceiling** (about 1,100 words). Figure 1: the daily
   mean price by series with the cutoff. Table 2: company timing. The
   share below the cutoff; the excise steps; Figure 2: persistence to
   30 November.
5. **The counterfactual** (about 1,700 words). Design (net prices,
   cross-country difference-in-differences, the all-countries panel in the
   main text); the fit before the cap; the estimate; synthetic
   difference-in-differences as the range; inference (leave-one-out,
   placebo countries, placebo dates); strata; the dating; the Brent model
   in an appendix box.
6. **The contribution to inflation** (about 900 words). Method (reference
   days, weights, the approximation of the territorial aggregation); the
   October rate, month on month and year on year; the range; validation
   against the official index.
7. **Who moved, and why** (about 1,300 words). The station-level model you
   choose at the gate; the exposure regressions; the operator proxy; the
   reading: company decisions first, local competition second.
8. **November: when the ceiling stopped binding** (about 600 words). The
   fall of the oil price; the November and cumulative effects; the slow
   fall of Italian prices relative to the donors'; what can and cannot be
   said.
9. **Conclusion** (about 500 words).

Appendices: A the selected panel; B the strata and the band variant; C the
Brent model; D the dating of the Bulletin; E France; F the station level:
the other set of models, the histograms by brand, the event study, the
pass-through of 28 October, the served minus self-service margin; G the
tables moved from the main text.

## 7. Decisions for the author at Gate D

1. **Outline** (section 6): sign it or amend it.
2. **Main-text station-level model**: the duration models (Cox and the
   discrete-time hazard) or the price-level regression. No criterion was
   fixed beforehand (your decision of 5 December). Two features to weigh:
   the duration models use the timing and keep their meaning on the
   extended window; the price-level model is one number per covariate and
   easy to read, but it loses its variation by 30 November. **Corrected
   after the Gate D report** (addendum, section 12): this point first
   cited the rejection of the proportional-hazards assumption found in the
   second version of the paper; the test had not been run on the new data.
   Run on both windows, it rejects the assumption on each, October alone
   included, and the discrete-time hazard with one coefficient per
   covariate has the same limit. My recommendation is now the
   discrete-time hazard with one coefficient per period in the main text,
   the same model with one coefficient per covariate beside it, the Cox
   model and the price-level regression in the appendix.
3. **The presentation of November** (W2, section 7): I recommend reporting
   the November and cumulative effects as computed, with the statement
   that the ceiling stopped binding.
4. **The dating**: A1 or A2 as the primary (D14.2; W2 adds that the choice
   doubles the November effect).
5. **The announcing brands**: Eni, Q8 and IP as used here. The sources
   confirm the three and add Tamoil, which announced measures without a
   figure on 1 October; a sample with Tamoil added is one line in
   `adoption/config.py` away. Esso is not an announcing brand: its banner
   belongs to IP's orbit since 2023.
6. **The diesel level after 23 October**: the companies communicated 2.25;
   the paper's cutoff computed from the excise is 2.261 (your rule D4).
   Keep the rule and state the difference in a footnote, or revisit it.
7. **The competition authority**: the paper cites the 2025 cartel decision
   as background and says that no act on the cap was issued.
8. **The comparison with past falls**: one paragraph in the paper, or the
   response memo only.

## 8. Sources for the framing

`revision/v3/sources/announcements.md` holds the dated public sources,
collected in a separate run and then checked: eight key pages were fetched
again by the agent after the run, and all carry the facts quoted (section 9
of that file). One correction was made on the re-fetch. What the sources
establish:

- **The government's role is on the record.** Q8 writes that it acts
  "accogliendo l'invito del governo italiano"; Palazzo Chigi thanks Eni
  for "un lodevole atto di attenzione all'Italia"; the Prime Minister
  thanks Azerbaijan's president and Socar for the IP network and, after
  her visit to Kuwait, Q8 extends to 31 December; the Minister of
  Enterprises says the government is working to extend the measure.
- **The companies that fixed a level are Eni (25 September, from the 28th,
  1.99 and 2.19 euro per litre, 30 days, "correlato all'agevolazione
  fiscale sulle accise in vigore"), IP (26 to 27 September, progressive,
  no figure) and Q8 (29 September, from 1 October).** Tamoil announced
  "misure volte a mitigare il prezzo" on 1 October, to 31 October, without
  a figure. Esso announced nothing: Esso Italiana sold its fuels business
  to Italiana Petroli in October 2023 and the Esso banner is in IP's orbit.
- **The fixed ceiling ended on 31 October**: IP and Tamoil did not renew;
  Eni and Q8 continued with levels they call mobile. The week of 2 November
  is the week the W2 memo finds the ceiling no longer binding.
- **There is no act of the competition authority on the cap.** The
  authority's decision of 25 September 2025 (case I864, 936.7 million euro
  of fines on Eni, Q8, IP, Esso, Tamoil and Saras for a restrictive
  agreement on road fuel) is the antitrust background; the independents
  announced a complaint.
- **Not sourced**: the outcome of the meeting with the refiners of 8
  October; the texts in the Official Journal (amounts from the Council of
  Ministers' communiqués); TotalEnergies' own communiqués of late 2022 and
  2023 on the French measures.

## 9. Checks

- The definitions (samples, exposure, outcomes, models, proxy) were
  written before the first estimate.
- The units and events of each fit are read from the fit (table 1).
  **Corrected**: this bullet first said that no unit is dropped for a
  missing covariate; that was wrong. The units without a region and those
  without a complete set of the model's covariates are left out of all
  three models, as in the second version (W0 facts, section 7); the counts
  by window are generated in `revision/v3/facts/w5_cox_ph_tables.md`,
  section 1, and are under half a per cent of the units.
- Every script of this phase was re-run after its last edit; the tables of
  this memo are printed from the outputs by one script.
- Errors of mine found and fixed before the tables were generated: a
  duplicated draft in the exposure script; the cluster argument of the
  regressions; the data mask taking a column for a function argument in
  three places (the comparison with past falls, the timing table, the
  memo tables).

## 10. Not done at this gate; limits

- Appendix items not yet produced: the histograms by brand, the event
  study to the window end, the pass-through of 28 October with
  uncertainty.
- The registry has no entry for a station-level number yet; the paper's
  text, its exhibits and the numeric gate come with the rewrite.
- The exposure is measured on the eve with the positions of the station
  layer (the centre of a 1-km cell), and the banner is the one of the
  static attributes; a station without a neighbour within the radius has
  no value (10 per cent of the stations at 3 km).
- The operator proxy is a proxy: the largest operator under a banner.
- No inference beyond clustering by operator (or by brand) is computed
  for the station-level models.

## 11. Files

- Scripts: `adoption/build_exposure.py` (exposure, regression inputs,
  shared definitions and station groups), `adoption/R/exposure_prices.R`,
  `adoption/R/station_models.R`, `adoption/R/persistence_november.R`
  (company timing), `revision/v3/w5_appendix_facts.R`,
  `revision/v3/w5_tables.R`; the definitions in `adoption/config.py`.
- Outputs: `tables/station_exposure.parquet`,
  `tables/exposure_prices*.csv`, `tables/exposure_results.csv`,
  `tables/station_models.csv`, `tables/company_timing.csv`,
  `tables/station_groups.csv`, `tables/station_definitions.csv`.
- Facts: `revision/v3/facts/w5_memo_tables.md`,
  `w5_operator_proxy.csv`, `w5_served_margin.csv`.
- Addendum: `revision/v3/w5_ph_check.R` (units left out, test of the
  proportional-hazards assumption, every covariate with one coefficient per
  period); facts `revision/v3/facts/w5_cox_ph_tables.md`, `w5_units.csv`,
  `w5_cox_ph.csv`, `w5_by_period.csv`.

## 12. Addendum of 6 December, after the Gate D report

Written to answer a question of the author: what the issue with the Cox
model is, and whether it is present on October alone. Three checks were
run after the report; the tables are generated by
`revision/v3/w5_ph_check.R` into
`revision/v3/facts/w5_cox_ph_tables.md`, and no number below is typed by
hand.

1. **The units** (table 1 of that file). The models use the units with a
   region and every covariate. The rest of the input is left out: some
   fifty units without a region and about a hundred without a price in the
   week before the cap or without a station below the cutoff within 50 km
   on the first day, on each window. The earlier statement that no unit is
   dropped was wrong; the rule is the one the second version used.

2. **The assumption of the Cox model** (table 2). The Cox model assumes
   that each covariate multiplies the daily probability of adopting by the
   same factor on every day of the window. The test of that assumption
   rejects it on the October window alone, for every sample, and again on
   the extended window. Among the stations outside the announcing brands
   two covariates pass on October: the distance to the nearest competitor
   and the population of the cell. With tens of thousands of events the
   test also rejects small departures, so the size of the departures
   matters more than the test.

3. **The size of the departures** (table 3): the discrete-time hazard with
   one coefficient per period, weekly to the end of October and in two
   halves of November, next to the same model with one coefficient per
   covariate.
   - The gap to the cutoff before the cap delays adoption in every period
     of both windows. It is weaker in the first week than in the second,
     though the two coefficients are not more than two standard errors
     apart; it fades from the last twelve days of October among the
     stations outside the announcing brands; in November it is roughly
     half its October size.
   - The distance to the nearest competitor delays adoption in every
     period of October with almost the same coefficient, and its effect
     is halved in November.
   - The motorway indicator changes sign: motorway stations adopted
     faster than roadside stations in the first week and, from the second
     week on, more slowly (clearly so from mid-October among all stations,
     already in the second week among the stations outside the announcing
     brands). Its single coefficient is an average of effects of opposite
     signs and should not be read as "no difference", as the summary of
     this memo first read it.
   - The three remaining covariates are small in every period. The size of
     the operator keeps a small positive coefficient in most periods among
     all stations; among the stations outside the announcing brands it is
     not distinguishable from zero in the first two weeks of October and
     changes sign in the third.

4. **What this does not change**: the two findings of the summary (a
   station further above the ceiling and farther from its competitors
   adopts later) hold in every period of October, and in November. What
   changes is how they are reported: a Cox coefficient, and a discrete-time
   hazard with one coefficient per covariate, are averages over periods
   whose effects differ, and the Cox model cannot show it. The
   discrete-time hazard can let the coefficients differ by period, which is
   why it carries the recommendation for the main text (section 7, point
   2).

5. **The two models' numbers are not on the same scale**: a Cox
   coefficient is a log hazard ratio, a coefficient of the discrete-time
   hazard a log-odds of adopting on a day, so their sizes are not meant to
   coincide.
