# Italy's response to past falls of the European net pump price: a check
# on the gaps of the extended window, read before the numbers of November
# are interpreted (W2 of the revision plan).
#
# In November 2026 the net pump prices of the donor countries fell by
# about 20 cents per litre in five weeks and Italy's by about 6. The
# cross-country gaps of late November are the cumulated difference. This
# script asks whether Italy lagged the donors by a similar margin in past
# falls of the same size, with the Bulletin's history from 2005.
#
# For each Monday t and horizon h (4, 5 and 8 weeks): the change of a
# country's net price since t - h weeks; the donors' change is the mean
# over the countries with both values (at least 15 of 19). An episode is
# the first Monday since 2010, eight weeks after the previous episode,
# whose donors' change over four weeks is a fall of at least MIN_FALL
# cents per litre. For each: the donors' and Italy's changes and their
# difference (Italy minus donors, cents per litre).
#
# Input (results folder):  tables/wob_weekly.csv (adoption/build_wob_series.py)
# Outputs: revision/v3/facts/w2_crash_lag.csv (the episodes before the cap)
#          revision/v3/facts/w2_crash_lag_under_cap.csv (the Mondays from the cap)
#          revision/v3/facts/w2_crash_lag_summary.csv
#
# Usage (cwd: adoption/):   Rscript ../revision/v3/w2_crash_lag.R
# FUEL_OUTPUT redirects the results folder.

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
})

CAP <- as.Date("2026-09-28")
FROM <- as.Date("2010-01-01")
MIN_FALL <- 8  # cents per litre over four weeks
MIN_COUNTRIES <- 15
GAP_WEEKS <- 8
HORIZONS <- c(4, 5, 8)
DONORS <- c("AT", "BE", "CY", "DE", "EE", "ES", "FI", "FR", "GR", "HR", "IE", "LT",
            "LU", "LV", "MT", "NL", "PT", "SI", "SK")

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
facts <- "../revision/v3/facts"

#' The change of each country's net price since h weeks before, by fuel
changes <- function(weekly, h) {
  weekly |>
    inner_join(
      weekly |> mutate(week = .data$week + 7 * h) |> select(week, country, fuel, lag = net),
      by = c("week", "country", "fuel")
    ) |>
    mutate(horizon = h, change = 100 * (.data$net - .data$lag)) |>
    select(-net)
}

#' The donors' mean change and Italy's, by week and horizon
relative <- function(weekly, h) {
  x <- changes(weekly, h)
  bind_rows(
    x |>
      filter(.data$country %in% DONORS) |>
      group_by(week, fuel, horizon) |>
      summarise(countries = n(), change = mean(.data$change), .groups = "drop") |>
      filter(.data$countries >= MIN_COUNTRIES) |>
      mutate(series = "donors"),
    x |>
      filter(.data$country == "IT") |>
      select(week, fuel, horizon, change) |>
      mutate(series = "Italy")
  )
}

#' The Mondays since t0 whose donors' change over four weeks is a fall of
#' at least MIN_FALL, the first of each eight weeks
fall_mondays <- function(relative_changes, fuel, t0) {
  at_first <- relative_changes |>
    filter(.data$horizon == 4, .data$series == "donors", .data$fuel == .env$fuel,
           .data$week >= t0, !is.na(.data$change)) |>
    arrange(.data$week) |>
    select(week, change)
  keep <- rep(FALSE, nrow(at_first))
  last <- as.Date("1000-01-01")
  for (i in seq_len(nrow(at_first))) {
    if (at_first$week[i] >= last + 7 * GAP_WEEKS && at_first$change[i] <= -MIN_FALL) {
      keep[i] <- TRUE
      last <- at_first$week[i]
    }
  }
  at_first[keep, ] |> mutate(fuel = fuel, .before = 1)
}

#' One row per Monday and fuel: the changes at every horizon, and Italy's
#' difference to the donors
table_of <- function(relative_changes, mondays) {
  relative_changes |>
    inner_join(mondays[c("week", "fuel")], by = c("week", "fuel")) |>
    select(week, fuel, horizon, series, change) |>
    pivot_wider(names_from = c(series, horizon), values_from = change) |>
    arrange(fuel, week) |>
    mutate(under_cap = .data$week >= CAP, .before = 1) |>
    relocate(week, fuel, under_cap) |>
    mutate(diff_4 = .data$Italy_4 - .data$donors_4,
           diff_5 = .data$Italy_5 - .data$donors_5,
           diff_8 = .data$Italy_8 - .data$donors_8)
}

main <- function() {
  weekly <- read.csv(file.path(out_dir, "tables", "wob_weekly.csv"),
                     colClasses = c(date = "Date"), na.strings = c("", "NA")) |>
    filter(.data$date >= as.Date("2005-01-01")) |>
    select(week = date, country,
           petrol = price_wo_tax_euro95, diesel = price_wo_tax_diesel) |>
    pivot_longer(c(petrol, diesel), names_to = "fuel", values_to = "net") |>
    filter(!is.na(.data$net)) |>
    arrange(fuel, week)
  rel <- map_dfr(HORIZONS, ~ relative(weekly, .x))

  past_mondays <- map_dfr(c("petrol", "diesel"), ~ fall_mondays(rel, .x, FROM)) |>
    filter(.data$week < CAP)
  past <- table_of(rel, past_mondays)
  current <- table_of(rel, rel |> filter(.data$week >= CAP) |> distinct(week, fuel))

  write.csv(past, file.path(facts, "w2_crash_lag.csv"), row.names = FALSE)
  write.csv(current, file.path(facts, "w2_crash_lag_under_cap.csv"), row.names = FALSE)
  diffs <- paste0("diff_", HORIZONS)
  summary <- past |>
    group_by(fuel) |>
    summarise(episodes = n(),
              across(all_of(diffs), list(min = min, median = median, mean = mean, max = max),
                     .names = "{.col}_{.fn}"),
              across(all_of(diffs), ~ round(mean(.x > 0), 3), .names = "{.col}_share_above_zero"))
  write.csv(summary, file.path(facts, "w2_crash_lag_summary.csv"), row.names = FALSE)

  show <- function(x) print(as.data.frame(mutate(x, across(where(is.numeric), ~ round(.x, 1)))), row.names = FALSE)
  cat("== episodes before the cap: the donors' net price fell by at least", MIN_FALL,
      "c/l over four weeks (first Monday of each, since", FROM, ") ==\n")
  show(past)
  cat("\n== summary over the episodes ==\n")
  show(summary)
  cat("\n== every Monday since the cap ==\n")
  show(current)
}

if (sys.nframe() == 0L) main()
