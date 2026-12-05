"""
Project 2, step 2 - Does the oil price drive Algeria's inflation?

Question: how much do changes in the world oil price and in the dinar's exchange rate pass
through to Algerian consumer prices, and does that information help forecast inflation?

Steps
  1. Charts of the data
  2. Unit-root tests (ADF): which series are stationary, in levels or in differences
  3. Distributed-lag regression of monthly inflation on current and lagged oil-price changes
     and dinar depreciation, with month dummies and Newey-West (HAC) standard errors;
     cumulative 6-month pass-through and joint F-tests
  4. Pseudo out-of-sample forecasts of monthly inflation over the last 48 months
     (rolling re-estimation): seasonal naive vs SARIMA vs SARIMA + oil/FX lags; RMSE and MAE

Outputs go to results/ (tables, text, results.md) and results/figures/ (PNG charts).
Usage:  python analysis.py
"""
from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from statsmodels.tsa.statespace.sarimax import SARIMAX  # noqa: E402
from statsmodels.tsa.stattools import adfuller  # noqa: E402

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FIG = RES / "figures"
FIG.mkdir(parents=True, exist_ok=True)

LAGS = 6          # months of lags in the pass-through regression
TEST_MONTHS = 48  # length of the out-of-sample evaluation window
NAVY, ORANGE, GREY = "#1F3A5F", "#D9822B", "#8A94A6"


def load() -> pd.DataFrame:
    df = pd.read_csv(HERE / "data" / "algeria_monthly.csv", parse_dates=["date"], index_col="date")
    df.index.freq = "MS"
    return df


