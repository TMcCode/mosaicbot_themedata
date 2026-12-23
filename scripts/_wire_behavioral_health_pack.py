#!/usr/bin/env python3
"""Wire Hospitals '26: Behavioral Health Facilities pack + forums."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from lib import r2 as r2lib  # noqa: E402

THEME = "Hospitals '26: Behavioral Health Facilities"
SLUG = "hospitals-26-behavioral-health-facilities"
GROUP = "Hospitals"
GROUP_SLUG = "hospitals"
PACK = "behavioral_health"
FORUMS_PACK = "behavioral_health_forums"

REUSE = [
    (
        "hca_medicaid_revenue",
        "ambulatory_outpatient",
        "Soft public-payer pressure — HCA has no psych segment",
    ),
    (
        "hca_managed_medicaid_revenue",
        "ambulatory_outpatient",
        "Soft Managed Medicaid — public-payer adjacency",
    ),
    (
        "cms_medicaid_chip_enrollment",
        "political_regimes",
        "Soft Medicaid rolls — IMD/public-payer volume backdrop",
    ),
]


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _catalog_series(name: str) -> list[dict]:
    return _load(ROOT / "config" / f"{name}_catalog.json").get("series") or []


def wire_themes():
    p = ROOT / "config" / "themes.json"
    d = _load(p)
    items = d["themes"] if isinstance(d, dict) and "themes" in d else d
    notes = (
        "UHS Behavioral + ACHC US/UK + LFST + psych hospital PPI "
        "(all/Medicaid/commercial) + QSS 6222 + CDC overdose + NHS OAP bed days "
        "+ Federal Register parity/IPF/IMD + SAMHSA CMHC grants + transcripts. "
        "Forums: r/psychiatry + r/nursing inpatient ops; r/therapists outpatient. "
        "Soft-attaches HCA Medicaid and Medicaid+CHIP enrollment. "
        "Differs from Ambulatory (ASC/RTT) — owns psych beds / SUD / parity."
    )
    entry = {
        "theme": THEME,
        "theme_slug": SLUG,
        "group": GROUP,
        "group_slug": GROUP_SLUG,
        "status": "active",
        "stockthemes": True,
        "packs": [
            PACK,
            FORUMS_PACK,
            "ambulatory_outpatient",
            "political_regimes",
        ],
        "notes": notes,
    }
    found = False
    for i, row in enumerate(items):
        if row.get("theme_slug") == SLUG:
            packs = list(row.get("packs") or [])
            for pk in entry["packs"]:
                if pk not in packs:
                    packs.append(pk)
            entry["packs"] = packs
            items[i] = entry
            found = True
            break
    if not found:
        items.append(entry)
    _save(p, d)


def wire_datasets():
    p = ROOT / "config" / "datasets.json"
    d = _load(p)
    rows = d["datasets"] if isinstance(d, dict) and "datasets" in d else d
    by_id = {r["id"]: i for i, r in enumerate(rows) if isinstance(r, dict) and "id" in r}
    for pack_name in (PACK, FORUMS_PACK):
        for s in _catalog_series(pack_name):
            did = s["dataset_id"]
            rec = {
                "id": did,
                "name": s.get("display_name") or s.get("label"),
                "source": s.get("source"),
                "license": "free",
                "status": "active",
                "access": s.get("access", "api"),
                "cadence": s.get("cadence", "weekly"),
                "as_of_semantics": s.get("as_of_semantics", "period_end"),
                "pack": pack_name,
                "series_keys": [s["key"]],
            }
            if did in by_id:
                rows[by_id[did]].update(rec)
            else:
                by_id[did] = len(rows)
                rows.append(rec)
    _save(p, d)
    return d


def wire_attachments():
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    atts = d.setdefault("attachments", [])
    existing = {
        (a.get("theme_slug"), a.get("series_key"), a.get("ticker"), a.get("scope"))
        for a in atts
    }

    def add(*, series_key, scope="theme", ticker=None, pack=None, note=None):
        key = (SLUG, series_key, ticker, scope)
        if key in existing:
            return
        row = {
            "scope": scope,
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": ticker,
            "series_key": series_key,
            "pack": pack or PACK,
        }
        if note:
            row["note"] = note
        atts.append(row)
        existing.add(key)

    for s in _catalog_series(PACK):
        add(series_key=s["key"], pack=PACK)
    for s in _catalog_series(FORUMS_PACK):
        add(series_key=s["key"], pack=FORUMS_PACK)
    for series_key, pack, note in REUSE:
        add(series_key=series_key, pack=pack, note=note)

    ticker_map = {
        "UHS": ["uhs_behavioral_revenue", "uhs_acute_care_revenue"],
        "ACHC": ["achc_us_facilities", "achc_uk_facility"],
        "LFST": ["lfst_revenue"],
        "HCA": ["hca_medicaid_revenue", "hca_managed_medicaid_revenue"],
        "AMBEA.ST": ["ambea_revenue"],
        "CLARI.PA": ["clariane_revenue"],
        "EMEIS.PA": ["emeis_revenue"],
        "RHC.AU": ["ramsay_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            add(series_key=k, scope="ticker", ticker=ticker)

    _save(p, d)
    return d


def wire_boards():
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    recipes = [
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": ["uhs_behavioral_revenue", "achc_us_facilities"],
            "sum_series_key": "bh_us_operator_stack",
            "display_name": "US behavioral operators (UHS Behavioral + ACHC US)",
            "section": "primary",
            "why_it_matters": "Core thesis — freestanding / specialized inpatient behavioral capacity.",
        },
        {
            "series_key": "uhs_behavioral_share",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "UHS mix toward Behavioral vs Acute — specialized capacity share.",
        },
        {
            "series_key": "psych_hospital_ppi",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Psychiatric hospital PPI — facility pricing / reimbursement yield.",
        },
        {
            "chart_type": "multi_line",
            "metric": "m3_avg_yoy_pct",
            "series_keys": [
                "psych_hospital_ppi_commercial",
                "psych_hospital_ppi_medicaid",
            ],
            "display_name": "Psych PPI commercial vs Medicaid YoY",
            "section": "primary",
            "why_it_matters": "Parity / commercial rate realization vs public-payer schedule pressure.",
        },
        {
            "series_key": "qss_psych_hospital_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "NAICS 6222 sector revenue — for-profit + nonprofit psych/SUD hospitals.",
        },
        {
            "series_key": "cdc_overdose_deaths",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "SUD acuity pulse — CTC / addiction treatment demand backdrop.",
        },
        {
            "series_key": "nhs_oap_bed_days",
            "metric": "m3_avg",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "NHS out-of-area psych bed days — UK independent-sector (Elysium/Ramsay) demand. Not RTT.",
        },
        {
            "series_key": "bh_reg_mandate_docs",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Federal Register MHPAEA / IMD / IPF / staffing intensity.",
        },
        {
            "series_key": "lfst_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Outpatient / hybrid therapy foil — PHP-IOP step-down adjacency.",
        },
        {
            "series_key": "hca_medicaid_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Soft public-payer pressure — HCA has no behavioral segment.",
        },
        {
            "series_key": "usaspending_samhsa_cmhc",
            "metric": "m3_avg",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "SAMHSA CMHC block grants — state system funding / referral solvency. Prefer level.",
        },
        {
            "chart_type": "multi_line",
            "metric": "m3_avg_yoy_pct",
            "series_keys": [
                "psych_hospital_employment",
                "residential_mh_employment",
                "outpatient_mh_employment",
            ],
            "display_name": "Behavioral health payroll growth (Inpatient vs Residential vs Outpatient)",
            "section": "primary",
            "why_it_matters": "NAICS 6222/6232/62142 staffing expansion — unlocking licensed beds vs outpatient growth.",
        },
        {
            "series_key": "residential_mh_wages",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "NAICS 6232 residential MH/SUD wage inflation — direct staffing cost pressure for UHS/ACHC.",
        },
        {
            "series_key": "bh_transcript_keywords",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "JV / contract labor / medical necessity / PHP-IOP / parity language on calls.",
        },
        {
            "series_key": "bh_inpatient_ops_mentions",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "r/psychiatry + r/nursing talk on beds, boarding, staffing, prior auth.",
        },
        {
            "series_key": "bh_sub_psychiatry_volume",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "r/psychiatry community volume — do not stack with r/nursing (general sub).",
        },
        {
            "series_key": "bh_outpatient_platform_mentions",
            "metric": "level",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "r/therapists LifeStance / PHP-IOP talk — separate from inpatient ops.",
        },
        {
            "series_key": "bh_inpatient_ops_sentiment",
            "metric": "level",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Clinician sentiment on bed/staffing/prior-auth posts.",
        },
        {
            "series_key": "ramsay_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Ramsay totals (semiannual) — UK/Aus hospital foil beside NHS OAP.",
        },
        {
            "series_key": "hospital_employment",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "more",
            "why_it_matters": "Broad all-hospital employment fallback (NAICS 622).",
        },
    ]
    d["boards"] = [
        b
        for b in (d.get("boards") or [])
        if not (b.get("theme_slug") == SLUG and b.get("scope") == "theme")
    ]
    d["boards"].append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": None,
            "recipes": recipes,
        }
    )
    _save(p, d)
    return d


def wire_scores():
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d["themes"] if isinstance(d, dict) and "themes" in d else d
    recipe = {
        "score_id": "behavioral_health_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "label": "Behavioral health facilities backdrop",
        "status": "active",
        "signal": {
            "yoy_clip_pct": 40.0,
            "exclude_incomplete_month": True,
            "history_smooth_months": 3,
        },
        "components": [
            {
                "series_key": "bh_us_operator_stack",
                "metric": "yoy_pct",
                "weight": 1.3,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "UHS Behavioral + ACHC US — primary operator pulse.",
            },
            {
                "series_key": "psych_hospital_ppi",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Facility pricing / reimbursement yield.",
            },
            {
                "series_key": "qss_psych_hospital_revenue",
                "metric": "yoy_pct",
                "weight": 0.6,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Sector NAICS 6222 revenue.",
            },
            {
                "series_key": "psych_hospital_ppi_commercial",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Commercial psych rate realization / parity.",
            },
            {
                "series_key": "lfst_revenue",
                "metric": "yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Outpatient step-down adjacency.",
            },
            {
                "series_key": "cdc_overdose_deaths",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.25,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "SUD demand backdrop (soft).",
            },
            {
                "series_key": "bh_reg_mandate_docs",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.2,
                "polarity": -1.0,
                "enabled": True,
                "yoy_clip_pct": 80.0,
                "rationale": "Regulatory scrutiny intensity (bearish polarity).",
            },
            {
                "series_key": "psych_hospital_employment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.3,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "NAICS 6222 psych hospital payrolls — staffing capacity to unlock licensed beds.",
            },
            {
                "series_key": "residential_mh_wages",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.25,
                "polarity": -1.0,
                "enabled": True,
                "rationale": "NAICS 6232 residential MH/SUD wage inflation — direct margin headwind (bearish polarity).",
            },
            {
                "series_key": "nhs_oap_bed_days",
                "metric": "yoy_pct",
                "weight": 0.2,
                "polarity": 1.0,
                "enabled": False,
                "rationale": "Chart-only UK — short history.",
            },
        ],
        "notes": (
            "US operator stack + psych PPI dominate. Forums / SAMHSA / HCA Medicaid "
            "chart-only. Differs from ambulatory ASC stack."
        ),
    }
    if isinstance(themes, dict):
        themes[SLUG] = recipe
    else:
        found = False
        for i, row in enumerate(themes):
            if row.get("theme_slug") == SLUG:
                themes[i] = recipe
                found = True
                break
        if not found:
            themes.append(recipe)
    _save(p, d)


def wire_schedule():
    p = ROOT / "config" / "update_schedule.json"
    d = _load(p)
    packs = d.get("packs") or []
    by_id = {r["id"]: i for i, r in enumerate(packs) if isinstance(r, dict) and "id" in r}
    for rec in [
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Thu"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "Behavioral health — UHS/ACHC + psych PPI + CDC/NHS OAP + FR/SAMHSA.",
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Sun"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS_PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS_PACK}/latest.json",
            },
            "description": "Weekly BH forums (r/psychiatry + r/nursing + r/therapists).",
        },
    ]:
        if rec["id"] in by_id:
            packs[by_id[rec["id"]]].update(rec)
        else:
            packs.append(rec)
    _save(p, d)


def main():
    wire_themes()
    ds = wire_datasets()
    att = wire_attachments()
    bds = wire_boards()
    wire_scores()
    wire_schedule()
    themes = json.loads((ROOT / "config" / "themes.json").read_text(encoding="utf-8"))
    r2lib.put_json("themedata/themes.json", themes)
    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", bds)
    print(f"Wired {PACK} + {FORUMS_PACK} and synced editorial configs to R2.")


if __name__ == "__main__":
    main()
