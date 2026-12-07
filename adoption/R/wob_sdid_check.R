# Check of R/wob_sdid.R against the authors' package `synthdid`.
#
# The package is not a dependency of the paper. When it is installed in a
# library of its own (see revision/reproduction_instructions.md), this
# script compares the own implementation with the package on random
# panels of the sizes the paper uses and on the package's California
# example, with and without the package's sparsification round. Without
# the package it prints that the check was not run and exits with status
# 3, so that it is never mistaken for a pass.
#
# Usage (cwd: adoption/):   Rscript R/wob_sdid_check.R
# Output: output/tables/wob_sdid_check.csv

lib <- Sys.getenv("SYNTHDID_LIB", "/tmp/Rlib_check")
out_csv <- file.path(Sys.getenv("FUEL_OUTPUT", "output"), "tables", "wob_sdid_check.csv")
if (!dir.exists(lib) || !nzchar(system.file(package = "synthdid", lib.loc = lib))) {
  cat("synthdid is not installed in", lib, ": the check was not run\n")
  quit(status = 3)
}
.libPaths(c(lib, "~/Rlibs", .libPaths()))

source("R/wob_sdid.R")

#' Compare the own estimate with the package's on one panel
#' @param Y,N0,T0 the panel (donors first, treated unit last)
#' @param label name of the panel in the output
#' @return one row: the two estimates without and with the sparsification
#'   round and their differences
compare <- function(Y, N0, T0, label) {
  plain <- synthdid::synthdid_estimate(Y, N0, T0, sparsify = NULL)
  sparse <- synthdid::synthdid_estimate(Y, N0, T0)
  own_plain <- sdid_estimate(Y, N0, T0)$estimate
  own_sparse <- sdid_estimate(Y, N0, T0, sparsify = TRUE)$estimate
  data.frame(
    panel = label, N0 = N0, T0 = T0, T1 = ncol(Y) - T0,
    package = as.numeric(plain), own = own_plain,
    diff = own_plain - as.numeric(plain),
    package_sparsified = as.numeric(sparse), own_sparsified = own_sparse,
    diff_sparsified = own_sparse - as.numeric(sparse)
  )
}

set.seed(20260928)
rows <- list()
# random panels with a factor structure and a treatment effect, in the
# shapes of the paper: 5 or 18 donors, 5, 8 or 11 pre weeks, 5 to 10 post
# weeks; the outcomes are net prices in euro per litre (about 0.5 to 1.1)
for (n0 in c(5, 18)) {
  for (t0 in c(5, 8, 11)) {
    for (t1 in c(5, 9, 10)) {
      periods <- t0 + t1
      common <- 0.8 + 0.1 * sin(seq_len(periods) / 3) + rnorm(periods, sd = 0.01)
      unit <- rnorm(n0 + 1, sd = 0.05)
      Y <- matrix(rep(unit, each = periods) + rep(common, times = n0 + 1),
                  nrow = n0 + 1, byrow = FALSE) + matrix(rnorm((n0 + 1) * periods, sd = 0.005),
                                                         nrow = n0 + 1)
      Y[n0 + 1, (t0 + 1):periods] <- Y[n0 + 1, (t0 + 1):periods] - 0.08
      rows[[length(rows) + 1]] <- compare(Y, n0, t0, sprintf("random N0=%d T0=%d T1=%d", n0, t0, t1))
    }
  }
}
# the package's own example: California's tobacco sales
data("california_prop99", package = "synthdid", lib.loc = lib)
setup <- synthdid::panel.matrices(california_prop99)
rows[[length(rows) + 1]] <- compare(setup$Y, setup$N0, setup$T0, "california_prop99")

check <- do.call(rbind, rows)
dir.create(dirname(out_csv), showWarnings = FALSE, recursive = TRUE)
write.csv(check, out_csv, row.names = FALSE)
print(check, digits = 10)
worst <- max(abs(c(check$diff, check$diff_sparsified)))
cat(sprintf("\nlargest absolute difference over %d panels: %.2e\n", nrow(check), worst))
quit(status = if (worst < 1e-8) 0 else 1)
