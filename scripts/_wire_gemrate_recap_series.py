#!/usr/bin/env python3
"""Wire GemRate monthly all-grader recap series (idempotent).

Adds total cards graded across graders, non-PSA volume and PSA share to the
``adult_collectibles`` pack; attaches to Adult Collectibles + GME ticker.
Run ``python scripts/assign_serials.py --pack adult_collectibles`` afterwards.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = "adult_collectibles"
THEME = "Consumer Behavior '25: Adult Collectibles & Kidulting"
SLUG = "consumer-behavior-25-adult-collectibles-kidulting"

COMMON = {
    "source": "gemrate",
    "frequency": "monthly",
    "derived": ["yoy_pct", "m3_avg_yoy_pct"],
    "scope_default": "theme",
    "access": "scrape",
    "cadence": "weekly",
    "as_of_semantics": "period_end",
}
SERIES = [
    {
        **COMMON,
        "key": "grading_total_all_graders",
        "metric_field": "grading_total_all_graders",
        "label": "GemRate total cards graded across PSA, CGC, Beckett, SGC & TAG (monthly)",
        "official_name": "GemRate monthly grading recap \u2014 PSA + CGC + Beckett + SGC + TAG cards graded (complete calendar months)",
        "short_name": "All-grader volume",
        "display_name": "Cards graded per month across all major graders",
        "unit": "count",
        "chart_type": "bar",
        "usefulness": 5,
        "dataset_id": "grading_total_all_graders",
    },
    {
        **COMMON,
        "key": "grading_non_psa_volume",
        "metric_field": "grading_non_psa_volume",
        "label": "GemRate cards graded excluding PSA (CGC + Beckett + SGC + TAG, monthly)",
        "official_name": "GemRate monthly grading recap \u2014 CGC + Beckett + SGC + TAG cards graded (complete calendar months)",
        "short_name": "Non-PSA volume",
        "display_name": "Cards graded per month by non-PSA graders",
        "unit": "count",
        "chart_type": "bar",
        "usefulness": 4,
        "dataset_id": "grading_non_psa_volume",
    },
    {
        **COMMON,
        "key": "psa_share_of_grading_pct",
        "metric_field": "psa_share_of_grading_pct",
        "label": "GemRate PSA share of cards graded across major graders (%)",
        "official_name": "GemRate monthly grading recap \u2014 PSA cards graded / (PSA + CGC + Beckett + SGC + TAG) (%)",
        "short_name": "PSA grading share",
        "display_name": "PSA share of cards graded across major graders (%)",
        "unit": "percent",
        "derived": [],
        "chart_type": "line",
        "usefulness": 4,
        "dataset_id": "psa_share_of_grading_pct",
    },
]
WHY = {
    "grading_total_all_graders": "Total cards submitted for grading across the major graders \u2014 a direct gauge of collector and reseller activity that PSA volume alone understates.",
    "grading_non_psa_volume": "Grading volume at CGC, Beckett, SGC and TAG \u2014 shows whether alternative graders are taking submissions from PSA.",
    "psa_share_of_grading_pct": "PSA's share of all cards graded \u2014 a falling share signals competitors winning volume; a rising share signals the incumbent's pricing and brand power.",
}


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p, d, ascii_=False):
    p.write_text(json.dumps(d, indent=2, ensure_ascii=ascii_) + "\n", encoding="utf-8")


def main() -> None:
    cp = ROOT / "config" / f"{PACK}_catalog.json"
    cat = _load(cp)
    have = {s["key"] for s in cat["series"]}
    add = [s for s in SERIES if s["key"] not in have]
    cat["series"].extend(add)
    _save(cp, cat, True)

    dp = ROOT / "config" / "datasets.json"
    ds = _load(dp)
    rows = ds["datasets"] if isinstance(ds, dict) else ds
    have_d = {r["id"] for r in rows}
    for s in SERIES:
        if s["key"] in have_d:
            continue
        rows.append({"id": s["key"], "name": s["display_name"], "source": "gemrate", "license": "free",
                     "status": "active", "access": "scrape", "cadence": "weekly",
                     "as_of_semantics": "period_end", "pack": PACK, "series_keys": [s["key"]]})
    _save(dp, ds, True)

    ap = ROOT / "config" / "series_attachments.json"
    att = _load(ap)
    arows = att["attachments"] if isinstance(att, dict) and "attachments" in att else att
    have_a = {(r.get("scope"), r.get("theme_slug"), r.get("ticker"), r.get("series_key")) for r in arows}
    n = 0
    wants = [("theme", None, s["key"]) for s in SERIES]
    wants += [("ticker", "GME", k) for k in ("grading_total_all_graders", "psa_share_of_grading_pct")]
    for scope, tk, key in wants:
        if (scope, SLUG, tk, key) in have_a:
            continue
        r = {"scope": scope, "theme": THEME, "theme_slug": SLUG, "ticker": tk, "series_key": key}
        if scope == "ticker":
            r["pack"] = PACK
        arows.append(r)
        n += 1
    _save(ap, att)

    bp = ROOT / "config" / "default_boards.json"
    boards = _load(bp)
    board = next(b for b in boards["boards"] if b["theme_slug"] == SLUG and not b.get("ticker") and b["scope"] == "theme")
    recs = board["recipes"]
    present = json.dumps(recs)
    pos = next((i + 1 for i, r in enumerate(recs) if r.get("series_key") == "psa_monthly_grades"), len(recs))
    new = []
    for s in SERIES:
        if f'"{s["key"]}"' in present:
            continue
        new.append({"chart_type": s["chart_type"], "metric": "level", "series_key": s["key"], "why_it_matters": WHY[s["key"]]})
    recs[pos:pos] = new
    _save(bp, boards)
    print(f"catalog +{len(add)}; attachments +{n}; recipes +{len(new)}")


if __name__ == "__main__":
    main()
