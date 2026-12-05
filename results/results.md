# Results: oil prices, the dinar and inflation in Algeria

Sample: Jan 2005 to Sep 2026 (monthly). Data: IMF CPI, Exchange Rates and Primary Commodity Prices datasets.

## 1. Unit-root tests (ADF)

| series                        | deterministics   |   ADF stat |   p-value |   lags (AIC) |   5% critical | conclusion             |
|:------------------------------|:-----------------|-----------:|----------:|-------------:|--------------:|:-----------------------|
| log CPI (level)               | constant + trend |      -2.92 |     0.155 |           14 |         -3.43 | unit root not rejected |
| log Brent (level)             | constant         |      -3.57 |     0.006 |            1 |         -2.87 | stationary             |
| log DZD/USD (level)           | constant + trend |      -1.88 |     0.666 |            1 |         -3.43 | unit root not rejected |
| Monthly inflation (dlog CPI)  | constant         |      -3.83 |     0.003 |           14 |         -2.87 | stationary             |
| Oil price change (dlog Brent) | constant         |      -9.64 |     0     |            2 |         -2.87 | stationary             |
| Depreciation (dlog DZD/USD)   | constant         |     -10.31 |     0     |            0 |         -2.87 | stationary             |

## 2. Pass-through regression

Monthly inflation on 0-6 lags of oil-price changes and dinar depreciation, one lag of inflation and month dummies; OLS with Newey-West standard errors (12 lags). N = 254, R-squared = 0.31, Aug 2005 to Sep 2026.

| driver                  |   sum of 0-6 month coefficients |   std. error (HAC) |   p-value (sum = 0) |   long-run effect (/(1-rho)) |   F-test all lags = 0, p |
|:------------------------|--------------------------------:|-------------------:|--------------------:|-----------------------------:|-------------------------:|
| Oil price (Brent)       |                          0.026  |             0.0134 |               0.052 |                       0.0277 |                    0.003 |
| Exchange rate (DZD/USD) |                          0.0534 |             0.0708 |               0.451 |                       0.0567 |                    0.021 |

Reading: all variables are monthly % changes, so the sum of coefficients is the cumulative % change in the CPI level over 0-6 months after a 1% change in the driver. Here a 10% rise in the oil price is associated with prices about 0.26% higher after six months, and a 10% depreciation of the dinar with prices about 0.53% higher. Small effects are plausible: Algeria administers and subsidises many energy and food prices.

Significance: Oil price (Brent): cumulative-effect p = 0.052 (borderline, significant at 10% only); joint F-test p = 0.003. Exchange rate (DZD/USD): cumulative-effect p = 0.451 (not significant); joint F-test p = 0.021.

## 3. Forecast evaluation (1 month ahead, rolling, last 48 months)

| model                                 |   RMSE (pp) |   MAE (pp) |   RMSE vs seasonal naive |
|:--------------------------------------|------------:|-----------:|-------------------------:|
| Seasonal naive (same month last year) |       1.117 |      0.898 |                     1    |
| SARIMA(1,0,0)(1,0,0)12                |       0.943 |      0.738 |                     0.84 |
| SARIMA + lagged oil & FX              |       0.956 |      0.748 |                     0.86 |

Figures: results/figures/fig1_inflation_vs_oil.png, fig2_exchange_rate.png, fig3_forecasts.png
Full regression output: results/regression_full_output.txt
