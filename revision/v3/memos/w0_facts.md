# W0 facts memo — what the registry says about the open points

Date: 2026-12-05. Source: `uv run python -I adoption/w0_facts.py` on the v2
data (self-service prices, effective daily reconstruction; roadside stations
unless stated). Full console output and the CSV tables are in
`revision/v3/facts/w0_facts_output.txt` and `revision/v3/facts/w0_*.csv`.
Euro per litre throughout.

## 1. Diesel by brand group: Eni stepped up on 6 October and came back within a week

Mean price on selected days:

| Date | Eni | Q8 | Api-Ip | Esso | Tamoil | Other brands | White pumps |
|---|---|---|---|---|---|---|---|
| 27 Sep | 2.385 | 2.388 | 2.385 | 2.387 | 2.383 | 2.368 | 2.329 |
| 5 Oct | 2.190 | 2.205 | 2.242 | 2.262 | 2.236 | 2.272 | 2.264 |
| **6 Oct** | **2.241** | 2.248 | 2.269 | 2.269 | 2.235 | 2.281 | 2.266 |
| 7 Oct | 2.225 | 2.253 | 2.274 | 2.276 | 2.268 | 2.277 | 2.266 |
| 15 Oct | 2.191 | 2.253 | 2.242 | 2.277 | 2.273 | 2.281 | 2.283 |
| 27 Oct | 2.191 | 2.253 | 2.256 | 2.275 | 2.274 | 2.287 | 2.304 |
| 28 Oct | 2.191 | 2.253 | 2.256 | 2.274 | 2.274 | 2.285 | 2.301 |
| 31 Oct | 2.190 | 2.216 | 2.229 | 2.250 | 2.240 | 2.271 | 2.286 |
| 5 Nov | 2.196 | 2.211 | 2.223 | 2.234 | 2.230 | 2.253 | 2.269 |

Eni's modal price and the share of its stations at it: 2.190 (84 per cent)
on 3–5 October; **2.250 (67 per cent) on 6 October**; 2.210 (50 and 62 per
cent) on 7–8 October; 2.190 again from 9 October (47 per cent), rising to
74 per cent by 14 October and staying there to the end of October.

So the referee is right that Eni moved its diesel price up on 6 October:
2.250 is 2.19 plus the withdrawn 5 c/l excise grossed up. But Eni then
returned to the announced 2.190 within a week and kept it. The 2.261
operational cutoff is therefore not Eni's level after 8 October; it is close
to the followers' (Q8 2.254 and 2.249, Tamoil 2.259, Esso 2.249 to 2.299).

The followers moved up on the same day and, Q8 at least, stayed there. On
5 October the modal diesel prices were 2.194 at Q8 (52 per cent of its
stations), 2.190 at Api-Ip (32 per cent), 2.199 at Esso (18 per cent) and
Tamoil (59 per cent); on 6–7 October they were 2.254 at Q8 (38 and 47 per
cent, 54 by 27 October), 2.250 at Api-Ip (25, 30 per cent), 2.249 at Esso (16 per cent) and, from
7 October, 2.259 at Tamoil (60, then 47–53 per cent). Stations that
had been treating 2.200 as the ceiling switched to 2.261 on the day the
ceiling moved, which is what the 6 October decomposition of the paper
shows. After the 28 October cut the followers moved to 2.199–2.209 while
Eni stayed at 2.190.

**Consequences.** The compliance ceilings stay as decided (2.200, 2.261,
2.212; question 13). One sentence of the paper is contradicted by the data
and must change: "Eni's network had been pricing at the announced nominal
level all along" (section 7, diesel). Eni priced at 2.190 for a week, at
2.250 for a day, at 2.210 for two days, then at 2.190 again; the episode is
worth a sentence, because it shows the leader absorbing the excise
withdrawal rather than passing it through. The observed-response section
should show the brand-by-day table (`w0_brand_day_prices.csv`).

## 2. Petrol: the leader prices at 1.990; the mass at 1.999 is the followers'

Most frequent prices, 28 September–5 November, share within the brand
group:

| Group | Petrol | Diesel |
|---|---|---|
| Eni | 1.990 (77%), 1.995 (18%) | 2.190 (68%), 2.195 (16%) |
| Q8 | 1.994 (48%), 1.989 (29%), 1.999 (8%) | 2.254 (32%), 2.249 (19%), 2.209 (9%) |
| Api-Ip | 1.999 (34%), 1.990 (17%) | 2.190 (13%), 2.199 (12%), 2.229 (7%) |
| Esso | 1.999 (27%), 1.989 (13%) | 2.299 (13%), 2.249 (13%), 2.259 (11%) |
| Tamoil | 1.999 (47%) | 2.259 (31%), 2.199 (14%), 2.299 (14%) |
| Other brands | 1.999 (18%), 1.989 (9%) | 2.299 (12%), 2.249 (10%) |
| White pumps | 1.999 (11%), 2.099 (8%) | 2.299 (13%), 2.399 (5%) |

Eni's mean was 2.004 on 28 September (modal price 1.990 at 82 per cent of
its stations on that first day), 1.992 on 1 October and 1.9905 from 5
October. Q8 repriced on 1 October (mean 2.161 on 30 September, 2.040 on
1 October, 2.019 on 2 October; mode 1.994 at 39 and 47 per cent). The
paper's focal price "one tenth of a cent below the cutoff" is the
followers' price; the leader's is 1.990.

