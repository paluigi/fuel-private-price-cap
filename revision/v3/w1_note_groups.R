# The donor groups of the Weekly Oil Bulletin note of 30 November 2026 run
# through the estimators of adoption/R/wob_counterfactual.R, on the
# registry series of every price, to locate the difference between the
# note's figures and the pre-specified estimate of D13.
#
# The note's statistic is the mean gross gap of the four weeks of 28
# September to 25 October (H2 of D13), in cents per litre; its gaps are
# counted positive when Italy is below the path. Its groups (note, §5):
#   A  Estonia, Finland, Ireland, Lithuania, the Netherlands, Belgium,
#      Luxembourg (the main group; Estonia is out of the donors of D13 for
#      a petrol excise change on 5 October)
#   B  A without Belgium and Luxembourg
#   E  the 18 other euro-area countries (the all-countries panel of D13)
# The pre-cap periods of the note are not the ones of D13; every period of
# D13 (5, 8 and 11 weeks) and both datings are run.
#
# It changes nothing in the results folder.
#
# Usage (cwd: adoption/):   FUEL_OUTPUT=output/rebuild Rscript ../revision/v3/w1_note_groups.R
# Output: ../revision/v3/facts/w0b/w1_note_groups.csv

.libPaths(c("~/Rlibs", .libPaths()))
suppressPackageStartupMessages({
  library(dplyr)
  library(purrr)
})
source("R/wob_counterfactual.R")  # functions and constants; main() is not run

NOTE_GROUPS <- list(
  A = c("EE", "FI", "IE", "LT", "NL", "BE", "LU"),
  B = c("EE", "FI", "IE", "LT", "NL"),
  A_without_IE = c("EE", "FI", "LT", "NL", "BE", "LU"),
  E = DONORS$ALL
)
out_csv <- file.path("..", "revision", "v3", "facts", "w0b", "w1_note_groups.csv")

excise <- read.csv(file.path(tables, "excise_daily.csv"), colClasses = c(date = "Date")) |>
  mutate(fuel = unname(FUEL_LABEL[.data$fuel]))
italy <- read_italy("all", excise)
italy_wk <- list(A1 = italy_weekly(italy, "A1"), A2 = italy_weekly(italy, "A2"))
donor_prices <- read_donors()
mondays <- sort(unique(donor_prices$week))

cells <- tidyr::expand_grid(group = names(NOTE_GROUPS), estimator = c("E1", "E2"),
                            pre = names(PRE_WEEKS), dating = c("A1", "A2"))
rows <- pmap(cells, function(group, estimator, pre, dating) {
  cfg <- tibble(panel = "selected", estimator = estimator, pre = pre, dating = dating,
                donors = "P")
  map_dfr(FUELS, function(fuel) {
    effect <- weekly_effect(cfg, fuel, HEADLINE_END, italy_wk[[dating]], donor_prices,
                            mondays, countries = NOTE_GROUPS[[group]])
    tibble(group = group, estimator = estimator, pre = pre, dating = dating, fuel = fuel,
           H2 = -effect$effect_four_weeks, H1_weekly = -effect$effect_window)
  })
}) |> list_rbind()
dir.create(dirname(out_csv), showWarnings = FALSE, recursive = TRUE)
write.csv(rows, out_csv, row.names = FALSE)

print(rows |> group_by(group, estimator, fuel) |>
        summarise(across(c(H2, H1_weekly), list(min = min, max = max)), .groups = "drop") |>
        arrange(group, estimator, fuel), digits = 3, width = 200, row.names = FALSE)
cat("\nwrote", out_csv, "\n")
