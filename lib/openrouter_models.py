"""OpenRouter public models catalog -> daily token pricing snapshots.

No auth required for current model pricing. OpenRouter reports pricing in USD
per token; pack series convert to USD per 1M tokens for chart readability.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

API_URL = "https://openrouter.ai/api/v1/models"
UA = "mosaicbot_themedata/0.1 (+openrouter_models)"
PER_MILLION = 1_000_000.0


def _fetch_models() -> list[dict[str, Any]]:
    req = Request(API_URL, headers={"User-Agent": UA, "Accept": "application/json"})
    with urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    rows = body.get("data") or []
    if not isinstance(rows, list):
        raise RuntimeError("OpenRouter models payload missing data[]")
    return [r for r in rows if isinstance(r, dict)]


def load_model_index() -> dict[str, dict[str, Any]]:
    return {str(r.get("id") or ""): r for r in _fetch_models() if r.get("id")}


def _to_per_million(raw: Any) -> float | None:
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    return round(val * PER_MILLION, 6)


def current_price_per_million(
    model_id: str,
    *,
    dimension: str,
    index: dict[str, dict[str, Any]] | None = None,
) -> tuple[float, dict[str, Any]]:
    rows = index or load_model_index()
    row = rows.get(model_id)
    if not row:
        raise RuntimeError(f"OpenRouter model not found: {model_id}")
    pricing = row.get("pricing") or {}
    raw_key = "prompt" if dimension == "prompt" else "completion"
    val = _to_per_million(pricing.get(raw_key))
    if val is None:
        raise RuntimeError(f"OpenRouter {model_id} missing pricing.{raw_key}")
    meta = {
        "model_id": model_id,
        "name": row.get("name"),
        "canonical_slug": row.get("canonical_slug"),
        "context_length": row.get("context_length"),
        "source": "openrouter_models",
        "url": f"https://openrouter.ai/{model_id}",
    }
    return val, meta


def points_from_history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    by_day: dict[str, float] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        d = row.get("date")
        v = row.get("value")
        if d is None or v is None:
            continue
        by_day[str(d)[:10]] = float(v)
    return [{"date": d, "value": by_day[d]} for d in sorted(by_day)]


def snapshot_price_history(
    model_id: str,
    *,
    dimension: str,
    history_path: Path | None = None,
    index: dict[str, dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    value, meta = current_price_per_million(model_id, dimension=dimension, index=index)
    by_day: dict[str, float] = {}
    if history_path is not None:
        for p in points_from_history(history_path):
            by_day[p["date"]] = float(p["value"])
    today = datetime.now(timezone.utc).date().isoformat()
    by_day[today] = value

    if history_path is not None:
        history_path.parent.mkdir(parents=True, exist_ok=True)
        fetched_at = datetime.now(timezone.utc).isoformat()
        lines = []
        for d in sorted(by_day):
            row: dict[str, Any] = {"date": d, "value": round(float(by_day[d]), 6)}
            if d == today:
                row.update(
                    {
                        "fetched_at": fetched_at,
                        "model_id": model_id,
                        "dimension": dimension,
                        "source": "openrouter_models",
                    }
                )
            lines.append(json.dumps(row, separators=(",", ":")))
        history_path.write_text(
            "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8"
        )

    pts = [{"date": d, "value": round(by_day[d], 6)} for d in sorted(by_day)]
    meta["dimension"] = dimension
    meta["price_per_million"] = value
    meta["n"] = len(pts)
    return pts, meta
