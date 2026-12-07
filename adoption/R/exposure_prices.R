# Exposure to the announcing brands and the price response of the other
# stations (W5 of the revision plan; the definitions are the W5 notes of
# revision/decision_log.md).
#
# For a day of the window and a fuel, the change of a station's
# self-service price since the eve of the cap (27 September), in cents per
# litre, and its gap to the cutoff of the day are regressed on the
# station's exposure: the share of the stations within 3 kilometres that
# carry the banner of an announcing brand (1 and 5 kilometres as
# alternatives), measured on the eve.
#
# Samples: the stations outside the announcing brands (the baseline), the
# stations outside Eni, every station. Station sets (D15, point 2): the
# roadside stations, the version of the main text, and every station,
# kept for the appendix. Models: the baseline controls (price of the eve,
# logarithm of the population of the cell, distance to the nearest other
# station; and the motorway indicator when every station is kept) with
# region fixed effects; brand-group fixed effects added; the baseline
# model estimated by brand group. Standard errors clustered by operator,
# and by brand group as the alternative. Both windows.
#
# Inputs (results folder): tables/exposure_prices.csv,
#     tables/exposure_prices_extended.csv (adoption/build_exposure.py)
# Outputs (results folder): tables/exposure_results.csv,
#     exposure_prices.txt
#
# Usage (cwd: adoption/):   Rscript R/exposure_prices.R
# FUEL_OUTPUT redirects the results folder.

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(data.table)
  library(dplyr)
  library(purrr)
  library(tidyr)
  library(fixest)
})

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")
WINDOWS <- c(headline = "", extended = "_extended")
SAMPLES <- list(
  non_announcing = expr(!announcing),
  excluding_eni = expr(brand != "Eni"),
  all = expr(TRUE)
)
STATION_SETS <- list(roadside = expr(tipo_impianto == "Stradale"), all = expr(TRUE))
CONTROLS <- c(
  roadside = "eve_price + log_pop + nn_dist_eve",
  all = "motorway + eve_price + log_pop + nn_dist_eve"
)
BASELINE_RADIUS <- "3"
RADII <- c("3", "1", "5")
CLUSTERS <- c(operator = "gestore", brand = "brand")
MIN_BRAND_STATIONS <- 1000
MONDAYS <- as.Date(c("2026-10-05", "2026-10-12", "2026-10-19", "2026-10-26"))

#' The regression inputs of one window, with the outcomes and the controls
read_window <- function(suffix) {
  fread(file.path(tables, paste0("exposure_prices", suffix, ".csv")),
        na.strings = c("", "NA")) |>
    as_tibble() |>
    mutate(
      fuel = unname(FUEL_LABEL[fuel]),
      date = as.Date(date),
      motorway = tipo_impianto == "Autostradale",
      log_pop = log1p(pop_cell),
      change = 100 * (prezzo - eve_price),
      gap = 100 * (prezzo - cutoff)
    )
}

#' The models of one day and fuel, on each station set: the base model at
#' every radius and with both clusters, the model with brand fixed
#' effects, and the base model by brand group
#'
#' @param brands The brand groups with enough stations for a model of their own.
#' @return A tibble with one row per model.
jobs <- function(brands) {
  bind_rows(
    expand_grid(model = "base", radius = RADII, cluster = names(CLUSTERS),
                stations = names(STATION_SETS)) |>
      mutate(brand = "all"),
    expand_grid(model = "brand_fe", radius = BASELINE_RADIUS, cluster = "operator",
                brand = "all", stations = names(STATION_SETS)),
    expand_grid(model = "by_brand", radius = BASELINE_RADIUS, cluster = "operator",
                brand = brands, stations = names(STATION_SETS))
  )
}

