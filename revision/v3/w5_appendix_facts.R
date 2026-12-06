# Appendix facts of the station level (W5 of the revision plan): two
# descriptive tables generated from the outputs.
#
# 1. Served minus self-service: the difference of the mean prices by week
#    and station type, before the cap and under it, from the daily series
#    (series self_road, served_road, self_motorway, served_motorway).
# 2. Operator proxy: for each brand group, the operator with the most
#    stations under the banner marks the company-owned stations and the
#    other operators of the banner are dealers (the proxy of the W5 notes,
#    point 9). For every brand group: the share of the stations that have
#    adopted by a day of the cap (first price below the cutoff on or
#    before it), company-owned against dealers, on the extended window.
#
# Inputs (results folder): tables/fuel_daily_prices.csv,
#     tables/survival_input_extended.csv, tables/station_groups.csv
# Outputs: revision/v3/facts/w5_served_margin.csv,
#     revision/v3/facts/w5_operator_proxy.csv
#
# Usage (cwd: adoption/):   Rscript ../revision/v3/w5_appendix_facts.R

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
})

CAP <- as.Date("2026-09-28")
DAYS <- c(0, 1, 3, 7, 14, 28)
FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")
out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
facts <- "../revision/v3/facts"

#' The weekly difference of the mean gross price, served minus self-service
served_margin <- function() {
  read.csv(file.path(tables, "fuel_daily_prices.csv"), colClasses = c(date = "Date")) |>
    filter(.data$date >= CAP - 7,
           .data$series %in% c("self_road", "served_road", "self_motorway",
                               "served_motorway")) |>
    mutate(fuel = unname(FUEL_LABEL[.data$fuel]),
           type = if_else(grepl("motorway", .data$series), "motorway", "road"),
           service = if_else(grepl("served", .data$series), "served", "self"),
           week = .data$date - (as.integer(format(.data$date, "%u")) - 1)) |>
    group_by(week, fuel, type, service) |>
    summarise(mean_gross = mean(.data$mean_gross), .groups = "drop") |>
    pivot_wider(names_from = service, values_from = mean_gross) |>
    mutate(margin_cl = 100 * (.data$served - .data$self)) |>
    select(week, fuel, type, margin_cl) |>
    arrange(fuel, type, week)
}

#' The operator with the most stations under each banner
top_operators <- function(stations) {
  stations |>
    distinct(id_impianto, brand, gestore) |>
    count(brand, gestore) |>
    group_by(.data$brand) |>
    slice_max(n, n = 1, with_ties = FALSE) |>
    ungroup() |>
    rename(top_operator = gestore, top_stations = n)
}

#' The share of the stations that have adopted by each day, company-owned
#' against dealers, for each brand group
operator_proxy <- function() {
  stations <- read.csv(file.path(tables, "survival_input_extended.csv"),
                       na.strings = c("", "NA")) |>
    inner_join(read.csv(file.path(tables, "station_groups.csv")), by = "id_impianto") |>
    mutate(fuel = unname(FUEL_LABEL[.data$fuel]))
  typed <- stations |>
    inner_join(top_operators(stations), by = "brand") |>
    mutate(operator_type = if_else(.data$gestore == .data$top_operator,
                                   "company-owned", "dealer"))
  map_dfr(DAYS, function(d) {
    typed |>
      group_by(brand, operator_type, fuel) |>
      summarise(
        stations = n(),
        adopted = mean(!is.na(.data$days_to_adopt) & .data$days_to_adopt <= d),
        .groups = "drop"
      ) |>
      mutate(day = d)
  }) |>
    pivot_wider(names_from = day, values_from = adopted, names_prefix = "day_") |>
    left_join(typed |> distinct(brand, operator_type, top_operator, top_stations),
              by = c("brand", "operator_type")) |>
    arrange(fuel, brand, operator_type)
}

main <- function() {
  margin <- served_margin()
  write.csv(margin, file.path(facts, "w5_served_margin.csv"), row.names = FALSE)
  cat("== served minus self-service, cents per litre, by week ==\n")
  print(as.data.frame(margin) |> transform(margin_cl = round(margin_cl, 2)),
        row.names = FALSE)
  proxy <- operator_proxy()
  write.csv(proxy, file.path(facts, "w5_operator_proxy.csv"), row.names = FALSE)
  cat("\n== operator proxy: share of the stations that have adopted by the day ==\n")
  print(as.data.frame(proxy) |> mutate(across(starts_with("day_"), ~ round(.x, 3))),
        row.names = FALSE)
}

if (sys.nframe() == 0L) main()
