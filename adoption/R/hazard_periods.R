# The model of the main text (D15, points 2 and 3): the discrete-time
# logit hazard of adopting the ceiling, with day and region fixed
# effects and standard errors clustered by operator, on roadside
# stations.
#
# Specifications:
# - one: one coefficient per covariate over the window;
# - oct_nov: one coefficient for October (28 September to 31 October) and
#   one for November (1 to 30 November) for every covariate; the
#   difference of the two coefficients is estimated and tested for every
#   covariate, and jointly;
# - weekly: one coefficient per period, weekly to 31 October and in two
#   halves of November.
# The extended window carries the three specifications; the headline
# window (October only) carries "one" and "weekly". Samples: every
# roadside station; the roadside stations outside the announcing brands;
# the white pumps.
#
# Covariates: the gap to the cutoff before the cap (per 10 c/l), the
# distance to the nearest other station, the distance on the first day to
# the nearest station below the cutoff, the population of the cell (per
# 1,000) and the stations of the operator (per 10); the fuel keeps one
# coefficient. A coefficient is a log-odd of adopting on a day.
#
# Inputs: those of R/station_data.R.
# Outputs (results folder): tables/hazard_periods.csv,
#     hazard_periods_tests.csv, hazard_periods.txt
#
# Usage (cwd: adoption/):   Rscript R/hazard_periods.R
# FUEL_OUTPUT redirects the results folder (the alternative diesel
# ceiling is built in output/alt_diesel_250).

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
  library(fixest)
})
Sys.setlocale("LC_TIME", "C")  # month names in English whatever the system locale

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
source("R/station_data.R")

CAP <- as.Date("2026-09-28")  # day 0; 31 October is day 33, 30 November day 63
LAST_DAY <- 63
OCTOBER_LAST <- 33
WEEKLY_BREAKS <- c(-1, 6, 13, 21, 33, 47, 63)
SPECS <- c(one = "One coefficient per covariate",
           oct_nov = "One coefficient for October, one for November",
           weekly = "One coefficient per week")
SAMPLES <- c("all", "non_announcing", "white_pumps")

#' The periods of a window under a specification
#'
#' @param window `headline` or `extended`.
#' @param spec `one`, `oct_nov` or `weekly`.
#' @return A list: `codes` (the label of every period) and `breaks` (the
#'   bounds of the periods, as [cut()] takes them).
periods_of <- function(window, spec) {
  n_weekly <- if (window == "extended") 6 else 4
  list(
    codes = switch(spec, one = "all", oct_nov = c("oct", "nov"),
                   weekly = paste0("p", seq_len(n_weekly))),
    breaks = switch(spec, one = c(-1, LAST_DAY),
                    oct_nov = c(-1, OCTOBER_LAST, LAST_DAY),
                    weekly = WEEKLY_BREAKS[seq_len(n_weekly + 1)])
  )
}

#' The periods of the cap in words
#'
#' @param window `headline` or `extended`.
#' @param spec A specification.
#' @return A named character vector: the dates of every period code.
period_words <- function(window, spec) {
  info <- periods_of(window, spec)
  set_names(map_chr(seq_along(info$codes), function(i) {
    days <- c(info$breaks[i] + 1, info$breaks[i + 1])
    paste(format(CAP + days, "%d %B"), collapse = " to ")
  }), info$codes)
}

#' The person-period data with its period, and one column per period and
#' covariate, equal to the covariate in the period and to zero elsewhere
#'
#' @param p The person-period data of a window.
#' @param window `headline` or `extended`.
#' @param spec A specification.
#' @return A list: `data` (the tibble) and `terms` (the names of the
#'   interaction columns).
with_interactions <- function(p, window, spec) {
  info <- periods_of(window, spec)
  d <- p |>
    mutate(period = cut(day, info$breaks, labels = info$codes)) |>
    filter(!is.na(period))
  terms <- as.vector(outer(info$codes, COVARIATES, paste, sep = "_"))
  columns <- map(terms, function(term) {
    code <- sub("_.*$", "", term)
    variable <- sub("^[a-z0-9]+_", "", term)
    ifelse(d$period == code, as.numeric(d[[variable]]), 0)
  }) |>
    set_names(terms)
  list(data = bind_cols(d, bind_cols(columns)), terms = terms)
}

#' The hazard model with one coefficient per period and covariate
#'
#' @param d The data, from [with_interactions()].
#' @param terms The interaction columns.
#' @return The fit.
fit_periods <- function(d, terms) {
  fml <- as.formula(paste("event ~", paste(c(terms, "fuel"), collapse = " + "),
                          "| day + regione"))
  feglm(fml, data = d, family = binomial("logit"), cluster = ~gestore, notes = FALSE)
}

#' The coefficients by period and covariate, with what the fit used
#'
#' @param fit The fit, from [fit_periods()].
#' @param d The data of the fit.
#' @param terms The interaction columns.
#' @param window,sample,spec Labels of the fit.
#' @return A tibble: a row per period and covariate, with the units at
#'   risk and the events of the period and the units and rows of the fit
#'   (the rows the fit keeps; a unit a covariate of which is missing is
#'   left out).
tidy_periods <- function(fit, d, terms, window, sample, spec) {
  co <- coeftable(fit)
  used <- obs(fit)
  counts <- d[used, ] |>
    group_by(period) |>
    summarise(at_risk = n_distinct(paste(id_impianto, fuel)), events = sum(event),
              .groups = "drop") |>
    mutate(period = as.character(period))
  tibble(term = rownames(co), estimate = co[, 1], std_error = co[, 2]) |>
    filter(.data$term %in% terms) |>
    mutate(period = sub("_.*$", "", .data$term),
           covariate = sub("^[a-z0-9]+_", "", .data$term), .keep = "unused") |>
    left_join(counts, by = "period") |>
    mutate(window = window, sample = sample, spec = spec,
           units = n_distinct(paste(d$id_impianto[used], d$fuel[used])), rows = nobs(fit)) |>
    select(window, sample, spec, covariate, period, estimate, std_error, at_risk, events,
           units, rows)
}

