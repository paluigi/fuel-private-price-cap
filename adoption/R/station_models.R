# Station-level models of the adoption of the ceiling (W5 of the revision
# plan; the definitions are the W5 notes of revision/decision_log.md).
#
# Two sets, on both windows (28 September to 31 October; to 30 November):
# - duration models: the Cox model of the days to the first price below
#   the cutoff (Efron ties, standard errors clustered by operator) and the
#   discrete-time logit hazard with day fixed effects (person-period);
# - the price-level regression: a linear probability model of adoption by
#   the end of the window, with region fixed effects.
# Each without and with the brand-group fixed effects, on four samples:
# every station, the stations outside the announcing brands, the stations
# outside Eni, the white pumps. The covariates: the gap to the cutoff
# before the cap (per 10 c/l), the distance to the nearest other station,
# the distance on the first day to the nearest station below the cutoff,
# the population of the cell (per 1,000), the stations of the operator
# (per 10), a motorway indicator and the fuel.
# The units each fit uses are read from the fit.
#
# Inputs (results folder): tables/survival_input.csv,
#     tables/survival_input_extended.csv, tables/adoption_person_period.csv,
#     tables/adoption_person_period_extended.csv,
#     tables/station_groups.csv, tables/station_definitions.csv
# Outputs (results folder): tables/station_models.csv, station_models.txt
#
# Usage (cwd: adoption/):   Rscript R/station_models.R
# FUEL_OUTPUT redirects the results folder.

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(data.table)
  library(dplyr)
  library(purrr)
  library(tidyr)
  library(fixest)
  library(survival)
})

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")
WINDOWS <- c(headline = "", extended = "_extended")
BRANDS <- c("Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands")
COVARIATES <- c("pre_gap_10c", "nn_dist_km", "cap_dist_km_d0", "pop_1000", "chain_10",
                "motorway")
SCALE <- list(pre_gap_10c = 0.10, pop_1000 = 1000, chain_10 = 10)  # units of the data

#' The definitions of the config and the brand group, flags and type of
#' every station
read_definitions <- function() {
  definitions <- fread(file.path(tables, "station_definitions.csv"))
  groups <- fread(file.path(tables, "station_groups.csv")) |> as_tibble()
  list(
    white_pump = definitions$value[definitions$key == "white_pump"],
    announcing = strsplit(definitions$value[definitions$key == "announcing_brands"],
                          "|", fixed = TRUE)[[1]],
    groups = groups
  )
}

#' The samples: every station, outside the announcing brands, outside Eni,
#' the white pumps
samples_of <- function(definitions) {
  list(
    all = expr(TRUE),
    non_announcing = expr(!brand %in% definitions$announcing),
    excluding_eni = expr(brand != "Eni"),
    white_pumps = expr(white_pump)
  )
}

#' The station data of a window (one row per station and fuel) with the
#' covariates
read_survival <- function(suffix, definitions) {
  fread(file.path(tables, paste0("survival_input", suffix, ".csv")),
        na.strings = c("", "NA")) |>
    as_tibble() |>
    inner_join(definitions$groups, by = "id_impianto") |>
    mutate(
      fuel = unname(FUEL_LABEL[fuel]),
      brand = factor(brand, levels = BRANDS),
      adopted = as.integer(tolower(as.character(adopted)) == "true"),
      pre_gap_10c = pre_gap_vs_cap / SCALE$pre_gap_10c,
      pop_1000 = pop_cell / SCALE$pop_1000,
      chain_10 = n_stations_gestore / SCALE$chain_10,
      motorway = tipo_impianto == "Autostradale",
      regione = na_if(regione, "")
    ) |>
    filter(!is.na(regione))
}

#' The person-period data of a window with the covariates
read_person_period <- function(suffix, definitions) {
  fread(file.path(tables, paste0("adoption_person_period", suffix, ".csv")),
        na.strings = c("", "NA")) |>
    as_tibble() |>
    inner_join(definitions$groups, by = "id_impianto", suffix = c("", ".group")) |>
    mutate(
      fuel = unname(FUEL_LABEL[fuel]),
      brand = factor(brand, levels = BRANDS),
      motorway = tipo_impianto == "Autostradale",
      regione = na_if(regione, ""),
      day = as.integer(day)
    ) |>
    filter(!is.na(regione))
}

