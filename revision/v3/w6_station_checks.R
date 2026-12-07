# Two checks of the station-level models on the sample of the paper
# (roadside stations, D15 point 2), on both windows. They succeed
# revision/v3/w5_ph_check.R, which documents the check made at Gate D on
# every station.
#
# 1. The units: how many a window holds, how many the models leave out
#    and why (motorway stations, no region, a null covariate), with the
#    units that adopted by the end of the window.
# 2. The proportional-hazards assumption of the Cox model of the
#    appendix: cox.zph (scaled Schoenfeld residuals, "km" transform) on
#    the model without brand fixed effects, for every sample and window.
#
# Inputs: those of adoption/R/station_data.R; tables/station_models.csv.
# Outputs: revision/v3/facts/w6_units.csv, w6_cox_ph.csv,
#     w6_station_checks.md
#
# Usage (cwd: adoption/):   Rscript ../revision/v3/w6_station_checks.R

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
facts <- "../revision/v3/facts"
source("R/station_data.R")

MOTORWAY <- "Autostradale"
#' The variables of the models whose missing value leaves a unit out
MODEL_VARIABLES <- c("pre_gap_vs_cap", "nn_dist_km", "cap_dist_km_d0", "pop_cell",
                     "n_stations_gestore", "tipo_impianto", "brand")
REASONS <- c(
  file = "Units in the input file (roadside and motorway stations)",
  motorway = "Motorway stations, left out by the models",
  region = "Roadside stations without a region, left out by the models",
  covariate = "Roadside stations with a null covariate, left out by the models",
  gap = "Of which: no price in the week before the cap",
  day0 = "Of which: no station below the cutoff within 50 km on the first day",
  used = "Units the models use"
)
PH_SAMPLES <- c("all", "non_announcing", "white_pumps")

#' A markdown table: a header row, a rule, one row per element of `rows`
md <- function(header, rows) {
  line <- function(x) paste0("| ", paste(x, collapse = " | "), " |")
  paste(c(line(header), line(rep("---", length(header))), map(rows, line)),
        collapse = "\n")
}
count <- function(x) format(x, big.mark = ",", trim = TRUE, scientific = FALSE)

# 1 ------------------------------------------------------------------ #
#' The units of a window by what the models do of them
#'
#' @param window `headline` or `extended`.
#' @param definitions The definitions, from [read_definitions()].
#' @return A tibble: a row per reason, with the units and the units that
#'   adopted by the end of the window.
units_check <- function(window, definitions) {
  raw <- fread(file.path(tables, paste0("survival_input", WINDOWS[[window]], ".csv")),
               na.strings = c("", "NA")) |>
    as_tibble() |>
    mutate(adopted = tolower(as.character(adopted)) %in% "true")
  joined <- inner_join(raw, definitions$groups, by = "id_impianto")
  roadside <- filter(joined, .data$tipo_impianto == ROADSIDE)
  with_region <- filter(roadside, !is.na(regione))
  complete <- filter(with_region, stats::complete.cases(with_region[MODEL_VARIABLES]))
  tibble(
    window = window,
    reason = names(REASONS),
    units = c(nrow(raw), sum(joined$tipo_impianto == MOTORWAY), nrow(roadside) - nrow(with_region),
              nrow(with_region) - nrow(complete), sum(is.na(with_region$pre_gap_vs_cap)),
              sum(is.na(with_region$cap_dist_km_d0)), nrow(complete)),
    adopted = c(sum(raw$adopted), sum(joined$adopted[joined$tipo_impianto == MOTORWAY]),
                sum(roadside$adopted) - sum(with_region$adopted),
                sum(with_region$adopted) - sum(complete$adopted),
                sum(with_region$adopted[is.na(with_region$pre_gap_vs_cap)]),
                sum(with_region$adopted[is.na(with_region$cap_dist_km_d0)]),
                sum(complete$adopted))
  )
}

