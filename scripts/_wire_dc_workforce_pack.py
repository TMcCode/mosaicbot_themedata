#!/usr/bin/env python3
"""Wire Data Centers '26: Data Center Workforce Training pack + forums."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.env import load_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402

load_env()

THEME = "Data Centers '26: Data Center Workforce Training"
SLUG = "data-centers-26-data-center-workforce-training"
GROUP = "Data Centers"
GROUP_SLUG = "data-centers"
PACK = "dc_workforce"
FORUMS_PACK = "dc_workforce_forums"

SOFT_ATTACH = [
    (
        "census_private_dc_construction",
        "dc_permitting",
        "US private data-center construction spending — demand for trained MEP labor.",
    ),
    (
        "construction_jolts_openings",
        "aec_software",
        "Construction job openings — tightness in the trades that hire graduates.",
    ),
    (
        "construction_employment",
        "data_center_buildout",
        "Broad US construction payrolls beside electrical and HVAC contractor employment.",
    ),
    (
        "construction_avg_hourly_earnings",
        "data_center_buildout",
        "Construction wages versus instructor pay at trade schools.",
    ),
    (
        "fix_electrical_revenue",
        "data_center_buildout",
        "Comfort Systems electrical revenue — contractor demand for licensed electricians.",
    ),
    (
        "eme_electrical_revenue",
        "data_center_buildout",
        "EMCOR US electrical construction revenue — MEP labor pull-through.",
    ),
    (
        "us_dc_specialty_trade_revenue",
        "data_center_buildout",
        "FIX+EME mechanical and electrical trade revenue stack.",
    ),
    (
        "vip_power",
        "aec_software",
        "US power construction spending — grid work that needs electricians.",
    ),
    (
        "hs_capex_stack",
        "hyperscalers",
        "Hyperscaler CapEx — upstream demand for data-center technicians.",
    ),
    (
        "hs_kalshi_dc_construction",
        "hyperscalers",
        "Kalshi odds on US data-center construction spending.",
    ),
    (
        "hs_kalshi_americas_dc_capacity",
        "hyperscalers",
        "Kalshi odds on Americas data-center capacity.",
    ),
]


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _catalog_series(name: str) -> list[dict]:
    return _load(ROOT / "config" / f"{name}_catalog.json").get("series") or []


def wire_themes() -> dict:
    p = ROOT / "config" / "themes.json"
    d = _load(p)
    items = d["themes"] if isinstance(d, dict) and "themes" in d else d
    notes = (
        "UTI/LINC trade-school revenue, deferred tuition, campus CapEx, student "
        "starts, and average students; IPEDS electrician and HVAC completions; "
        "China vocational operator revenue; BLS electrical and HVAC contractor "
        "payrolls and wages; OEWS electrician and HVAC occupation stock; BLS "
        "technical and trade school employment; Indeed installation, construction, "
        "and instructor postings; FRED nonresidential and educational construction "
        "plus electrical-equipment PPI; College Scorecard campus enrollment; "
        "Perkins and Registered Apprenticeship grants; Wikipedia career interest; "
        "earnings-call keywords. Forums: r/HVAC + r/electricians + r/datacenter "
        "trade-school brands and skilled-trades shortage talk. Attaches Census DC "
        "construction, JOLTS, MEP contractor segments, hyperscaler CapEx, and "
        "Kalshi DC construction and capacity markets from existing packs."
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
            "dc_permitting",
            "data_center_buildout",
            "aec_software",
            "hyperscalers",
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
    return d


def wire_datasets() -> dict:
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
    rows[:] = [
        r
        for r in rows
        if not (
            isinstance(r, dict)
            and r.get("id") == "china_quarterly_edu_revenue"
            and r.get("pack") == PACK
        )
    ]
    _save(p, d)
    return d


def wire_attachments() -> dict:
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    atts = d.setdefault("attachments", [])
    atts[:] = [
        a
        for a in atts
        if not (
            a.get("theme_slug") == SLUG
            and a.get("series_key")
            in (
                "kalshi_datacenter_construction_90b",
                "china_quarterly_edu_revenue",
            )
        )
    ]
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
    for series_key, pack, note in SOFT_ATTACH:
        add(series_key=series_key, pack=pack, note=note)

    ticker_map = {
        "UTI": [
            "uti_revenue",
            "uti_student_starts",
            "uti_avg_students",
            "uti_deferred_tuition",
            "uti_capex",
            "uti_employees",
            "uti_scorecard_enrollment",
            "wiki_uti_pageviews",
        ],
        "LINC": [
            "linc_revenue",
            "linc_student_starts",
            "linc_student_start_growth",
            "linc_avg_student_population_growth",
            "linc_deferred_tuition",
            "linc_capex",
            "linc_employees",
            "linc_scorecard_enrollment",
            "wiki_lincoln_tech_pageviews",
        ],
        "003032.SHE": ["chuanzhi_edu_revenue"],
        "0667.HK": ["china_east_edu_revenue"],
        "0839.HK": ["china_edu_group_revenue"],
        "1756.HK": ["china_sci_edu_revenue"],
        "1890.HK": ["china_kepei_revenue"],
        "2001.HK": ["china_new_higher_edu_revenue"],
        "6913.HK": ["south_china_voc_revenue"],
    }
    for ticker, keys in ticker_map.items():
        for k in keys:
            add(series_key=k, scope="ticker", ticker=ticker, pack=PACK)

    _save(p, d)
    return d


def _recipe_key(recipe: dict) -> str:
    keys = recipe.get("series_keys") or []
    if keys:
        return "multi:" + "+".join(sorted(keys))
    return "one:" + (recipe.get("series_key") or "")


def _company_recipe(series_key: str, why: str, *, metric="raw", chart_type="bar") -> dict:
    return {
        "series_key": series_key,
        "metric": metric,
        "chart_type": chart_type,
        "why_it_matters": why,
    }


def wire_boards() -> dict:
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    recipes = [
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": ["uti_revenue", "linc_revenue"],
            "sum_series_key": "us_trade_school_revenue",
            "display_name": "US trade-school operator revenue (UTI + Lincoln)",
            "section": "primary",
            "why_it_matters": "Reported tuition revenue at the two US listed trade-school operators training electricians, HVAC techs, and other skilled trades.",
        },
        {
            "series_key": "uti_student_starts",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Quarterly new-student starts disclosed by Universal Technical Institute — the operator print behind skilled-trades enrollment growth.",
        },
        {
            "series_key": "linc_student_start_growth",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Lincoln disclosed quarterly student-start growth — the operator print when start counts are not published.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": [
                "ipeds_electrician_completions",
                "ipeds_hvac_completions",
            ],
            "sum_series_key": "ipeds_electrician_hvac_completions",
            "display_name": "US electrician and HVAC program completions",
            "section": "primary",
            "why_it_matters": "National first-major awards from electrician and HVAC programs — graduate supply into the trades.",
        },
        {
            "series_key": "us_trade_school_deferred",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Unearned tuition on the balance sheet — a lead on enrolled students not yet recognized as revenue.",
        },
        {
            "series_key": "census_private_dc_construction",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "US private data-center construction spending — the build pipeline that pulls licensed electricians and HVAC technicians.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": [
                "electrical_contractor_employment",
                "hvac_contractor_employment",
            ],
            "sum_series_key": "mep_contractor_employment",
            "display_name": "US electrical and HVAC contractor employment",
            "section": "primary",
            "why_it_matters": "Payroll jobs at electrical and HVAC/plumbing contractors that absorb trade-school graduates.",
        },
        {
            "series_key": "trade_school_employment",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Employment at US technical and trade schools — instructor and campus staffing capacity.",
        },
        {
            "chart_type": "multi_line",
            "metric": "wma4",
            "series_keys": [
                "indeed_installation_maintenance_postings",
                "indeed_construction_postings",
                "indeed_education_instruction_postings",
            ],
            "display_name": "Indeed installation, construction, and instructor job postings (4W avg)",
            "section": "primary",
            "why_it_matters": "Hiring demand for technicians, construction trades, and the instructors who staff trade-school classrooms.",
        },
        {
            "series_key": "construction_jolts_openings",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Construction job openings — tightness in the trades that hire vocational graduates.",
        },
        {
            "series_key": "china_east_edu_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "China vocational operator behind Xinhua Internet and Wisezone data-technology programs.",
        },
        {
            "series_key": "dcw_skilled_trades_shortage_mentions",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Weekly forum talk on electrician and HVAC shortages, apprenticeships, and data-center technician training.",
        },
        {
            "series_key": "dcw_trade_brand_mentions",
            "metric": "raw",
            "chart_type": "bar",
            "section": "primary",
            "why_it_matters": "Forum mentions of trade-school brands and trade-school pathways.",
        },
        {
            "series_key": "dcw_skilled_trades_sentiment",
            "metric": "raw",
            "chart_type": "line",
            "section": "primary",
            "why_it_matters": "Community tone on skilled-trades training, shortages, and apprenticeship posts.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": [
                "dcw_sub_hvac_volume",
                "dcw_sub_electricians_volume",
                "dcw_sub_datacenter_volume",
            ],
            "display_name": "Forum community volume (r/HVAC + r/electricians + r/datacenter)",
            "section": "primary",
            "why_it_matters": "Weekly post volume in the HVAC, electrician, and data-center communities.",
        },
        {
            "series_key": "uti_avg_students",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "UTI average full-time active students — the enrolled population that drives tuition revenue.",
        },
        {
            "series_key": "us_trade_school_capex",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Campus and lab capital spending that expands physical seat capacity for skilled-trades programs.",
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "series_keys": [
                "electrical_contractor_ahe",
                "hvac_contractor_ahe",
            ],
            "display_name": "Electrical vs HVAC contractor average hourly earnings",
            "section": "more",
            "why_it_matters": "Craft wages that compete with trade-school instructor pay and support graduate placement.",
        },
        {
            "series_key": "linc_avg_student_population_growth",
            "metric": "raw",
            "chart_type": "line",
            "section": "more",
            "why_it_matters": "Lincoln disclosed growth in average student population.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": [
                "oews_electrician_employment",
                "oews_hvac_employment",
            ],
            "sum_series_key": "oews_mep_occupation_employment",
            "display_name": "US electrician and HVAC occupation employment",
            "section": "more",
            "why_it_matters": "May occupation stock for electricians and HVAC technicians, beside monthly contractor payrolls.",
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "series_keys": [
                "oews_electrician_annual_wage",
                "oews_hvac_annual_wage",
            ],
            "display_name": "Electrician vs HVAC annual mean wages",
            "section": "more",
            "why_it_matters": "National annual mean wages for electricians and HVAC technicians.",
        },
        {
            "series_key": "fix_electrical_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Comfort Systems electrical-segment revenue — contractor demand for licensed electricians.",
        },
        {
            "series_key": "eme_electrical_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "EMCOR US electrical construction revenue — MEP labor pull-through.",
        },
        {
            "series_key": "hs_capex_stack",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Hyperscaler capital spending — upstream demand for data-center technicians.",
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "series_keys": [
                "hs_kalshi_dc_construction",
                "hs_kalshi_americas_dc_capacity",
            ],
            "display_name": "Kalshi data-center construction and Americas capacity odds",
            "section": "more",
            "why_it_matters": "Prediction-market odds on data-center construction spend and Americas capacity — forward demand for trained technicians.",
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "series_keys": [
                "uti_scorecard_enrollment",
                "linc_scorecard_enrollment",
            ],
            "display_name": "UTI and Lincoln campus fall enrollment",
            "section": "more",
            "why_it_matters": "Fall undergraduate headcount at UTI and Lincoln campuses — an independent enrollment check beside operator prints.",
        },
        {
            "series_key": "educational_construction_spending",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "line",
            "section": "more",
            "why_it_matters": "Public educational construction — a capacity backdrop for vocational campuses.",
        },
        {
            "series_key": "usaspending_perkins_obligations",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Federal Perkins grants for career and technical education — public funding beside operator enrollment.",
        },
        {
            "series_key": "usaspending_apprenticeship_obligations",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Federal Registered Apprenticeship grants — public funding for earn-and-learn pathways.",
        },
        {
            "series_key": "chuanzhi_edu_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "Chuanzhi Education quarterly revenue from IT and digital-skills training.",
        },
        {
            "series_key": "china_edu_group_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "China Education Group half-year revenue from private higher and vocational campuses.",
        },
        {
            "series_key": "china_kepei_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "China Kepei half-year vocational-education revenue, including engineering majors.",
        },
        {
            "series_key": "china_new_higher_edu_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "China New Higher Education half-year revenue from private campuses.",
        },
        {
            "series_key": "south_china_voc_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "South China Vocational Education college revenue.",
        },
        {
            "series_key": "china_sci_edu_revenue",
            "metric": "raw",
            "chart_type": "bar",
            "section": "more",
            "why_it_matters": "China Science and Education applied-education revenue.",
        },
    ]
    ticker_company = {
        "UTI": [
            _company_recipe(
                "uti_revenue",
                "Universal Technical Institute reported tuition revenue.",
            ),
            _company_recipe(
                "uti_student_starts",
                "Quarterly new-student starts disclosed by Universal Technical Institute.",
            ),
            _company_recipe(
                "uti_avg_students",
                "UTI average full-time active students — the enrolled population behind tuition revenue.",
            ),
            _company_recipe(
                "uti_deferred_tuition",
                "UTI unearned tuition — enrolled students not yet recognized as revenue.",
            ),
            _company_recipe(
                "uti_capex",
                "UTI campus and lab capital spending that expands seat capacity.",
            ),
            _company_recipe(
                "uti_employees",
                "UTI employee count from the annual filing — campus staffing capacity.",
            ),
            _company_recipe(
                "uti_scorecard_enrollment",
                "Fall undergraduate headcount at UTI-branded campuses.",
            ),
        ],
        "LINC": [
            _company_recipe(
                "linc_revenue",
                "Lincoln Educational Services reported tuition revenue.",
            ),
            _company_recipe(
                "linc_student_starts",
                "Lincoln quarterly start counts in the quarters when management prints a number.",
            ),
            _company_recipe(
                "linc_student_start_growth",
                "Lincoln disclosed quarterly student-start growth.",
            ),
            _company_recipe(
                "linc_avg_student_population_growth",
                "Lincoln disclosed growth in average student population.",
                chart_type="line",
            ),
            _company_recipe(
                "linc_deferred_tuition",
                "Lincoln unearned tuition — enrolled students not yet recognized as revenue.",
            ),
            _company_recipe(
                "linc_capex",
                "Lincoln campus and lab capital spending that expands seat capacity.",
            ),
            _company_recipe(
                "linc_employees",
                "Lincoln employee count from the annual filing — campus staffing capacity.",
            ),
            _company_recipe(
                "linc_scorecard_enrollment",
                "Fall undergraduate headcount at Lincoln Technical Institute and Lincoln College of Technology campuses.",
            ),
        ],
        "003032.SHE": [
            _company_recipe(
                "chuanzhi_edu_revenue",
                "Chuanzhi Education quarterly revenue from IT and digital-skills training.",
            ),
        ],
        "0667.HK": [
            _company_recipe(
                "china_east_edu_revenue",
                "China East Education vocational revenue, including digital-skills programs.",
            ),
        ],
        "0839.HK": [
            _company_recipe(
                "china_edu_group_revenue",
                "China Education Group half-year revenue from private higher and vocational campuses.",
            ),
        ],
        "1756.HK": [
            _company_recipe(
                "china_sci_edu_revenue",
                "China Science and Education applied-education revenue.",
            ),
        ],
        "1890.HK": [
            _company_recipe(
                "china_kepei_revenue",
                "China Kepei half-year vocational-education revenue, including engineering majors.",
            ),
        ],
        "2001.HK": [
            _company_recipe(
                "china_new_higher_edu_revenue",
                "China New Higher Education half-year revenue from private campuses.",
            ),
        ],
        "6913.HK": [
            _company_recipe(
                "south_china_voc_revenue",
                "South China Vocational Education college revenue.",
            ),
        ],
    }
    d["boards"] = [
        b
        for b in (d.get("boards") or [])
        if not (b.get("theme_slug") == SLUG)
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
    for ticker, company in ticker_company.items():
        seen: set[str] = set()
        ticker_recipes: list[dict] = []
        for recipe in [*company, *recipes]:
            key = _recipe_key(recipe)
            if key in seen:
                continue
            seen.add(key)
            ticker_recipes.append(recipe)
        d["boards"].append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "recipes": ticker_recipes,
            }
        )
    _save(p, d)
    return d


def wire_scores() -> dict:
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    themes = d["themes"] if isinstance(d, dict) and "themes" in d else d
    recipe = {
        "score_id": "dc_workforce_backdrop",
        "theme": THEME,
        "theme_slug": SLUG,
        "pack": PACK,
        "label": "Data center workforce training backdrop",
        "status": "active",
        "signal": {
            "yoy_clip_pct": 35.0,
            "exclude_incomplete_month": True,
            "history_smooth_months": 3,
        },
        "components": [
            {
                "series_key": "uti_student_starts",
                "metric": "yoy_pct",
                "weight": 1.2,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "UTI disclosed new-student starts — operator enrollment growth.",
            },
            {
                "series_key": "linc_student_start_growth",
                "metric": "raw",
                "weight": 0.9,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 35.0,
                "rationale": "Lincoln disclosed quarterly student-start growth.",
            },
            {
                "series_key": "us_trade_school_revenue",
                "metric": "yoy_pct",
                "weight": 1.3,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "UTI + Lincoln reported tuition revenue — operator delivery against skilled-trades demand.",
            },
            {
                "series_key": "ipeds_electrician_hvac_completions",
                "metric": "yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "IPEDS electrician and HVAC completions — graduate supply into the trades.",
            },
            {
                "series_key": "census_private_dc_construction",
                "source_pack": "dc_permitting",
                "metric": "m3_avg_yoy_pct",
                "weight": 1.0,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 60.0,
                "rationale": "US private data-center construction spending — demand for trained MEP labor.",
            },
            {
                "series_key": "electrical_contractor_employment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.7,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 12.0,
                "rationale": "Electrical contractor payrolls — hiring demand for licensed electricians.",
            },
            {
                "series_key": "hvac_contractor_employment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.55,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 12.0,
                "rationale": "HVAC and plumbing contractor payrolls — cooling-plant and liquid-cooling labor demand.",
            },
            {
                "series_key": "trade_school_employment",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.5,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 15.0,
                "rationale": "Technical and trade school employment — instructor and campus capacity.",
            },
            {
                "series_key": "indeed_installation_maintenance_postings",
                "metric": "wma4_yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 25.0,
                "rationale": "Indeed installation and maintenance job postings — technician hiring demand.",
            },
            {
                "series_key": "construction_jolts_openings",
                "source_pack": "aec_software",
                "metric": "m3_avg_yoy_pct",
                "weight": 0.4,
                "polarity": 1.0,
                "enabled": True,
                "yoy_clip_pct": 30.0,
                "rationale": "Construction job openings — tightness in trades that hire vocational graduates.",
            },
            {
                "series_key": "us_trade_school_deferred",
                "metric": "yoy_pct",
                "weight": 0.35,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "Unearned tuition at UTI and Lincoln — enrolled-student pipeline.",
            },
            {
                "series_key": "china_east_edu_revenue",
                "metric": "yoy_pct",
                "weight": 0.3,
                "polarity": 1.0,
                "enabled": True,
                "rationale": "China East Education vocational revenue — China digital-skills training foil.",
            },
        ],
        "notes": (
            "UTI starts, Lincoln start growth, trade-school revenue, reused DC "
            "construction, IPEDS electrician and HVAC completions, electrical/HVAC "
            "contractor payrolls, trade-school employment, Indeed installation "
            "postings, reused construction JOLTS, deferred tuition, and China "
            "East Education drive the score. OEWS, Scorecard, grants, Kalshi, "
            "forums, Wikipedia, and campus CapEx are chart-only."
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
    return d


def wire_schedule() -> None:
    p = ROOT / "config" / "update_schedule.json"
    d = _load(p)
    packs = d.setdefault("packs", [])
    by_id = {x["id"]: i for i, x in enumerate(packs) if isinstance(x, dict) and "id" in x}
    for rec in (
        {
            "id": PACK,
            "job": f"jobs/{PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Mon"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{PACK}/latest.json",
            },
            "description": "DC workforce training — UTI/LINC starts and revenue, IPEDS/OEWS, China vocational, BLS MEP/trade schools, Indeed, FRED, Scorecard, grants, Wikipedia.",
        },
        {
            "id": FORUMS_PACK,
            "job": f"jobs/{FORUMS_PACK}.py",
            "enabled": True,
            "hosts": ["vps", "any"],
            "cadence": "weekly",
            "due": {"weekdays": ["Sat"], "max_age_days": 8},
            "freshness": {
                "r2_key": f"themedata/{FORUMS_PACK}/metrics_latest.json",
                "as_of_field": "as_of",
                "local_relative": f"data/{FORUMS_PACK}/latest.json",
            },
            "description": "Weekly DC workforce forums (r/HVAC + r/electricians + r/datacenter).",
        },
    ):
        if rec["id"] in by_id:
            packs[by_id[rec["id"]]] = rec
        else:
            packs.append(rec)
    _save(p, d)


def main():
    themes = wire_themes()
    ds = wire_datasets()
    att = wire_attachments()
    bds = wire_boards()
    wire_scores()
    wire_schedule()
    r2lib.put_json("themedata/themes.json", themes)
    r2lib.put_json("themedata/datasets.json", ds)
    r2lib.put_json("themedata/series_attachments.json", att)
    r2lib.put_json("themedata/boards.json", bds)
    print(f"Wired {PACK} + {FORUMS_PACK} and synced editorial configs (incl. themes.json) to R2.")


if __name__ == "__main__":
    main()
