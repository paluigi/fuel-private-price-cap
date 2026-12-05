# Brent model of the no-cap price: the appendix box of the revised paper,
# kept next to the cross-country estimates of D13 to show the error of a
# single cost driver.
#
# The log-log ARDL of the second version on the pooled series of every
# price: ln(net price) on its own lags and on lags of ln(Brent, euro per
# barrel), estimated from 1 January to 27 September 2026, order chosen by
# BIC with at least seven oil lags, projected over the actual path of
# Brent. The machinery (lag construction, fit, order selection) is the one
# of R/analysis_ardl.R, which is sourced without being run. Two changes:
# the projection is corrected for the reversion of the logarithm
# (exp(mean + variance / 2)), and its error over a horizon equal to the
# projection's is read from a backtest made before the cap (fit to
# 23 August, 34 days projected from 24 August to 26 September): root mean
# square error and mean bias, next to a random walk.
#
# A gap is the actual gross price minus the no-cap gross price, in cents
# per litre: a negative gap is a price below the no-cap path.
#
# Inputs (results folder): tables/fuel_daily_prices.csv (series `all`),
#          tables/excise_daily.csv, tables/oil_fx_daily_ffill.csv
# Outputs (results folder): tables/brent_box_daily.csv
#                           tables/brent_box_summary.csv
#                           tables/brent_box_backtest.csv
#                           brent_box.txt
#
# Usage (cwd: adoption/):   Rscript R/brent_box.R
# FUEL_OUTPUT redirects the results folder.

Sys.setenv(ARDL_SKIP_MAIN = "1")
source("R/analysis_ardl.R")  # machinery and constants; main() is not run

out_dir <- Sys.getenv("FUEL_OUTPUT", "output")
tables <- file.path(out_dir, "tables")
CAP <- as.Date("2026-09-28")
HEADLINE_END <- as.Date("2026-10-31")
LAST <- as.Date("2026-11-30")
# backtest: fit to BT_FIT_TO, project BT_N_AHEAD days from the day after
BT_FIT_TO <- as.Date("2026-08-23")
BT_N_AHEAD <- as.integer(HEADLINE_END - CAP) + 1L  # the length of the headline window
REFERENCE_DAYS <- as.Date(c("2026-10-01", "2026-10-11", "2026-10-21",
                            "2026-11-01", "2026-11-11", "2026-11-21"))
FUEL_LABEL <- c(Benzina = "petrol", Gasolio = "diesel")

#' Daily panel of one fuel: net price, its logarithm and the logarithm of
#' Brent, from FIT_FROM on
fuel_panel <- function(prices, oil, registry_fuel) {
  d <- prices[fuel_name == registry_fuel & series == "all" & date >= FIT_FROM]
  d <- oil[d, .(date, mean_net, brent_eur), on = "date", nomatch = 0L]
  setorder(d, date)
  d[, `:=`(y = log(mean_net), x = log(brent_eur))]
  d[]
}

#' Deterministic projection of the logarithm over a given path of x,
#' on the model's own projected lags
#' @param obj fit of `fit_ardl()`
#' @param hist_y the logarithm of the net price up to the fit end
#' @param x_path the full path of the logarithm of Brent (history and
#'   future)
#' @param n_ahead number of days projected
project_path <- function(obj, hist_y, x_path, n_ahead) {
  k <- coefs(obj)
  p <- obj$p
  q <- obj$q
  idx0 <- length(hist_y)
  stopifnot(length(x_path) >= idx0 + n_ahead, idx0 >= max(p, q, 1))
  projected <- hist_y
  for (h in seq_len(n_ahead)) {
    t <- idx0 + h
    value <- k$a + k$th0 * x_path[t]
    if (p > 0) for (i in seq_len(p)) value <- value + k$phi[i] * projected[t - i]
    if (q > 0) for (j in seq_len(q)) value <- value + k$th[j] * x_path[t - j]
    projected[t] <- value
  }
  projected[(idx0 + 1):(idx0 + n_ahead)]
}

#' Fit the model up to a date and project the days after it
#' @param d panel of `fuel_panel()`
#' @param fit_to last day of the estimation
#' @param n_ahead days projected after it
fit_and_project <- function(d, fit_to, n_ahead) {
  fit <- d[date <= fit_to]
  sel <- select_order(fit)
  obj <- fit_ardl(fit, sel$best_bic$p, sel$best_bic$q)
  log_path <- project_path(obj, fit$y, d$x, n_ahead)
  # exp of a forecast of the logarithm understates the level: correct for
  # half the residual variance
  net <- exp(log_path + sigma(obj$fit)^2 / 2)
  window_ <- d[date > fit_to][seq_len(n_ahead)]
  list(
    obj = obj, p = sel$best_bic$p, q = sel$best_bic$q,
    table = data.table(date = window_$date, actual_net = window_$mean_net, nocap_net = net)
  )
}

