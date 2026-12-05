# Inflation contribution of the cap: October 2026 month on month with the
# price-updated weights, the annual rate, the band variant, and the range
# over the cells of D13. The official monthly rates are the validation.
#
# Reference days are the 1st, the 11th and the 21st of a month; a month's
# price is the mean of its three reference-day prices (every price,
# weighed by the number of prices; `fuel_daily_prices.csv`, series `all`).
# The no-cap price of a day is the actual price minus the gap of a cell
# of R/wob_counterfactual.R (`cf_daily.csv`, `cf_grid.csv`); a negative
# gap is a price below the no-cap path.
#
# Weights: the 2026 HICP weights of the items petrol (CP07222) and diesel
# (CP07221), moved from December 2025 to the month before October with the
# official indices, w = w2026 x (I_Sep / I_Dec) / (T_Sep / T_Dec), where I
# is the item's index and T the all-items index (Eurostat `prc_hicp_mir`,
# index 2025 = 100, and `prc_hicp_iw`; data/external/eurostat_hicp_*.csv).
# A contribution is a weight times a rate, in points of the all-items
# rate. `effect` is the actual contribution minus the no-cap one: it is
# negative when the cap lowered the rate.
#
# Inputs (results folder): tables/fuel_daily_prices.csv,
#          tables/fuel_daily_band.csv, tables/cf_daily.csv, tables/cf_grid.csv
#          ../data/external/eurostat_hicp_monthly.csv, eurostat_hicp_weights_2026.csv
# Outputs (results folder): tables/inflation_days.csv       the reference days
#                           tables/inflation_summary.csv   the variants
#                           tables/inflation_range.csv     every cell of the grid
#                           tables/inflation_validation.csv registry and official
#                           inflation_tables.txt
#
# Usage (cwd: adoption/):   Rscript R/inflation_tables.R
# FUEL_OUTPUT redirects the results folder.

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(purrr)
})

FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")
FUELS <- unname(FUEL_LABEL)
CODE <- c(petrol = "CP07222", diesel = "CP07221")  # Eurostat item codes
REFERENCE <- c(1, 11, 21)
DEC <- as.Date("2025-12-01")
SEP <- as.Date("2026-09-01")
OCT <- as.Date("2026-10-01")
# the cells shown as variants (P1, headline window) and the band variant
VARIANTS <- list(
  list(label = "DiD, selected countries", panel = "selected", estimator = "E1", dating = "A1",
       donors = "P", series = "all"),
  list(label = "Synthetic DiD, selected countries", panel = "selected", estimator = "E2",
       dating = "A1", donors = "P", series = "all"),
  list(label = "DiD, all countries", panel = "all", estimator = "E1", dating = "A1",
       donors = "ALL", series = "all")
)
BAND <- list(label = "DiD, selected countries, band variant", panel = "selected",
             estimator = "E1", dating = "A1", donors = "P", series = "band")

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
external <- file.path("..", "data", "external")

# ---------------------------------------------------------------- #
# Data
# ---------------------------------------------------------------- #

#' The pooled daily price of a series file
#' @param band read the band variant
#' @return a tibble: date, fuel, gross, n
read_prices <- function(band = FALSE) {
  file <- if (band) "fuel_daily_band.csv" else "fuel_daily_prices.csv"
  read.csv(file.path(tables, file), colClasses = c(date = "Date")) |>
    filter(.data$series == "all") |>
    transmute(date, fuel = unname(FUEL_LABEL[fuel]), gross = mean_gross, n)
}

#' True on the reference days of a month
on_reference_day <- function(dates) as.integer(format(dates, "%d")) %in% REFERENCE

#' A month's price: the mean of the prices of its reference days
#' @return a tibble: month (its first day), fuel, price, days (reference
#'   days found), prices (sum of the prices in force)
reference_prices <- function(prices) {
  prices |>
    filter(on_reference_day(date)) |>
    mutate(month = as.Date(format(date, "%Y-%m-01"))) |>
    group_by(month, fuel) |>
    summarise(price = mean(gross), days = n(), prices = sum(n), .groups = "drop")
}

#' The official monthly indices and rates of the two fuels, the class and
#' all items
read_hicp <- function() {
  read.csv(file.path(external, "eurostat_hicp_monthly.csv")) |>
    filter(code %in% c(CODE, CP0722 = "CP0722", TOTAL = "TOTAL")) |>
    mutate(month = as.Date(paste0(month, "-01"))) |>
    select(month, code, unit, value)
}

#' The official value of a code, a unit and a month; stops when it is
#' missing
official <- function(hicp, code, unit, month) {
  value <- hicp$value[hicp$code == code & hicp$unit == unit & hicp$month == month]
  if (length(value) != 1 || is.na(value)) stop("no official value for ", code, " ", unit, " ",
                                              as.character(month), call. = FALSE)
  value
}