tidy_fit <- function(table, set, model, window, sample, units, events, rows) {
  tibble(
    window = window, set = set, model = model, sample = sample,
    term = rownames(table), estimate = table[, 1], std_error = table[, 2],
    units = units, events = events, rows = rows
  )
}

#' The Cox model of the days to adoption
fit_cox <- function(d, with_brand, window, sample) {
  rhs <- c(COVARIATES, "fuel", if (with_brand) "brand")
  fit <- coxph(reformulate(rhs, "Surv(duration, event)"), data = d,
               ties = "efron", cluster = gestore)
  table <- cbind(coef(fit), sqrt(diag(fit$var)))
  tidy_fit(table, "duration_cox", if (with_brand) "brand" else "base", window, sample,
           fit$n, fit$nevent, fit$n)
}

#' The discrete-time logit hazard with day fixed effects
fit_hazard <- function(d, with_brand, window, sample) {
  fixed <- paste(c("day", "regione", if (with_brand) "brand"), collapse = " + ")
  fml <- as.formula(sprintf("event ~ %s | %s", paste(c(COVARIATES, "fuel"), collapse = " + "),
                            fixed))
  fit <- feglm(fml, data = d, family = binomial("logit"), cluster = ~gestore,
               notes = FALSE)
  used <- obs(fit)
  table <- coeftable(fit)[, 1:2]
  tidy_fit(table, "duration_hazard", if (with_brand) "brand" else "base", window,
           sample, n_distinct(paste(d$id_impianto[used], d$fuel[used])),
           sum(d$event[used]), nobs(fit))
}

#' The linear probability model of adoption by the end of the window
fit_lpm <- function(d, with_brand, window, sample) {
  rhs <- paste(c(COVARIATES, "fuel", if (with_brand) "brand"), collapse = " + ")
  fit <- feols(as.formula(sprintf("adopted ~ %s | regione", rhs)), data = d,
               cluster = ~gestore, notes = FALSE)
  table <- coeftable(fit)[, 1:2]
  tidy_fit(table, "price_lpm", if (with_brand) "brand" else "base", window, sample,
           nobs(fit), sum(d$adopted[obs(fit)]), nobs(fit))
}

#' Every fit of one window
run_window <- function(window, definitions) {
  samples <- samples_of(definitions)
  d <- read_survival(WINDOWS[[window]], definitions)
  pp <- read_person_period(WINDOWS[[window]], definitions)
  map_dfr(names(samples), function(sample) {
    dd <- filter(d, !!samples[[sample]]) |> droplevels()
    p <- filter(pp, !!samples[[sample]]) |> droplevels()
    map_dfr(c(FALSE, TRUE), function(with_brand) {
      if (with_brand && n_distinct(dd$brand) < 2) return(NULL)
      bind_rows(
        fit_cox(dd, with_brand, window, sample),
        fit_hazard(p, with_brand, window, sample),
        fit_lpm(dd, with_brand, window, sample)
      )
    })
  })
}

#' Print the report to station_models.txt
report <- function(results) {
  show <- function(x) {
    print(as.data.frame(mutate(x, across(where(is.numeric), ~ signif(.x, 4)))),
          row.names = FALSE)
  }
  cat("== Units and events of each fit ==\n")
  show(results |> distinct(window, set, sample, model, units, events, rows))
  cat("\n== Coefficients of the covariates (estimate, standard error) ==\n")
  show(results |>
         filter(term %in% COVARIATES, model == "base") |>
         select(window, set, sample, term, estimate, std_error) |>
         pivot_wider(names_from = term, values_from = c(estimate, std_error)))
}

main <- function() {
  definitions <- read_definitions()
  results <- map_dfr(names(WINDOWS), run_window, definitions = definitions) |>
    relocate(window, set, model, sample) |>
    arrange(window, set, model, sample, term)
  write.csv(results, file.path(tables, "station_models.csv"), row.names = FALSE)
  sink(file.path(out_dir, "station_models.txt"))
  on.exit(sink())
  report(results)
}

if (sys.nframe() == 0L) main()