#' The difference of the October and the November coefficient of every
#' covariate, and the joint test that the five differences are zero
#'
#' @param fit The fit of the `oct_nov` specification.
#' @return A tibble: a row per covariate (`difference` of the October and
#'   the November coefficient, `std_error`, `statistic`, `p_value`) and a
#'   last row `joint` (the Wald statistic of the five restrictions and
#'   its p-value, chi-squared with five degrees of freedom).
october_november_tests <- function(fit) {
  b <- coef(fit)
  v <- vcov(fit)
  by_covariate <- map_dfr(COVARIATES, function(covariate) {
    oct <- paste("oct", covariate, sep = "_")
    nov <- paste("nov", covariate, sep = "_")
    difference <- unname(b[oct] - b[nov])
    std_error <- sqrt(v[oct, oct] + v[nov, nov] - 2 * v[oct, nov])
    statistic <- difference / std_error
    tibble(covariate = covariate, difference = difference, std_error = std_error,
           statistic = statistic, p_value = 2 * pnorm(-abs(statistic)))
  })
  contrast <- reduce(map(COVARIATES, function(covariate) {
    x <- set_names(numeric(length(b)), names(b))
    x[paste("oct", covariate, sep = "_")] <- 1
    x[paste("nov", covariate, sep = "_")] <- -1
    x
  }), rbind)
  delta <- contrast %*% b
  joint <- as.numeric(t(delta) %*% solve(contrast %*% v %*% t(contrast)) %*% delta)
  bind_rows(
    by_covariate,
    tibble(covariate = "joint", difference = NA_real_, std_error = NA_real_,
           statistic = joint,
           p_value = pchisq(joint, df = nrow(contrast), lower.tail = FALSE))
  )
}

#' Every fit of one window
#'
#' @param window `headline` or `extended`.
#' @param definitions The definitions, from [read_definitions()].
#' @return A list: `coefficients` (the tibble of the coefficients) and
#'   `tests` (the tibble of the tests of October against November; empty
#'   on the headline window).
run_window <- function(window, definitions) {
  specs <- if (window == "extended") names(SPECS) else c("one", "weekly")
  samples <- samples_of(definitions)
  p_all <- read_person_period(WINDOWS[[window]], definitions)
  coefficients <- map_dfr(SAMPLES, function(sample) {
    p <- filter(p_all, !!samples[[sample]]) |> droplevels()
    map_dfr(specs, function(spec) {
      x <- with_interactions(p, window, spec)
      fit <- fit_periods(x$data, x$terms)
      tidy_periods(fit, x$data, x$terms, window, sample, spec)
    })
  })
  tests <- if (window != "extended") {
    tibble()
  } else {
    map_dfr(SAMPLES, function(sample) {
      p <- filter(p_all, !!samples[[sample]]) |> droplevels()
      x <- with_interactions(p, window, "oct_nov")
      october_november_tests(fit_periods(x$data, x$terms)) |>
        mutate(window = window, sample = sample, .before = 1)
    })
  }
  list(coefficients = coefficients, tests = tests)
}

#' Print the report to hazard_periods.txt
#'
#' @param coefficients The coefficients of both windows.
#' @param tests The tests of both windows.
report <- function(coefficients, tests) {
  show <- function(x) print(as.data.frame(x), row.names = FALSE)
  cat("== Coefficients by period: estimate (standard error) ==\n")
  show(coefficients |>
         mutate(cell = sprintf("%.3f (%.3f)", .data$estimate, .data$std_error)) |>
         select(window, sample, spec, covariate, period, cell) |>
         pivot_wider(names_from = period, values_from = cell) |>
         mutate(covariate = factor(.data$covariate, levels = COVARIATES)) |>
         arrange(.data$window, .data$sample, .data$spec, .data$covariate) |>
         mutate(covariate = as.character(.data$covariate)))
  cat("\n== Units and rows of each fit; units at risk and events of every period ==\n")
  show(coefficients |>
         distinct(window, sample, spec, period, units, rows, at_risk, events) |>
         arrange(window, sample, spec, match(period, c("all", "oct", "nov", paste0("p", 1:6)))))
  cat("\n== October against November (October minus November) ==\n")
  show(tests |> mutate(across(where(is.numeric), ~ signif(.x, 4))))
}

main <- function() {
  definitions <- read_definitions()
  runs <- map(set_names(names(WINDOWS)), run_window, definitions = definitions)
  coefficients <- map_dfr(runs, "coefficients")
  tests <- map_dfr(runs, "tests")
  write.csv(coefficients, file.path(tables, "hazard_periods.csv"), row.names = FALSE)
  write.csv(tests, file.path(tables, "hazard_periods_tests.csv"), row.names = FALSE)
  sink(file.path(out_dir, "hazard_periods.txt"))
  on.exit(sink())
  report(coefficients, tests)
}

if (sys.nframe() == 0L) main()
