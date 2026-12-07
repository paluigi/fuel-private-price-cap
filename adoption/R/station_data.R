# The data of the station-level models, shared by the scripts that
# estimate them (adoption/R/station_models.R, hazard_periods.R and the
# checks of revision/v3/w6_station_checks.R).
#
# The models are estimated on roadside stations only (D15, point 2): a
# station is roadside or motorway by the type of its latest registry
# snapshot. A unit is a station and a fuel on self-service prices;
# adoption is the first day from 28 September with a price strictly
# below the cutoff of the day.
#
# This file defines constants and functions only. Source it from the
# results folder (cwd: adoption/), after `out_dir` and `tables` are set:
#   out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
#   tables <- file.path(out_dir, "tables")
#   source("R/station_data.R")
#
# Inputs (results folder): tables/station_definitions.csv,
#     tables/station_groups.csv, tables/survival_input*.csv,
#     tables/adoption_person_period*.csv

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(data.table)
  library(dplyr)
})

ROADSIDE <- "Stradale"  # tipo_impianto of a roadside station
FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")
WINDOWS <- c(headline = "", extended = "_extended")
WINDOW_LABELS <- c(headline = "28 September to 31 October",
                   extended = "28 September to 30 November")
BRANDS <- c("Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands")
COVARIATES <- c("pre_gap_10c", "nn_dist_km", "cap_dist_km_d0", "pop_1000", "chain_10")
SCALE <- list(pre_gap_10c = 0.10, pop_1000 = 1000, chain_10 = 10)  # units of the data

#' The definitions of the config and the brand group, flags and type of
#' every station
#'
#' @return A list: `white_pump` (the registry's name of an unbranded
#'   station), `announcing` (the announcing brands) and `groups` (one row
#'   per station: banner, type, brand group, flags).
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

#' The samples of the models, each as an expression to filter the data
#' with: every roadside station; the stations outside the announcing
#' brands; the stations outside Eni; the white pumps
#'
#' @param definitions The definitions, from [read_definitions()].
#' @return A named list of quosures, to unquote with `!!` in a filter.
samples_of <- function(definitions) {
  announcing <- definitions$announcing
  list(
    all = quo(TRUE),
    non_announcing = quo(!brand %in% announcing),
    excluding_eni = quo(brand != "Eni"),
    white_pumps = quo(white_pump)
  )
}

#' The labels of the samples
SAMPLE_LABELS <- c(all = "All roadside stations",
                   non_announcing = "Outside the announcing brands",
                   excluding_eni = "Outside Eni", white_pumps = "White pumps")

#' The station data of a window (one row per station and fuel) with the
#' brand group and the covariates on the scales of the models, roadside
#' stations with a region
#'
#' @param suffix "" for the headline window, "_extended" for the extended
#'   window.
#' @param definitions The definitions, from [read_definitions()].
#' @return A tibble: the survival input of the window with `fuel`
#'   (petrol, diesel), `brand` (a factor), `adopted`, `event` and the
#'   covariates `pre_gap_10c` (gap before the cap, per 10 c/l),
#'   `pop_1000` (population of the cell, per 1,000) and `chain_10`
#'   (stations of the operator, per 10).
read_survival <- function(suffix, definitions) {
  fread(file.path(tables, paste0("survival_input", suffix, ".csv")),
        na.strings = c("", "NA")) |>
    as_tibble() |>
    inner_join(definitions$groups, by = "id_impianto", suffix = c("", ".group")) |>
    mutate(
      fuel = unname(FUEL_LABEL[fuel]),
      brand = factor(brand, levels = BRANDS),
      adopted = as.integer(tolower(as.character(adopted)) == "true"),
      pre_gap_10c = pre_gap_vs_cap / SCALE$pre_gap_10c,
      pop_1000 = pop_cell / SCALE$pop_1000,
      chain_10 = n_stations_gestore / SCALE$chain_10,
      regione = na_if(regione, "")
    ) |>
    filter(!is.na(regione), tipo_impianto == ROADSIDE)
}

#' The person-period data of a window (one row per station, fuel and day
#' at risk) with the brand group, roadside stations with a region
#'
#' @param suffix "" for the headline window, "_extended" for the extended
#'   window.
#' @param definitions The definitions, from [read_definitions()].
#' @return A tibble: the person-period input of the window with `fuel`,
#'   `brand` (a factor), `regione` and `day` (an integer; day 0 is
#'   28 September).
read_person_period <- function(suffix, definitions) {
  fread(file.path(tables, paste0("adoption_person_period", suffix, ".csv")),
        na.strings = c("", "NA")) |>
    as_tibble() |>
    inner_join(definitions$groups, by = "id_impianto", suffix = c("", ".group")) |>
    mutate(
      fuel = unname(FUEL_LABEL[fuel]),
      brand = factor(brand, levels = BRANDS),
      regione = na_if(regione, ""),
      day = as.integer(day)
    ) |>
    filter(!is.na(regione), tipo_impianto == ROADSIDE)
}
