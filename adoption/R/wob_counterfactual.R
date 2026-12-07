# Cross-country counterfactual for the Italian price cap: the estimates of
# the pre-specification memo D13 (revision/v3/memos/
# D13_counterfactual_prereg.md, with the implementation notes in
# revision/decision_log.md).
#
# Italy: the registry's daily series (output/tables/fuel_daily_prices.csv,
# series `all`, the four strata and the band variant), net of the excise
# in force each day (output/tables/excise_daily.csv). Donors: the Weekly
# Oil Bulletin (output/tables/wob_weekly.csv), net prices, one value per
# country and Monday. Dating: A1, a Bulletin value dated T is the average
# of Monday T-7 to Sunday T-1, matched with Italy's mean over the same
# days and placed on Thursday T-4; A2, it is the Monday price, matched
# with Italy's price of T and placed on T.
#
# Estimators: E1, difference-in-differences on the donors' mean; E2,
# synthetic difference-in-differences (R/wob_sdid.R). Two donor panels:
# the selected countries of D13 and all the other euro-area countries.
# A gap is the actual price minus the no-cap price, in cents per litre: a
# negative gap is a price below the no-cap path.
#
# Inputs (results folder): tables/fuel_daily_prices.csv,
#          tables/fuel_daily_band.csv, tables/excise_daily.csv,
#          tables/wob_weekly.csv
# Outputs (results folder): tables/cf_grid.csv    one row per cell, fuel
#                             and window: H1, H2, H3, the gaps on the
#                             reference days; the strata, the band variant
#                             and the W set follow the cells; the strata
#                             and the band variant are on both panels
#                           tables/cf_range.csv  the range of each panel
#                           tables/cf_weekly.csv weekly prices and gaps
#                           tables/cf_daily.csv  the daily path
#                           tables/cf_sdid_weights.csv
#                           tables/cf_sdid_sparsified.csv  a check on the solver
#                           tables/cf_strata_check.csv  strata, weighed
#                             by their share of the prices
#                           tables/cf_inference.csv  leave-one-out, placebo
#                             countries, placebo dates
#                           wob_counterfactual.txt the tables, printed
#
# Usage (cwd: adoption/):   Rscript R/wob_counterfactual.R
# FUEL_OUTPUT redirects the results folder.

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(purrr)
})
source("R/wob_sdid.R")

CAP <- as.Date("2026-09-28")
HEADLINE_END <- as.Date("2026-10-31")
LAST <- as.Date("2026-11-30")
VAT <- 1.22
FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")
FUELS <- unname(FUEL_LABEL)
# the four strata of D13, section 8
STRATA <- c("self_road", "self_motorway", "served_road", "served_motorway")
PRE_WEEKS <- c(P1 = 8, P2 = 11, P3 = 5)
# donor sets (D13, sections 3 and 12)
DONORS <- list(
  P = c("BE", "FI", "LT", "LU", "NL"),
  `P+IE` = c("BE", "FI", "IE", "LT", "LU", "NL"),
  W = c("BE", "CY", "FI", "GR", "LT", "LU", "NL", "SK"),
  ALL = c("AT", "BE", "CY", "DE", "EE", "ES", "FI", "FR", "GR", "HR", "IE", "LT",
          "LU", "LV", "MT", "NL", "PT", "SI", "SK")
)
# panel -> donor sets that form the grid on it
PANELS <- list(selected = c("P", "P+IE"), all = "ALL")
# the set of the leave-one-out and placebo computations on each panel
BASE_SET <- c(selected = "P", all = "ALL")
# headline window only: Ireland's levy rises on 1 November
HEADLINE_ONLY <- "P+IE"
REFERENCE_DAYS <- list(headline = as.Date(c("2026-10-01", "2026-10-11", "2026-10-21")),
                       extended = as.Date(c("2026-11-01", "2026-11-11", "2026-11-21")))
PLACEBO_DATES <- seq(as.Date("2026-03-02"), as.Date("2026-07-27"), by = 7)

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")

`%||%` <- function(x, y) if (is.null(x)) y else x

# ---------------------------------------------------------------- #
# Data
# ---------------------------------------------------------------- #