formula_of <- function(outcome, model, radius, stations) {
  rhs <- sprintf("exposure_%s + %s", radius, CONTROLS[[stations]])
  switch(model,
    base = sprintf("%s ~ %s | regione", outcome, rhs),
    brand_fe = sprintf("%s ~ %s | regione + brand", outcome, rhs),
    by_brand = sprintf("%s ~ %s | regione", outcome, rhs)
  )
}

#' One fit: the coefficient of the exposure, its standard error, the units
fit_one <- function(day, outcome, stations, sample, model, radius, cluster, brand) {
  exposure <- paste0("exposure_", radius)
  d <- day |>
    filter(!!STATION_SETS[[stations]], !!SAMPLES[[sample]], !is.na(.data[[exposure]])) |>
    mutate(cluster_by = .data[[CLUSTERS[[cluster]]]])
  if (model == "by_brand") {
    d <- filter(d, .data$brand == !!brand)
    if (nrow(d) < MIN_BRAND_STATIONS) return(NULL)
  }
  fit <- feols(as.formula(formula_of(outcome, model, radius, stations)), data = d,
               cluster = ~cluster_by, notes = FALSE)
  term <- sprintf("exposure_%s", radius)
  tibble(
    stations = stations, sample = sample, outcome = outcome, model = model,
    radius = radius, cluster = cluster, brand = brand,
    estimate = unname(coef(fit)[term]), std_error = unname(se(fit)[term]),
    n = nobs(fit), r2 = unname(r2(fit)[["r2"]])
  )
}

#' The fits of one window
run_window <- function(window) {
  frame <- read_window(WINDOWS[[window]])
  brands <- frame |>
    filter(!announcing) |>
    count(brand) |>
    filter(n >= MIN_BRAND_STATIONS) |>
    pull(brand)
  map_dfr(group_split(frame, date, fuel), function(day) {
    map_dfr(names(SAMPLES), function(sample) {
      jobs(brands) |>
        pmap(function(model, radius, cluster, brand, stations) {
          map_dfr(c("change", "gap"), function(outcome) {
            fit_one(day, outcome, stations, sample, model, radius, cluster, brand)
          })
        }) |>
        list_rbind()
    }) |>
      mutate(window = window, date = day$date[1], fuel = day$fuel[1])
  }) |>
    relocate(window, stations, sample, date, fuel) |>
    arrange(window, stations, sample, outcome, fuel, date, model, radius, cluster, brand)
}

#' Print the report to exposure_prices.txt
report <- function(results) {
  show <- function(x) {
    print(as.data.frame(mutate(x, across(where(is.numeric), ~ signif(.x, 4)))),
          row.names = FALSE)
  }
  base <- results |>
    filter(.data$stations == "roadside", .data$sample == "non_announcing",
           .data$model == "base", .data$radius == BASELINE_RADIUS,
           .data$cluster == "operator", .data$brand == "all")
  cat("== Base model: roadside stations outside the announcing brands, 3 km,",
      "clustered by operator.\n   Coefficient on the exposure, standard error,",
      "units.\n")
  show(base |> select(window, fuel, date, outcome, estimate, std_error, n, r2))
  cat("\n== Base model within each brand group (roadside) ==\n")
  show(results |>
         filter(.data$model == "by_brand", .data$stations == "roadside") |>
         select(window, fuel, date, outcome, brand, estimate, std_error, n))
  cat("\n== Alternatives on the Mondays of the headline window: change since",
      "the eve (roadside) ==\n")
  show(results |>
         filter(.data$date %in% MONDAYS, .data$outcome == "change",
                .data$model != "by_brand", .data$window == "headline",
                .data$stations == "roadside") |>
         select(sample, fuel, date, model, radius, cluster, estimate,
                std_error, n))
}

main <- function() {
  results <- map_dfr(names(WINDOWS), run_window)
  write.csv(results, file.path(tables, "exposure_results.csv"), row.names = FALSE)
  sink(file.path(out_dir, "exposure_prices.txt"))
  on.exit(sink())
  report(results)
}

if (sys.nframe() == 0L) main()
