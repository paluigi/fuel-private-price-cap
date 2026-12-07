# 00 — Reproduction manifest

## Rebuild of the inputs (5 December 2026)

Branch `revision/v3-reviews`. Record of the data the pipeline reads after the
rebuild; every count below is printed by the script named next to it.

| Input | State | Produced or checked by |
|---|---|---|
| `data/prices_raw.parquet` | 10,323,259 rows, 2026-07-01 → 2026-11-30, 151 extract days (none 16–17 Oct), 22,044 stations; one row per extract date, station, fuel and service type | `adoption/mongo_refresh_incremental.py --from 2026-07-01 --to 2026-11-30 --replace`; log `revision/v3/facts/w0b/mongo_reextract.txt` |
| check of the cache | its 5,115,727 self-service rows to 5 November coincide, row for row, with those of the extract built incrementally until 6 November; 0 rows without a date; 0 placeholder prices | `revision/v3/facts/w0b/validate_reextract.py`; log `validate_reextract.txt` |
| `data/prices_archive.parquet` | 12,360,823 rows, 181 daily files, 2026-01-01 → 2026-06-30, 22,268 stations; 143 placeholder prices dropped (5 stations) | `adoption/build_archive_prices.py`; log `archive_build.txt` |
| `data/prices_full_2026.parquet` | 22,684,082 rows, 332 extract days, 22,888 stations (self-service: 13,440,018; served: 9,244,064) | `adoption/make_prices_full.py`; log `prices_full.txt` |
| `data/tax.parquet` | 63 changes, 2005-02-21 → 2026-11-24; no cached row differs from the collection | `adoption/refresh_tax.py` |
| `data/stations.parquet` | unchanged: 35 weekly snapshots, 2026-03-10 → 2026-11-02, 24,773 stations | — |
| `data/external/Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx` | Mondays 2005-01-03 → 2026-11-30, 29 countries; taxes 1987-12-01 → 2026-11-30 | `adoption/build_wob_series.py` → `wob_weekly.csv`, `wob_taxes.csv` in the results folder |
| `data/external/brent_usd_daily.csv`, `usd_per_eur_daily.csv` | Brent 1987-05-20 → 2026-12-01, USD/EUR 1999-01-04 → 2026-11-23 (FRED, refreshed 5 December 2026, after the chain of Gate B: no earlier value revised; the days after the last quote carry it) | `adoption/build_oil_series.py --refresh` |
| `data/external/eurostat_hicp_*.csv`, `eurostat_prc_hicp_{iw,minr}_IT.json` | weights 2026; monthly index and rates 2025-01 → 2026-10 for the fuels and their class, all-items to 2026-11 | `adoption/download_hicp.py` |
| `data/external/product_cost/` | daily maximum prices of Belgium (2025-12-08 → 2026-12-07) and Luxembourg (updates from 2025-12-01), downloaded 5 December 2026 | `adoption/build_product_cost.py` → `product_cost_daily.csv` in the results folder, `revision/v3/facts/w0b/d13_product_criterion.csv` |

Built with the default settings (every station listed in the weekly
registry, both service types, 1 Jan → 30 Nov), the builders give: an
effective panel of 22,780,573 station-days (410 stations of the price file
are in no weekly snapshot and are left out of every series); daily series
with 34,064 petrol and 34,043 diesel prices in force on an average day of
October; a band variant that leaves out 29,278 prices (0.129 per cent); a
station-level panel of 4,942,657 station-days and 40,400 station–fuel units
(33,680 of them below a ceiling by 31 October), and the same layer to
30 November in files with the suffix `_extended` (6,144,951 station-days,
40,408 units). Tables: `revision/v3/facts/w0b/w0b_*.csv`
(`adoption/w0b_rebuild_facts.py`).

The estimators of the second version, run on the self-service roadside
slice of the rebuilt data (`Rscript revision/v3/gate_b_regression.R`),
reproduce every file of `revision/v3/baseline_v2/` that the chain
produces: 45 files, 37 byte-identical or equal within 5 × 10⁻⁹ and 8
different for reasons recorded in `revision/v3/facts/00_reproduce_v2.md`;
the other 6 are results of the first version with no producer and no
reader. The regression runs in the frozen tree
`revision/v3/frozen_gate_b/`.

## Record of 11 November 2026 (Step 01)

Branch `revision/v2-rewrite` (off `feat/counterfactual-brent-ardl` @ 5e6ea5e).
Original frozen at tag `paper-v1-2026-11-08` (`adoption/paper.tex`, 31 pp, 12 sections).
The environment, chain and numbers below are those of that day.

