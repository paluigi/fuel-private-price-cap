# D13 §5 — the product-cost criterion: daily maximum prices of Belgium and Luxembourg

Test made on 5 December 2026, before any estimate, as fixed in
`revision/v3/memos/D13_counterfactual_prereg.md` §5: the refined-product
appendix model may be estimated only if the daily maximum prices of
Belgium and Luxembourg form a clean daily series — no missing working day
in 2026, and a weekly mean within 1.0 c/l of the Bulletin's value in at
least 45 of the 48 weeks (Mondays 2026-01-05 to 2026-11-30).

**Result: neither country passes. The refined-product appendix model is
not estimated.**

| country | product (source label) | no missing working day | weeks within 1.0 c/l (of 48) | criterion |
|---|---|---|---|---|
| BE | euro95 (`Benzine 95 RON E10`) | pass (0 of 238) | **2** — fail | no |
| BE | diesel (`Diesel B7`) | pass (0 of 238) | **5** — fail | no |
| LU | euro95 (`Super 95`, SP95) | pass (0 of 238) | **20** — fail | no |
| LU | diesel (`Diesel`, DIE) | pass (0 of 238) | **19** — fail | no |

Details per country and product (full precision, signed weekly
differences and the list of the weeks beyond 1.0 c/l):
`d13_product_criterion.csv` next to this note. Daily table:
`adoption/output/tables/product_cost_daily.csv` (one row per country,
product and calendar day of 2026 to 30 November; a day without a
published price would carry a null price and `price_covered = false` —
none occur).

## Sources (all accessed 5 December 2026; raw downloads in `data/external/product_cost/`)

**Belgium** — FPS Economy official rates as republished by Statbel
(be.STAT), view "Officieel tarief van de aardolieproducten in euro,
laatste 365 wijzigingen":

- download: <https://bestat.statbel.fgov.be/bestat/api/views/f8d4c0ce-bec4-4f58-b2a2-4f6b8667ad24/result/CSV>
- landing pages: the FPS Economy rate page
  <https://economie.fgov.be/en/themes/energy/energy-prices/maximum-prices-petroleum/official-rate-petroleum>
  (rate no. 2026/234 "valid from 5.12.2026", and the statement that the
  history of the official rate is at Statbel) and
  <https://economie.fgov.be/nl/themas/energie/energieprijzen/maximumprijzen/officieel-tarief-van-de>.

One row per product and calendar day; the rate dated a day is the
maximum price in force on that day (the rates are published every
calendar day, weekends included). The view spans 8 Dec 2025 – 7 Dec 2026,
so every day of 2026 is present. Products: `Benzine 95 RON E5/E10`,
`Benzine 98 RON E5/E10`, `Diesel B7/B10/B20/B30/XTL`, heating oil, LPG.
Belgium's Euro 95 is E10; the E5 rate is also published (see below).

**Luxembourg** — STATEC/LUSTAT (the national statistics portal's record
of the maxima fixed by the ministry; author: STATEC, periodicity
"variable", SDMX REST):

- petrol: <https://lustat.statec.lu/rest/data/LU1,DSD_PRIX_ESSENCE@DF_E5301,1.0/all?startPeriod=2025-12-01&endPeriod=2026-11-30> — "Maxima motor petrol prices" (dimensions SP95, SP98);
- diesel: <https://lustat.statec.lu/rest/data/LU1,DSD_PRIX_ESSENCE@DF_E5302,1.0/all?startPeriod=2025-12-01&endPeriod=2026-11-30> — "Maxima diesel prices" (DIE);
- tables: <https://lustat.statec.lu/vis?df[ds]=ds-release&df[ag]=LU1&df[id]=DSD_PRIX_ESSENCE@DF_E5301> (and `@DF_E5302`).

One row per update date; a price stays in force between two updates (and
over weekends and holidays). The downloads start 2025-12-01 so that the
first test week (Mon 29 Dec 2025 – Sun 4 Jan 2026) is covered.

Sources that were checked and **not** used: `prix-carburants.eco.public.lu`
(the ministry page named in the preregistration) does not resolve in DNS
as of the access date; the data.public.lu dataset "Comparaison des prix
de carburants par motorisation" (Ministère de l'Économie) is monthly
averages over several fuels, not the daily maxima.

