"""EIA-860M Planned generator inventory — permitting backlog & gas peaker pipeline.

Parses the ``Planned`` sheet of monthly EIA-860M Excel workbooks and caches
monthly snapshots locally so subsequent runs only refresh recent months.

Metrics (all in GW or %):
- ``planned_reg_pending_gw``: Status ``(L)`` Regulatory approvals pending
- ``planned_pre_approval_gw``: Status ``(P)`` + ``(L)`` (not yet cleared for construction)
- ``planned_pre_approval_share_pct``: ``(P+L) / total_planned * 100``
- ``planned_gas_peaker_gw``: Planned Natural Gas Combustion Turbine + IC Engine GW
  (behind-the-meter / fast-start onsite gas surge driving Title V air permits)
"""

from __future__ import annotations

import io
import json
import time
from datetime import date
from pathlib import Path
from typing import Any

from lib import eia_860m as _base

HISTORY_NAME = "eia860m_planned_history.json"


def _parse_planned(raw: bytes) -> dict[str, float]:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    if "Planned" not in wb.sheetnames:
        wb.close()
        raise RuntimeError("EIA-860M workbook missing Planned sheet")
    ws = wb["Planned"]
    rows = ws.iter_rows(values_only=True)

    hdr: list[str] | None = None
    for r in rows:
        if r and any(str(c or "").strip().lower() == "technology" for c in r):
            hdr = [str(c or "").strip() for c in r]
            break
    if not hdr:
        wb.close()
        raise RuntimeError("EIA-860M Planned header not found")

    idx_tech = next(i for i, h in enumerate(hdr) if h.lower() == "technology")
    idx_mw = next(
        i for i, h in enumerate(hdr) if "nameplate" in h.lower() and "mw" in h.lower()
    )
    idx_stat = next(i for i, h in enumerate(hdr) if h.lower() == "status")

    total_mw = 0.0
    reg_pending_mw = 0.0
    pre_approval_mw = 0.0
    gas_peaker_mw = 0.0

    for r in rows:
        if not r or len(r) <= max(idx_tech, idx_mw, idx_stat):
            continue
        try:
            mw = float(r[idx_mw])
        except (TypeError, ValueError):
            continue
        if mw <= 0:
            continue
        st = str(r[idx_stat] or "").strip()
        tech = str(r[idx_tech] or "").strip().lower()

        total_mw += mw
        if st.startswith("(L)"):
            reg_pending_mw += mw
            pre_approval_mw += mw
        elif st.startswith("(P)"):
            pre_approval_mw += mw

        if (
            "natural gas" in tech
            and ("combustion turbine" in tech or "internal combustion" in tech)
        ):
            gas_peaker_mw += mw

    wb.close()
    if total_mw <= 0:
        raise RuntimeError("EIA-860M Planned total_mw == 0")

    return {
        "planned_reg_pending_gw": round(reg_pending_mw / 1000.0, 3),
        "planned_pre_approval_gw": round(pre_approval_mw / 1000.0, 3),
        "planned_pre_approval_share_pct": round(
            (pre_approval_mw / total_mw) * 100.0, 2
        ),
        "planned_gas_peaker_gw": round(gas_peaker_mw / 1000.0, 3),
    }


def _load_history(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"schema_version": 0, "months": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"schema_version": 0, "months": {}}
    if not isinstance(data, dict):
        return {"schema_version": 0, "months": {}}
    data.setdefault("months", {})
    return data


def _save_history(path: Path, hist: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(hist, indent=2) + "\n", encoding="utf-8")


def refresh_planned_metrics(
    *,
    history_path: Path,
    start: str = "2023-01",
    refresh_months: int = 3,
    backfill_if_empty: int = 24,
    sleep_s: float = 0.25,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Refresh EIA-860M Planned permitting & gas-peaker metrics."""
    hist = _load_history(history_path)
    months: dict[str, Any] = dict(hist.get("months") or {})
    today = date.today()
    start_y, start_m = int(start[:4]), int(start[5:7])
    curs = date(start_y, start_m, 1)
    end = date(today.year, today.month, 1)
    if end.month == 1:
        end = date(end.year - 1, 12, 1)
    else:
        end = date(end.year, end.month - 1, 1)

    all_keys: list[str] = []
    while curs <= end:
        all_keys.append(f"{curs.year:04d}-{curs.month:02d}")
        if curs.month == 12:
            curs = date(curs.year + 1, 1, 1)
        else:
            curs = date(curs.year, curs.month + 1, 1)

    if not months and backfill_if_empty > 0:
        want = set(all_keys[-backfill_if_empty:])
    else:
        want = set(all_keys[-max(refresh_months, 1) :])
        for k in all_keys[-max(backfill_if_empty, refresh_months) :]:
            if k not in months:
                want.add(k)

    fetched = 0
    skipped = 0
    errors: list[str] = []
    for key in sorted(want):
        y, m = int(key[:4]), int(key[5:7])
        raw = None
        used = None
        for url in _base._month_urls(y, m):
            raw = _base._get_bytes(url, timeout=90)
            if raw:
                used = url
                break
            time.sleep(sleep_s)
        if not raw:
            skipped += 1
            continue
        try:
            metrics = _parse_planned(raw)
        except Exception as e:
            errors.append(f"{key}: {e}")
            continue
        months[key] = {
            **metrics,
            "source_url": used,
            "fetched_at": date.today().isoformat(),
        }
        fetched += 1
        time.sleep(sleep_s)

    hist["months"] = months
    hist["updated_at"] = date.today().isoformat()
    _save_history(history_path, hist)

    series: dict[str, list[dict[str, Any]]] = {
        "planned_reg_pending_gw": [],
        "planned_pre_approval_gw": [],
        "planned_pre_approval_share_pct": [],
        "planned_gas_peaker_gw": [],
    }
    for key in sorted(months):
        if key < start[:7]:
            continue
        row = months[key]
        d = f"{key}-01"
        for sk in series:
            if sk in row and row[sk] is not None:
                series[sk].append({"date": d, "value": float(row[sk])})

    meta = {
        "source": "eia.gov/electricity/data/eia860m (Planned tab)",
        "fetched_months": fetched,
        "skipped_missing": skipped,
        "n_history": len(months),
        "errors": errors,
    }
    return series, meta
