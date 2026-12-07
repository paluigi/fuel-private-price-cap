# Station-level models of the adoption of the ceiling (W5 of the revision
# plan; the definitions are the W5 notes of revision/decision_log.md, as
# amended by D15): the models of the appendix.
#
# Roadside stations only (D15, point 2). Two sets, on both windows
# (28 September to 31 October; to 30 November):
# - duration models: the Cox model of the days to the first price below
#   the cutoff (Efron ties, standard errors clustered by operator) and the
#   discrete-time logit hazard with day fixed effects (person-period);
# - the price-level regression: a linear probability model of adoption by
#   the end of the window, with region fixed effects.
# Each without and with the brand-group fixed effects, on four samples:
# every roadside station, the stations outside the announcing brands, the
# stations outside Eni, the white pumps. The covariates: the gap to the
# cutoff before the cap (per 10 c/l), the distance to the nearest other
# station, the distance on the first day to the nearest station below the
# cutoff, the population of the cell (per 1,000), the stations of the
# operator (per 10) and the fuel. The units each fit uses are read from
# the fit.
#
# The model of the main text, with one coefficient per period, is in
# R/hazard_periods.R.
#
# Inputs: those of R/station_data.R.
# Outputs (results folder): tables/station_models.csv, station_models.txt
#
# Usage (cwd: adoption/):   Rscript R/station_models.R
# FUEL_OUTPUT redirects the results folder (the alternative diesel
# ceiling is built in output/alt_diesel_250).

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
  library(fixest)
  library(survival)
})

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
source("R/station_data.R")

#' One fit as a tidy table: a row per coefficient
#'
#' @param table A matrix of estimates and standard errors.
#' @param set `duration_cox`, `duration_hazard` or `price_lpm`.
#' @param model `base` or `brand`.
#' @param window `headline` or `extended`.
#' @param sample The sample.
#' @param units,events,rows What the fit used.
tidy_fit <- function(table, set, model, window, sample, units, events, rows) {
  tibble(
    window = window, set = set, model = model, sample = sample,
    term = rownames(table), estimate = table[, 1], std_error = table[, 2],
    units = units, events = events, rows = rows
  )
}

#' The Cox model of the days to adoption
#'
#' @param d The station data of a window.
#' @param with_brand Add the brand-group fixed effects.
#' @param window,sample Labels of the fit.
fit_cox <- function(d, with_brand, window, sample) {
  rhs <- c(COVARIATES, "fuel", if (with_brand) "brand")
  fit <- coxph(reformulate(rhs, "Surv(duration, event)"), data = d,
               ties = "efron", cluster = gestore)
  table <- cbind(coef(fit), sqrt(diag(fit$var)))
  tidy_fit(table, "duration_cox", if (with_brand) "brand" else "base", window, sample,
           fit$n, fit$nevent, fit$n)
}

#' The discrete-time logit hazard with day fixed effects
#'
#' @param p The person-period data of a window.
#' @param with_brand Add the brand-group fixed effects.
#' @param window,sample Labels of the fit.
fit_hazard <- function(p, with_brand, window, sample) {
  fixed <- paste(c("day", "regione", if (with_brand) "brand"), collapse = " + ")
  fml <- as.formula(sprintf("event ~ %s | %s", paste(c(COVARIATES, "fuel"), collapse = " + "),
                            fixed))
  fit <- feglm(fml, data = p, family = binomial("logit"), cluster = ~gestore,
               notes = FALSE)
  used <- obs(fit)
  table <- coeftable(fit)[, 1:2]
  tidy_fit(table, "duration_hazard", if (with_brand) "brand" else "base", window,
           sample, n_distinct(paste(p$id_impianto[used], p$fuel[used])),
           sum(p$event[used]), nobs(fit))
}

#' The linear probability model of adoption by the end of the window
#'
#' @param d The station data of a window.
#' @param with_brand Add the brand-group fixed effects.
#' @param window,sample Labels of the fit.
fit_lpm <- function(d, with_brand, window, sample) {
  rhs <- paste(c(COVARIATES, "fuel", if (with_brand) "brand"), collapse = " + ")
  fit <- feols(as.formula(sprintf("adopted ~ %s | regione", rhs)), data = d,
               cluster = ~gestore, notes = FALSE)
  table <- coeftable(fit)[, 1:2]
  tidy_fit(table, "price_lpm", if (with_brand) "brand" else "base", window, sample,
           nobs(fit), sum(d$adopted[obs(fit)]), nobs(fit))
}

#' Every fit of one window
#'
#' @param window `headline` or `extended`.
#' @param definitions The definitions, from [read_definitions()].
#' @return A tibble: one row per coefficient of every fit.
run_window <- function(window, definitions) {
  samples <- samples_of(definitions)
  d_all <- read_survival(WINDOWS[[window]], definitions)
  p_all <- read_person_period(WINDOWS[[window]], definitions)
  map_dfr(names(samples), function(sample) {
    d <- filter(d_all, !!samples[[sample]]) |> droplevels()
    p <- filter(p_all, !!samples[[sample]]) |> droplevels()
    map_dfr(c(FALSE, TRUE), function(with_brand) {
      if (with_brand && n_distinct(d$brand) < 2) return(NULL)
      bind_rows(
        fit_cox(d, with_brand, window, sample),
        fit_hazard(p, with_brand, window, sample),
        fit_lpm(d, with_brand, window, sample)
      )
    })
  })
}

#' Print the report to station_models.txt
#'
#' @param results The fits, from [run_window()].
report <- function(results) {
  show <- function(x) {
    print(as.data.frame(mutate(x, across(where(is.numeric), ~ signif(.x, 4)))),
          row.names = FALSE)
  }
  cat("== Units and events of each fit ==\n")
  show(results |> distinct(window, set, model, sample, units, events, rows))
  cat("\n== Coefficients of the covariates (estimate, standard error) ==\n")
  show(results |>
         filter(.data$term %in% COVARIATES, .data$model == "base") |>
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