#' Daily series of Italy for one series, net of the excise in force
#' @param series `all`, `band` (the band variant of `all`) or a stratum
#' @param excise the daily excise calendar (date, fuel, excise)
#' @return a tibble: date, fuel (petrol, diesel), n, gross, net
read_italy <- function(series, excise) {
  file <- if (series == "band") "fuel_daily_band.csv" else "fuel_daily_prices.csv"
  wanted <- if (series == "band") "all" else series
  read.csv(file.path(tables, file), colClasses = c(date = "Date")) |>
    filter(.data$series == .env$wanted) |>
    mutate(fuel = unname(FUEL_LABEL[.data$fuel])) |>
    left_join(excise, by = c("date", "fuel")) |>
    mutate(net = .data$mean_gross / VAT - .data$excise) |>
    select(date, fuel, n, gross = mean_gross, net)
}

#' The Monday of the week a day belongs to
monday_of <- function(d) d - (as.POSIXlt(d)$wday + 6) %% 7

#' Italy's observation that matches each Bulletin date
#' @param italy daily series of `read_italy()`
#' @param dating A1 (mean of Monday T-7 to Sunday T-1) or A2 (Monday price)
#' @return a tibble: week (the Bulletin date), fuel, net
italy_weekly <- function(italy, dating) {
  if (dating == "A2") {
    return(italy |>
      filter(as.POSIXlt(date)$wday == 1) |>
      mutate(week = date) |>
      select(week, fuel, net))
  }
  italy |>
    mutate(week = monday_of(date) + 7) |>
    group_by(week, fuel) |>
    summarise(net = if (n() == 7) mean(net) else NA_real_, .groups = "drop")
}

#' Net prices of the donors, long
read_donors <- function() {
  read.csv(file.path(tables, "wob_weekly.csv"), colClasses = c(date = "Date")) |>
    filter(date >= as.Date("2025-11-01")) |>
    select(week = date, country, petrol = price_wo_tax_euro95, diesel = price_wo_tax_diesel) |>
    pivot_longer(c(petrol, diesel), names_to = "fuel", values_to = "net")
}

# ---------------------------------------------------------------- #
# Weeks
# ---------------------------------------------------------------- #

#' The Bulletin dates of a treated period
#' @param mondays the Bulletin dates
#' @param dating A1 or A2
#' @param n_pre number of pre weeks
#' @param treated the day the treatment starts (the cap date, or a placebo
#'   date)
#' @param n_post number of post weeks (default: every week whose anchor day
#'   falls in the window that ends on `window_end`)
cell_weeks <- function(mondays, dating, n_pre, treated = CAP, n_post = NULL, window_end = NULL) {
  last_pre <- if (dating == "A1") treated else treated - 7
  pre <- mondays[mondays <= last_pre] |> tail(n_pre)
  first_post <- if (dating == "A1") treated + 7 else treated
  after <- mondays[mondays >= first_post]
  post <- if (!is.null(n_post)) {
    head(after, n_post)
  } else {
    after[after <= window_end + (if (dating == "A1") 4 else 0)]
  }
  list(pre = pre, post = post)
}

# ---------------------------------------------------------------- #
# Estimators on a panel of weekly net prices
# ---------------------------------------------------------------- #

#' Matrix of the donors' net prices: one row per donor, one column per
#' week; stops when a value is missing or duplicated
donor_matrix <- function(donors, countries, fuel, weeks) {
  cells <- expand.grid(country = countries, week = weeks, stringsAsFactors = FALSE)
  values <- donors |>
    filter(.data$fuel == .env$fuel, .data$country %in% countries, .data$week %in% weeks) |>
    select(country, week, net)
  joined <- left_join(cells, values, by = c("country", "week"))
  if (nrow(joined) != nrow(cells) || anyNA(joined$net)) {
    stop("donor prices missing or duplicated for ", fuel, call. = FALSE)
  }
  matrix(joined$net, nrow = length(countries), dimnames = list(countries, NULL))
}

#' Difference-in-differences on the donors' mean
#' @param y1 the treated unit's net prices (pre weeks, then post weeks)
#' @param y0 donors' net prices, one row per donor
#' @param n_pre number of pre weeks
#' @return a list: `gap0` (mean gap over the pre weeks), `donor_level`
#'   (the comparison path, week by week), `net_gap` (the gap net of
#'   `gap0`), `pre_rmse` (root mean square of the pre-period gap around
#'   its mean), `weights` (NULL), `estimate` (NA)
did_fit <- function(y1, y0, n_pre) {
  donor_level <- colMeans(y0)
  g <- y1 - donor_level
  gap0 <- mean(g[seq_len(n_pre)])
  list(
    gap0 = gap0, donor_level = donor_level, net_gap = g - gap0,
    pre_rmse = sqrt(mean((g[seq_len(n_pre)] - gap0)^2)), weights = NULL, estimate = NA_real_
  )
}

