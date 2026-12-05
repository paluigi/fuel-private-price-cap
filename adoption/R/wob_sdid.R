# Synthetic difference-in-differences for one treated unit: Algorithm 1 of
# Arkhangelsky, Athey, Hirshberg, Imbens and Wager (2021).
#
# Own implementation, following the estimator of the authors' package
# `synthdid` (0.0.9): the same regularisation and the same two penalised
# least squares problems over the simplex, solved with the same
# Frank-Wolfe steps, so that the two agree to rounding (checked by
# R/wob_sdid_check.R where the package installs). The package's optional
# sparsification round is not part of Algorithm 1 and is not applied,
# except by `sparsify = TRUE`, which exists for that check only.
#
# Outcome matrix Y: rows 1..N0 the donors, the last row the treated unit;
# columns 1..T0 the pre-period, the others the post-period.
#
# Sourced by R/wob_counterfactual.R; base R only, nothing is run here.

#' Collapse an outcome matrix to (N0 + 1) x (T0 + 1): every donor's post
#' period is averaged, the treated unit keeps its pre-period path.
#' @param Y outcome matrix (donors first, treated unit last)
#' @param N0 number of donors
#' @param T0 number of pre-period columns
#' @return the collapsed matrix
collapse_form <- function(Y, N0, T0) {
  post <- (T0 + 1):ncol(Y)
  rbind(
    cbind(Y[1:N0, 1:T0, drop = FALSE], rowMeans(Y[1:N0, post, drop = FALSE])),
    c(colMeans(Y[N0 + 1, 1:T0, drop = FALSE]), mean(Y[N0 + 1, post]))
  )
}

#' One Frank-Wolfe step with exact line search towards the minimum over the
#' simplex of ||A x - b||^2 + eta ||x||^2
#' @param A design matrix
#' @param x current weights (on the simplex)
#' @param b target
#' @param eta ridge penalty
#' @return the next weights
fw_step <- function(A, x, b, eta) {
  ax <- A %*% x
  half_grad <- t(ax - b) %*% A + eta * x
  i <- which.min(half_grad)
  d_x <- -x
  d_x[i] <- 1 - x[i]
  if (all(d_x == 0)) return(x)
  d_err <- A[, i] - ax
  step <- -as.numeric(half_grad %*% d_x) / (sum(d_err^2) + eta * sum(d_x^2))
  x + min(1, max(0, step)) * d_x
}

#' Weights on the simplex minimising ||A w - b||^2 + n zeta^2 ||w||^2 with
#' an intercept (every column of the design is demeaned, which absorbs it)
#' @param M matrix whose last column is the target and whose other columns
#'   form the design
#' @param zeta regularisation parameter
#' @param max_iter fallback stopping criterion
#' @param min_decrease stops when the penalised error falls by less than
#'   its square between two steps
#' @param start starting weights (default: uniform)
#' @return a list: weights, iterations, penalised error
sc_weights_fw <- function(M, zeta, max_iter = 1e4, min_decrease = 1e-3, start = NULL) {
  n <- nrow(M)
  k <- ncol(M) - 1
  demeaned <- sweep(M, 2, colMeans(M))
  A <- demeaned[, 1:k, drop = FALSE]
  b <- demeaned[, k + 1]
  eta <- n * zeta^2
  w <- if (is.null(start)) rep(1 / k, k) else start
  vals <- rep(NA_real_, max_iter)
  t <- 0
  while (t < max_iter && (t < 2 || vals[t - 1] - vals[t] > min_decrease^2)) {
    t <- t + 1
    w <- fw_step(A, w, b, eta)
    err <- A %*% w - b
    vals[t] <- zeta^2 * sum(w^2) + sum(err^2) / n
  }
  list(w = as.numeric(w), iterations = t, value = vals[t])
}

#' The weights of one of the two problems, as the package computes them
#' @param M design and target (last column)
#' @param zeta regularisation parameter
#' @param min_decrease stopping tolerance
#' @param sparsify the package's optional second pass: the weights below a
#'   quarter of the largest one are set to zero after a first pass of at
#'   most 100 steps, and the solver restarts from there
#' @return a list: weights, iterations, penalised error
solve_weights <- function(M, zeta, min_decrease, sparsify) {
  if (!sparsify) return(sc_weights_fw(M, zeta, 1e4, min_decrease))
  first <- sc_weights_fw(M, zeta, 100, min_decrease)
  start <- first$w
  start[start <= max(start) / 4] <- 0
  sc_weights_fw(M, zeta, 1e4, min_decrease, start = start / sum(start))
}

#' Synthetic difference-in-differences estimate for one treated unit
#' @param Y outcome matrix: donors in rows 1..N0, the treated unit last;
#'   pre-period in columns 1..T0
#' @param N0 number of donors
#' @param T0 number of pre-period columns
#' @param sparsify apply the package's sparsification round (a check on the
#'   solver; not part of Algorithm 1)
#' @return a list: `estimate` (mean effect over the post period), `curve`
#'   (effect in every post period), `effect` (treated minus synthetic in
#'   every period), the weights `omega` (donors) and `lambda` (pre
#'   periods), the noise level `sigma` and the two regularisation
#'   parameters `zeta`
sdid_estimate <- function(Y, N0, T0, sparsify = FALSE) {
  stopifnot(is.matrix(Y), nrow(Y) == N0 + 1, ncol(Y) > T0, T0 >= 2, N0 >= 2,
            all(is.finite(Y)))
  t1 <- ncol(Y) - T0
  # noise level: standard deviation of the donors' first differences over
  # the pre period
  sigma <- sd(as.numeric(apply(Y[1:N0, 1:T0, drop = FALSE], 1, diff)))
  zeta <- c(omega = t1^(1 / 4) * sigma, lambda = 1e-6 * sigma)
  min_decrease <- 1e-5 * sigma
  y_c <- collapse_form(Y, N0, T0)
  lambda <- solve_weights(y_c[1:N0, , drop = FALSE], zeta["lambda"], min_decrease, sparsify)$w
  omega <- solve_weights(t(y_c[, 1:T0, drop = FALSE]), zeta["omega"], min_decrease, sparsify)$w
  # treated minus synthetic donor, period by period
  effect <- as.numeric(Y[N0 + 1, ] - t(Y[1:N0, , drop = FALSE]) %*% omega)
  curve <- effect[T0 + seq_len(t1)] - sum(lambda * effect[seq_len(T0)])
  list(
    estimate = mean(curve), curve = curve, effect = effect,
    omega = omega, lambda = lambda, sigma = sigma, zeta = zeta
  )
}
