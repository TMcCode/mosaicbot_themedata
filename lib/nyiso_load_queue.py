"""NYISO interconnection Load Projects queue — data-center MW snapshot.

Downloads the public queue workbook and sums Peak MW for data-center end-use
codes (DAT / DAT-AI / DAT-CM) plus name heuristics. Point-in-time: callers
append the latest snapshot into local/R2 history on each pack run.
"""

from __future__ import annotations

import io
import re
import urllib.request
from datetime import datetime, timezone
from typing import Any

import openpyxl

QUEUE_URL = (
    "https://www.nyiso.com/documents/20142/1407078/NYISO-Interconnection-Queue.xlsx"
)
UA = "mosaicbot_themedata/0.1 (+data_center_buildout; NYISO queue read-only)"

_DC_END_USE = frozenset({"DAT", "DAT-AI", "DAT-CM"})
_NAME_RX = re.compile(
    r"data\s*center|datacenter|\bai\s+data|\bDAT[- ]?AI\b",
    re.I,
)


def fetch_workbook_bytes(*, timeout: int = 90) -> bytes:
    req = urllib.request.Request(QUEUE_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def summarize_load_projects(xlsx_bytes: bytes) -> dict[str, Any]:
    wb = openpyxl.load_workbook(
        io.BytesIO(xlsx_bytes), read_only=True, data_only=True
    )
    if "Load Projects" not in wb.sheetnames:
        raise RuntimeError("NYISO workbook missing 'Load Projects' sheet")
    ws = wb["Load Projects"]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise RuntimeError("NYISO Load Projects empty")
    hdr = [str(h).strip() if h is not None else "" for h in rows[0]]
    idx = {h: i for i, h in enumerate(hdr) if h}
    need = ("Peak MW load", "End-Use", "Project: Project Name")
    for col in need:
        if col not in idx:
            raise RuntimeError(f"NYISO Load Projects missing column {col!r}")

    n_all = 0
    mw_all = 0.0
    n_dc = 0
    mw_dc = 0.0
    by_end: dict[str, float] = {}
    for r in rows[1:]:
        if not r or r[0] is None:
            continue
        n_all += 1
        try:
            mw = float(r[idx["Peak MW load"]] or 0)
        except (TypeError, ValueError):
            mw = 0.0
        mw_all += mw
        end_raw = r[idx["End-Use"]]
        end = str(end_raw).strip().upper() if end_raw is not None else ""
        name = str(r[idx["Project: Project Name"]] or "")
        if end:
            by_end[end] = by_end.get(end, 0.0) + mw
        is_dc = end in _DC_END_USE or bool(_NAME_RX.search(name))
        if is_dc:
            n_dc += 1
            mw_dc += mw

    as_of = datetime.now(timezone.utc).date().isoformat()
    return {
        "as_of": as_of,
        "n_load_projects": n_all,
        "mw_load_projects": round(mw_all, 2),
        "n_dc_projects": n_dc,
        "mw_dc_projects": round(mw_dc, 2),
        "mw_by_end_use": {k: round(v, 2) for k, v in sorted(by_end.items())},
        "source_url": QUEUE_URL,
    }


def append_history(
    hist_path,
    *,
    metric: str = "mw",
) -> list[dict[str, float]]:
    """Fetch latest queue, append snapshot, return history points.

    ``metric``: ``mw`` → megawatts; ``count`` → project count.
    """
    from pathlib import Path

    hist_path = Path(hist_path)
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    snap = summarize_load_projects(fetch_workbook_bytes())
    value = (
        float(snap["mw_dc_projects"])
        if metric == "mw"
        else float(snap["n_dc_projects"])
    )
    row = {
        "date": snap["as_of"],
        "value": value,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "n_dc_projects": snap["n_dc_projects"],
        "mw_dc_projects": snap["mw_dc_projects"],
        "n_load_projects": snap["n_load_projects"],
        "mw_by_end_use": snap["mw_by_end_use"],
    }
    # merge prior
    prior: list[dict[str, Any]] = []
    if hist_path.exists():
        import json

        for line in hist_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            prior.append(json.loads(line))
    by_date = {str(p.get("date")): p for p in prior if p.get("date")}
    by_date[row["date"]] = row
    ordered = [by_date[d] for d in sorted(by_date)]
    import json

    hist_path.write_text(
        "".join(json.dumps(p, separators=(",", ":")) + "\n" for p in ordered),
        encoding="utf-8",
    )
    return [{"date": str(p["date"]), "value": float(p["value"])} for p in ordered]