#' Synthetic difference-in-differences (R/wob_sdid.R)
#' @param y1,y0,n_pre as in `did_fit()`
#' @param sparsify the package's sparsification round (a check only)
#' @return as `did_fit()`, with `weights` (a tibble) and `estimate` (the
#'   estimator's own statistic: the mean effect over the post weeks, in
#'   euro per litre)
sdid_fit <- function(y1, y0, n_pre, sparsify = FALSE) {
  fit <- sdid_estimate(rbind(y0, italy = y1), N0 = nrow(y0), T0 = n_pre, sparsify = sparsify)
  gap0 <- sum(fit$lambda * fit$effect[seq_len(n_pre)])
  weights <- bind_rows(
    tibble(type = "omega", name = rownames(y0), index = NA_integer_, weight = fit$omega),
    tibble(type = "lambda", name = NA_character_, index = seq_along(fit$lambda),
           weight = fit$lambda)
  )
  list(
    gap0 = gap0, donor_level = y1 - fit$effect, net_gap = fit$effect - gap0,
    pre_rmse = sqrt(mean((fit$effect[seq_len(n_pre)] - gap0)^2)), weights = weights,
    estimate = fit$estimate
  )
}

#' Fit the estimator of a cell on a panel of weekly net prices
fit_cell <- function(estimator, y1, y0, n_pre, sparsify = FALSE) {
  switch(estimator, E1 = did_fit(y1, y0, n_pre), E2 = sdid_fit(y1, y0, n_pre, sparsify))
}

# ---------------------------------------------------------------- #
# One cell
# ---------------------------------------------------------------- #

