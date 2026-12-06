# Persistence of the announced prices to 30 November, and the pass-through
# of the excise steps before and after the cap.
#
# Weekly, from the week before the cap: for the roadside stations (the
# motorway stations, 2 per cent of the count and priced far above the
# ceiling, are in the CSV only), the mean self-service price by brand
# group, its difference to Eni's, the modal price and its share, and the
# shares of the stations priced at the ceiling and below it.
#
# Pass-through, over every self-service station (roadside and motorway):
# for every change of the excise in force from 1 July on,
# the change of the brand group's mean price from the day before the step
# at 0, 1, 3 and 7 days after it, in cents per litre, and its ratio to the
# gross change of the excise (VAT times the change: what a price would
# move if the step were passed on in full). A step before the cap is a
# market response; after the cap the cutoff moves by the same amount, and
# a station at the cutoff that follows it shows full pass-through.
#
# Inputs (results folder): tables/brand_day_prices.csv, tables/brand_week_prices.csv
#                         (adoption/build_brand_series.py),
#                         tables/excise_daily.csv
# Company timing: for every brand group, station type and fuel, the share
# of the stations below the cutoff on selected days of the cap and the
# first day on which it reaches a half and nine tenths.
#
# Outputs (results folder): tables/persistence_weekly.csv
#                           tables/excise_steps.csv
#                           tables/pass_through_steps.csv
#                           tables/company_timing.csv
#                           persistence_november.txt
#
# Usage (cwd: adoption/):   Rscript R/persistence_november.R
# FUEL_OUTPUT redirects the results folder.

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
})

CAP <- as.Date("2026-09-28")
FROM <- as.Date("2026-09-21")  # the Monday of the week before the cap
STEPS_FROM <- as.Date("2026-07-01")
VAT <- 1.22
FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")
HORIZONS <- c(0, 1, 3, 7)
BRANDS <- c("Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands")
EVERY <- c(BRANDS, "All stations")

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")

read_daily <- function(name, column) {
  read.csv(file.path(tables, name), colClasses = setNames("Date", column)) |>
    mutate(fuel = unname(FUEL_LABEL[.data$fuel]))
}

ROAD <- "road"

#' The weekly table from the week before the cap
#' @param week output of build_brand_series.py, by week and stratum
weekly_table <- function(week) {
  week |>
    filter(.data$week >= FROM) |>
    rename(modal_price = modal) |>
    mutate(stations_per_day = .data$station_days / .data$days_of_data,
           modal = sprintf("%.3f (%d)", .data$modal_price,
                           round(100 * .data$share_modal))) |>
    group_by(.data$week, .data$fuel, .data$stratum) |>
    mutate(diff_eni_cl = (.data$mean - .data$mean[.data$brand == "Eni"]) * 100) |>
    ungroup() |>
    select(week, fuel, stratum, brand, days_of_data, stations_per_day, mean, diff_eni_cl,
           modal, modal_price, share_modal, share_at_ceiling, share_complying) |>
    arrange(fuel, stratum, week, match(.data$brand, BRANDS))
}

#' The excise steps of the period: every change of the excise in force
#' from STEPS_FROM on
excise_steps <- function(excise) {
  excise |>
    arrange(fuel, date) |>
    group_by(fuel) |>
    mutate(change = .data$excise - dplyr::lag(.data$excise)) |>
    ungroup() |>
    filter(!is.na(.data$change), .data$change != 0, .data$date >= STEPS_FROM) |>
    group_by(fuel) |>
    arrange(date, .by_group = TRUE) |>
    # a horizon longer than this includes the next step
    mutate(days_to_next_step = as.integer(dplyr::lead(.data$date) - .data$date)) |>
    ungroup() |>
    transmute(date, fuel, change_eur_l = .data$change,
              gross_change_cl = VAT * .data$change * 100, days_to_next_step,
              cap_in_force = .data$date >= CAP)
}

#' The mean price of the stations of each group, by day and fuel, over the
#' strata (the rows weighed by their number of stations)
#' @param day output of build_brand_series.py, by day and stratum
#' @param keys the grouping columns, a prefix of date, fuel, brand
pool_strata <- function(day, keys) {
  day |>
    mutate(total = .data$n * .data$mean) |>
    group_by(across(all_of(keys))) |>
    summarise(n = sum(.data$n), mean = sum(.data$total) / .data$n, .groups = "drop")
}

#' The pass-through of each excise step by brand group
#' @param day output of build_brand_series.py, by day and stratum
#' @param steps output of `excise_steps()`
pass_through <- function(day, steps) {
  by_brand <- pool_strata(day, c("date", "fuel", "brand"))
  every <- pool_strata(day, c("date", "fuel")) |> mutate(brand = "All stations")
  day <- bind_rows(by_brand, every)

  map_dfr(seq_len(nrow(steps)), function(i) {
    s <- steps[i, ]
    eve <- day |>
      filter(.data$fuel == s$fuel, .data$date == s$date - 1) |>
      select(brand, eve = mean)
    map_dfr(HORIZONS, function(h) {
      day |>
        filter(.data$fuel == s$fuel, .data$date == s$date + h) |>
        inner_join(eve, by = "brand") |>
        mutate(date = s$date, horizon = h, gross_change_cl = s$gross_change_cl,
               cap_in_force = s$cap_in_force, days_to_next_step = s$days_to_next_step,
               change_cl = (.data$mean - .data$eve) * 100,
               pass_through = .data$change_cl / .data$gross_change_cl)
    })
  }) |>
    select(date, fuel, brand, cap_in_force, days_to_next_step, horizon, eve, mean,
           change_cl, gross_change_cl, pass_through) |>
    arrange(fuel, date, horizon, match(.data$brand, EVERY))
}

