# Historical script: the three checks made at Gate D, on every station,
# before the decisions of D15 (commit e323c3a). It sourced the readers
# of adoption/R/station_models.R, which have moved to R/station_data.R
# and now keep the roadside stations only; it is kept for the record and
# is not re-run. The checks on the sample of the paper are in
# revision/v3/w6_station_checks.R and adoption/R/hazard_periods.R.
#
# Three checks of the station-level models, on both windows (W5; they
# answer a question of the author at Gate D and correct two statements of
# the W5 memo).
#
# 1. The units: how many a window holds, how many the models leave out
#    and why (no region, a null covariate), with their events.
# 2. The proportional-hazards assumption of the Cox model: cox.zph (scaled
#    Schoenfeld residuals, "km" transform) on the model without brand fixed
#    effects, for every sample and window.
# 3. The discrete-time logit hazard with day fixed effects in which every
#    covariate has one coefficient per period (days 0-6, 7-13, 14-21 and
#    22-33, that is 28 September to 31 October; and, on the extended
#    window, 1-14 and 15-30 November), beside the model with one
#    coefficient: the profile that the Cox model averages.
#
# Inputs: those of adoption/R/station_models.R; tables/station_models.csv.
# Outputs: revision/v3/facts/w5_units.csv, w5_cox_ph.csv,
#     w5_by_period.csv, w5_cox_ph_tables.md
#
# Usage (cwd: adoption/):   Rscript ../revision/v3/w5_ph_check.R

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
  library(fixest)
  library(survival)
})
Sys.setlocale("LC_TIME", "C")  # month names in English whatever the system locale

facts <- "../revision/v3/facts"
src <- readLines("R/station_models.R")
eval(parse(text = src[1:(grep("^#' Print the report", src)[1] - 1)]))

CAP <- as.Date("2026-09-28")  # day 0; 31 October is day 33, 30 November day 63
BREAKS <- list(headline = c(-1, 6, 13, 21, 33), extended = c(-1, 6, 13, 21, 33, 47, 63))
PERIODS <- list(headline = paste0("p", 1:4), extended = paste0("p", 1:6))
#' The first and last day of the cap in a period
period_days <- function(window, code) {
  i <- match(code, PERIODS[[window]])
  c(first = BREAKS[[window]][i] + 1, last = BREAKS[[window]][i + 1])
}
#' A period in words: its dates
period_label <- function(window, code) {
  days <- period_days(window, code)
  dates <- format(CAP + days, "%d %b")
  if (days[1] == days[2]) dates[1] else paste(dates, collapse = " to ")
}
SAMPLES <- c(all = "All stations", non_announcing = "Outside the announcing brands",
             excluding_eni = "Outside Eni", white_pumps = "White pumps")
WINDOW_LABELS <- c(headline = "28 September to 31 October",
                   extended = "28 September to 30 November")
TERM_LABELS <- c(
  pre_gap_10c = "Gap to the cutoff before the cap (per 10 c/l)",
  nn_dist_km = "Distance to the nearest other station (km)",
  cap_dist_km_d0 = "Distance on day 0 to the nearest station below the cutoff (km)",
  pop_1000 = "Population of the cell (per 1,000)",
  chain_10 = "Stations of the operator (per 10)",
  motorway = "Motorway station", fuel = "Fuel", GLOBAL = "All covariates together"
)
#' The variables of the models whose missing value leaves a unit out
MODEL_VARIABLES <- c("pre_gap_vs_cap", "nn_dist_km", "cap_dist_km_d0", "pop_cell",
                     "n_stations_gestore", "tipo_impianto", "brand")
