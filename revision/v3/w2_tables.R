# The tables of the W2 memo (the extended window to 30 November), printed
# as markdown from the outputs, so that no number of the memo is typed by
# hand: revision/v3/facts/w2_memo_tables.md.
#
# 1. the extended window (28 September to 30 November): the average gap
# 2. the gaps on the November reference days and on 30 November
# 3. the inflation effect of November and the cumulative effect
# 4. persistence by brand group (roadside self-service stations)
# 5. the pass-through of the excise steps
# 6. Italy against the donors in past falls of the net price
#
# A gap is the actual price minus the no-cap price, in cents per litre:
# a negative gap is a price below the no-cap path.
#
# Inputs (results folder): tables/cf_grid.csv, tables/cf_daily.csv,
#     tables/inflation_november.csv, tables/inflation_range_november.csv,
#     tables/inflation_all_items.csv, tables/persistence_weekly.csv,
#     tables/pass_through_steps.csv;
#     ../revision/v3/facts/w2_crash_lag*.csv (revision/v3/w2_crash_lag.R)
#
# Usage (cwd: adoption/):   Rscript ../revision/v3/w2_tables.R

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
})
Sys.setlocale("LC_TIME", "C")  # month names in English whatever the system locale

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
facts <- "../revision/v3/facts"

FUELS <- c(petrol = "Petrol", diesel = "Diesel")
PANELS <- c(all = "All countries", selected = "Selected countries")
ESTIMATORS <- c(E1 = "DiD", E2 = "Synthetic DiD")
BASE <- c(all = "ALL", selected = "P")
BRANDS <- c("Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands")
WEEKS <- as.Date(c("2026-09-21", "2026-09-28", "2026-11-02", "2026-11-09", "2026-11-16",
                   "2026-11-23", "2026-11-30"))
DAYS <- c(nov01 = "1 Nov", nov11 = "11 Nov", nov21 = "21 Nov", nov30 = "30 Nov")
VARIANTS <- c(
  "DiD, all countries", "DiD, all countries, Monday dating",
  "Synthetic DiD, all countries", "Synthetic DiD, all countries, Monday dating",
  "DiD, all countries, band variant",
  "DiD, selected countries", "DiD, selected countries, Monday dating",
  "Synthetic DiD, selected countries", "Synthetic DiD, selected countries, Monday dating",
  "DiD, selected countries, band variant"
)
NOVEMBER_RATE <- "month on month (November)"
CELL <- c("panel", "estimator", "pre", "dating", "donors")

read_table <- function(name) read.csv(file.path(tables, name), na.strings = "NA")

#' A markdown table: a header row, a rule, one row per element of `rows`
#' (each a character vector)
md <- function(header, rows) {
  line <- function(x) paste0("| ", paste(x, collapse = " | "), " |")
  paste(c(line(header), line(rep("---", length(header))), map_chr(rows, line)),
        collapse = "\n")
}

fixed <- function(x, digits = 1) {
  x <- round(x, digits)
  x[x == 0] <- 0  # no negative zero
  ifelse(is.na(x), "", formatC(x, format = "f", digits = digits))
}

signed <- function(x, digits = 1) {
  plus <- ifelse(!is.na(x) & x > 0, "+", "")
  ifelse(is.na(x), "", paste0(plus, fixed(x, digits)))
}

share <- function(x, digits = 0) {
  ifelse(is.na(x), "", paste0(fixed(100 * x, digits), "%"))
}

section <- function(title, table) paste0("## ", title, "\n\n", table, "\n")

# 1 ------------------------------------------------------------------ #
extended <- function(grid) {
  x <- grid |>
    filter(.data$window == "extended", .data$pre == "P1", .data$series == "all",
           !.data$sparsified, .data$donors == BASE[.data$panel]) |>
    mutate(panel = PANELS[.data$panel], estimator = ESTIMATORS[.data$estimator]) |>
    select(panel, estimator, dating, fuel, H1, H2, H3) |>
    pivot_wider(names_from = fuel, values_from = c(H1, H2, H3)) |>
    arrange(panel, estimator, dating)
  section(
    "1. The extended window: average gap by window (cells with eight pre weeks, base set, each fitted on the extended window)",
    md(c("Panel", "Estimator", "Dating", "Petrol, 28 Sep-31 Oct", "Diesel",
         "Petrol, first 4 weeks", "Diesel", "Petrol, 28 Sep-30 Nov", "Diesel"),
       pmap(list(x$panel, x$estimator, x$dating, fixed(x$H1_petrol, 2),
                 fixed(x$H1_diesel, 2), fixed(x$H2_petrol, 2), fixed(x$H2_diesel, 2),
                 fixed(x$H3_petrol, 2), fixed(x$H3_diesel, 2)), c))
  )
}

