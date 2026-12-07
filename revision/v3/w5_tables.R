# Historical script: the tables of the W5 memo as the author saw them at
# Gate D, on every station and with Eni, Q8 and Api-Ip as the announcing
# brands (commit e323c3a). The outputs it reads have since been computed
# again on the decisions of D15 (roadside stations only, Tamoil added);
# it is kept for the record and is not re-run. The tables of the paper
# are written by adoption/make_paper_tables.py.
#
# The tables of the W5 memo (the station level), printed as markdown from
# the outputs: revision/v3/facts/w5_memo_tables.md.
#
# 1. the units and events of every fit
# 2. the two sets side by side on the headline window: covariates
# 3. the same on the extended window
# 4. the brand groups in the price-level regression
# 5. the exposure regressions
# 6. company timing
# 7. the operator proxy
# 8. served minus self-service
#
# Inputs (results folder): tables/station_models.csv,
#     tables/exposure_results.csv, tables/company_timing.csv;
#     ../revision/v3/facts/w5_operator_proxy.csv, w5_served_margin.csv
#     (revision/v3/w5_appendix_facts.R)
#
# Usage (cwd: adoption/):   Rscript ../revision/v3/w5_tables.R

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
  library(tidyr)
})
Sys.setlocale("LC_TIME", "C")  # month names in English whatever the system locale

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
facts <- "../revision/v3/facts"

TERMS <- c(
  pre_gap_10c = "Gap to the cutoff before the cap (per 10 c/l)",
  nn_dist_km = "Distance to the nearest other station (km)",
  cap_dist_km_d0 = "Distance on day 0 to the nearest station below the cutoff (km)",
  pop_1000 = "Population of the cell (per 1,000)",
  chain_10 = "Stations of the operator (per 10)",
  motorwayTRUE = "Motorway station"
)
SETS <- c(duration_cox = "Cox", duration_hazard = "Hazard", price_lpm = "LPM")
SAMPLES <- c(all = "All stations", non_announcing = "Outside the announcing brands",
             excluding_eni = "Outside Eni", white_pumps = "White pumps")
BRANDS <- c("Eni", "Q8", "Api-Ip", "Tamoil", "Esso", "White pumps", "Other brands")
LAST_MONDAY <- as.Date("2026-10-26")

#' A markdown table: a header row, a rule, one row per element of `rows`
md <- function(header, rows) {
  line <- function(x) paste0("| ", paste(x, collapse = " | "), " |")
  paste(c(line(header), line(rep("---", length(header))), map_chr(rows, line)),
        collapse = "\n")
}

cell <- function(estimate, se, digits = 3) {
  ifelse(is.na(estimate), "",
         sprintf(paste0("%.", digits, "f (%.", digits, "f)"), estimate, se))
}

share <- function(x, digits = 0) {
  ifelse(is.na(x), "", paste0(round(100 * x, digits), "%"))
}

section <- function(title, table) paste0("## ", title, "\n\n", table, "\n")

read_table <- function(name) read.csv(file.path(tables, name), na.strings = c("", "NA"))

# 1 ------------------------------------------------------------------ #
units_table <- function(results) {
  x <- results |>
    filter(.data$model == "base") |>
    mutate(set = unname(SETS[.data$set]), sample = unname(SAMPLES[.data$sample])) |>
    distinct(window, set, sample, units, events)
  md(c("Window", "Set", "Sample", "Units", "Events"),
     pmap(list(x$window, x$set, x$sample, format(x$units, big.mark = ","),
               format(x$events, big.mark = ",")), c))
}

# 2 and 3 ----------------------------------------------------------- #
side_by_side <- function(results, window, samples) {
  columns <- as.vector(outer(SAMPLES[samples], unname(SETS), paste, sep = ", "))
  x <- results |>
    filter(.data$window == {{ window }}, .data$model == "base",
           .data$sample %in% samples, .data$term %in% names(TERMS)) |>
    mutate(column = paste(SAMPLES[.data$sample], SETS[.data$set], sep = ", "),
           value = cell(.data$estimate, .data$std_error)) |>
    select(term, column, value) |>
    pivot_wider(names_from = column, values_from = value) |>
    arrange(match(.data$term, names(TERMS)))
  for (column in setdiff(columns, names(x))) x[[column]] <- NA_character_
  rows <- map(seq_len(nrow(x)), function(i) {
    c(TERMS[[x$term[i]]], unlist(x[i, columns], use.names = FALSE))
  })
  md(c("Covariate", columns), rows)
}

# 4 ------------------------------------------------------------------ #
brands_table <- function(results) {
  fits <- results |>
    filter(.data$window == "headline", .data$set == "price_lpm", .data$model == "brand",
           .data$sample == "all")
  rows <- map(BRANDS, function(brand) {
    if (brand == "Eni") return(c(brand, "reference"))
    hit <- fits[fits$term == paste0("brand", brand), ]
    c(brand, if (nrow(hit) == 1) cell(hit$estimate, hit$std_error) else "")
  })
  md(c("Brand group", "Difference in the probability of adoption by 31 October"), rows)
}