# ---------------------------------------------------------------- 1. charts
def charts(df: pd.DataFrame) -> None:
    fig, ax1 = plt.subplots(figsize=(10, 4.6))
    ax1.plot(df.index, df["infl_yoy"], color=NAVY, lw=2, label="Algeria inflation, % y/y (left)")
    ax1.set_ylabel("% year on year")
    ax2 = ax1.twinx()
    ax2.plot(df.index, df["brent_usd"], color=ORANGE, lw=1.5, label="Brent, US$/barrel (right)")
    ax2.set_ylabel("US$ per barrel")
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [l.get_label() for l in lines], loc="upper center", bbox_to_anchor=(0.5, -0.08),
               ncol=2, frameon=False)
    ax1.set_title("Algeria: consumer price inflation and the oil price", loc="left", fontweight="bold")
    for a in (ax1, ax2):
        a.spines["top"].set_visible(False)
    fig.text(0.01, 0.01, "Source: IMF CPI and Primary Commodity Prices datasets (data.imf.org).", fontsize=8, color=GREY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / "fig1_inflation_vs_oil.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(df.index, df["dzd_per_usd"], color=NAVY, lw=2)
    ax.set_title("Algerian dinars per US dollar (monthly average; up = weaker dinar)", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Source: IMF Exchange Rates dataset (data.imf.org).", fontsize=8, color=GREY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / "fig2_exchange_rate.png", dpi=160)
    plt.close(fig)


# ---------------------------------------------------------------- 2. unit roots
def adf_table(df: pd.DataFrame) -> pd.DataFrame:
    tests = {
        "log CPI (level)": (np.log(df["cpi"]), "ct"),
        "log Brent (level)": (np.log(df["brent_usd"]), "c"),
        "log DZD/USD (level)": (np.log(df["dzd_per_usd"]), "ct"),
        "Monthly inflation (dlog CPI)": (df["dl_cpi"], "c"),
        "Oil price change (dlog Brent)": (df["dl_brent"], "c"),
        "Depreciation (dlog DZD/USD)": (df["dl_dzd"], "c"),
    }
    rows = []
    for name, (s, reg) in tests.items():
        stat, p, lags, nobs, crit, _ = adfuller(s.dropna(), regression=reg, autolag="AIC")
        rows.append({"series": name, "deterministics": {"c": "constant", "ct": "constant + trend"}[reg],
                     "ADF stat": round(stat, 2), "p-value": round(p, 3), "lags (AIC)": lags,
                     "5% critical": round(crit["5%"], 2),
                     "conclusion": "stationary" if p < 0.05 else "unit root not rejected"})
    out = pd.DataFrame(rows)
    out.to_csv(RES / "adf_tests.csv", index=False)
    return out


# ---------------------------------------------------------------- 3. pass-through regression
def design(df: pd.DataFrame, lags: int = LAGS) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    for k in range(lags + 1):
        X[f"oil_L{k}"] = df["dl_brent"].shift(k)
        X[f"fx_L{k}"] = df["dl_dzd"].shift(k)
    X["infl_L1"] = df["dl_cpi"].shift(1)
    months = pd.get_dummies(df["month"], prefix="m", drop_first=True, dtype=float)
    return sm.add_constant(pd.concat([X, months], axis=1))


def passthrough(df: pd.DataFrame) -> tuple[str, pd.DataFrame, dict]:
    X = design(df)
    data = pd.concat([df["dl_cpi"], X], axis=1).dropna()
    y, X = data["dl_cpi"], data.drop(columns="dl_cpi")
    model = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 12})

    oil = [f"oil_L{k}" for k in range(LAGS + 1)]
    fx = [f"fx_L{k}" for k in range(LAGS + 1)]
    rows, tests = [], {}
    for label, cols in (("Oil price (Brent)", oil), ("Exchange rate (DZD/USD)", fx)):
        r = np.zeros(len(model.params))
        for c in cols:
            r[list(model.params.index).index(c)] = 1
        t = model.t_test(r)
        f = model.f_test(" = 0, ".join(cols) + " = 0")
        lr = model.params["infl_L1"]
        rows.append({
            "driver": label,
            "sum of 0-6 month coefficients": round(float(t.effect[0]), 4),
            "std. error (HAC)": round(float(t.sd[0][0]), 4),
            "p-value (sum = 0)": round(float(t.pvalue), 3),
            "long-run effect (/(1-rho))": round(float(t.effect[0]) / (1 - lr), 4),
            "F-test all lags = 0, p": round(float(f.pvalue), 3),
        })
        tests[label] = float(f.pvalue)
    table = pd.DataFrame(rows)
    table.to_csv(RES / "passthrough.csv", index=False)
    (RES / "regression_full_output.txt").write_text(model.summary().as_text(), encoding="utf-8")
    meta = {"nobs": int(model.nobs), "r2": model.rsquared, "start": y.index.min(), "end": y.index.max(),
            "rho": model.params["infl_L1"]}
    return model.summary().as_text(), table, meta