## Definitions used

- **Working day**: Mon–Fri; 238 working days in 2026-01-01..2026-11-30.
- **Net price**: `gross / (1 + VAT) - excise / 1000`, euro per litre,
  with the Bulletin's own tax rows for the country
  (`output/tables/wob_taxes.csv`), so the comparison is not driven by a
  tax-table difference: BE VAT 21 %, excise 600.16 EUR/1,000 l on both
  fuels (unchanged since 2022/2023); LU VAT 17 %, excise 569.11 → 526.38
  (euro95) and 464.60 → 421.87 (diesel) on 1 July 2026, applied day by
  day (the D13 §2 convention: the excise in force on the day).
- **Weekly mean**: mean of the daily net maximum prices in force from
  Monday T−7 to Sunday T−1, compared with the Bulletin net value dated
  Monday T; a week counts only if all seven days have a price in force.
  All 48 weeks are complete for both countries.
- **No rounding in favour of passing**: the count uses `|diff| <= 1.0`
  unrounded. Borderline weeks: LU diesel 2026-05-04 is −1.0012 c/l
  (beyond); BE diesel 2026-03-09 is +0.9516 c/l (within).

## Why each country fails

**Belgium — the maximum price is not the Bulletin's concept.** The
Bulletin reports average observed pump prices, which sit below the legal
maximum: the weekly mean of the net maximum prices is 5.7 c/l (petrol)
and 5.0 c/l (diesel) above the Bulletin value on average, up to 10.3 and
9.2 c/l. The petrol differences are positive in all 46 weeks beyond the
tolerance (the maximum can only be at or above the average). The daily
series itself is complete and clean — the failure is conceptual, not a
data gap, so the series remains usable as a *ceiling* series, but not as
a counterfactual level.

**Luxembourg — the Bulletin's dating is end-of-week, not a mean.** The
maximum-price series is complete and matches the Bulletin exactly where
no update falls inside the week (week of Monday 2026-06-29: +0.0005 c/l
petrol, +0.0000 c/l diesel; in those weeks the Bulletin value is
identical to the price in force). The Bulletin's Luxembourg value is in
fact the last maximum price in force of the previous week (checked on
the volatile weeks of March–April: e.g. the Bulletin of 9 March is the
update of Saturday 7 March). Whenever an update falls mid-week, the
preregistered weekly mean diverges: up to −12.6 c/l (diesel, week of
9 March) and +5.3 c/l (petrol, week of 1 June). 20 of 48 (petrol) and 19
of 48 (diesel) weeks are within the tolerance, far below the required 45.

## Notes for the author

1. **Product match.** Belgium publishes both E5 and E10 rates for 95
   RON; the Bulletin's single "euro-super 95" column was matched to E10,
   the common pump product. With the E5 rate instead the test fails even
   harder (0 of 48 weeks within 1.0 c/l; mean 7.83, max 12.65 c/l) —
   obtained by swapping the be.STAT label in `BE_PRODUCTS` of
   `build_product_cost.py`. Luxembourg sells Super 95 as E10; SP95 is
   the match (its gross values equal the Bulletin's euro-super 95 in
   stable weeks).
2. **Tax tables.** The net conversion uses the Bulletin's tax rows, so
   the only tax movement in the window is Luxembourg's excise cut of
   1 July 2026. The weeks of Monday 2026-07-06 straddle it; netting per
   day puts them beyond the tolerance (euro95 −1.80, diesel −1.56 c/l);
   netting the whole week at Monday's taxes would put them within
   (−0.57, −0.34). Either reading leaves Luxembourg far from 45/48.
   Separately, the Bulletin's own BE net price implies an excise of
   ≈599.99 against its tax table's 600.16 — a rounding artifact of the
   published gross price, worth 0.02 c/l, immaterial here.
3. **Update rhythm.** Belgium publishes a new rate every calendar day
   (the formula moves daily); Luxembourg updates a few times a month on
   any weekday. Neither source publishes station-level or by-country
   prices beyond the national maximum.
4. **Reproduction.** `uv run python -I adoption/build_product_cost.py
   [--refresh]` re-downloads (cache `data/external/product_cost/`) and
   rewrites both output files; the test dates, tolerance and week count
   are the constants at the top of the script.
