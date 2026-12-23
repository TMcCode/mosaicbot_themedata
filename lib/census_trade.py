"""Census International Trade (HS imports) helpers."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


UA = "mosaicbot_themedata/0.1 (+census_trade)"
BASE_IMPORTS = "https://api.census.gov/data/timeseries/intltrade/imports/hs"
BASE_EXPORTS = "https://api.census.gov/data/timeseries/intltrade/exports/hs"
# Legacy alias
BASE = BASE_IMPORTS

# Partner country codes for intltrade filters
CTY_CHINA = "5700"
CTY_VIETNAM = "5520"


class CensusApiError(RuntimeError):
    pass


def _get_json(
    params: dict[str, str],
    *,
    timeout: int = 120,
    base: str = BASE_IMPORTS,
) -> list[list[str]]:
    url = base + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:400]
        raise CensusApiError(f"Census HTTP {e.code}: {detail}") from e

    # Census sometimes returns HTTP 200 with an empty body for years where a
    # commodity code did not exist yet (e.g. HS 382219 pre-~2022).
    if not raw.strip():
        return []

    if raw.lstrip().lower().startswith("<!DOCTYPE") or raw.lstrip().lower().startswith(
        "<html"
    ):
        title = "HTML error"
        if "Invalid Key" in raw:
            title = "Invalid Key — check CENSUS_API_KEY (activate email link, then re-paste)"
        elif "Missing Key" in raw:
            title = "Missing Key"
        raise CensusApiError(f"Census API returned {title}")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise CensusApiError(f"Census non-JSON response: {raw[:200]!r}") from e
    if not isinstance(data, list) or not data:
        raise CensusApiError(f"unexpected Census payload: {raw[:200]!r}")
    return data


def fetch_hs6_world_monthly(
    hs6: str,
    *,
    start_year: int,
    end_year: int,
    api_key: str,
    comm_lvl: str | None = None,
    cty_code: str = "-",
) -> tuple[list[dict[str, float]], list[dict[str, float]], str | None]:
    """Monthly general import value + qty1 (default world-total CTY_CODE=-).

    ``comm_lvl`` defaults to HS4 for a 4-digit heading (e.g. 3301) and HS6
    otherwise. Quantity units are often only reliable at HS10 — callers may
    fall back to ``fetch_hs10_world_kg_monthly``.
    """
    code = str(hs6).strip()
    level = comm_lvl or ("HS4" if len(code) == 4 else "HS6")
    params = {
        "get": "I_COMMODITY,I_COMMODITY_LDESC,COMM_LVL,GEN_VAL_MO,GEN_QY1_MO,UNIT_QY1,YEAR,MONTH",
        "time": f"from {start_year:04d}-01 to {end_year:04d}-12",
        "I_COMMODITY": code,
        "COMM_LVL": level,
        "CTY_CODE": cty_code,
        "key": api_key,
    }
    rows = _get_json(params)
    if not rows:
        return [], [], None
    header = rows[0]
    idx = {name: i for i, name in enumerate(header)}
    need = ("GEN_VAL_MO", "YEAR", "MONTH")
    for n in need:
        if n not in idx:
            raise CensusApiError(f"Census missing column {n}: {header}")

    value_pts: list[dict[str, float]] = []
    qty_pts: list[dict[str, float]] = []
    unit: str | None = None
    for row in rows[1:]:
        try:
            y = int(row[idx["YEAR"]])
            m = int(row[idx["MONTH"]])
            val = float(row[idx["GEN_VAL_MO"]])
        except (TypeError, ValueError, KeyError, IndexError):
            continue
        date = f"{y:04d}-{m:02d}-01"
        value_pts.append({"date": date, "value": val})
        if "UNIT_QY1" in idx:
            u = (row[idx["UNIT_QY1"]] or "").strip()
            if u:
                unit = u
        if "GEN_QY1_MO" in idx:
            qraw = row[idx["GEN_QY1_MO"]]
            if qraw not in (None, "", "0", "-"):
                try:
                    qty_pts.append({"date": date, "value": float(qraw)})
                except (TypeError, ValueError):
                    pass

    value_pts.sort(key=lambda p: p["date"])
    qty_pts.sort(key=lambda p: p["date"])
    return value_pts, qty_pts, unit


def fetch_hs10_world_kg_monthly(
    hs6_prefix: str,
    *,
    start_year: int,
    end_year: int,
    api_key: str,
    chunk_years: int = 3,
    # HS 382219 (and many current 6-digit codes) only exist after HS2022.
    min_year: int = 2022,
) -> list[dict[str, float]]:
    """Sum GEN_QY1_MO across HS10 children where UNIT_QY1 is kilograms.

    Empty Census responses for pre-code years are skipped (not treated as fatal).
    """
    by_date: dict[str, float] = {}
    y0 = max(start_year, min_year)
    empty_chunks = 0
    while y0 <= end_year:
        y1 = min(y0 + chunk_years - 1, end_year)
        params = {
            "get": "I_COMMODITY,GEN_VAL_MO,GEN_QY1_MO,UNIT_QY1,YEAR,MONTH",
            "time": f"from {y0:04d}-01 to {y1:04d}-12",
            "I_COMMODITY": f"{hs6_prefix}*",
            "COMM_LVL": "HS10",
            "CTY_CODE": "-",
            "key": api_key,
        }
        rows = _get_json(params, timeout=180)
        if len(rows) < 2:
            empty_chunks += 1
        else:
            header = rows[0]
            idx = {name: i for i, name in enumerate(header)}
            for row in rows[1:]:
                unit = (row[idx["UNIT_QY1"]] if "UNIT_QY1" in idx else "") or ""
                if unit.strip().upper() not in ("KG", "KGS", "KILOGRAM", "KILOGRAMS"):
                    continue
                try:
                    y = int(row[idx["YEAR"]])
                    m = int(row[idx["MONTH"]])
                    q = float(row[idx["GEN_QY1_MO"]])
                except (TypeError, ValueError, KeyError):
                    continue
                date = f"{y:04d}-{m:02d}-01"
                by_date[date] = by_date.get(date, 0.0) + q
        y0 = y1 + 1
        time.sleep(0.2)

    if not by_date and empty_chunks:
        # Soft signal for callers; not raised — value series may still be fine.
        pass
    return [{"date": d, "value": by_date[d]} for d in sorted(by_date)]

def unit_value_usd_per_kg(
    value_pts: list[dict[str, float]],
    kg_pts: list[dict[str, float]],
) -> list[dict[str, float]]:
    kg_map = {p["date"]: p["value"] for p in kg_pts}
    out: list[dict[str, float]] = []
    for p in value_pts:
        kg = kg_map.get(p["date"])
        if kg is None or kg == 0:
            continue
        out.append({"date": p["date"], "value": p["value"] / kg})
    return out


def fetch_hs6_exports_monthly(
    hs6: str,
    *,
    start_year: int,
    end_year: int,
    api_key: str,
    cty_code: str = "-",
) -> list[dict[str, float]]:
    """Monthly US export value (ALL_VAL_MO) for an HS6 code.

    ``cty_code`` ``-`` = world total; ``5700`` = mainland China.
    """
    params = {
        "get": "E_COMMODITY,ALL_VAL_MO,YEAR,MONTH",
        "time": f"from {start_year:04d}-01 to {end_year:04d}-12",
        "E_COMMODITY": hs6,
        "COMM_LVL": "HS6",
        "CTY_CODE": cty_code,
        "key": api_key,
    }
    rows = _get_json(params, base=BASE_EXPORTS)
    if not rows:
        return []
    header = rows[0]
    idx = {name: i for i, name in enumerate(header)}
    for n in ("ALL_VAL_MO", "YEAR", "MONTH"):
        if n not in idx:
            raise CensusApiError(f"Census exports missing column {n}: {header}")
    pts: list[dict[str, float]] = []
    for row in rows[1:]:
        try:
            y = int(row[idx["YEAR"]])
            m = int(row[idx["MONTH"]])
            val = float(row[idx["ALL_VAL_MO"]])
        except (TypeError, ValueError, KeyError, IndexError):
            continue
        pts.append({"date": f"{y:04d}-{m:02d}-01", "value": val})
    pts.sort(key=lambda p: p["date"])
    return pts
