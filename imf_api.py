"""
imf_api.py - small client for the two public IMF data APIs used in this portfolio.

1. IMF DataMapper API (World Economic Outlook headline indicators, annual)
   https://www.imf.org/external/datamapper/api/v1/<INDICATOR>
2. IMF SDMX 3.0 API (data.imf.org, launched 2025; replaced the legacy IFS/DOTS service)
   https://api.imf.org/external/sdmx/3.0/data/dataflow/<AGENCY>/<DATAFLOW>/+/<KEY>

Every download is saved to data/raw/ (inside this project) first ("raw layer"), so analyses can be
re-run offline and every number can be traced back to the exact file it came from.
Run any script with --offline to use the saved raw files instead of the internet.
"""
from __future__ import annotations

import json
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent          # this project folder
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

DATAMAPPER_URL = "https://www.imf.org/external/datamapper/api/v1/{indicator}"
SDMX_URL = "https://api.imf.org/external/sdmx/3.0/data/dataflow/{agency}/{flow}/+/{key}"
SDMX_ACCEPT = "application/vnd.sdmx.data+xml;version=3.0.0"
HEADERS = {"User-Agent": "imf-rap-portfolio/1.0 (research project)"}


def _get(url: str, accept: str | None = None, params: dict | None = None) -> str:
    headers = dict(HEADERS)
    if accept:
        headers["Accept"] = accept
    r = requests.get(url, headers=headers, params=params, timeout=90)
    r.raise_for_status()
    return r.text


# ---------------------------------------------------------------- DataMapper (WEO)
def fetch_datamapper(indicator: str, offline: bool = False) -> pd.DataFrame:
    """Return a long table: country, year, value for one WEO indicator (all countries)."""
    path = RAW_DIR / f"datamapper_{indicator}.json"
    if not offline:
        path.write_text(_get(DATAMAPPER_URL.format(indicator=indicator)), encoding="utf-8")
    payload = json.loads(path.read_text(encoding="utf-8"))
    values = payload["values"][indicator]
    rows = [
        {"country": c, "year": int(y), "value": float(v)}
        for c, series in values.items()
        for y, v in series.items()
        if v is not None
    ]
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- SDMX 3.0
def fetch_sdmx(agency: str, flow: str, key: str, start: str | None = None,
               offline: bool = False) -> pd.DataFrame:
    """Return a long table of every series in an SDMX 3.0 structure-specific XML reply.

    Columns: all series dimensions (e.g. COUNTRY, INDICATOR, FREQUENCY ...),
    TIME_PERIOD (str, e.g. '2024-M03'), OBS_VALUE (float).
    """
    path = RAW_DIR / f"sdmx_{flow}.xml"
    if not offline:
        params = {"c[TIME_PERIOD]": f"ge:{start}"} if start else None
        url = SDMX_URL.format(agency=agency, flow=flow, key=key)
        path.write_text(_get(url, accept=SDMX_ACCEPT, params=params), encoding="utf-8")
    return parse_sdmx_xml(path.read_text(encoding="utf-8"))


def parse_sdmx_xml(xml_text: str) -> pd.DataFrame:
    root = ET.fromstring(xml_text.encode("utf-8"))
    rows = []
    for series in root.iter():
        if not series.tag.endswith("Series"):
            continue
        dims = dict(series.attrib)
        for obs in series:
            if not obs.tag.endswith("Obs"):
                continue
            val = obs.attrib.get("OBS_VALUE")
            if val in (None, "", "NaN"):
                continue
            rows.append({**dims, "TIME_PERIOD": obs.attrib["TIME_PERIOD"], "OBS_VALUE": float(val)})
    return pd.DataFrame(rows)


def monthly_index(period: pd.Series) -> pd.DatetimeIndex:
    """'2024-M03' -> Timestamp('2024-03-01')."""
    return pd.to_datetime(period.str.replace("-M", "-", regex=False) + "-01")


def fetched_at(path_name: str) -> str:
    """UTC timestamp of a raw file (used as the data 'vintage')."""
    p = RAW_DIR / path_name
    ts = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def is_offline_flag() -> bool:
    import sys
    return "--offline" in sys.argv or os.environ.get("IMF_OFFLINE") == "1"
