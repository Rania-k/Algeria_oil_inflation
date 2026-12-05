# Project 2 in R - replicates analysis.py (unit roots, pass-through regression, forecasts).
#
# Setup once:   install.packages(c("urca", "sandwich", "lmtest"))
# Run:          open this file in RStudio and click "Source", or from a terminal in this folder:
#               Rscript analysis.R
# Input:        ../data/algeria_monthly.csv (made by build_dataset.py)
# Output:       printed to the console and saved to ../results/r_output.txt

library(urca)      # ADF unit-root tests with AIC lag selection
library(sandwich)  # Newey-West (HAC) standard errors
library(lmtest)    # coeftest

# find this script's folder whether run with Rscript or "Source" in RStudio
file_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
this_dir <- if (length(file_arg)) dirname(normalizePath(sub("^--file=", "", file_arg))) else
  tryCatch(dirname(normalizePath(sys.frame(1)$ofile)), error = function(e) getwd())
setwd(this_dir)
sink("../results/r_output.txt", split = TRUE)

df <- read.csv("../data/algeria_monthly.csv")
df$date <- as.Date(df$date)
cat("Sample:", format(min(df$date)), "to", format(max(df$date)), "-", nrow(df), "months\n\n")

# ------------------------------------------------------------ 1. ADF unit-root tests
adf <- function(x, type, name) {
  t <- ur.df(na.omit(x), type = type, lags = 14, selectlags = "AIC")
  stat <- t@teststat[1]
  crit <- t@cval[1, "5pct"]
  cat(sprintf("%-32s %-6s ADF = %6.2f  5%% crit = %6.2f  -> %s\n", name, type, stat, crit,
              ifelse(stat < crit, "stationary", "unit root not rejected")))
}
cat("== ADF tests ==\n")
adf(log(df$cpi), "trend", "log CPI (level)")
adf(log(df$brent_usd), "drift", "log Brent (level)")
adf(log(df$dzd_per_usd), "trend", "log DZD/USD (level)")
adf(df$dl_cpi, "drift", "Monthly inflation (dlog CPI)")
adf(df$dl_brent, "drift", "Oil price change (dlog Brent)")
adf(df$dl_dzd, "drift", "Depreciation (dlog DZD/USD)")

# ------------------------------------------------------------ 2. Pass-through regression
L <- function(x, k) c(rep(NA, k), head(x, -k))
lags <- 0:6
X <- data.frame(dl_cpi = df$dl_cpi, infl_L1 = L(df$dl_cpi, 1), month = factor(df$month))
for (k in lags) {
  X[[paste0("oil_L", k)]] <- if (k == 0) df$dl_brent else L(df$dl_brent, k)
  X[[paste0("fx_L", k)]]  <- if (k == 0) df$dl_dzd   else L(df$dl_dzd, k)
}
X <- na.omit(X)
fit <- lm(dl_cpi ~ ., data = X)
V <- NeweyWest(fit, lag = 12, prewhite = FALSE)
cat("\n== Pass-through regression (Newey-West SE, 12 lags) ==\n")
print(coeftest(fit, vcov. = V))
cat(sprintf("N = %d, R-squared = %.2f\n", nobs(fit), summary(fit)$r.squared))

sum_test <- function(prefix, label) {
  idx <- grep(paste0("^", prefix, "_L"), names(coef(fit)))
  r <- rep(0, length(coef(fit))); r[idx] <- 1
  est <- sum(coef(fit)[idx]); se <- sqrt(as.numeric(t(r) %*% V %*% r))
  b <- coef(fit)[idx]; Vb <- V[idx, idx]
  wald <- as.numeric(t(b) %*% solve(Vb) %*% b) / length(idx)
  p_f <- pf(wald, length(idx), df.residual(fit), lower.tail = FALSE)
  cat(sprintf("%-26s sum(0-6) = %.4f (SE %.4f, p = %.3f); joint F p = %.3f\n",
              label, est, se, 2 * pt(-abs(est / se), df.residual(fit)), p_f))
}
cat("\n== Cumulative pass-through ==\n")
sum_test("oil", "Oil price (Brent)")
sum_test("fx", "Exchange rate (DZD/USD)")

# ------------------------------------------------------------ 3. Forecast evaluation
y <- ts(df$dl_cpi[-1], start = c(as.numeric(format(df$date[2], "%Y")), as.numeric(format(df$date[2], "%m"))),
        frequency = 12)
n <- length(y); H <- 48
err_naive <- err_sarima <- numeric(H)
for (i in 1:H) {
  t <- n - H + i
  train <- window(y, end = time(y)[t - 1])
  m <- arima(train, order = c(1, 0, 0), seasonal = list(order = c(1, 0, 0), period = 12), method = "CSS-ML")
  err_sarima[i] <- y[t] - predict(m, n.ahead = 1)$pred[1]
  err_naive[i]  <- y[t] - y[t - 12]
}
cat("\n== 1-month-ahead forecasts, last 48 months ==\n")
cat(sprintf("Seasonal naive  RMSE = %.3f  MAE = %.3f\n", sqrt(mean(err_naive^2)), mean(abs(err_naive))))
cat(sprintf("SARIMA          RMSE = %.3f  MAE = %.3f\n", sqrt(mean(err_sarima^2)), mean(abs(err_sarima))))
sink()
