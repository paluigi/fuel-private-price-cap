# Gate B regression: the estimators of the second version on the compat slice.
#
# The compat slice is the design of the second version of the paper (the
# self-service prices of roadside stations, extracts to 5 November 2026,
# its file layout), rebuilt from the re-extracted data by the builders
# with FUEL_COMPAT=1. It runs in the frozen tree revision/v3/frozen_gate_b/
# (README there): the builders, the estimators and the exhibit generators
# as they were on 5 December 2026, after the Gate B fixes. The scripts
# under adoption/ may change from then on without touching this
# regression; the checksums of the tree are verified before it runs.
# Every output is compared with the frozen baseline revision/v3/baseline_v2/.
#
# Usage (repository root):   Rscript revision/v3/gate_b_regression.R
# Logs: revision/v3/facts/w0b/compat/r/<step>.log; the script stops at the
# first step that fails.

script <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1])
root <- normalizePath(file.path(dirname(script), "..", ".."))
tree <- file.path(root, "revision", "v3", "frozen_gate_b")
logs <- file.path(root, "revision", "v3", "facts", "w0b", "compat")
dir.create(file.path(logs, "r"), recursive = TRUE, showWarnings = FALSE)
# files that differ from the baseline for a recorded reason (listed in
# revision/v3/facts/00_reproduce_v2.md)
allowed <- c("event_study_coefs.csv", "revision/threshold_boundary_counts.csv",
             "revision/price_endings_pre.csv", "revision/price_endings_post.csv",
             "tex/paper_tables.tex", "tex/paper_v2_appendix.tex",
             "tex/paper_v2_extra.tex", "tex/paper_v2_tables.tex")

# one step, run from `dir` (relative to the frozen tree) with the compat
# flag and without a redirected results folder; returns the exit status
step <- function(name, dir, ...) {
  command <- paste(c("cd", shQuote(file.path(tree, dir)), "&&", "env -u FUEL_OUTPUT FUEL_COMPAT=1", ...),
                   collapse = " ")
  log <- file.path(logs, "r", paste0(name, ".log"))
  t0 <- Sys.time()
  status <- system2("sh", c("-c", shQuote(command)), stdout = log, stderr = log)
  cat(sprintf("%-24s exit %d  (%.0f s)\n", name, status,
              as.numeric(difftime(Sys.time(), t0, units = "secs"))))
  if (status != 0) stop("step ", name, " failed: see ", log, call. = FALSE)
  invisible(status)
}

cat("Gate B regression on", format(Sys.Date()), "in revision/v3/frozen_gate_b\n")
# the frozen tree must be the one that was frozen
status <- system2("sh", c("-c", shQuote(paste(
  "cd", shQuote(tree), "&& sha256sum --check --quiet SHA256SUMS"))))
if (status != 0) stop("a file of revision/v3/frozen_gate_b differs from SHA256SUMS", call. = FALSE)
# the tree reads the repository's two data folders through links: the
# builders join the tree root to `data/` (prices, stations, taxes, the
# external downloads) and adoption/ to `data/` (anagrafica, grid, borders)
for (folder in c("", "adoption")) {
  link <- file.path(tree, folder, "data")
  if (file.exists(link) && !nzchar(Sys.readlink(link))) stop(link, " is not a link", call. = FALSE)
  if (!file.exists(link)) file.symlink(file.path(root, folder, "data"), link)
}
dir.create(file.path(tree, "revision"), showWarnings = FALSE)

# data builders
step("01_oil",              ".", "uv run python adoption/build_oil_series.py")
step("02_station_day",      ".", "uv run python adoption/build_station_day.py")
step("03_covariates",       ".", "uv run python adoption/build_station_covariates.py")
step("04_fuel_daily",       ".", "uv run python adoption/build_fuel_daily.py")
step("05_distances",        ".", "uv run python adoption/build_distances.py")
step("06_panel",            ".", "uv run python adoption/build_panel.py")
step("07_definitions",      ".", "uv run python adoption/build_definitions_series.py")
step("08_person_period",    ".", "uv run python adoption/build_person_period.py")
# econometrics
step("10_survival",         ".", "Rscript adoption/R/analysis_survival.R")
step("11_panel",            "adoption", "Rscript R/analysis_panel.R")
step("12_event_study",      "adoption", "uv run python revision_analysis.py")
step("13_revision_samples", "adoption", "Rscript R/revision_samples.R")
step("14_ardl",             "adoption", "Rscript R/analysis_ardl.R")
step("15_spec",             "adoption", "Rscript R/spec_robustness.R")
step("16_uncertainty",      "adoption", "Rscript R/uncertainty_ardl.R")
step("17_ecm_bounds",       "adoption", "Rscript R/ecm_bounds.R")
step("18_hazard",           "adoption", "Rscript R/analysis_hazard_discrete.R")
# decomposition and exhibits
step("19_decomposition",    "adoption", "uv run python -I analysis_decomposition.py")
step("20_figs_v2",          "adoption", "uv run python make_paper_v2_figs.py")
step("21_numbers",          "adoption", "uv run python -I make_numbers_tex.py")
step("22_tables",           "adoption", "uv run python make_tables.py")
step("23_v2_tables",        "adoption", "uv run python make_paper_v2_tables.py")

# comparison with the frozen baseline
log <- file.path(logs, "compare_baseline.log")
status <- system2("sh", c("-c", shQuote(paste(
  "cd", shQuote(root), "&& uv run python -I revision/v3/compare_baseline.py --live-root",
  shQuote(tree), paste(allowed, collapse = " ")))),
  stdout = log, stderr = log)
cat(sprintf("%-24s exit %d\n", "compare_baseline", status))
cat(tail(readLines(log), 1), "\n")
quit(status = status)