# 5 ------------------------------------------------------------------ #
exposure_tables <- function(results) {
  results <- mutate(results, date = as.Date(.data$date))
  at <- function(frame, ...) filter(frame, .data$window == "headline", ...)
  base <- at(results, .data$sample == "non_announcing", .data$model == "base",
             .data$radius == "3", .data$cluster == "operator", .data$brand == "all",
             .data$outcome == "change") |>
    mutate(value = cell(.data$estimate, .data$std_error, 2)) |>
    select(date, fuel, value) |>
    pivot_wider(names_from = fuel, values_from = value) |>
    arrange(.data$date)
  t1 <- md(c("Day", "Petrol", "Diesel"),
           pmap(list(format(base$date, "%d %b"), base$petrol, base$diesel), c))
  alt <- at(results, .data$sample == "non_announcing", .data$date == LAST_MONDAY,
            .data$outcome == "change", .data$model != "by_brand") |>
    mutate(spec = paste0(.data$model, ", ", .data$radius, " km, clustered by ", .data$cluster)) |>
    select(spec, fuel, estimate, std_error) |>
    pivot_wider(names_from = fuel, values_from = c(estimate, std_error)) |>
    arrange(.data$spec)
  t2 <- md(c("Specification on 26 October", "Petrol", "Diesel"),
           pmap(list(alt$spec, cell(alt$estimate_petrol, alt$std_error_petrol, 2),
                     cell(alt$estimate_diesel, alt$std_error_diesel, 2)), c))
  by_brand <- at(results, .data$sample == "non_announcing", .data$model == "by_brand",
                 .data$outcome == "change", .data$date == LAST_MONDAY) |>
    select(brand, fuel, estimate, std_error) |>
    pivot_wider(names_from = fuel, values_from = c(estimate, std_error)) |>
    arrange(match(.data$brand, BRANDS))
  t3 <- md(c("Brand group on 26 October (3 km, by operator)", "Petrol", "Diesel"),
           pmap(list(by_brand$brand, cell(by_brand$estimate_petrol, by_brand$std_error_petrol, 2),
                     cell(by_brand$estimate_diesel, by_brand$std_error_diesel, 2)), c))
  paste(t1, t2, t3, sep = "\n\n")
}

# 6 ------------------------------------------------------------------ #
timing_table <- function(timing) {
  make <- function(fuel) {
    x <- timing |>
      filter(.data$stratum == "road", .data$fuel == .env$fuel) |>
      arrange(match(.data$brand, BRANDS))
    md(c(paste0(tools::toTitleCase(fuel), ", roadside: brand group"), "Days to a half",
         "Days to 9 in 10", "Day 0", "Day 1", "Day 3", "Day 7", "Day 14", "Day 28"),
       pmap(list(x$brand, x$days_to_half, x$days_to_ninety, share(x$day_0),
                 share(x$day_1), share(x$day_3), share(x$day_7), share(x$day_14),
                 share(x$day_28)), c))
  }
  paste(make("petrol"), make("diesel"), sep = "\n\n")
}

# 7 ------------------------------------------------------------------ #
proxy_table <- function(proxy) {
  x <- proxy |>
    select(brand, operator_type, fuel, stations, day_0, day_3, day_7, day_14, day_28) |>
    pivot_wider(names_from = fuel, values_from = c(stations, day_0, day_3, day_7, day_14,
                                                   day_28)) |>
    arrange(match(.data$brand, BRANDS), .data$operator_type != "company-owned")
  md(c("Brand group", "Operator", "Stations (petrol)", "Day 0", "Day 3", "Day 7",
       "Day 14", "Day 28", "Stations (diesel)", "Day 0", "Day 3", "Day 7", "Day 14",
       "Day 28"),
     pmap(list(x$brand, x$operator_type, x$stations_petrol, share(x$day_0_petrol),
               share(x$day_3_petrol), share(x$day_7_petrol), share(x$day_14_petrol),
               share(x$day_28_petrol), x$stations_diesel, share(x$day_0_diesel),
               share(x$day_3_diesel), share(x$day_7_diesel), share(x$day_14_diesel),
               share(x$day_28_diesel)), c))
}

# 8 ------------------------------------------------------------------ #
margin_table <- function(margin) {
  x <- margin |>
    filter(.data$type == "road") |>
    mutate(value = sprintf("%.1f", .data$margin_cl)) |>
    select(week, fuel, value) |>
    pivot_wider(names_from = fuel, values_from = value)
  md(c("Week (roadside stations)", "Petrol", "Diesel"),
     pmap(list(format(x$week, "%d %b"), x$petrol, x$diesel), c))
}

main <- function() {
  models <- read_table("station_models.csv")
  exposure <- read_table("exposure_results.csv")
  timing <- read_table("company_timing.csv")
  proxy <- read.csv(file.path(facts, "w5_operator_proxy.csv"))
  margin <- read.csv(file.path(facts, "w5_served_margin.csv")) |> mutate(week = as.Date(week))

  text <- c(
    section("1. The units and events of every fit (models without brand fixed effects)",
            units_table(models)), "",
    section("2. The two sets side by side, headline window (28 September to 31 October): estimate (standard error)",
            paste0(
              "Cox: log hazard ratio. Hazard: discrete-time logit hazard with day fixed ",
              "effects. LPM: probability of adoption by 31 October.\n\n",
              side_by_side(models, "headline", c("all", "non_announcing", "white_pumps"))
            )), "",
    section("3. The same on the extended window (28 September to 30 November)",
            side_by_side(models, "extended", c("all", "non_announcing"))), "",
    section("4. The brand groups in the price-level regression (headline window, all stations)",
            brands_table(models)), "",
    section("5. The exposure regressions (stations outside the announcing brands)",
            exposure_tables(exposure)), "",
    section("6. Company timing: share of the roadside stations below the cutoff",
            timing_table(timing)), "",
    section("7. Operator proxy: share of the stations that have adopted by the day",
            proxy_table(proxy)), "",
    section("8. Served minus self-service mean price, cents per litre",
            margin_table(margin)), ""
  )
  writeLines(text, file.path(facts, "w5_memo_tables.md"))
  cat(text, sep = "\n")
}

if (sys.nframe() == 0L) main()