#' The official value when it is published, NA otherwise
official_or_na <- function(hicp, code, unit, month) {
  value <- hicp$value[hicp$code == code & hicp$unit == unit & hicp$month == month]
  if (length(value) == 1) value else NA_real_
}

#' The 2026 weights of the two fuels (share of the basket), in December
#' and moved to October with the official indices
#' @return a tibble: fuel, weight_dec, weight_oct
read_weights <- function(hicp) {
  read.csv(file.path(external, "eurostat_hicp_weights_2026.csv")) |>
    filter(code %in% CODE) |>
    mutate(fuel = unname(names(CODE)[match(code, CODE)]), weight_dec = weight_permille / 1000) |>
    rowwise() |>
    mutate(weight_oct = weight_dec * (official(hicp, code, "I25", SEP) / official(hicp, code, "I25", DEC)) /
             (official(hicp, "TOTAL", "I25", SEP) / official(hicp, "TOTAL", "I25", DEC))) |>
    ungroup() |>
    select(fuel, weight_dec, weight_oct)
}

#' The gaps of a cell on every day of the headline window
#' @param cell a list: panel, estimator, dating, donors, series (P1 and
#'   the headline window are implied)
cell_gaps <- function(cell, cf_daily) {
  cf_daily |>
    filter(panel == cell$panel, estimator == cell$estimator, pre == "P1", dating == cell$dating,
           donors == cell$donors, series == cell$series, window == "headline", !sparsified) |>
    select(date, fuel, gap)
}

# ---------------------------------------------------------------- #
# The contribution
# ---------------------------------------------------------------- #

#' One variant: the change of September to October with and without the
#' cap and its contribution to the all-items rates
#' @param gaps gaps of a cell on the reference days (cents per litre)
#' @param ref reference-day prices of the series the gaps belong to
#' @param weights output of `read_weights()`
#' @return a tibble: one row per fuel and the row of the two together
inflation_variant <- function(label, gaps, ref, weights, hicp) {
  price_of <- function(fuel, month) ref$price[ref$fuel == fuel & ref$month == month]
  rows <- map_dfr(FUELS, function(fuel) {
    sep <- price_of(fuel, SEP)
    oct <- price_of(fuel, OCT)
    in_october <- format(gaps$date, "%Y-%m") == format(OCT, "%Y-%m")
    gap <- mean(gaps$gap[gaps$fuel == fuel & on_reference_day(gaps$date) & in_october]) / 100
    w <- weights$weight_oct[weights$fuel == fuel]
    mom_a <- oct / sep - 1
    mom_c <- (oct - gap) / sep - 1
    yoy_a <- official(hicp, CODE[[fuel]], "RCH_A", OCT) / 100
    yoy_c <- (1 + yoy_a) * (oct - gap) / oct - 1
    tibble(
      variant = label, fuel = fuel, sep_price = sep, oct_price = oct, gap_cpl = gap * 100,
      weight_oct = w, weight_dec = weights$weight_dec[weights$fuel == fuel],
      mom_actual = mom_a * 100, mom_nocap = mom_c * 100,
      official_mom = official(hicp, CODE[[fuel]], "RCH_M", OCT),
      contribution_actual = w * mom_a * 100, contribution_nocap = w * mom_c * 100,
      effect = w * (mom_a - mom_c) * 100,
      yoy_actual = yoy_a * 100, yoy_nocap = yoy_c * 100,
      official_yoy = yoy_a * 100, effect_yoy = w * (yoy_a - yoy_c) * 100
    )
  })
  bind_rows(
    rows,
    rows |>
      summarise(
        variant = label, fuel = "petrol and diesel",
        sep_price = NA_real_, oct_price = NA_real_, gap_cpl = NA_real_,
        weight_oct = sum(weight_oct), weight_dec = sum(weight_dec),
        mom_actual = NA_real_, mom_nocap = NA_real_,
        official_mom = official(hicp, "CP0722", "RCH_M", OCT),
        contribution_actual = sum(contribution_actual),
        contribution_nocap = sum(contribution_nocap), effect = sum(effect),
        yoy_actual = NA_real_, yoy_nocap = NA_real_,
        official_yoy = official(hicp, "CP0722", "RCH_A", OCT), effect_yoy = sum(effect_yoy)
      )
  )
}

#' The reference days of September and October: price in force, number of
#' prices, no-cap price and gap, for a variant
inflation_days <- function(label, prices, gaps) {
  prices |>
    filter(on_reference_day(date), date >= SEP, date <= as.Date("2026-10-31")) |>
    inner_join(gaps, by = c("date", "fuel")) |>
    mutate(variant = label, nocap_gross = gross - gap / 100) |>
    select(variant, date, fuel, n, gross, nocap_gross, gap) |>
    arrange(variant, date, fuel)
}