# 2 ------------------------------------------------------------------ #
november_days <- function(grid, daily) {
  pick <- function(frame, ...) {
    frame |>
      filter(.data$window == "extended", .data$pre == "P1", .data$series == "all",
             !.data$sparsified, .data$estimator == "E1", .data$donors == BASE[.data$panel]) |>
      mutate(panel = PANELS[.data$panel])
  }
  cells <- pick(grid) |>
    select(panel, dating, fuel, H3, nov01 = gap_nov01, nov11 = gap_nov11, nov21 = gap_nov21)
  last <- pick(daily) |>
    filter(.data$date == as.Date("2026-11-30")) |>
    transmute(panel, dating, fuel, nov30 = gap)
  x <- inner_join(cells, last, by = c("panel", "dating", "fuel")) |>
    mutate(mean_ref = (.data$nov01 + .data$nov11 + .data$nov21) / 3) |>
    arrange(panel, fuel, dating)
  section(
    "2. The gaps on the November reference days and on 30 November (DiD)",
    md(c("Panel", "Fuel", "Dating", DAYS, "Mean of the three reference days",
         "Average, 28 Sep-30 Nov"),
       pmap(list(x$panel, unname(FUELS[x$fuel]), x$dating, signed(x$nov01, 2),
                 signed(x$nov11, 2), signed(x$nov21, 2), signed(x$nov30, 2),
                 signed(x$mean_ref, 2), signed(x$H3, 2)), c))
  )
}

# 3 ------------------------------------------------------------------ #
inflation <- function(november, range, items) {
  one <- function(frame, column, variant, fuel) {
    hit <- frame$variant == variant & (is.null(fuel) | frame$fuel == fuel)
    if (sum(hit) != 1) stop("expected one row for ", variant, " ", fuel, ", found ", sum(hit))
    frame[[column]][hit]
  }
  rate <- function(variant, column) {
    hit <- items$variant == variant & items$rate == NOVEMBER_RATE
    if (sum(hit) != 1) stop("expected one all-items row for ", variant)
    items[[column]][hit]
  }
  rows <- map(VARIANTS, function(v) {
    c(v,
      signed(one(november, "effect", v, "petrol"), 3),
      signed(one(november, "effect", v, "diesel"), 3),
      signed(one(november, "effect", v, "petrol and diesel"), 3),
      signed(one(november, "effect_cumulative", v, "petrol and diesel"), 3),
      fixed(rate(v, "official"), 1),
      signed(rate(v, "nocap"), 3),
      signed(rate(v, "effect"), 3))
  })
  per_cell <- range |>
    group_by(across(all_of(CELL))) |>
    summarise(effect = sum(.data$effect_november), cumulative = sum(.data$effect_cumulative),
              .groups = "drop") |>
    mutate(panel = PANELS[.data$panel]) |>
    group_by(.data$panel) |>
    summarise(cells = n(), low = min(.data$effect), high = max(.data$effect),
              cumulative_low = min(.data$cumulative), cumulative_high = max(.data$cumulative),
              .groups = "drop")
  rng <- md(c("Panel", "Cells", "Lowest effect", "Highest effect",
              "Lowest cumulative", "Highest cumulative"),
            pmap(list(per_cell$panel, per_cell$cells, signed(per_cell$low, 3),
                      signed(per_cell$high, 3), signed(per_cell$cumulative_low, 3),
                      signed(per_cell$cumulative_high, 3)), c))
  paste(
    section("3. The inflation effect of November (percentage points of the all-items index)",
            md(c("Variant", "Petrol", "Diesel", "Both fuels", "Cumulative Sep-Nov",
                 "All-items rate, official", "Without the cap", "Effect on the all-items rate"),
               rows)),
    "**Range over the cells that form the grid of each panel on the extended window (the base set, twelve cells)**\n\n",
    rng, sep = ""
  )
}

# 4 ------------------------------------------------------------------ #
persistence <- function(weekly) {
  x <- weekly |>
    filter(.data$stratum == "road", .data$week %in% WEEKS) |>
    arrange(fuel, week) |>
    mutate(week = format(.data$week, "%d %b"), fuel = unname(FUELS[.data$fuel]))
  tbl <- function(column, render, title, digits_label) {
    z <- x |>
      select(week, fuel, brand, all_of(column)) |>
      pivot_wider(names_from = brand, values_from = all_of(column))
    paste0("**", title, "** (", digits_label, ")\n\n",
           md(c("Week", "Fuel", BRANDS),
              pmap(c(list(z$week, z$fuel), map(BRANDS, \(b) render(z[[b]]))), c)))
  }
  paste(
    tbl("mean", function(x) fixed(x, 4), "Mean self-service price", "EUR per litre"),
    tbl("share_at_ceiling", share, "Share of the stations within one cent below the cutoff", "per cent"),
    tbl("share_complying", share, "Share of the stations priced below the cutoff", "per cent"),
    sep = "\n\n"
  )
}

