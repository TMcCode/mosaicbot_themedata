"""Carbon Arc public Prisms — historical YoY index backfill for Kalshi KPI monthly series."""

from __future__ import annotations

import calendar
import re
import unicodedata
import urllib.request
from typing import Any

from lib.kalshi_carbon_kpi import MetricKind

_PUBLIC_URL = "https://api.carbonarc.co/v2/public-prisms"
_USER_AGENT = "mosaicbot-themedata/1.0"

_METRIC_CATEGORY: dict[str, str] = {
    "credit_card_spend": "Credit Card",
    "credit_card_spend_daily": "Credit Card",
    "foot_traffic": "Foot Traffic",
    "point_of_sale": "Point of Sale",
    "app_downloads": "App",
}

_NAME_ALIASES: dict[tuple[str, str], str] = {
    # (kalshi company name, metric) → substring to prefer in Carbon entity_name
    ("Cinemark", "foot_traffic"): "cinemark",
}

_STOP_TOKENS = frozenset(
    {
        "inc",
        "corp",
        "corporation",
        "company",
        "co",
        "llc",
        "ltd",
        "the",
        "group",
        "holdings",
        "stores",
        "store",
        "brands",
        "brand",
        "international",
    }
)


def _normalize_name(name: str) -> tuple[list[str], str]:
    s = unicodedata.normalize("NFKD", str(name or ""))
    s = s.encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    tokens = [t for t in s.split() if t and t not in _STOP_TOKENS]
    return tokens, " ".join(tokens)


def month_end_from_prism_month(month: str) -> str | None:
    """``2026-11`` → ``2026-11-30``."""
    m = re.match(r"^(\d{4})-(\d{2})$", str(month or "").strip())
    if not m:
        return None
    y, mo = int(m.group(1)), int(m.group(2))
    if mo < 1 or mo > 12:
        return None
    last = calendar.monthrange(y, mo)[1]
    return f"{y:04d}-{mo:02d}-{last:02d}"


def fetch_public_prisms(*, timeout: float = 120.0) -> dict[str, Any]:
    req = urllib.request.Request(
        _PUBLIC_URL,
        headers={"User-Agent": _USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return __import__("json").load(resp)


class PrismsIndex:
    """In-memory index of public Prisms entities for company + metric matching."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.prism_count = 0
        self._pool: dict[str, list[tuple[str, str, dict[str, Any]]]] = {}
        for prism in payload.get("prisms") or []:
            self.prism_count += 1
            category = str(prism.get("category") or "")
            title = str(prism.get("title") or "")
            for ent in prism.get("entities") or []:
                if str(ent.get("entity_representation") or "company") not in (
                    "company",
                    "",
                ):
                    continue
                self._pool.setdefault(category, []).append(
                    (title, str(ent.get("entity_name") or ""), ent)
                )

    @classmethod
    def from_api(cls) -> PrismsIndex:
        return cls(fetch_public_prisms())

    def entity_count(self) -> int:
        return sum(len(v) for v in self._pool.values())

    def match_entity(
        self, company_name: str, metric: str | MetricKind | None
    ) -> dict[str, Any] | None:
        category = _METRIC_CATEGORY.get(str(metric or ""))
        if not category:
            return None
        pool = self._pool.get(category) or []
        if not pool:
            return None

        ctoks, cstr = _normalize_name(company_name)
        if not ctoks:
            return None

        alias = _NAME_ALIASES.get((str(company_name), str(metric or "")))
        best_ent: dict[str, Any] | None = None
        best_score = 0.0
        best_title = ""

        for title, ename, ent in pool:
            etoks, estr = _normalize_name(ename)
            if alias and alias not in estr:
                continue
            score = 0.0
            if cstr and (cstr in estr or estr in cstr):
                score = 100.0 + min(len(cstr), len(estr))
            else:
                inter = set(ctoks) & set(etoks)
                if not inter:
                    continue
                score = (len(inter) / max(len(ctoks), len(etoks))) * 50.0
                if ctoks[:1] == etoks[:1]:
                    score += 10.0
            if score > best_score:
                best_score = score
                best_ent = ent
                best_title = title

        if best_ent is None or best_score < 15.0:
            return None
        return {
            **best_ent,
            "prism_title": best_title,
            "match_score": round(best_score, 2),
        }

    def hist_yoy_points(
        self, company_name: str, metric: str | MetricKind | None
    ) -> list[dict[str, Any]]:
        ent = self.match_entity(company_name, metric)
        if not ent:
            return []
        out: list[dict[str, Any]] = []
        for row in ent.get("hist_yoy") or []:
            if str(row.get("status") or "") != "complete":
                continue
            pe = month_end_from_prism_month(str(row.get("month") or ""))
            if not pe:
                continue
            try:
                val = float(row["value"])
            except (KeyError, TypeError, ValueError):
                continue
            out.append(
                {
                    "date": pe,
                    "value": round(val, 4),
                    "incomplete": False,
                    "source": "carbon_arc",
                }
            )
        out.sort(key=lambda p: str(p["date"]))
        return out


def merge_monthly_with_prisms(
    kalshi_points: list[dict[str, Any]],
    prism_points: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Carbon Arc history + Kalshi settlements; Kalshi open-month consensus wins tail."""
    by_date: dict[str, dict[str, Any]] = {}
    for p in prism_points:
        d = str(p.get("date") or "")[:10]
        if len(d) == 10:
            by_date[d] = dict(p)

    open_tail: list[dict[str, Any]] = []
    for p in kalshi_points:
        d = str(p.get("date") or "")[:10]
        if len(d) != 10:
            continue
        if p.get("incomplete"):
            open_tail.append(dict(p))
            by_date.pop(d, None)
            continue
        row = dict(p)
        row.setdefault("source", "kalshi_settlement")
        by_date[d] = row

    merged = sorted(by_date.values(), key=lambda x: str(x["date"]))
    for p in open_tail:
        d = str(p["date"])[:10]
        if not any(str(x["date"])[:10] == d for x in merged):
            p = dict(p)
            p.setdefault("source", "kalshi_consensus")
            merged.append(p)
    merged.sort(key=lambda x: str(x["date"]))
    return merged