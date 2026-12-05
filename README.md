# Project 2: Does the oil price drive Algeria's inflation?

Algeria's economy and budget depend heavily on hydrocarbons, and the dinar has weakened over time.
This project asks how much oil-price swings and dinar depreciation feed into consumer prices,
and whether they help forecast inflation.

**Data** (monthly, Jan 2005 to Sep 2026, IMF SDMX 3.0 API): Algeria CPI (IMF CPI dataset),
dinars per US dollar (IMF Exchange Rates), Brent crude price (IMF Primary Commodity Prices).

## Method
1. **Unit-root tests** (augmented Dickey-Fuller, AIC lag selection) on levels and monthly changes.
2. **Pass-through regression**: monthly inflation on 0–6 monthly lags of oil-price changes and dinar
   depreciation, lagged inflation and month dummies (seasonality); OLS with Newey-West (HAC) standard errors.
   Cumulative 6-month pass-through = sum of lag coefficients, tested with Wald / F-tests.
3. **Forecasting**: rolling 1-month-ahead forecasts over the last 48 months; seasonal naive vs
   SARIMA(1,0,0)(1,0,0)12 vs SARIMA with lagged oil and FX; compared by RMSE and MAE.

## Main results (see `results/results.md`)
- Price levels (log CPI, log DZD/USD) behave like unit-root series; monthly changes are stationary,
  so the regression is run in changes.
- Oil: the 0–6 month oil-price lags are jointly significant (F-test p = 0.003), so oil-price changes do matter for
  the *timing* of inflation. The cumulative 6-month effect is small, about 0.26% higher prices after a 10% rise in Brent,
  and its p-value is **0.052: borderline, not significant at the conventional 5% level** (significant only at 10%).
- Exchange rate: lags are jointly significant (p = 0.02), but the 6-month sum (about 0.5% for a 10% depreciation)
  is imprecisely estimated (p = 0.45).
- Forecasting: SARIMA beats a seasonal naive benchmark by about 16% in RMSE; adding oil and FX lags
  does **not** improve 1-month-ahead forecasts.
- Interpretation: low and slow pass-through is consistent with administered and subsidised prices for
  fuel and staple foods. A hypothesis for further work: oil may affect Algeria mainly through the budget and
  imports rather than directly through consumer prices.

## Same analysis in four tools
| Tool | File | Status |
|---|---|---|
| Python (statsmodels) | `build_dataset.py`, `analysis.py` | main version, produces `results/` |
| R (urca, sandwich, lmtest) | `r/analysis.R` | replicates the Python results exactly |
| EViews | `eviews/algeria_inflation.prg`, `eviews/EVIEWS_STEPS.md` | program + step-by-step commands |
| MATLAB | `matlab/plot_inflation_oil.m` | chart, OLS check, rolling correlation |

## Setup and run
This folder is self-contained: the IMF API client (`imf_api.py`) and a snapshot of the raw data (`data/raw/`) are included.
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python build_dataset.py          # downloads fresh data from the IMF; add --offline to use data/raw/
python analysis.py               # writes results/ and results/figures/
Rscript r/analysis.R             # optional R replication: install.packages(c("urca", "sandwich", "lmtest"))
```

## Limitations
Reduced-form, monthly, single-country evidence: coefficients are associations, not causal effects.
The sample includes structural breaks (2014–16 oil collapse, COVID-19, the 2022 price surge); a
natural extension is sub-sample estimates or a VAR with impulse responses, and adding fiscal data.