## Environment

| Component | Status |
|---|---|
| Python | `uv` project env (pyproject/uv.lock), polars etc. as locked |
| R | `~/Rlibs` (survival, data.table, fixest, sandwich, lmtest, zoo, ARDL) — all present |
| Data | cache only: `data/prices_raw.parquet` (5,115,727 rows, 2026-07-01→2026-11-05, 20,967 stations), `data/stations.parquet`, `data/tax.parquet`, `data/external/` FRED CSVs |
| MongoDB | not used for prices; `fuels.tax` queried once for the 2005→ excise history (see D6; values within Jul–Oct identical to the cached rows, so v1 outputs are unaffected) |
| Seed | 20260928 (`R/analysis_ardl.R:66`) |

## Reproduction chain (all re-run from cache on 11 Nov 2026)

```
uv run fuel-price-cap --cache            # (deferred — descriptive layer, not a paper input)
uv run python adoption/build_oil_series.py        # cached FRED, no refresh
uv run python adoption/build_station_day.py
uv run python adoption/build_fuel_daily.py
uv run python adoption/build_station_covariates.py
uv run python adoption/build_distances.py         # heavy (KDTree per fuel×day)
uv run python adoption/build_panel.py
Rscript adoption/R/analysis_survival.R            # cwd = repo root
cd adoption && Rscript R/analysis_panel.R && Rscript R/revision_samples.R \
  && Rscript R/analysis_ardl.R && Rscript R/spec_robustness.R   # cwd = adoption/
cd adoption && for s in revision_analysis make_fig1_v2 make_figs_update make_hist \
  make_maps make_report_figs make_sec57_figs make_counterfactual_figs make_tables \
  make_tables_cf; do uv run python $s.py; done
```

## Headline v1 numbers reproduced (vs 8 Nov paper)

| Claim (paper location) | Paper | Reproduced | Status |
|---|---|---|---|
| Ever at/below cap by 31 Oct (abstract, §5) | 84.5% of 39,423 units | 0.8446 (Benzina, 19,746) / 0.8454 (Gasolio, 19,677) | ✓ |
| Final-day shares | 81.8% petrol / 73.0% diesel | 81.8 / 73.0 (`make_fig1_v2` log) | ✓ |
| Median adoption day | day 4 | 4.0 / 4.0 | ✓ |
| ARDL orders (BIC, q≥7) | petrol (4,7), diesel (1,7) | same (`ardl_summary.csv`) | ✓ |
| Backtest RMSE vs random walk | 1.93 vs 3.69 (petrol); 4.01 vs 5.07 (diesel) | 1.9346/3.6873; 4.0137/5.0749 | ✓ |
| Long-run oil elasticity | 0.43 / 0.50 | 0.4280 / 0.5024 | ✓ |
| CPI contribution | −0.40 pp | −0.400845 (−0.1624 petrol −0.2384 diesel) | ✓ |
| Petrol/diesel MoM (actual vs cf) | −2.34% vs +4.85%; +1.58% vs +12.13% | identical (`inflation_summary.csv`) | ✓ |
| Oct mean gaps | 16.3 / 24.3 c/l | `counterfactual_daily.csv` means identical | ✓ |
| Cox/LPM tables | `paper_tables*.tex` | byte-identical regeneration | ✓ |

## Diffs vs tracked v1 outputs (git)

- `output/tables/fuel_daily_prices.csv` — 1 line, last-digit float artifact (1.3327106259469215→…242).
- `output/tables/province_dispersion.csv`, `nonadopter_competitiveness.csv` — sd/gap columns differ in the last 2–3 significant digits (polars parallel group-by summation order); counts, means, percentiles identical (verified on Milano rows).
- `output/figures/event_study_by_capdist.png` — matplotlib re-render, byte differences only.
- **All other tracked outputs and every auto-generated TeX table byte-identical.**

Verdict: **v1 fully reproduced from cache.**

## Known environmental notes

- README's `Rscript adoption/R/*.R` chain only works from repo root for `analysis_survival.R`; the other four need `cwd = adoption/` (to be fixed with the v2 chain).
- `adoption/mongo_refresh_incremental.py` hardcodes `/home/ubuntu/coding/...` (unused in this revision; left as-is, documented).
- Extract-day gap: `prices_raw` has 121 extract days 1 Jul–31 Oct (no extracts 16–17 Oct) → the post-cap daily path has 32 of 34 calendar days; the paper's "34 post-cap days" wording is a claim-ledger item (audit A-7).