UNIT_LABELS <- c(
  `units in the file` = "Units in the input file",
  `without a station group` = "Not in the station groups (left out by every model)",
  `without a region` = "Without a region (left out by every model)",
  `null covariate` = "With a null covariate, any of the model's variables (left out by every model)",
  pre_gap_vs_cap = "Of the units with a region: no price in the week before the cap",
  nn_dist_km = "Of the units with a region: no distance to the nearest other station",
  cap_dist_km_d0 = "Of the units with a region: no station below the cutoff within 50 km on day 0",
  pop_cell = "Of the units with a region: no population of the cell",
  n_stations_gestore = "Of the units with a region: no count of the operator's stations",
  tipo_impianto = "Of the units with a region: no station type",
  brand = "Of the units with a region: no brand group",
  `gap and day-0 distance` = "Of the units with a region: no pre-cap gap and no day-0 station",
  `gap only` = "Of the units with a region: no pre-cap gap only",
  `day-0 distance only` = "Of the units with a region: no day-0 station only"
)

#' A markdown table: a header row, a rule, one row per element of `rows`
md <- function(header, rows) {
  line <- function(x) paste0("| ", paste(x, collapse = " | "), " |")
  paste(c(line(header), line(rep("---", length(header))), map(rows, line)),
        collapse = "\n")
}
#' The rows of a data frame, each as an unnamed character vector
rows_of <- function(x) map(seq_len(nrow(x)), function(i) unname(unlist(x[i, ], use.names = FALSE)))
count <- function(x) format(x, big.mark = ",", trim = TRUE, scientific = FALSE)

# 1 ------------------------------------------------------------------ #
#' Units and events under a flag
tally <- function(frame, flag, window, variable) {
  tibble(window = window, variable = variable, units = sum(flag),
         events = sum(frame$event[flag]))
}

#' The units of a window: in the file, without a station group, without a
#' region, with a null covariate, variable by variable
units_check <- function(window, definitions) {
  raw <- fread(file.path(tables, paste0("survival_input", WINDOWS[[window]], ".csv")),
               na.strings = c("", "NA")) |>
    as_tibble() |>
    mutate(event = tolower(as.character(adopted)) %in% "true")
  joined <- raw |> inner_join(definitions$groups, by = "id_impianto")
  typed <- joined |> filter(!is.na(regione))
  no_gap <- is.na(typed$pre_gap_vs_cap)
  no_day0 <- is.na(typed$cap_dist_km_d0)
  bind_rows(
    tally(raw, rep(TRUE, nrow(raw)), window, "units in the file"),
    tally(raw, !raw$id_impianto %in% definitions$groups$id_impianto, window,
          "without a station group"),
    tally(joined, is.na(joined$regione), window, "without a region"),
    tally(typed, !stats::complete.cases(typed[MODEL_VARIABLES]), window, "null covariate"),
    map_dfr(MODEL_VARIABLES, function(v) tally(typed, is.na(typed[[v]]), window, v)),
    tally(typed, no_gap & no_day0, window, "gap and day-0 distance"),
    tally(typed, no_gap & !no_day0, window, "gap only"),
    tally(typed, !no_gap & no_day0, window, "day-0 distance only")
  ) |>
    mutate(share = units / nrow(raw))
}

# 2 ------------------------------------------------------------------ #
#' The test of the proportional-hazards assumption, one row per covariate
ph_test <- function(d, window, sample) {
  fit <- coxph(reformulate(c(COVARIATES, "fuel"), "Surv(duration, event)"), data = d,
               ties = "efron", cluster = gestore)
  z <- cox.zph(fit, transform = "km")$table
  tibble(window = window, sample = sample, term = rownames(z),
         chisq = z[, 1], df = z[, 2], p = z[, 3])
}

# 3 ------------------------------------------------------------------ #
#' The person-period data with the periods of the cap
with_periods <- function(pp, window, sample, announcing) {
  outside <- if (sample == "non_announcing") expr(!brand %in% announcing) else expr(TRUE)
  pp |>
    filter(!!outside) |>
    mutate(period = cut(day, BREAKS[[.env$window]], labels = PERIODS[[.env$window]])) |>
    filter(!is.na(period))
}

