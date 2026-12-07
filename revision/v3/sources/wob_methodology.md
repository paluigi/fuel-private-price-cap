# Source note — what the Weekly Oil Bulletin's values refer to

**Source.** European Commission (DG Energy), *Weekly Oil Bulletin*, section
"Methodological notes on price reporting":
<https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en>,
accessed 6 December 2026. Each link opens the national administration's
own note, a one-page table whose first row is "Date of data collection or
reference period". The notes are stored as downloaded in
`data/external/wob_methods/`; the row of each country is transcribed in
`revision/v3/sources/wob_reference_period.csv`.

The page states: "The national data and prices are submitted to the
Commission on Wednesdays and our subscribers receive the bulletin per
mail every Thursday." The general framework it links is the Commission
Recommendation on reporting weekly petroleum product prices
(COM(2013) 8737, 11 December 2013) and its annex, the Oil Bulletin
survey and data collection methodology of 2008; those documents open
through CIRCABC and were not read.

## The row "Date of data collection or reference period", by country

| Country | Reference period as documented | Note of | Class |
|---|---|---|---|
| Austria | Consumer prices on Monday | 2018 | Monday |
| Belgium | Monday prices | 2018 | Monday |
| Croatia | Consumer prices on Monday | 2021 | Monday |
| Cyprus | Monday market prices collected by Tuesday 10am | 2018 | Monday |
| Germany | Consumer prices on Monday | 2018 | Monday |
| Estonia | Consumer prices on Monday | 2018 | Monday |
| Finland | Consumer prices on Monday | 13 March 2026 | Monday |
| Greece | Consumer prices on each Monday | 2018 | Monday |
| Lithuania | Consumer prices on Monday | 2021 | Monday |
| Latvia | Consumer prices on Monday | 2018 | Monday |
| Netherlands | Consumer prices effective on Monday | 2014 | Monday |
| Portugal | "the weighted average price for Monday of the week" (the national weighted averages are computed daily) | 2021 | Monday |
| France | Average consumer prices on the previous Friday | 2018 | previous Friday |
| Slovakia | Consumer prices in force on Friday of the previous week | 2021 | previous Friday |
| Spain | "weekly prices are calculated as the arithmetic average daily price from Tuesday to Monday (inclusive)" (since 13 May 2013) | 2018 | Tuesday to Monday |
| Ireland | Weekly average consumer prices on Monday; "national average retail weekly price supplied by one oil company" | 8 October 2025 | weekly average |
| Italy | Weekly average | 2014 | weekly average |
| Luxembourg | Weekly average consumer prices; "arithmetic weekly average based on the maximum daily prices" | 2018 | weekly average |
| Slovenia | Weekly average consumer prices, "collected on Friday previous week for the next week's Monday WOB report" | October 2020 | weekly average |
| Malta | Not stated ("Reference period 2020-2022"); prices published by Enemed | 2021 | not stated |

Other information in the notes that bears on the comparison: Belgium
reports no price discounts; Finland takes an arithmetic average of prices
posted by the public on the application Tankille.fi (more than 2,000
stations) and reports no discounts; Lithuania obliges every company with
more than five filling stations to report (95.7 per cent of the volumes
of Euro-Super, 79.1 per cent of diesel), arithmetic average, no discounts;
the Netherlands report a weighted average of 3,800 of the 4,206 stations,
no discounts; Portugal covers about 3,000 stations of the mainland and
takes discounts into account.

## What the notes imply for the two datings of D13

The Bulletin is dated on Mondays (T). D13 §4 makes two assumptions:
**A1**, the value dated T is the average of T−7 to T−1 (the primary);
**A2**, it is the price of T.

- **Monday** is the documented reference period of 12 of the 19 countries
  of the all-countries panel (Austria, Belgium, Cyprus, Germany, Estonia,
  Finland, Greece, Croatia, Lithuania, Latvia, the Netherlands,
  Portugal) and of 4 of the 5 selected donors (Belgium, Finland,
  Lithuania, the Netherlands). For them A2 is exact and A1 is four days
  off.
- **Previous Friday** (France, Slovakia): A2 is three days off, A1 one.
- **Tuesday to Monday** (Spain): the average is centred on T−2.5: A1 is
  one and a half days off, A2 two and a half.
- **Weekly average** (Ireland, Luxembourg, Slovenia): centred on about
  T−3.5, so A1 is close; A2 is three and a half days off. Italy's own
  series is a weekly average, as D13 records.
- **Luxembourg** is documented as a weekly average of the maximum prices,
  but in the data its value dated T equals the maximum price in force on
  Monday T in 45 of 45 weeks for petrol and 44 of 45 for diesel
  (`adoption/wob_dating_check.py`,
  `revision/v3/facts/w0b/w1_dating_evidence.csv`).
- **Malta** does not state a day.

So neither assumption fits every country. A2 fits 12 of the 19 countries
of the all-countries panel exactly and the rest within three and a half
days; A1 fits none exactly and is four days off for the 12. On the
selected panel A2 fits four donors by documentation and the fifth by the
data.

The hierarchy of D13 (A1 primary) is unchanged by this note; whether it
is revised is the author's decision (`revision/decision_log.md`, D14.2).

**Correction of 6 December (count).** The all-countries panel has 19
donors, the other euro-area members; several passages above said 18. The
lists and every computation always had 19 (placebo countries: 19).