# ---------------------------------------------------------------- 4. forecasting
def forecast_eval(df: pd.DataFrame) -> pd.DataFrame:
    y = df["dl_cpi"].dropna()
    exog = pd.concat({"oil_L1": df["dl_brent"].shift(1), "fx_L1": df["dl_dzd"].shift(1),
                      "oil_L2": df["dl_brent"].shift(2), "fx_L2": df["dl_dzd"].shift(2)}, axis=1)
    data = pd.concat([y, exog], axis=1).dropna()
    y, exog = data["dl_cpi"], data[exog.columns]
    n = len(y)
    preds = {"Seasonal naive (same month last year)": [], "SARIMA(1,0,0)(1,0,0)12": [],
             "SARIMA + lagged oil & FX": []}
    actual = []
    for t in range(n - TEST_MONTHS, n):
        y_tr = y.iloc[:t]
        actual.append(y.iloc[t])
        preds["Seasonal naive (same month last year)"].append(y.iloc[t - 12])
        m1 = SARIMAX(y_tr, order=(1, 0, 0), seasonal_order=(1, 0, 0, 12), trend="c").fit(disp=False)
        preds["SARIMA(1,0,0)(1,0,0)12"].append(float(m1.forecast(1).iloc[0]))
        m2 = SARIMAX(y_tr, exog=exog.iloc[:t], order=(1, 0, 0), seasonal_order=(1, 0, 0, 12),
                     trend="c").fit(disp=False)
        preds["SARIMA + lagged oil & FX"].append(float(m2.forecast(1, exog=exog.iloc[[t]]).iloc[0]))
    actual = np.array(actual)
    rows = []
    for name, p in preds.items():
        e = actual - np.array(p)
        rows.append({"model": name, "RMSE (pp)": round(float(np.sqrt(np.mean(e ** 2))), 3),
                     "MAE (pp)": round(float(np.mean(np.abs(e))), 3)})
    out = pd.DataFrame(rows)
    base = out.loc[0, "RMSE (pp)"]
    out["RMSE vs seasonal naive"] = (out["RMSE (pp)"] / base).round(2)
    out.to_csv(RES / "forecast_evaluation.csv", index=False)

    idx = y.index[n - TEST_MONTHS:]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(idx, actual, color=NAVY, lw=2, label="Actual")
    ax.plot(idx, preds["SARIMA(1,0,0)(1,0,0)12"], color=ORANGE, lw=1.5, label="SARIMA forecast")
    ax.plot(idx, preds["SARIMA + lagged oil & FX"], color=GREY, lw=1.5, ls="--", label="SARIMA + oil & FX")
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title("Algeria: monthly inflation, 1-month-ahead forecasts (last 48 months)", loc="left", fontweight="bold")
    ax.set_ylabel("% month on month")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "fig3_forecasts.png", dpi=160)
    plt.close(fig)
    return out


def main() -> None:
    df = load()
    charts(df)
    adf = adf_table(df)
    _, pt, meta = passthrough(df)
    fc = forecast_eval(df)

    md = [
        "# Results: oil prices, the dinar and inflation in Algeria",
        "",
        f"Sample: {df.index.min():%b %Y} to {df.index.max():%b %Y} (monthly). "
        "Data: IMF CPI, Exchange Rates and Primary Commodity Prices datasets.",
        "",
        "## 1. Unit-root tests (ADF)", "", adf.to_markdown(index=False), "",
        "## 2. Pass-through regression", "",
        f"Monthly inflation on 0-{LAGS} lags of oil-price changes and dinar depreciation, one lag of inflation "
        f"and month dummies; OLS with Newey-West standard errors (12 lags). "
        f"N = {meta['nobs']}, R-squared = {meta['r2']:.2f}, {meta['start']:%b %Y} to {meta['end']:%b %Y}.",
        "", pt.to_markdown(index=False), "",
        "Reading: all variables are monthly % changes, so the sum of coefficients is the cumulative % change "
        f"in the CPI level over 0-{LAGS} months after a 1% change in the driver. Here a 10% rise in the oil price "
        f"is associated with prices about {10 * pt.loc[0, 'sum of 0-6 month coefficients']:.2f}% higher after six months, "
        f"and a 10% depreciation of the dinar with prices about {10 * pt.loc[1, 'sum of 0-6 month coefficients']:.2f}% higher. "
        "Small effects are plausible: Algeria administers and subsidises many energy and food prices.",
        "",
        "Significance: " + " ".join(
            f"{r['driver']}: cumulative-effect p = {r['p-value (sum = 0)']:.3f} "
            f"({'significant at 5%' if r['p-value (sum = 0)'] < 0.05 else 'borderline, significant at 10% only' if r['p-value (sum = 0)'] < 0.10 else 'not significant'}); "
            f"joint F-test p = {r['F-test all lags = 0, p']:.3f}."
            for r in pt.to_dict("records")),
        "",
        f"## 3. Forecast evaluation (1 month ahead, rolling, last {TEST_MONTHS} months)", "",
        fc.to_markdown(index=False), "",
        "Figures: results/figures/fig1_inflation_vs_oil.png, fig2_exchange_rate.png, fig3_forecasts.png",
        "Full regression output: results/regression_full_output.txt",
    ]
    (RES / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