#' Estimate one cell of the grid for one fuel and one window
#' @param cfg a one-row tibble: panel, estimator, pre, dating, donors
#' @param window `headline` or `extended`
#' @param italy_daily daily series of Italy (`read_italy()`)
#' @param italy_wk Italy's weekly observations (`italy_weekly()`)
#' @param excise_fuel the daily excise of the fuel, a named numeric vector
#' @param series the Italian series estimated: `all`, `band` or a stratum
#' @param sparsify the package's sparsification round (a check only)
#' @return a list: `stats`, `weekly`, `daily`, `weights`
estimate_cell <- function(cfg, fuel, window, italy_daily, italy_wk, donors, excise_fuel,
                          mondays, series = "all", sparsify = FALSE) {
  window_end <- if (window == "headline") HEADLINE_END else LAST
  weeks <- cell_weeks(mondays, cfg$dating, PRE_WEEKS[[cfg$pre]], window_end = window_end)
  all_weeks <- sort(c(weeks$pre, weeks$post))
  italy_daily <- italy_daily[italy_daily$fuel == fuel, ]
  italy_net <- italy_wk |> filter(.data$fuel == .env$fuel, .data$week %in% all_weeks) |>
    pull(net)
  stopifnot(length(italy_net) == length(all_weeks), !anyNA(italy_net))
  y0 <- donor_matrix(donors, DONORS[[cfg$donors]], fuel, all_weeks)
  fit <- fit_cell(cfg$estimator, italy_net, y0, length(weeks$pre), sparsify)

  # from weeks to days: anchors, linear interpolation, constant outside
  anchors <- if (cfg$dating == "A1") all_weeks - 4 else all_weeks
  # the path of a window stops where the window does: after its last
  # anchor it would only repeat a week
  days <- seq(CAP, window_end, by = "day")
  nocap_net <- approx(anchors, fit$donor_level, xout = days, rule = 2)$y + fit$gap0
  excise_day <- excise_fuel[match(days, as.Date(names(excise_fuel)))]
  nocap_gross <- (nocap_net + excise_day) * VAT
  actual <- italy_daily$gross[match(days, italy_daily$date)]
  gap <- (actual - nocap_gross) * 100
  weekly_gap <- fit$net_gap * VAT * 100
  # the post weeks of the headline window and the four weeks of H2
  headline_post <- cell_weeks(mondays, cfg$dating, 1, window_end = HEADLINE_END)$post
  four_weeks <- cell_weeks(mondays, cfg$dating, 1, n_post = 4)$post
  # the gap of a reference day; NA when the day lies outside the window
  on_day <- function(day) if (day %in% days) gap[days == day] else NA_real_
  keys <- cfg |>
    mutate(fuel = .env$fuel, window = .env$window, series = .env$series,
           sparsified = .env$sparsify)
  stats <- keys |>
    mutate(
      n_pre = length(weeks$pre), n_post = length(weeks$post),
      gap0 = fit$gap0 * 100, pre_rmse = fit$pre_rmse * VAT * 100,
      H1 = mean(gap[days <= HEADLINE_END]),
      H1_weekly = mean(weekly_gap[all_weeks %in% headline_post]),
      H2 = mean(weekly_gap[all_weeks %in% four_weeks]),
      H3 = if (window == "extended") mean(gap) else NA_real_,
      gap_oct01 = on_day(REFERENCE_DAYS$headline[1]),
      gap_oct11 = on_day(REFERENCE_DAYS$headline[2]),
      gap_oct21 = on_day(REFERENCE_DAYS$headline[3]),
      gap_nov01 = on_day(REFERENCE_DAYS$extended[1]),
      gap_nov11 = on_day(REFERENCE_DAYS$extended[2]),
      gap_nov21 = on_day(REFERENCE_DAYS$extended[3]),
      # the estimator's own statistic when it has one (E2): the mean weekly
      # gross gap over the post weeks of the window it was fitted on
      effect_weekly_fit = if (is.na(fit$estimate)) NA_real_ else fit$estimate * VAT * 100
    )
  weekly <- bind_cols(
    keys[rep(1L, length(all_weeks)), ],
    tibble(
      week = all_weeks, anchor = anchors, italy_net = italy_net,
      donor_net = as.numeric(fit$donor_level), gap_net = italy_net - fit$donor_level,
      net_gap = fit$net_gap, gross_gap = weekly_gap, post = all_weeks %in% weeks$post
    )
  )
  daily <- bind_cols(
    keys[rep(1L, length(days)), ],
    tibble(date = days, actual_gross = actual, nocap_gross = nocap_gross, gap = gap)
  )
  weights <- if (is.null(fit$weights)) {
    NULL
  } else {
    bind_cols(fit$weights, keys[rep(1L, nrow(fit$weights)), ]) |>
      mutate(week = all_weeks[.data$index]) |>
      select(-index)
  }
  list(stats = stats, weekly = weekly, daily = daily, weights = weights)
}

#' The primary cell of a panel: DiD, 8 pre weeks, dating A1, the panel's
#' base set (the cell the strata, the band variant and the ranks refer to)
primary_cell <- function(panel) {
  tibble(panel = panel, estimator = "E1", pre = "P1", dating = "A1",
         donors = BASE_SET[[panel]])
}

#' The cells of the grid of D13 on both panels
grid_cells <- function() {
  tidyr::expand_grid(panel = names(PANELS), estimator = c("E1", "E2"), pre = names(PRE_WEEKS),
                     dating = c("A1", "A2")) |>
    rowwise() |>
    mutate(donors = list(PANELS[[.data$panel]])) |>
    unnest(donors) |>
    ungroup()
}

#' Estimate one cell for both fuels
run_cell <- function(cfg, window, italy, italy_wk, excise_fuel, donor_prices, mondays,
                     series = "all", sparsify = FALSE) {
  fit_fuel <- function(fuel) {
    estimate_cell(cfg, fuel, window, italy, italy_wk, donor_prices, excise_fuel[[fuel]],
                  mondays, series, sparsify)
  }
  lapply(FUELS, fit_fuel)
}

# ---------------------------------------------------------------- #
# Inference on weekly prices
# ---------------------------------------------------------------- #

