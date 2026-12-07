# The alternative diesel ceiling of the appendix (D15, point 6): the
# station-level models estimated with the ceiling of 2.250, instead of
# 2.261, on every day from 23 October on which the rule gives 2.261,
# beside the same models under the rule.
#
# The alternative ceiling is built in adoption/output/alt_diesel_250
# (FUEL_DIESEL_ALT=1). Compared: the model of the main text with one
# coefficient per covariate over the extended window and with one for
# October and one for November (with its tests), and the Cox model and the
# price-level regression of the appendix.
#
# Inputs: tables/hazard_periods.csv, hazard_periods_tests.csv,
#     station_models.csv in both results folders
# Outputs: revision/v3/facts/w6_diesel_alternative.csv,
#     w6_diesel_alternative.md
#
# Usage (cwd: adoption/):   Rscript ../revision/v3/w6_diesel_alternative.R

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
})
Sys.setlocale("LC_TIME", "C")

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
alt_dir <- Sys.getenv("FUEL_ALT_OUTPUT", "output/alt_diesel_250")
facts <- "../revision/v3/facts"
source("R/station_data.R")

SPECS <- c(one = "One coefficient per covariate", oct_nov = "One for October, one for November")
KEY <- c("pre_gap_10c", "nn_dist_km")  # the covariates shown for the appendix models
LABELS <- c(
  all = "All roadside stations", non_announcing = "Outside the announcing brands",
  white_pumps = "White pumps", pre_gap_10c = "Gap to the cutoff before the cap (per 10 c/l)",
  nn_dist_km = "Distance to the nearest other station (km)", cap_dist_km_d0 = "Distance on day 0 to the nearest station below the cutoff (km)",
  pop_1000 = "Population of the cell (per 1,000)", chain_10 = "Stations of the operator (per 10)",
  duration_cox = "Cox", price_lpm = "Price level", rule = "Rule (2.261)",
  alternative = "Alternative (2.250)", oct = "October", nov = "November"
)

#' A markdown table: a header row, a rule, one row per element of `rows`
md <- function(header, rows) {
  line <- function(x) paste0("| ", paste(x, collapse = " | "), " |")
  paste(c(line(header), line(rep("---", length(header))), map(rows, line)),
        collapse = "\n")
}
cell <- function(estimate, std_error) ifelse(is.na(estimate), "", sprintf("%.3f (%.3f)", estimate, std_error))
rows_of <- function(x) map(seq_len(nrow(x)), function(i) unname(unlist(x[i, ], use.names = FALSE)))
read_alt <- function(folder, name) fread(file.path(folder, "tables", name)) |> as_tibble()

#' The main-text model under the two ceilings, in long form
#'
#' @return A tibble: ceiling, sample, spec, covariate, period, estimate,
#'   std_error, units, events.
main_text <- function() {
  map_dfr(c(rule = out_dir, alternative = alt_dir) |> set_names(c("rule", "alternative")),
          ~ read_alt(.x, "hazard_periods.csv"), .id = "ceiling") |>
    filter(.data$window == "extended", .data$spec %in% names(SPECS)) |>
    select(ceiling, sample, spec, covariate, period, estimate, std_error, units, at_risk, events)
}

#' The tests of October against November under the two ceilings
tests <- function() {
  map_dfr(c(rule = out_dir, alternative = alt_dir) |> set_names(c("rule", "alternative")),
          ~ read_alt(.x, "hazard_periods_tests.csv"), .id = "ceiling") |>
    select(ceiling, sample, covariate, difference, std_error, statistic, p_value)
}

#' The Cox model and the price-level regression under the two ceilings
appendix_models <- function() {
  map_dfr(c(rule = out_dir, alternative = alt_dir) |> set_names(c("rule", "alternative")),
          ~ read_alt(.x, "station_models.csv"), .id = "ceiling") |>
    filter(.data$model == "base", .data$set %in% c("duration_cox", "price_lpm"),
           .data$sample %in% c("all", "non_announcing"), .data$term %in% KEY) |>
    select(ceiling, window, set, sample, covariate = term, estimate, std_error, units, events)
}