#' Statistics of a daily gap path, in the definitions of D13
gap_statistics <- function(gap, dates) {
  days <- seq(CAP, HEADLINE_END, by = "day")
  weeks <- lapply(0:3, function(k) seq(CAP + 7 * k, by = "day", length.out = 7))
  on_day <- function(day) gap[dates == day]
  c(
    H1 = mean(gap[dates %in% days]),
    H2 = mean(vapply(weeks, function(w) mean(gap[dates %in% w]), numeric(1))),
    H3 = mean(gap),
    setNames(vapply(REFERENCE_DAYS, on_day, numeric(1)), format(REFERENCE_DAYS))
  )
}

#' The box for one fuel
brent_box_fuel <- function(prices, oil, excise, registry_fuel) {
  label <- FUEL_LABEL[[registry_fuel]]
  d <- fuel_panel(prices, oil, registry_fuel)
  # backtest before the cap, over the length of the headline window
  bt <- fit_and_project(d, BT_FIT_TO, BT_N_AHEAD)
  rw <- rep(bt$obj$lag$y[nrow(bt$obj$lag)], BT_N_AHEAD)  # random walk: last fitted log
  bt$table[, rw_net := exp(rw)]
  bt$table[, `:=`(
    err_cpl = (actual_net - nocap_net) * VAT * 100,
    err_rw_cpl = (actual_net - rw_net) * VAT * 100
  )]
  # the projection from the cap date
  proj <- fit_and_project(d, FIT_TO, as.integer(LAST - CAP + 1))
  excise_day <- excise[fuel == registry_fuel, .(date, excise)]
  daily <- excise_day[proj$table, on = "date"]
  daily[, `:=`(
    fuel = label,
    actual_gross = (actual_net + excise) * VAT,
    nocap_gross = (nocap_net + excise) * VAT
  )]
  daily[, gap := (actual_gross - nocap_gross) * 100]
  daily <- daily[, .(fuel, date, actual_gross, nocap_gross, gap)]
  stats <- gap_statistics(daily$gap, daily$date)
  bias <- mean(bt$table$err_cpl)
  summary_ <- data.table(
    fuel = label,
    p = proj$p, q = proj$q, n_fit = nrow(proj$obj$lag),
    long_run_elasticity = long_run(proj$obj),
    backtest_rmse = sqrt(mean(bt$table$err_cpl^2)),
    backtest_rmse_rw = sqrt(mean(bt$table$err_rw_cpl^2)),
    backtest_bias = bias,
    H1 = stats[["H1"]], H1_bias_adjusted = stats[["H1"]] - bias, H2 = stats[["H2"]],
    H3 = stats[["H3"]],
    gap_oct01 = stats[["2026-10-01"]], gap_oct11 = stats[["2026-10-11"]],
    gap_oct21 = stats[["2026-10-21"]], gap_nov01 = stats[["2026-11-01"]],
    gap_nov11 = stats[["2026-11-11"]], gap_nov21 = stats[["2026-11-21"]]
  )
  bt$table[, fuel := label]
  list(daily = daily, summary = summary_, backtest = bt$table, fit = proj$obj)
}

main <- function() {
  prices <- fread(file.path(tables, "fuel_daily_prices.csv"),
                  select = c("date", "fuel", "series", "mean_net"))
  setnames(prices, "fuel", "fuel_name")
  oil <- fread(file.path(tables, "oil_fx_daily_ffill.csv"), select = c("date", "brent_eur"))
  excise <- fread(file.path(tables, "excise_daily.csv"))
  boxes <- lapply(c("Benzina", "Gasolio"), brent_box_fuel,
                  prices = prices, oil = oil, excise = excise)
  names(boxes) <- FUEL_LABEL[c("Benzina", "Gasolio")]
  summary_ <- rbindlist(lapply(boxes, `[[`, "summary"))
  daily <- rbindlist(lapply(boxes, `[[`, "daily"))
  backtest <- rbindlist(lapply(boxes, `[[`, "backtest"))

  fwrite(daily, file.path(tables, "brent_box_daily.csv"))
  fwrite(summary_, file.path(tables, "brent_box_summary.csv"))
  fwrite(backtest, file.path(tables, "brent_box_backtest.csv"))
  sink(file.path(out_dir, "brent_box.txt"))
  on.exit(sink())
  cat("Brent model on the pooled series (appendix box). Gaps in cents per litre,",
      "actual minus no-cap price.\n\n")
  print(summary_, digits = 4)
  last_quote <- oil[fread(file.path(tables, "oil_fx_daily.csv"))[, .(date)], on = "date", nomatch = 0L,
                    max(date)]
  cat("\nlast day with a Brent quote:", format(last_quote),
      "(later days carry the last quote in the calendar file)\n")
}

if (sys.nframe() == 0L) main()