#' Weekly statistics of a cell: the mean weekly gross gap over the post
#' weeks of a window, and H2
#' @param countries the donors (default: those of the cell's set)
#' @param treated_unit a donor, for a placebo: it takes Italy's place and
#'   leaves the donors
weekly_effect <- function(cfg, fuel, window_end, italy_wk, donor_prices, mondays, treated = CAP,
                          n_post = NULL, countries = NULL, placebo = NULL) {
  weeks <- cell_weeks(mondays, cfg$dating, PRE_WEEKS[[cfg$pre]], treated = treated,
                      n_post = n_post, window_end = window_end)
  all_weeks <- sort(c(weeks$pre, weeks$post))
  countries <- countries %||% DONORS[[cfg$donors]]
  y0 <- donor_matrix(donor_prices, countries, fuel, all_weeks)
  if (is.null(placebo)) {
    y1 <- italy_wk |> filter(.data$fuel == .env$fuel, .data$week %in% all_weeks) |> pull(net)
  } else {
    y1 <- y0[placebo, ]
    y0 <- y0[setdiff(rownames(y0), placebo), , drop = FALSE]
  }
  stopifnot(length(y1) == length(all_weeks), !anyNA(y1))
  gap <- fit_cell(cfg$estimator, y1, y0, length(weeks$pre))$net_gap * VAT * 100
  list(
    effect_window = mean(gap[all_weeks %in% weeks$post]),
    effect_four_weeks = mean(gap[all_weeks %in% head(weeks$post, 4)])
  )
}

#' Leave-one-out: the primary specification without each donor in turn
leave_one_out <- function(estimator, italy_wk, donor_prices, mondays) {
  map_dfr(names(BASE_SET), function(panel) {
    map_dfr(DONORS[[BASE_SET[[panel]]]], function(left_out) {
      cfg <- tibble(panel = panel, estimator = estimator, pre = "P1", dating = "A1",
                    donors = BASE_SET[[panel]])
      map_dfr(FUELS, function(fuel) {
        effect <- weekly_effect(cfg, fuel, HEADLINE_END, italy_wk, donor_prices, mondays,
                                countries = setdiff(DONORS[[BASE_SET[[panel]]]], left_out))
        tibble(panel = panel, estimator = estimator, fuel = fuel, left_out = left_out,
               H1_weekly = effect$effect_window, H2 = effect$effect_four_weeks)
      })
    })
  })
}

#' Placebo countries: each donor treated in turn on 28 September against
#' the others
placebo_countries <- function(estimator, italy_wk, donor_prices, mondays) {
  map_dfr(names(BASE_SET), function(panel) {
    map_dfr(FUELS, function(fuel) {
      map_dfr(DONORS[[BASE_SET[[panel]]]], function(placebo) {
        cfg <- tibble(panel = panel, estimator = estimator, pre = "P1", dating = "A1",
                      donors = BASE_SET[[panel]])
        effect <- weekly_effect(cfg, fuel, HEADLINE_END, italy_wk, donor_prices, mondays,
                                placebo = placebo)
        tibble(panel = panel, estimator = estimator, fuel = fuel, placebo = placebo,
               H1_weekly = effect$effect_window, H2 = effect$effect_four_weeks)
      })
    })
  })
}

#' Placebo dates: a placebo cap on every Monday from 2 March to 27 July,
#' Italy against the donors; the statistic is the mean of the four weekly
#' gaps after the placebo date
placebo_dates <- function(estimator, italy_wk, donor_prices, mondays) {
  map_dfr(names(BASE_SET), function(panel) {
    map_dfr(FUELS, function(fuel) {
      map_dfr(PLACEBO_DATES, function(placebo_date) {
        cfg <- tibble(panel = panel, estimator = estimator, pre = "P1", dating = "A1",
                      donors = BASE_SET[[panel]])
        effect <- weekly_effect(cfg, fuel, NULL, italy_wk, donor_prices, mondays,
                                treated = placebo_date, n_post = 4)
        tibble(panel = panel, estimator = estimator, fuel = fuel,
               placebo_date = placebo_date, effect = effect$effect_four_weeks)
      })
    })
  })
}

# ---------------------------------------------------------------- #
# Main
# ---------------------------------------------------------------- #