# 5 ------------------------------------------------------------------ #
pass_through <- function(pt) {
  every <- pt |>
    filter(.data$brand == "All stations") |>
    select(date, fuel, gross_change_cl, cap_in_force, days_to_next_step, horizon,
           pass_through) |>
    pivot_wider(names_from = horizon, values_from = pass_through, names_prefix = "day_") |>
    mutate(cap = ifelse(.data$cap_in_force, "in force", "before"),
           note = case_when(
             .data$date == as.Date("2026-09-26") ~ "cap two days later",
             !is.na(.data$days_to_next_step) & .data$days_to_next_step <= 7 ~
               "next step within the week",
             .default = ""
           ),
           date = format(.data$date, "%d %b")) |>
    arrange(fuel, date)
  t1 <- md(c("Step", "Fuel", "Gross change (c/l)", "Cap", "Day 0", "Day 1", "Day 3", "Day 7", "Note"),
           pmap(list(every$date, unname(FUELS[every$fuel]), signed(every$gross_change_cl, 2),
                     every$cap, fixed(every$day_0, 2), fixed(every$day_1, 2),
                     fixed(every$day_3, 2), fixed(every$day_7, 2), every$note), c))
  steps <- as.Date(c("2026-09-18", "2026-10-06", "2026-10-28", "2026-11-10", "2026-11-24"))
  brands <- pt |>
    filter(.data$fuel == "diesel", .data$date %in% steps, .data$horizon %in% c(0, 7)) |>
    select(date, brand, horizon, pass_through) |>
    pivot_wider(names_from = brand, values_from = pass_through) |>
    arrange(.data$date, .data$horizon) |>
    mutate(date = format(.data$date, "%d %b"))
  t2 <- md(c("Diesel step", "Days after", BRANDS, "All stations"),
           pmap(c(list(brands$date, brands$horizon),
                  map(c(BRANDS, "All stations"), ~ fixed(brands[[.x]], 2))), c))
  paste(
    "**Ratio of the change of the mean self-service price since the day before the step to the gross change of the excise, all stations**\n\n",
    t1, "\n\n**Diesel, selected steps, by brand group**\n\n", t2, sep = ""
  )
}

# 6 ------------------------------------------------------------------ #
crash_lag <- function(past, current) {
  header <- c("Monday", "Fuel", "Donors, 4 weeks", "Italy, 4 weeks", "Donors, 5 weeks",
              "Italy, 5 weeks", "Italy minus donors, 4 weeks", "5 weeks")
  rows <- function(x, by_fall = FALSE) {
    x <- if (by_fall) x[order(match(x$fuel, names(FUELS)), x$donors_5), ] else
      x[order(match(x$fuel, names(FUELS)), x$week), ]
    pmap(list(format(x$week, "%d %b %Y"), unname(FUELS[x$fuel]), x$donors_4, x$Italy_4,
              x$donors_5, x$Italy_5, x$diff_4, x$diff_5) |> map_if(is.numeric, signed), c)
  }
  paste("**Falls before the cap** (first Monday of each: the donors' net price fell by at least 8 c/l over four weeks)\n\n",
        md(header, rows(past, by_fall = TRUE)), "\n\n**Every Monday since the cap**\n\n",
        md(header, rows(current)),
        sep = "")
}

main <- function() {
  grid <- read_table("cf_grid.csv")
  daily <- read_table("cf_daily.csv") |> mutate(date = as.Date(.data$date))
  november <- read_table("inflation_november.csv")
  range <- read_table("inflation_range_november.csv")
  items <- read_table("inflation_all_items.csv")
  weekly <- read_table("persistence_weekly.csv") |> mutate(week = as.Date(.data$week))
  pt <- read_table("pass_through_steps.csv") |> mutate(date = as.Date(.data$date))
  past <- read.csv(file.path(facts, "w2_crash_lag.csv")) |> mutate(week = as.Date(.data$week))
  current <- read.csv(file.path(facts, "w2_crash_lag_under_cap.csv")) |>
    mutate(week = as.Date(.data$week))

  text <- c(
    extended(grid), "",
    november_days(grid, daily), "",
    inflation(november, range, items), "",
    section("4. Persistence by brand group, roadside self-service stations",
            persistence(weekly)), "",
    section("5. Pass-through of the excise steps", pass_through(pt)), "",
    section("6. Italy against the donors in past falls of the net price (cents per litre, net of tax)",
            crash_lag(past, current)), ""
  )
  writeLines(text, file.path(facts, "w2_memo_tables.md"))
  cat(text, sep = "\n")
}

if (sys.nframe() == 0L) main()