## 3. There is no mass just above the petrol ceiling

Share of petrol observations at 2.000–2.009: 0.06 per cent on 28 September,
at most 1.0 per cent (18 October), 0.85 per cent on 31 October; exactly
2.000: 0.02 per cent. The "11 per cent at 2.00" that the referee read in
Table 9 is an artefact of two-decimal rounding: 1.999 becomes 2.00.

## 4. Table 9 does not measure what the text says

Its endings are two-decimal roundings, so 1.999 falls in the ".00" class
and 2.259 in ".26"; and its shares are computed over both fuels pooled
although the column is called share per fuel. Post-cap: ".99" is 18.1 per
cent of all observations (petrol at 1.990 alone is 19.9 per cent of petrol
observations); ".00" is 11.7 per cent, of which 1.999 alone is 9.0 points.
Diesel at exactly 2.199 is 6.25 per cent of diesel observations after the
cap, and at exactly 2.259, 6.18 per cent. The paper's sentence, "the share
of diesel observations ending in .199 rises from 2.0 per cent before the
cap to 11.2 per cent after it", is read off that table: 2.0 and 11.1 are
the shares of the two-decimal class ".19", which holds every diesel price
from 2.190 to 2.199. The sentence says ".199", the table counts ".19", and
computed over the same windows as the rebuilt table (1–27 September
against 28 September–31 October), the share of diesel observations at
exactly 2.199 is 6.4 per cent before the cap and 4.5 per cent after it:
it does not rise.

Decision at Gate A (author, 5 December): Table 9 lists the most frequent
exact three-decimal prices, with shares within the fuel
(`revision/price_endings_{pre,post}.csv`, produced by `endings()` in
`adoption/analysis_decomposition.py`).

| Window | Fuel | Most frequent prices (share of the fuel's observations) |
|---|---|---|
| 1–27 Sep | Petrol | 2.099 (6.4%), 2.159 (6.1%), 2.149 (5.8%) |
| 1–27 Sep | Diesel | 2.199 (6.4%), 2.349 (4.1%), 2.169 (4.0%) |
| 28 Sep–31 Oct | Petrol | 1.990 (19.8%), 1.999 (16.9%), 1.989 (7.8%), 1.994 (6.6%) |
| 28 Sep–31 Oct | Diesel | 2.190 (16.4%), 2.249 (7.8%), 2.299 (7.7%), 2.259 (6.6%) |

The leader's 1.990, not 1.999, is the most frequent petrol price after
the cap, and 2.190 the most frequent diesel price; 1.999 (one tenth of a
cent below the 2.000 cutoff) and 2.259 (two tenths of a cent below the
2.261 cutoff) are the followers' prices. Before the cap no single petrol
price held more than 6.4 per cent.

## 5. The share at exactly 1.999

16.9 per cent of petrol observations over 28 September–31 October, rising
from 6.8 per cent in the first week to 26.7 per cent in the last three
days. The figure is the same on the two sources the paper draws on:
112,979 of 669,523 observations in the adoption panel (16.87 per cent;
19,747 petrol stations) and 116,176 of 689,893 in the station-day prices
(16.84 per cent; 20,428 stations). The adoption panel is the subset of
stations with covariates; prices are identical where both exist. The
text's 17.9 per cent cannot be traced. The committed table said 16.69 per
cent of 648,904 observations, a sample that matches neither source; it had
no producer. `boundary_counts()` in `adoption/analysis_decomposition.py`
now produces it; Table 8 of the current draft changes accordingly (1.999:
112,979; 2.000: 146; 2.199: 10,104; 2.259: 37,082; 2.211: 0).

## 6. Motorway stations: 551, and they fell more than roadside ones

551 motorway stations in the registry (latest weekly snapshot) against
24,222 roadside; 448 (petrol) to 525 (diesel) report a price on 27 September.
Self-service mean prices:

| Fuel | Motorway 27 Sep → 23 Oct | Roadside | Motorway → 31 Oct | Roadside |
|---|---|---|---|---|
| Petrol | 2.251 → 2.043 (−20.8 c/l) | −13.9 | −21.4 | −14.9 |
| Diesel | 2.455 → 2.301 (−15.4 c/l) | −11.6 | −16.8 | −13.5 |

Motorway stations followed the cap and fell more, as the referee said.
"Some 2,000 motorway stations" in section 2 is wrong.

## 7. The 97 unrecorded deletions

39,425 station–fuel units enter the duration models' input. 49 have no
region (decision D12). 97 have a null covariate: 89 have neither a price in
21–27 September nor a day-zero adopter within 50 km, 8 no day-zero adopter
within 50 km. Complete cases: 39,279, the number the models fit.

## 8. "4.8 million station-days"

The panel has 4,823,039 station-days over 1 July–31 October and 1,336,701
over the post-cap window of 28 September–31 October. The paper attaches the
first count to the second window.

## What this changes in the revision

- Observed-response section: brand-by-day price table, with the Eni diesel
  episode of 6–13 October stated as it happened.
- Table 9 lists the most frequent exact three-decimal prices; the
  statements about a focal price are rewritten for leader (1.990) against
  followers (1.999).
- Motorway stations enter the price and inflation estimates (they fell
  more), with their count stated correctly.
- Every number above is computed by a script and will reach the text through
  `paper_numbers.tex`.