# ---------------------------------------------------------------- #
# Validation and range
# ---------------------------------------------------------------- #

#' The month-on-month rate implied by the registry's reference-day prices
#' next to the official rate, for every month with both
inflation_validation <- function(ref, hicp) {
  ref |>
    group_by(fuel) |>
    mutate(mom_registry = (price / lag(price) - 1) * 100) |>
    ungroup() |>
    rowwise() |>
    mutate(official_mom = official_or_na(hicp, CODE[[fuel]], "RCH_M", month)) |>
    ungroup() |>
    filter(!is.na(mom_registry), !is.na(official_mom)) |>
    mutate(difference = mom_registry - official_mom) |>
    select(month, fuel, days, price, mom_registry, official_mom, difference)
}

#' The October effect of every cell of the grid on the month-on-month
#' contribution, from the gaps of the three October reference days
inflation_range <- function(cf_grid, ref, weights) {
  cf_grid |>
    filter(window == "headline", series == "all", !sparsified) |>
    mutate(gap_ref = (gap_oct01 + gap_oct11 + gap_oct21) / 3 / 100) |>
    inner_join(ref |> filter(month == OCT) |> select(fuel, price), by = "fuel") |>
    inner_join(weights, by = "fuel") |>
    mutate(effect = weight_oct * gap_ref / price * 100) |>
    select(panel, estimator, pre, dating, donors, fuel, gap_ref, effect) |>
    arrange(fuel, panel, effect)
}

#' The all-items rates with and without the cap
all_items <- function(summary_, hicp) {
  effect <- summary_$effect[summary_$fuel == "petrol and diesel"]
  effect_yoy <- summary_$effect_yoy[summary_$fuel == "petrol and diesel"]
  mom_a <- official(hicp, "TOTAL", "RCH_M", OCT)
  yoy_a <- official(hicp, "TOTAL", "RCH_A", OCT)
  tibble(
    variant = unique(summary_$variant), rate = c("month on month", "year on year"),
    official = c(mom_a, yoy_a), nocap = c(mom_a - effect, yoy_a - effect_yoy),
    effect = c(effect, effect_yoy)
  )
}

# ---------------------------------------------------------------- #
# Main
# ---------------------------------------------------------------- #

main <- function() {
  prices <- read_prices()
  ref <- reference_prices(prices)
  cf_daily <- read.csv(file.path(tables, "cf_daily.csv"), colClasses = c(date = "Date"))
  cf_grid <- read.csv(file.path(tables, "cf_grid.csv"))
  hicp <- read_hicp()
  weights <- read_weights(hicp)

  summary_ <- map_dfr(VARIANTS, function(cell) {
    inflation_variant(cell$label, cell_gaps(cell, cf_daily), ref, weights, hicp)
  })
  summary_ <- bind_rows(
    summary_,
    inflation_variant(BAND$label, cell_gaps(BAND, cf_daily),
                      reference_prices(read_prices(band = TRUE)), weights, hicp)
  )
  days <- bind_rows(
    map_dfr(VARIANTS, ~ inflation_days(.x$label, prices, cell_gaps(.x, cf_daily))),
    inflation_days(BAND$label, read_prices(band = TRUE), cell_gaps(BAND, cf_daily))
  )
  range_ <- inflation_range(cf_grid, ref, weights)
  validation <- inflation_validation(ref, hicp)
  all_items_ <- map_dfr(unique(summary_$variant), function(v) {
    all_items(filter(summary_, variant == v), hicp)
  })

  write_table <- function(x, name) write.csv(x, file.path(tables, name), row.names = FALSE)
  write_table(summary_, "inflation_summary.csv")
  write_table(days, "inflation_days.csv")
  write_table(range_, "inflation_range.csv")
  write_table(validation, "inflation_validation.csv")
  write_table(all_items_, "inflation_all_items.csv")
  report(summary_, days, range_, validation, all_items_, weights)
}

#' Print the tables to inflation_tables.txt
report <- function(summary_, days, range_, validation, all_items_, weights) {
  sink(file.path(out_dir, "inflation_tables.txt"))
  on.exit(sink())
  show <- function(x, digits = 4) print(x, digits = digits, width = 250, row.names = FALSE)
  cat("Inflation contribution of the cap, October 2026. Rates in per cent;",
      "contributions and effects in points of the all-items rate.\n")
  cat("\n== weights ==\n")
  show(weights)
  cat("\n== variants ==\n")
  show(summary_)
  cat("\n== all items ==\n")
  show(all_items_)
  cat("\n== reference days ==\n")
  show(days)
  cat("\n== every cell of the grid ==\n")
  show(range_)
  cat("\n== registry against the official monthly rates ==\n")
  show(validation)
}

if (sys.nframe() == 0L) main()
