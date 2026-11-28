"""CMS Medicaid & CHIP monthly enrollment (Performance Indicator).

Primary: data.medicaid.gov metastore item
``State Medicaid and CHIP Applications, Eligibility Determinations, and
Enrollment Data`` — download the latest cumulative PI CSV, sum state-level
``Total Medicaid and CHIP Enrollment`` (prefer Updated over Preliminary when
≥50 states report).
"""

from __future__ import annotations

import csv
import io
import json
import urllib.request
from collections import defaultdict
from typing import Any

UA = "mosaicbot_themedata/0.1 (+cms_medicaid)"
DATASET_ID = "6165f45b-ca93-5bb5-9d06-db29c692a360"
_METASTORE = (
    "https://data.medicaid.gov/api/1/metastore/schemas/dataset/items/"
    f"{DATASET_ID}"
)
_FALLBACK_CSV = (
    "https://download.medicaid.gov/data/pi-dataset-october-2026-release.csv"
)


def _get_bytes(url: str, *, timeout: int = 180) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _get_json(url: str, *, timeout: int = 60) -> Any:
    return json.loads(_get_bytes(url, timeout=timeout).decode("utf-8", errors="replace"))


def resolve_download_url() -> str:
    """Latest PI CSV from metastore; fall back to a known release URL."""
    try:
        ds = _get_json(_METASTORE)
        for dist in ds.get("distribution") or []:
            url = dist.get("downloadURL")
            if not url and isinstance(dist.get("data"), dict):
                url = dist["data"].get("downloadURL")
            if url and str(url).endswith(".csv"):
                return str(url)
    except Exception:
        pass
    return _FALLBACK_CSV


def _parse_num(raw: Any) -> float | None:
    if raw is None or raw == "":
        return None
    s = str(raw).replace(",", "").strip()
    if not s or s.upper() in {"N/A", "NA", "-", "DS"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _period_to_date(period: str) -> str | None:
    p = str(period or "").strip()
    if len(p) == 6 and p.isdigit():
        return f"{p[:4]}-{p[4:6]}-01"
    if len(p) == 7 and p[4] == "-" and p[:4].isdigit() and p[5:].isdigit():
        return f"{p}-01"
    return None


def national_medicaid_chip_enrollment(
    *,
    start: str = "2017-01-01",
    csv_url: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """National monthly Total Medicaid+CHIP enrollment.

    Returns (points, meta) where points are ``{date, value}`` sorted ascending.
    """
    url = csv_url or resolve_download_url()
    raw = _get_bytes(url)
    text = raw.decode("utf-8-sig", errors="replace")
    rows = list(csv.DictReader(io.StringIO(text)))
    by_period: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"updated": 0.0, "prelim": 0.0, "n_u": 0, "n_p": 0}
    )
    enroll_col = "Total Medicaid and CHIP Enrollment"
    for r in rows:
        period = str(r.get("Reporting Period") or "").strip()
        if not period:
            continue
        val = _parse_num(r.get(enroll_col))
        if val is None:
            continue
        flag = str(r.get("Preliminary or Updated") or "").strip().upper()
        bucket = by_period[period]
        if flag.startswith("U"):
            bucket["updated"] = float(bucket["updated"]) + val
            bucket["n_u"] = int(bucket["n_u"]) + 1
        elif flag.startswith("P"):
            bucket["prelim"] = float(bucket["prelim"]) + val
            bucket["n_p"] = int(bucket["n_p"]) + 1

    points: list[dict[str, Any]] = []
    for period in sorted(by_period):
        d = _period_to_date(period)
        if not d or d < start:
            continue
        b = by_period[period]
        if int(b["n_u"]) >= 50:
            points.append(
                {
                    "date": d,
                    "value": float(b["updated"]),
                    "quality": "updated",
                    "n_states": int(b["n_u"]),
                }
            )
        elif int(b["n_p"]) >= 50:
            points.append(
                {
                    "date": d,
                    "value": float(b["prelim"]),
                    "quality": "preliminary",
                    "n_states": int(b["n_p"]),
                }
            )

    meta = {
        "source_url": url,
        "n_rows": len(rows),
        "n_points": len(points),
        "latest": points[-1] if points else None,
    }
    return points, meta