# 2 ------------------------------------------------------------------ #
#' The test of the proportional-hazards assumption of the Cox model, one
#' row per covariate
#'
#' @param d The station data of a window and sample.
#' @param window,sample Labels of the fit.
#' @return A tibble: the chi-squared, the degrees of freedom and the
#'   p-value per covariate (`GLOBAL`: all together).
ph_test <- function(d, window, sample) {
  fit <- coxph(reformulate(c(COVARIATES, "fuel"), "Surv(duration, event)"), data = d,
               ties = "efron", cluster = gestore)
  z <- cox.zph(fit, transform = "km")$table
  tibble(window = window, sample = sample, term = rownames(z),
         chisq = z[, 1], df = z[, 2], p = z[, 3])
}

#' The tables in markdown
#'
#' @param units The units of both windows.
#' @param ph The tests of both windows.
#' @return A character scalar.
tables_markdown <- function(units, ph) {
  u <- units |>
    group_by(.data$window) |>
    mutate(share = sprintf("%.2f", 100 * .data$units / first(.data$units)), .before = 1) |>
    ungroup() |>
    mutate(cell = paste0(count(.data$units), " (", .data$share, "%); ", count(.data$adopted),
                         " adopted"),
           reason = unname(REASONS[.data$reason])) |>
    select(reason, window, cell) |>
    pivot_wider(names_from = window, values_from = cell) |>
    arrange(match(.data$reason, unname(REASONS)))
  rows <- map(seq_len(nrow(u)), function(i) unname(unlist(u[i, ], use.names = FALSE)))
  z <- ph |>
    mutate(cell = trimws(format.pval(.data$p, digits = 2, eps = 1e-300)),
           sample = unname(SAMPLE_LABELS[.data$sample]),
           window = paste0(WINDOW_LABELS[.data$window], " (", .data$window, ")")) |>
    select(window, sample, term, cell) |>
    pivot_wider(names_from = term, values_from = cell) |>
    arrange(.data$window, .data$sample)
  paste(
    "## 1. The units of the station-level models: units (share of the input file); units adopted by the end of the window",
    "", md(c("Units (a station and a fuel)", WINDOW_LABELS), rows),
    "", "The models use the roadside stations with a region and every covariate. The rows that start with \"Of which\" are counted among the roadside stations with a region and overlap.",
    "", "## 2. Test of the proportional-hazards assumption of the Cox model (p-values; GLOBAL: all covariates together)",
    "", md(c("Window", "Sample", setdiff(names(z), c("window", "sample"))),
          map(seq_len(nrow(z)), function(i) unname(unlist(z[i, ], use.names = FALSE)))),
    "", "cox.zph on the Cox model without brand fixed effects, standard errors clustered by operator. A small p-value rejects the assumption that a covariate multiplies the hazard by the same factor on every day of the window.",
    "", sep = "\n")
}

main <- function() {
  definitions <- read_definitions()
  samples <- samples_of(definitions)

  units <- map_dfr(names(WINDOWS), units_check, definitions = definitions)
  write.csv(units, file.path(facts, "w6_units.csv"), row.names = FALSE)
  cat("== Units of the models ==\n")
  print(as.data.frame(units), row.names = FALSE)

  ph <- map_dfr(names(WINDOWS), function(window) {
    d <- read_survival(WINDOWS[[window]], definitions)
    map_dfr(PH_SAMPLES, function(sample) {
      ph_test(filter(d, !!samples[[sample]]) |> droplevels(), window, sample)
    })
  })
  write.csv(ph, file.path(facts, "w6_cox_ph.csv"), row.names = FALSE)
  cat("\n== Proportional-hazards test of the Cox model ==\n")
  show <- as.data.frame(ph) |> transform(chisq = signif(chisq, 3), p = signif(p, 3))
  print(show[order(show$window, show$sample, show$term), ], row.names = FALSE)

  writeLines(tables_markdown(units, ph), file.path(facts, "w6_station_checks.md"))
}

if (sys.nframe() == 0L) main()