#' The hazard model in which every covariate has one coefficient per period
by_period <- function(pp, window, sample, announcing) {
  d <- with_periods(pp, window, sample, announcing)
  counts <- d |>
    group_by(period) |>
    summarise(at_risk = n_distinct(paste(id_impianto, fuel)), events = sum(event),
              .groups = "drop") |>
    mutate(period = as.character(period))
  terms <- as.vector(outer(PERIODS[[window]], COVARIATES, paste, sep = "_"))
  for (term in terms) {
    code <- sub("_.*$", "", term)
    d[[term]] <- ifelse(d$period == code, as.numeric(d[[sub("^[p][0-9]+_", "", term)]]), 0)
  }
  fml <- as.formula(paste("event ~", paste(c(terms, "fuel"), collapse = " + "),
                          "| day + regione"))
  fit <- feglm(fml, data = d, family = binomial("logit"), cluster = ~gestore,
               notes = FALSE)
  co <- coeftable(fit)
  tibble(window = window, sample = sample, term = rownames(co),
         estimate = co[, 1], std_error = co[, 2]) |>
    filter(term %in% terms) |>
    mutate(period = sub("_.*$", "", term), covariate = sub("^[p][0-9]+_", "", term),
           .keep = "unused") |>
    left_join(counts, by = "period") |>
    mutate(units = n_distinct(paste(d$id_impianto, d$fuel)), rows = nobs(fit))
}

#' The hazard model with one coefficient (adoption/R/station_models.R)
one_coefficient <- function(window, sample) {
  fread(file.path(tables, "station_models.csv")) |>
    as_tibble() |>
    filter(.data$window == .env$window, .data$sample == .env$sample, .data$set == "duration_hazard",
           .data$model == "base") |>
    mutate(covariate = sub("TRUE$", "", .data$term)) |>
    filter(.data$covariate %in% COVARIATES) |>
    select(covariate, constant = estimate, constant_se = std_error)
}

#' The tables in markdown
tables_markdown <- function(units, ph, periods) {
  u <- units |>
    mutate(cell = paste0(count(units), " (", sprintf("%.2f", 100 * .data$share),
                         "%); ", count(events), " events"),
           variable = unname(UNIT_LABELS[.data$variable])) |>
    select(variable, window, cell) |>
    pivot_wider(names_from = window, values_from = cell) |>
    arrange(match(variable, UNIT_LABELS))
  units_table <- md(c("Units (a station and a fuel)", paste(WINDOW_LABELS, "- units (share of the file); events")),
                    rows_of(u))

  z <- ph |>
    mutate(cell = trimws(format.pval(.data$p, digits = 2, eps = 1e-300)),
           sample = unname(SAMPLES[.data$sample]), term = unname(TERM_LABELS[.data$term])) |>
    select(window, sample, term, cell) |>
    pivot_wider(names_from = term, values_from = cell) |>
    mutate(window = unname(WINDOW_LABELS[window])) |>
    select(window, sample, all_of(unname(TERM_LABELS)))
  ph_table <- md(c("Window", "Sample", names(z)[-1:-2]), rows_of(z))

  periods_table <- map(names(WINDOWS), function(window) {
    map(c("all", "non_announcing"), function(sample) {
      one <- one_coefficient(window, sample)
      x <- periods |>
        filter(.data$window == .env$window, .data$sample == .env$sample) |>
        left_join(one, by = "covariate") |>
        mutate(cell = sprintf("%.2f (%.2f)", round(.data$estimate, 2) + 0, round(.data$std_error, 2) + 0),
               constant = sprintf("%.2f (%.2f)", round(.data$constant, 2) + 0, round(.data$constant_se, 2) + 0),
               covariate = unname(TERM_LABELS[.data$covariate])) |>
        select(covariate, constant, period, cell) |>
        pivot_wider(names_from = period, values_from = cell) |>
        relocate(all_of(PERIODS[[window]]), .after = constant) |>
        arrange(match(covariate, TERM_LABELS))
      at_risk <- periods |>
        filter(.data$window == .env$window, .data$sample == .env$sample) |>
        distinct(.data$period, .data$at_risk, .data$events) |>
        arrange(match(.data$period, PERIODS[[window]])) |>
        mutate(cell = paste0(count(.data$at_risk), " / ", count(.data$events))) |>
        pull(.data$cell)
      rows <- c(list(c("Units at risk in the period / events in it", "", at_risk)), rows_of(x))
      paste0("### ", WINDOW_LABELS[[window]], "; ", SAMPLES[[sample]], "\n\n",
             md(c("Covariate", "One coefficient", map_chr(PERIODS[[window]], period_label, window = window)),
                rows))
    }) |> paste(collapse = "\n\n")
  }) |> paste(collapse = "\n\n")

  paste(
    "## 1. The units of the station-level models",
    "", units_table,
    "", "The three models (Cox, discrete-time hazard, linear probability model) use the same units: those with a region and every covariate of the models. The rows after the first three are counted among the units with a region and overlap: a unit without a pre-cap gap usually has no day-0 station either.",
    "", "## 2. Test of the proportional-hazards assumption of the Cox model (p-values)",
    "", ph_table,
    "", "cox.zph on the Cox model without brand fixed effects, standard errors clustered by operator. A small p-value rejects the assumption that a covariate multiplies the hazard by the same factor on every day of the window. With tens of thousands of events the test rejects small departures too; the size of the departures is in the next table.",
    "", "## 3. Every covariate with one coefficient per period",
    "", "Discrete-time logit hazard with day and region fixed effects, standard errors clustered by operator: estimate (standard error). The first column is the same model with one coefficient per covariate (the model of the W5 memo); the others let every covariate have its own coefficient in each period. Log-odds of adopting on a day: the gap per 10 c/l, distances in km, population per 1,000, stations of the operator per 10, motorway against roadside.",
    "", periods_table,
    "", sep = "\n")
}