main <- function() {
  excise <- read.csv(file.path(tables, "excise_daily.csv"), colClasses = c(date = "Date")) |>
    mutate(fuel = unname(FUEL_LABEL[.data$fuel]))
  excise_fuel <- excise |>
    group_by(fuel) |>
    group_map(~ setNames(.x$excise, .x$date)) |>
    setNames(sort(unique(excise$fuel)))
  donor_prices <- read_donors()
  mondays <- sort(unique(donor_prices$week))
  stopifnot(all(diff(mondays) == 7), max(mondays) == LAST)
  italy <- read_italy("all", excise)
  italy_wk <- list(A1 = italy_weekly(italy, "A1"), A2 = italy_weekly(italy, "A2"))

  # ---- the grid: every cell on the headline window, and on the extended
  # window every cell but P+IE
  cells <- grid_cells()
  jobs <- bind_rows(
    cells |> mutate(window = "headline"),
    cells |> filter(donors != HEADLINE_ONLY) |> mutate(window = "extended"),
    # the W set, a sensitivity outside the range
    tidyr::expand_grid(estimator = c("E1", "E2")) |>
      mutate(panel = "selected", pre = "P1", dating = "A1", donors = "W", window = "headline")
  )
  fits <- map(seq_len(nrow(jobs)), function(i) {
    job <- jobs[i, ]
    run_cell(job, job$window, italy, italy_wk[[job$dating]], excise_fuel, donor_prices, mondays)
  }) |> list_flatten()
  grid <- fits |> map("stats") |> list_rbind()
  weekly <- fits |> map("weekly") |> list_rbind()
  daily <- fits |> map("daily") |> list_rbind()
  weights <- fits |> map("weights") |> compact() |> list_rbind()

  # ---- strata and the band variant, on both panels (note 5 of the
  # implementation notes): the primary cell with Italy's series replaced
  run_variant <- function(panel, series) {
    italy_x <- read_italy(series, excise)
    map(c("headline", "extended"), function(w) {
      run_cell(primary_cell(panel), w, italy_x, italy_weekly(italy_x, "A1"),
               excise_fuel, donor_prices, mondays, series = series)
    })
  }
  variants <- map(names(BASE_SET), function(panel) {
    map(c(STRATA, "band"), function(series) run_variant(panel, series))
  }) |>
    list_flatten() |>  # panels
    list_flatten() |>  # series
    list_flatten()     # windows: one element per fuel fit
  stopifnot(all(map_lgl(variants, ~ all(c("stats", "daily") %in% names(.x)))))
  variant_daily <- variants |> map("daily") |> list_rbind()
  variant_stats <- variants |> map("stats") |> list_rbind()
  grid <- bind_rows(grid, variant_stats)
  daily <- bind_rows(daily, variant_daily)

  # each stratum's share of the prices, day by day, and the sum of the
  # stratum gaps weighed by it next to the pooled gap
  counts <- read.csv(file.path(tables, "fuel_daily_prices.csv"), colClasses = c(date = "Date")) |>
    filter(.data$series %in% STRATA) |>
    mutate(fuel = unname(FUEL_LABEL[.data$fuel])) |>
    select(date, fuel, stratum = series, n) |>
    group_by(date, fuel) |>
    mutate(share = n / sum(n)) |>
    ungroup()
  pooled <- daily |> filter(series == "all", estimator == "E1", pre == "P1", dating == "A1",
                            donors == BASE_SET[panel], !sparsified)
  strata_check <- variant_daily |>
    filter(series %in% STRATA) |>
    inner_join(counts, by = c("date", "fuel", "series" = "stratum")) |>
    group_by(panel, window, fuel, date) |>
    summarise(gap_weighed = sum(gap * share), .groups = "drop") |>
    inner_join(pooled |> select(panel, window, fuel, date, gap_pooled = gap),
               by = c("panel", "window", "fuel", "date"))

  # ---- the range of each panel: the smallest and the largest headline
  # estimate over the cells that form the grid on it
  in_range <- bind_rows(map(names(PANELS), function(panel) {
    tibble(panel = panel, donors = PANELS[[panel]])
  }))
  range_ <- grid |>
    filter(series == "all", window == "headline", !sparsified) |>
    inner_join(in_range, by = c("panel", "donors")) |>
    group_by(panel, fuel) |>
    summarise(range_min = min(H1), range_max = max(H1), n_cells = n(), .groups = "drop")

  # ---- a check on the solver: the package's sparsification round on the
  # primary cell of E2 of each panel
  sparsified <- map_dfr(names(BASE_SET), function(panel) {
    cfg_e2 <- primary_cell(panel) |> mutate(estimator = "E2")
    bind_rows(
      map_dfr(FUELS, function(fuel) {
        estimate_cell(cfg_e2, fuel, "headline", italy, italy_wk$A1, donor_prices,
                      excise_fuel[[fuel]], mondays)$stats
      }) |> mutate(solver = "Algorithm 1"),
      map_dfr(FUELS, function(fuel) {
        estimate_cell(cfg_e2, fuel, "headline", italy, italy_wk$A1, donor_prices,
                      excise_fuel[[fuel]], mondays, sparsify = TRUE)$stats
      }) |> mutate(solver = "package default (sparsified)")
    )
  }) |>
    select(solver, panel, fuel, effect_weekly_fit, H1, H1_weekly, H2, gap_oct01, gap_oct11, gap_oct21)

  # ---- inference
  inference <- map_dfr(c("E1", "E2"), function(estimator) {
    bind_rows(
      leave_one_out(estimator, italy_wk$A1, donor_prices, mondays) |>
        mutate(method = "leave-one-out"),
      placebo_countries(estimator, italy_wk$A1, donor_prices, mondays) |>
        mutate(method = "placebo countries"),
      placebo_dates(estimator, italy_wk$A1, donor_prices, mondays) |>
        mutate(method = "placebo dates")
    )
  })

  # Italy's rank among the placebos (1 is the largest absolute value); the
  # comparison is with the statistic of the same panel, estimator and set
  primary <- grid |>
    filter(series == "all", window == "headline", pre == "P1", dating == "A1",
           donors == BASE_SET[panel], !sparsified)
  ranks <- bind_rows(
    inference |>
      filter(method == "placebo countries") |>
      inner_join(primary |> select(panel, estimator, fuel, italy_H1_weekly = H1_weekly,
                                   italy_H2 = H2), by = c("panel", "estimator", "fuel")) |>
      group_by(panel, estimator, fuel) |>
      summarise(
        method = "placebo countries", n_placebos = n(),
        share_H1_weekly = mean(abs(H1_weekly) >= abs(first(italy_H1_weekly)) - 1e-12),
        rank_H1_weekly = 1 + sum(abs(H1_weekly) > abs(first(italy_H1_weekly))),
        share_H2 = mean(abs(H2) >= abs(first(italy_H2)) - 1e-12),
        rank_H2 = 1 + sum(abs(H2) > abs(first(italy_H2))),
        .groups = "drop"
      ),
    inference |>
      filter(method == "placebo dates") |>
      inner_join(primary |> select(panel, estimator, fuel, italy_H2 = H2),
                 by = c("panel", "estimator", "fuel")) |>
      group_by(panel, estimator, fuel) |>
      summarise(
        method = "placebo dates", n_placebos = n(),
        share_H2 = mean(abs(effect) >= abs(first(italy_H2)) - 1e-12),
        rank_H2 = 1 + sum(abs(effect) > abs(first(italy_H2))),
        .groups = "drop"
      )
  )

  # ---- outputs
  dir.create(tables, showWarnings = FALSE, recursive = TRUE)
  write_table <- function(x, name) write.csv(x, file.path(tables, name), row.names = FALSE)
  write_table(grid, "cf_grid.csv")
  write_table(range_, "cf_range.csv")
  write_table(weekly, "cf_weekly.csv")
  write_table(daily, "cf_daily.csv")
  write_table(weights, "cf_sdid_weights.csv")
  write_table(sparsified, "cf_sdid_sparsified.csv")
  write_table(strata_check, "cf_strata_check.csv")
  write_table(inference, "cf_inference.csv")
  write_table(ranks, "cf_ranks.csv")
  report(grid, range_, sparsified, inference, ranks)
}

#' Print the tables of the run to wob_counterfactual.txt
report <- function(grid, range_, sparsified, inference, ranks) {
  sink(file.path(out_dir, "wob_counterfactual.txt"))
  on.exit(sink())
  show <- function(x, digits = 2) print(x, digits = digits, width = 220, row.names = FALSE)
  cat("Counterfactual of the cap (D13). Gaps in cents per litre, actual minus no-cap price.\n")
  cat("\n== range over the cells of each panel, headline window ==\n")
  show(range_)
  cat("\n== every cell ==\n")
  show(grid |> select(-dplyr::any_of(c("gap0"))))
  cat("\n== solver check: the package's sparsification round on the primary cell of E2 ==\n")
  show(sparsified)
  cat("\n== ranks of Italy among the placebos ==\n")
  show(ranks)
  cat("\n== leave-one-out ==\n")
  show(inference |> filter(method == "leave-one-out"))
  cat("\n== placebo countries ==\n")
  show(inference |> filter(method == "placebo countries"))
  cat("\n== placebo dates ==\n")
  show(inference |> filter(method == "placebo dates"))
}

if (sys.nframe() == 0L) main()
