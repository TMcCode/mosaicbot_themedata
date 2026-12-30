"""Editorial equity tickers for Kalshi Carbon KPI company rows."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_MAP = _ROOT / "config" / "kalshi_company_equity.json"


@lru_cache(maxsize=1)
def _load_map(path: str | None = None) -> dict[str, Any]:
    p = Path(path) if path else _DEFAULT_MAP
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def resolve_company_tickers(
    company_id: str,
    company_name: str,
    guessed: list[str] | None = None,
    *,
    map_path: str | None = None,
) -> list[str]:
    """Return sorted equity symbols for a KPI brand row."""
    cfg = _load_map(map_path)
    cid = str(company_id or "").strip().lower()
    cname = str(company_name or "").strip()

    by_id: dict[str, list[str]] = cfg.get("by_company_id") or {}
    if cid and cid in by_id:
        return _norm_symbols(by_id[cid])

    by_name: dict[str, list[str]] = cfg.get("by_company_name") or {}
    if cname and cname in by_name:
        return _norm_symbols(by_name[cname])

    suppress_raw = (cfg.get("suppress_guess") or {}).get(cid) or []
    suppress = {str(s).upper() for s in suppress_raw}
    out: list[str] = []
    for sym in guessed or []:
        s = str(sym or "").strip().upper()
        if not s or s in suppress:
            continue
        out.append(s)
    return sorted(set(out))


def _norm_symbols(symbols: list[str]) -> list[str]:
    return sorted({str(s).strip().upper() for s in symbols if str(s).strip()})


def apply_equity_map_to_dashboard(dashboard: dict[str, Any]) -> dict[str, Any]:
    """Rewrite ``companies[].tickers`` from config + suppress bad guesses."""
    companies = dashboard.get("companies")
    if not isinstance(companies, list):
        return dashboard
    for company in companies:
        if not isinstance(company, dict):
            continue
        resolved = resolve_company_tickers(
            str(company.get("id") or ""),
            str(company.get("name") or ""),
            list(company.get("tickers") or []),
        )
        company["tickers"] = resolved
    return dashboard