#' The tables in markdown
#'
#' @param main From [main_text()].
#' @param tests From [tests()].
#' @param appendix From [appendix_models()].
#' @return A character scalar.
tables_markdown <- function(main, tests, appendix) {
  wide <- main |>
    mutate(cell = cell(.data$estimate, .data$std_error)) |>
    select(ceiling, sample, spec, covariate, period, cell) |>
    pivot_wider(names_from = period, values_from = cell) |>
    mutate(covariate = unname(LABELS[.data$covariate]), ceiling = unname(LABELS[.data$ceiling]),
           sample = unname(LABELS[.data$sample]), spec = unname(SPECS[.data$spec])) |>
    select(sample, spec, covariate, ceiling, any_of(c("all", "oct", "nov")))
  # a fit with one coefficient per period has a row per period: its
  # units are those of the fit and its events the sum over the periods
  used <- main |>
    filter(.data$covariate == "pre_gap_10c") |>  # one row per fit and period
    group_by(sample, spec, ceiling) |>
    summarise(units = first(.data$units), events = sum(.data$events), .groups = "drop") |>
    mutate(cell = paste0(format(.data$units, big.mark = ","), " units, ",
                         format(.data$events, big.mark = ","), " events"),
           sample = unname(LABELS[.data$sample]), spec = unname(SPECS[.data$spec]),
           ceiling = unname(LABELS[.data$ceiling])) |>
    select(sample, spec, ceiling, cell) |>
    pivot_wider(names_from = ceiling, values_from = cell)
  t <- tests |>
    filter(.data$covariate != "joint") |>
    mutate(cell = sprintf("%.3f (%.3f), p %s", .data$difference, .data$std_error,
                          format.pval(.data$p_value, digits = 2, eps = 1e-300)),
           covariate = unname(LABELS[.data$covariate]), ceiling = unname(LABELS[.data$ceiling]),
           sample = unname(LABELS[.data$sample])) |>
    select(sample, covariate, ceiling, cell) |>
    pivot_wider(names_from = ceiling, values_from = cell)
  a <- appendix |>
    mutate(cell = cell(.data$estimate, .data$std_error),
           covariate = unname(LABELS[.data$covariate]), ceiling = unname(LABELS[.data$ceiling]),
           sample = unname(LABELS[.data$sample]), set = unname(LABELS[.data$set]),
           window = unname(WINDOW_LABELS[.data$window])) |>
    select(window, set, sample, covariate, ceiling, cell) |>
    pivot_wider(names_from = ceiling, values_from = cell)
  renames <- set_names(c("all", "oct", "nov"), c("Extended window", "October", "November"))
  names(wide)[names(wide) %in% names(renames)] <- renames[names(wide)[names(wide) %in% names(renames)]]
  paste(
    "## 1. The model of the main text under the two ceilings: estimate (standard error)",
    "", md(c("Sample", "Specification", "Covariate", "Ceiling", setdiff(names(wide), c("sample", "spec", "covariate", "ceiling"))),
           rows_of(wide)),
    "", md(c("Sample", "Specification", "Rule (2.261)", "Alternative (2.250)"), rows_of(used)),
    "", "## 2. October minus November, under the two ceilings: difference (standard error), p-value",
    "", md(c("Sample", "Covariate", "Rule (2.261)", "Alternative (2.250)"), rows_of(t)),
    "", paste("## 3. The Cox model and the price-level regression of the appendix under the two ceilings",
              "(Cox: log hazard ratio; price level: adoption as a share, a coefficient times 100 is in points)"),
    "", md(c("Window", "Model", "Sample", "Covariate", "Rule (2.261)", "Alternative (2.250)"), rows_of(a)),
    "", sep = "\n")
}

main <- function() {
  main <- main_text()
  tests <- tests()
  appendix <- appendix_models()
  write.csv(bind_rows(main, tests, appendix), file.path(facts, "w6_diesel_alternative.csv"),
            row.names = FALSE)
  text <- tables_markdown(main, tests, appendix)
  writeLines(text, file.path(facts, "w6_diesel_alternative.md"))
  cat(text, sep = "\n")
}

if (sys.nframe() == 0L) main()
