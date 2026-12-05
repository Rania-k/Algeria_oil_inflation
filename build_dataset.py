"""
Project 2, step 1 - build the monthly dataset for Algeria.

Series (all from the IMF SDMX 3.0 API, data.imf.org):
  cpi    Algeria consumer price index, all items         IMF.STA/CPI   DZA.CPI._T.IX.M
  dzd    Algerian dinars per US dollar, period average   IMF.STA/ER    DZA.XDC_USD.PA_RT.M
  brent  Brent crude oil price, US$ per barrel           IMF.RES/PCPS  G001.POILBRE.USD.M

The same download also brings Morocco, Tunisia and Egypt (CPI and exchange rate) and other
oil benchmarks, so the analysis can be extended to peers later.

Output: data/algeria_monthly.csv (also used by the R, EViews and MATLAB scripts)
Usage:  python build_dataset.py [--offline]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from imf_api import fetch_sdmx, is_offline_flag, monthly_index  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)
START = "2000-M01"


def series(df: pd.DataFrame, **filters) -> pd.Series:
    for k, v in filters.items():
        df = df[df[k] == v]
    s = pd.Series(df["OBS_VALUE"].values, index=monthly_index(df["TIME_PERIOD"])).sort_index()
    if s.index.duplicated().any():
        raise ValueError(f"duplicate dates for {filters}")
    return s


def main() -> None:
    off = is_offline_flag()
    cpi = fetch_sdmx("IMF.STA", "CPI", "DZA+MAR+TUN+EGY.CPI._T.IX.M", start=START, offline=off)
    er = fetch_sdmx("IMF.STA", "ER", "DZA+MAR+TUN+EGY.XDC_USD.PA_RT.M", start=START, offline=off)
    oil = fetch_sdmx("IMF.RES", "PCPS", "G001.POILBRE+POILAPSP+POILWTI+PNGASEU.USD.M", offline=off)

    df = pd.concat({
        "cpi": series(cpi, COUNTRY="DZA"),
        "dzd_per_usd": series(er, COUNTRY="DZA"),
        "brent_usd": series(oil, INDICATOR="POILBRE", DATA_TRANSFORMATION="USD"),
    }, axis=1, sort=True)
    df = df.dropna()              # keep months where all three exist
    df.index.name = "date"

    # Transformations used in every software version of the analysis
    df["infl_yoy"] = 100 * (df["cpi"] / df["cpi"].shift(12) - 1)          # 12-month inflation, %
    df["dl_cpi"] = 100 * np.log(df["cpi"]).diff()                          # monthly inflation, %
    df["dl_brent"] = 100 * np.log(df["brent_usd"]).diff()                  # monthly % change in oil price
    df["dl_dzd"] = 100 * np.log(df["dzd_per_usd"]).diff()                  # monthly % depreciation of DZD
    df["month"] = df.index.month

    df.round(4).to_csv(DATA / "algeria_monthly.csv")
    print(f"Saved data/algeria_monthly.csv: {len(df)} months, "
          f"{df.index.min():%Y-%m} to {df.index.max():%Y-%m}")


if __name__ == "__main__":
    main()
