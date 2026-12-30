#!/usr/bin/env python3
"""Add Kalshi CC score components to config/theme_scores.json (themes[] only).

Editorial (backdrop chip):
- Reported / official series dominate component weights.
- Kalshi × Carbon card index + ATM odds are a light overlay (~10–20% of enabled
  component weight per theme).
- Prefer *_cc_index + optional *_cc_atm in scores; *_cc_monthly is for charts.
- Foot / POS / app: boards first; score only with explicit low weights.

Audit: python3 scripts/patch_kalshi_cc_scores.py
Apply:  python3 scripts/patch_kalshi_cc_scores.py --write
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_RECIPE = _ROOT / "config" / "theme_scores.json"
_SRC = "kalshi_company_kpi"

# Share of enabled component weights from kalshi_company_kpi / kalshi_* keys.
KALSHI_SHARE_TARGET_LO = 0.08
KALSHI_SHARE_TARGET_HI = 0.22
WEIGHT_INDEX_LO, WEIGHT_INDEX_HI = 0.03, 0.06
WEIGHT_ATM_LO, WEIGHT_ATM_HI = 0.03, 0.04


def _is_carbon_card_component(comp: dict) -> bool:
    """Kalshi × Carbon backdrop inputs only (not election / LLM prediction markets)."""
    if comp.get("source_pack") != _SRC:
        return False
    sm = comp.get("signal_map")
    sk = str(comp.get("series_key") or "")
    if sm == "carbon_index" or sk.endswith("_cc_index"):
        return True
    if sm == "probability_centered" and sk.endswith("_cc_atm"):
        return True
    return False


def _enabled_components(theme: dict) -> list[dict]:
    out: list[dict] = []
    for c in theme.get("components") or []:
        if c.get("status") in ("disabled", "skipped"):
            continue
        if c.get("enabled") is False:
            continue
        out.append(c)
    return out


def audit_kalshi_weights(data: dict) -> list[str]:
    warnings: list[str] = []
    for theme in data.get("themes") or []:
        slug = theme.get("theme_slug") or "?"
        comps = _enabled_components(theme)
        if not comps:
            continue
        carbon = [c for c in comps if _is_carbon_card_component(c)]
        if not carbon:
            continue
        total = sum(float(c.get("weight") or 0) for c in comps)
        ksum = sum(float(c.get("weight") or 0) for c in carbon)
        if total <= 0:
            continue
        share = ksum / total
        if share < KALSHI_SHARE_TARGET_LO:
            warnings.append(
                f"{slug}: carbon card share {share:.0%} below ~{KALSHI_SHARE_TARGET_LO:.0%} "
                f"(carbon {ksum:.2f} / total {total:.2f})"
            )
        elif share > KALSHI_SHARE_TARGET_HI:
            warnings.append(
                f"{slug}: carbon card share {share:.0%} above ~{KALSHI_SHARE_TARGET_HI:.0%} "
                f"(carbon {ksum:.2f} / total {total:.2f}) — reported should dominate"
            )
        for c in carbon:
            w = float(c.get("weight") or 0)
            sk = c.get("series_key") or ""
            if c.get("signal_map") == "carbon_index" or sk.endswith("_cc_index"):
                if w < WEIGHT_INDEX_LO or w > WEIGHT_INDEX_HI:
                    warnings.append(
                        f"{slug}: {sk} weight {w} outside index band "
                        f"{WEIGHT_INDEX_LO}–{WEIGHT_INDEX_HI}"
                    )
            if c.get("signal_map") == "probability_centered" or sk.endswith("_cc_atm"):
                if w < WEIGHT_ATM_LO or w > WEIGHT_ATM_HI:
                    warnings.append(
                        f"{slug}: {sk} weight {w} outside ATM band "
                        f"{WEIGHT_ATM_LO}–{WEIGHT_ATM_HI}"
                    )
    return warnings


def _idx(series_key: str, weight: float, rationale: str) -> dict:
    return {
        "series_key": series_key,
        "metric": "raw",
        "weight": weight,
        "polarity": 1.0,
        "enabled": True,
        "source_pack": _SRC,
        "signal_map": "carbon_index",
        "min_history_points": 1,
        "rationale": rationale,
    }


def _atm(series_key: str, weight: float, rationale: str) -> dict:
    return {
        "series_key": series_key,
        "metric": "raw",
        "weight": weight,
        "polarity": 1.0,
        "enabled": True,
        "source_pack": _SRC,
        "signal_map": "probability_centered",
        "min_history_points": 3,
        "rationale": rationale,
    }


# Settled index + light ATM odds (forward period) per anchor name.
_ADDITIONS: dict[str, list[dict]] = {
    "return-to-office-24-downtown-lunch-coffee": [
        _idx("kalshi_sbuxcc_cc_index", 0.06, "Starbucks settled card index → commute coffee spend."),
        _atm("kalshi_sbuxcc_cc_atm", 0.04, "Starbucks ATM card odds → next period spend momentum."),
        _idx("kalshi_cmgcc_cc_index", 0.06, "Chipotle settled card index → fast-casual lunch spend."),
        _atm("kalshi_cmgcc_cc_atm", 0.04, "Chipotle ATM card odds → next period spend momentum."),
    ],
    "restaurant-inputs-26-chicken-buyers": [
        _idx("kalshi_mcdcc_cc_index", 0.05, "McDonald's settled card index → QSR traffic."),
        _idx("kalshi_wencc_cc_index", 0.05, "Wendy's settled card index → QSR traffic."),
    ],
    "restaurants-26-value-sit-down": [
        _idx("kalshi_cbrlcc_cc_index", 0.06, "Cracker Barrel settled card index → value sit-down demand."),
    ],
    "payments-24-integrated-pos": [
        _idx("kalshi_wmtcc_cc_index", 0.05, "Walmart settled card index → mass retail volume."),
        _idx("kalshi_tgtcc_cc_index", 0.05, "Target settled card index → general merchandise spend."),
        _idx("kalshi_costcc_cc_index", 0.04, "Costco settled card index → warehouse club spend."),
    ],
    "agentic-utilities-26-agentic-payments": [
        _idx("kalshi_amzncc_cc_index", 0.06, "Amazon settled card index → e-commerce spend rail."),
        _atm("kalshi_amzncc_cc_atm", 0.04, "Amazon ATM card odds → next period e-com spend."),
        _idx("kalshi_wmtcc_cc_index", 0.04, "Walmart settled card index → brick spend (duplicate rail read)."),
        _idx("kalshi_afrmcc_cc_index", 0.04, "Affirm settled card index → BNPL spend panel."),
    ],
    "beauty-26-prestige-beauty": [
        _idx("kalshi_ultacc_cc_index", 0.06, "Ulta settled card index → specialty beauty spend."),
        _idx("kalshi_himscc_cc_index", 0.03, "Hims settled card index → DTC beauty/wellness spend."),
    ],
    "fashion-styles-24-streetwear-sportstyle-sneaker-culture": [
        _idx("kalshi_lulucc_cc_index", 0.05, "Lululemon settled card index → athleisure spend."),
        _idx("kalshi_flcc_cc_index", 0.05, "Foot Locker settled card index → sneaker spend."),
    ],
    "home-improvement-26-home-improvement-retailers": [
        _idx("kalshi_hdcc_cc_index", 0.06, "Home Depot settled card index → project spend."),
        _idx("kalshi_lowcc_cc_index", 0.05, "Lowe's settled card index → project spend."),
    ],
    "video-games-25-premium-pc-console-publishers": [
        _idx("kalshi_bbycc_cc_index", 0.04, "Best Buy settled card index → CE / games retail."),
    ],
    "consumer-behavior-25-adult-collectibles-kidulting": [
        _idx("kalshi_fivecc_cc_index", 0.05, "Five Below settled card index → value novelty retail."),
        _idx("kalshi_asocc_cc_index", 0.04, "Academy settled card index → hobby/outdoor retail."),
    ],
    "consumer-trends-25-experience-economy": [
        _idx("kalshi_dalcc_cc_index", 0.05, "Delta settled card index → airline spend."),
        _idx("kalshi_aalcc_cc_index", 0.04, "American settled card index → airline spend."),
    ],
}


def main() -> int:
    write = "--write" in sys.argv
    data = json.loads(_RECIPE.read_text(encoding="utf-8"))
    themes = data.get("themes") or []
    by_slug = {t.get("theme_slug"): t for t in themes if t.get("theme_slug")}
    added = 0
    for slug, comps in _ADDITIONS.items():
        theme = by_slug.get(slug)
        if not theme:
            print("skip missing theme", slug)
            continue
        existing = {c.get("series_key") for c in theme.get("components") or []}
        for comp in comps:
            if comp["series_key"] in existing:
                continue
            theme.setdefault("components", []).append(comp)
            existing.add(comp["series_key"])
            added += 1
            print("add", comp["series_key"], "->", slug)
    print(f"components_added={added}")

    warnings = audit_kalshi_weights(data)
    if warnings:
        print("audit:")
        for w in warnings:
            print(" ", w)
    else:
        print("audit: ok (carbon card shares within editorial bands)")

    if write and added:
        _RECIPE.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print("wrote", _RECIPE)
    elif not write:
        print("dry-run; pass --write to persist")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())