TIMING_DAYS <- c(0, 1, 3, 7, 14, 28)

#' Company timing: the share of a group's stations below the cutoff on
#' selected days of the cap, and the first of those days on which it
#' reaches a half and nine tenths (NA when it never does)
#' @param day output of build_brand_series.py, by day and stratum
timing_table <- function(day) {
  x <- day |>
    filter(.data$date >= CAP) |>
    mutate(days = as.integer(.data$date - CAP), .before = 1) |>
    select(fuel, stratum, brand, days, share_complying, modal)
  on_days <- x |>
    filter(.data$days %in% TIMING_DAYS) |>
    mutate(days = paste0("day_", .data$days)) |>
    select(-modal) |>
    pivot_wider(names_from = days, values_from = share_complying)
  first_of <- function(share, level) {
    hit <- x$days[!is.na(share) & share >= level]
    if (length(hit)) min(hit) else NA_integer_
  }
  x |>
    group_by(fuel, stratum, brand) |>
    summarise(
      days_to_half = first_of(.data$share_complying, 0.5),
      days_to_ninety = first_of(.data$share_complying, 0.9),
      modal_day_0 = .data$modal[.data$days == 0],
      modal_day_7 = .data$modal[.data$days == 7],
      .groups = "drop"
    ) |>
    inner_join(on_days, by = c("fuel", "stratum", "brand")) |>
    arrange(fuel, stratum, match(.data$brand, BRANDS))
}

main <- function() {
  day <- read_daily("brand_day_prices.csv", "date")
  week <- read_daily("brand_week_prices.csv", "week")
  excise <- read_daily("excise_daily.csv", "date")
  if (min(day$date) > STEPS_FROM) stop("the brand series do not reach back to ", STEPS_FROM)

  weekly <- weekly_table(week)
  steps <- excise_steps(excise)
  pt <- pass_through(day, steps)
  # every step, brand group and horizon within the data has its row
  within <- map_int(steps$date, ~ sum(.x + HORIZONS <= max(day$date)))
  if (nrow(pt) != sum(within) * length(EVERY)) {
    stop("some step, horizon or brand group has no pass-through row")
  }

  write_table <- function(x, name) write.csv(x, file.path(tables, name), row.names = FALSE)
  write_table(weekly, "persistence_weekly.csv")
  write_table(steps, "excise_steps.csv")
  write_table(pt, "pass_through_steps.csv")
  timing <- timing_table(day)
  write_table(timing, "company_timing.csv")
  report(weekly, steps, pt, timing)
}

#' Print the tables to persistence_november.txt
report <- function(weekly, steps, pt, timing) {
  sink(file.path(out_dir, "persistence_november.txt"))
  on.exit(sink())
  # every row, numbers rounded to `digits` decimals
  section <- function(title, x, digits = 3) {
    cat("\n==", title, "==\n")
    x |>
      mutate(across(where(is.numeric), ~ round(.x, digits))) |>
      as.data.frame() |>
      print(digits = digits + 2L, row.names = FALSE)
  }
  # one row per week and fuel (or per step and brand group), one column
  # per brand group (or per horizon)
  wide <- function(x, keys, values) {
    x |>
      select(all_of(keys), brand, all_of(values)) |>
      pivot_wider(names_from = brand, values_from = all_of(values))
  }
  # one row per step and brand group, one column per horizon
  pt_wide <- function(values) {
    pt |>
      mutate(horizon = paste0("day_", .data$horizon)) |>
      select(fuel, date, gross_change_cl, brand, horizon, all_of(values)) |>
      pivot_wider(names_from = horizon, values_from = all_of(values)) |>
      arrange(fuel, date, match(.data$brand, EVERY))
  }

  road <- weekly |> filter(.data$stratum == ROAD)
  week_wide <- local({
    base <- road
    function(values) wide(base, c("week", "fuel"), values) |> arrange(fuel, week)
  })
  cat("Persistence to 30 November and pass-through of the excise steps.\n")
  section("excise steps from 1 July", steps, 2)
  cat("\n(weekly tables: roadside self-service stations)\n")
  section("weekly: stations with a price in force, mean by brand group",
          week_wide("stations_per_day"), 0)
  section("weekly: mean self-service price by brand group, euro per litre",
          week_wide("mean"), 4)
  section("weekly: difference of the mean price to Eni's, cents per litre",
          week_wide("diff_eni_cl"), 2)
  section("weekly: modal price and its share of the stations (per cent)",
          week_wide("modal"))
  section("weekly: share of the stations at the ceiling (within one cent below the cutoff)",
          week_wide("share_at_ceiling"))
  section("weekly: share of the stations priced below the cutoff",
          week_wide("share_complying"))
  section("weekly, motorway stations: mean self-service price by brand group, euro per litre",
          weekly |> filter(.data$stratum != ROAD) |>
            wide(c("week", "fuel"), "mean") |> arrange(fuel, week), 4)
  section("pass-through: change of the mean price since the day before the step, cents per litre",
          pt_wide("change_cl"))
  section("pass-through: ratio to the gross change of the excise",
          pt_wide("pass_through"))
  section("company timing: share of the stations below the cutoff by day of the cap",
          timing, 3)
}

if (sys.nframe() == 0L) main()