main <- function() {
  definitions <- read_definitions()
  samples <- samples_of(definitions)

  units <- map_dfr(names(WINDOWS), units_check, definitions = definitions) |>
    mutate(across(c(units, events), as.integer))
  write.csv(units, file.path(facts, "w5_units.csv"), row.names = FALSE)
  cat("== Units of the models ==\n")
  print(as.data.frame(units) |> mutate(share = sprintf("%.2f", 100 * .data$share)), row.names = FALSE)

  ph <- map_dfr(names(WINDOWS), function(window) {
    d <- read_survival(WINDOWS[[window]], definitions)
    map_dfr(c("all", "non_announcing", "white_pumps"), function(sample) {
      ph_test(filter(d, !!samples[[sample]]) |> droplevels(), window, sample)
    })
  })
  write.csv(ph, file.path(facts, "w5_cox_ph.csv"), row.names = FALSE)
  cat("\n== Proportional-hazards test of the Cox model ==\n")
  show <- as.data.frame(ph) |> transform(chisq = signif(chisq, 3), p = signif(p, 3))
  print(show[order(show$window, show$sample, show$term), ], row.names = FALSE)

  periods <- map_dfr(names(WINDOWS), function(window) {
    pp <- read_person_period(WINDOWS[[window]], definitions)
    map_dfr(c("all", "non_announcing"), function(sample) {
      by_period(pp, window, sample, definitions$announcing)
    })
  })
  write.csv(periods, file.path(facts, "w5_by_period.csv"), row.names = FALSE)
  cat("\n== Covariates by period (estimate, standard error) ==\n")
  print(as.data.frame(periods |>
                        mutate(cell = sprintf("%.2f (%.2f)", .data$estimate, .data$std_error)) |>
                        select(window, sample, covariate, period, cell) |>
                        pivot_wider(names_from = period, values_from = cell) |>
                        relocate(all_of(PERIODS$extended), .after = covariate)),
        row.names = FALSE)

  writeLines(tables_markdown(units, ph, periods), file.path(facts, "w5_cox_ph_tables.md"))
}

if (sys.nframe() == 0L) main()
