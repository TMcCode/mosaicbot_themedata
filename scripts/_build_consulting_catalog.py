#!/usr/bin/env python3
"""Build config/professional_services_consulting_catalog.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "config" / "professional_services_consulting_catalog.json"


def S(**kw):
    kw.setdefault("access", "api")
    kw.setdefault("as_of_semantics", "period_end")
    kw.setdefault("dataset_id", kw["key"])
    kw.setdefault("scope_default", "theme")
    kw.setdefault("derived", ["yoy_pct", "m3_avg_yoy_pct"])
    return kw


def main() -> None:
    series = []

    # ---- Macro ----
    series.append(
        S(
            key="management_consulting_employment",
            source="bls",
            bls_id="CES6054160001",
            label="Management consulting employment (NAICS 5416)",
            official_name="BLS CES6054160001 — All employees, management consulting services",
            short_name="NAICS 5416 employment",
            display_name="Management consulting employment",
            frequency="monthly",
            unit="thousands",
            cadence="monthly",
            usefulness=5,
            notes="Differentiator vs billable_hours NAICS 54 / 5415. Thousands of employees.",
        )
    )

    # ---- Huron segments ----
    for key, aliases, display, usefulness, hist, notes in [
        (
            "hurn_healthcare_revenue",
            ["Healthcare"],
            "Huron healthcare revenue",
            5,
            "2025-03-31",
            "Current Healthcare label only; older Healthcare Segment / Huron Healthcare excluded via history_start.",
        ),
        (
            "hurn_education_revenue",
            ["Education"],
            "Huron education revenue",
            5,
            "2017-06-30",
            "Education line; do not stack older Education And Life Sciences.",
        ),
        (
            "hurn_commercial_revenue",
            ["Commercial"],
            "Huron commercial revenue",
            4,
            "2022-03-31",
            "Commercial advisory; predecessor Business Advisory excluded via history_start.",
        ),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_segment",
                fmp_symbol="HURN",
                fmp_limit=48,
                segment_aliases=aliases,
                history_start=hist,
                label=display,
                official_name=f"FMP revenue-product-segmentation — HURN {aliases[0]}",
                short_name=display.replace(" revenue", ""),
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=usefulness,
                notes=notes,
            )
        )
    series.append(
        S(
            key="hurn_advisory_revenue",
            source="derived_sum",
            sum_of=[
                "hurn_healthcare_revenue",
                "hurn_education_revenue",
                "hurn_commercial_revenue",
            ],
            require_all=False,
            label="Huron healthcare+education+commercial revenue",
            official_name="Derived sum — HURN Healthcare + Education + Commercial",
            short_name="Huron advisory total",
            display_name="Huron advisory revenue (three segments)",
            frequency="quarterly",
            unit="usd_billions",
            cadence="quarterly",
            usefulness=4,
            access="derived",
        )
    )

    # ---- FTI segments ----
    for key, aliases, display, usefulness, notes in [
        (
            "fcn_corporate_finance_revenue",
            ["Corporate Finance Segment", "Corporate Finance Restructuring"],
            "FTI corporate finance revenue",
            5,
            "Stitches Corporate Finance Restructuring → Corporate Finance Segment rename.",
        ),
        (
            "fcn_forensic_litigation_revenue",
            ["Forensic And Litigation Consulting"],
            "FTI forensic and litigation revenue",
            5,
            "Exact title-case And label; parallel title-case row ignored.",
        ),
        (
            "fcn_economic_revenue",
            ["Economic Consulting"],
            "FTI economic consulting revenue",
            5,
            "",
        ),
        (
            "fcn_technology_revenue",
            ["Technology"],
            "FTI technology revenue",
            3,
            "Prefer Technology over one-quarter Technology Segment stub.",
        ),
        (
            "fcn_strategic_communications_revenue",
            ["Strategic Communications"],
            "FTI strategic communications revenue",
            3,
            "",
        ),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_segment",
                fmp_symbol="FCN",
                fmp_limit=60,
                segment_aliases=aliases,
                label=display,
                official_name=f"FMP revenue-product-segmentation — FCN {aliases[0]}",
                short_name=display.replace(" revenue", ""),
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=usefulness,
                notes=notes or None,
            )
        )
    series.append(
        S(
            key="fcn_disputes_restructuring_revenue",
            source="derived_sum",
            sum_of=[
                "fcn_corporate_finance_revenue",
                "fcn_forensic_litigation_revenue",
                "fcn_economic_revenue",
            ],
            require_all=False,
            label="FTI disputes and restructuring revenue",
            official_name="Derived sum — FCN CF + Forensic + Economic",
            short_name="FTI disputes/restructuring",
            display_name="FTI disputes and restructuring revenue",
            frequency="quarterly",
            unit="usd_billions",
            cadence="quarterly",
            usefulness=5,
            access="derived",
            notes="Distress / regulatory demand book.",
        )
    )

    # ---- Exponent ----
    for key, aliases, display, usefulness in [
        (
            "expo_engineering_revenue",
            ["Engineering And Other Scientific"],
            "Exponent engineering and scientific revenue",
            5,
        ),
        (
            "expo_environmental_revenue",
            ["Environmental And Health"],
            "Exponent environmental and health revenue",
            4,
        ),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_segment",
                fmp_symbol="EXPO",
                fmp_limit=48,
                segment_aliases=aliases,
                calendar_bucket=False,
                label=display,
                official_name=f"FMP revenue-product-segmentation — EXPO {aliases[0]}",
                short_name=display.replace(" revenue", ""),
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=usefulness,
                notes="Raw fiscal period ends (Friday), not calendar-bucketed.",
            )
        )

    # ---- EPAM verticals ----
    for key, aliases, display, usefulness in [
        (
            "epam_financial_services_revenue",
            ["Financial Services Sector"],
            "EPAM financial services revenue",
            4,
        ),
        (
            "epam_healthcare_vertical_revenue",
            ["Healthcare Sector"],
            "EPAM healthcare vertical revenue",
            4,
        ),
        (
            "epam_software_hitech_revenue",
            ["Software And Hi-Tech Sector"],
            "EPAM software and hi-tech revenue",
            3,
        ),
        (
            "epam_consumer_revenue",
            ["Consumer Goods, Retail & Travel", "Consumer Goods, Retail and Travel"],
            "EPAM consumer / retail / travel revenue",
            3,
        ),
        (
            "epam_emerging_vertical_revenue",
            ["Emerging Vertical Sector"],
            "EPAM emerging vertical revenue",
            2,
        ),
        (
            "epam_business_info_media_revenue",
            ["Business Information and Media Sectors"],
            "EPAM business information and media revenue",
            2,
        ),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_segment",
                fmp_symbol="EPAM",
                fmp_limit=40,
                segment_aliases=aliases,
                history_start="2021-03-31",
                label=display,
                official_name=f"FMP revenue-product-segmentation — EPAM {aliases[0]}",
                short_name=display.replace(" revenue", ""),
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=usefulness,
                notes="Client vertical mix from 2021; company total reused from billable_hours.",
            )
        )
    series.append(
        S(
            key="epam_regulated_verticals_revenue",
            source="derived_sum",
            sum_of=[
                "epam_financial_services_revenue",
                "epam_healthcare_vertical_revenue",
            ],
            require_all=False,
            label="EPAM regulated verticals revenue",
            official_name="Derived sum — EPAM Financial Services + Healthcare",
            short_name="EPAM regulated verticals",
            display_name="EPAM financial services + healthcare revenue",
            frequency="quarterly",
            unit="usd_billions",
            cadence="quarterly",
            usefulness=4,
            access="derived",
        )
    )

    # ---- CRAI contract mix (stop before Operating Segment break) ----
    for key, aliases, display in [
        (
            "crai_tm_revenue",
            ["Time-and-Materials", "Time and Materials"],
            "CRA time-and-materials revenue",
        ),
        (
            "crai_fixed_price_revenue",
            ["Fixed-Price", "Fixed Price"],
            "CRA fixed-price revenue",
        ),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_segment",
                fmp_symbol="CRAI",
                fmp_limit=40,
                segment_aliases=aliases,
                calendar_bucket=False,
                history_start="2022-07-02",
                history_end="2026-04-04",
                exclude_dates=["2026-07-04", "2026-10-03"],
                label=display,
                official_name=f"FMP revenue-product-segmentation — CRAI {aliases[0]}",
                short_name=display.replace(" revenue", ""),
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=5,
                notes="Stops at 2026-04-04 before taxonomy collapses to Operating Segment.",
            )
        )
    series.append(
        S(
            key="crai_contract_revenue",
            source="derived_sum",
            sum_of=["crai_tm_revenue", "crai_fixed_price_revenue"],
            require_all=True,
            label="CRA T&M + fixed-price revenue",
            official_name="Derived sum — CRAI T&M + Fixed-Price",
            short_name="CRA contract total",
            display_name="CRA contract-mix total",
            frequency="quarterly",
            unit="usd_billions",
            cadence="quarterly",
            usefulness=3,
            access="derived",
        )
    )
    series.append(
        S(
            key="crai_fixed_price_share",
            source="derived_ratio",
            numerator="crai_fixed_price_revenue",
            denominator="crai_contract_revenue",
            ratio_scale=100,
            label="CRA fixed-price share of contract mix",
            official_name="Derived ratio — CRAI fixed-price / (T&M + fixed)",
            short_name="CRA fixed-price share",
            display_name="CRA fixed-price share of contract mix",
            frequency="quarterly",
            unit="percent",
            cadence="quarterly",
            usefulness=5,
            access="derived",
            notes="Outcome-contract bear case inside specialist advisory.",
            derived=["yoy_pct"],
        )
    )

    # ---- Talent sidebar ----
    for key, aliases, display, hist, excl, notes in [
        (
            "rgp_consulting_revenue",
            ["Consulting"],
            "Resources Connection consulting revenue",
            "2024-08-24",
            [],
            "From Aug 2024 professional-services taxonomy only — drop midstream energy history.",
        ),
        (
            "rgp_ondemand_revenue",
            ["On-Demand Talent"],
            "Resources Connection on-demand talent revenue",
            "2024-08-24",
            [],
            "From Aug 2024 taxonomy only.",
        ),
        (
            "rgp_outsourced_revenue",
            ["Outsourced Services"],
            "Resources Connection outsourced services revenue",
            "2024-08-24",
            [],
            "From Aug 2024 taxonomy only.",
        ),
        (
            "rhi_contract_talent_revenue",
            ["Contract Talent Solutions"],
            "Robert Half contract talent revenue",
            "2025-03-31",
            [],
            "Current contract vs permanent pair; older practice lines die 2024.",
        ),
        (
            "rhi_permanent_placement_revenue",
            ["Permanent Placement Staffing"],
            "Robert Half permanent placement revenue",
            "2016-01-01",
            [],
            "Permanent placement vs contract — in-house hiring proxy.",
        ),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_segment",
                fmp_symbol="RGP" if key.startswith("rgp_") else "RHI",
                fmp_limit=48,
                segment_aliases=aliases,
                calendar_bucket=False if key.startswith("rgp_") else True,
                history_start=hist,
                exclude_dates=excl or None,
                label=display,
                official_name=f"FMP revenue-product-segmentation — {aliases[0]}",
                short_name=display.replace(" revenue", ""),
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=4 if key.startswith("rhi_") or "consulting" in key else 3,
                notes=notes,
                scope_default="theme",
            )
        )

    for key, aliases, display in [
        ("kfy_industrial_revenue", ["Industrial"], "Korn Ferry industrial revenue"),
        (
            "kfy_financial_revenue",
            ["Financial Service", "Financial Services"],
            "Korn Ferry financial services revenue",
        ),
        (
            "kfy_life_sciences_revenue",
            ["Life Sciences And Healthcare"],
            "Korn Ferry life sciences and healthcare revenue",
        ),
        (
            "kfy_technology_revenue",
            ["Technology Service", "Technology"],
            "Korn Ferry technology revenue",
        ),
        (
            "kfy_consumer_revenue",
            ["Consumer Goods"],
            "Korn Ferry consumer goods revenue",
        ),
        (
            "kfy_education_nonprofit_revenue",
            ["Education Non Profit And General", "Education Non-Profit And General"],
            "Korn Ferry education / nonprofit revenue",
        ),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_segment",
                fmp_symbol="KFY",
                fmp_limit=40,
                segment_aliases=aliases,
                history_start="2018-07-31",
                history_end="2026-04-30",
                exclude_dates=["2026-07-31"],
                label=display,
                official_name=f"FMP revenue-product-segmentation — KFY {aliases[0]}",
                short_name=display.replace(" revenue", ""),
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=3,
                notes="Industry mix through Apr 2026; Jul 2026 collapsed to Service stub.",
            )
        )

    for key, sym, display, usefulness in [
        ("glob_revenue", "GLOB", "Globant revenue", 3),
        ("icfi_revenue", "ICFI", "ICF revenue", 3),
        ("hsii_revenue", "HSII", "Heidrick & Struggles revenue", 2),
        ("nsp_revenue", "NSP", "Insperity revenue", 2),
        ("hurn_revenue", "HURN", "Huron revenue", 4),
        ("fcn_revenue", "FCN", "FTI Consulting revenue", 4),
        ("expo_revenue", "EXPO", "Exponent revenue", 4),
        ("crai_revenue", "CRAI", "CRA International revenue", 3),
    ]:
        series.append(
            S(
                key=key,
                source="fmp_revenue_ticker",
                fmp_symbol=sym,
                fmp_limit=40,
                label=display,
                official_name=f"FMP income-statement — {sym} revenue",
                short_name=display,
                display_name=display,
                frequency="quarterly",
                unit="usd_billions",
                cadence="quarterly",
                usefulness=usefulness,
            )
        )

    # ---- EDGAR utilization / headcount ----
    edgar_specs = [
        (
            "hurn_consulting_utilization",
            "HURN",
            "consulting_utilization",
            "Huron consulting utilization",
            "percent",
            5,
            "EDGAR 8-K exhibit — Consulting capability utilization.",
        ),
        (
            "hurn_digital_utilization",
            "HURN",
            "digital_utilization",
            "Huron digital utilization",
            "percent",
            5,
            "EDGAR 8-K exhibit — Digital capability utilization.",
        ),
        (
            "hurn_revenue_generating_professionals",
            "HURN",
            "revenue_generating_professionals",
            "Huron revenue-generating professionals",
            "employees",
            4,
            "Excludes Managed Services professionals.",
        ),
        (
            "hurn_managed_services_professionals",
            "HURN",
            "managed_services_professionals",
            "Huron managed-services professionals",
            "employees",
            4,
            "Outcome / RCM delivery headcount; no utilization printed.",
        ),
        (
            "fcn_cf_utilization",
            "FCN",
            "corporate_finance_utilization",
            "FTI corporate finance utilization",
            "percent",
            5,
            "EDGAR 8-K segment KPI table.",
        ),
        (
            "fcn_flc_utilization",
            "FCN",
            "forensic_litigation_utilization",
            "FTI forensic and litigation utilization",
            "percent",
            5,
            "",
        ),
        (
            "fcn_econ_utilization",
            "FCN",
            "economic_utilization",
            "FTI economic consulting utilization",
            "percent",
            4,
            "",
        ),
        (
            "fcn_cf_bill_rate",
            "FCN",
            "corporate_finance_bill_rate",
            "FTI corporate finance average billable rate",
            "usd_per_hour",
            4,
            "Rising rates with soft utilization = price holding idle capacity.",
        ),
        (
            "fcn_cf_billable_headcount",
            "FCN",
            "corporate_finance_billable_headcount",
            "FTI corporate finance billable headcount",
            "employees",
            3,
            "",
        ),
        (
            "crai_utilization",
            "CRAI",
            "utilization",
            "CRA companywide utilization",
            "percent",
            5,
            "EDGAR 8-K Item 2.02 / CFO exhibit.",
        ),
        (
            "crai_consultant_headcount",
            "CRAI",
            "consultant_headcount",
            "CRA consultant headcount",
            "employees",
            4,
            "",
        ),
        (
            "crai_officers",
            "CRAI",
            "officers",
            "CRA officers",
            "employees",
            3,
            "Pyramid layer.",
        ),
        (
            "crai_senior_staff",
            "CRAI",
            "senior_staff",
            "CRA other senior staff",
            "employees",
            3,
            "",
        ),
        (
            "crai_junior_staff",
            "CRAI",
            "junior_staff",
            "CRA junior staff",
            "employees",
            4,
            "Junior layer most exposed to AI substitution.",
        ),
        (
            "expo_utilization",
            "EXPO",
            "utilization",
            "Exponent utilization",
            "percent",
            5,
            "From 10-Q MD&A (8-K press release often rounds).",
        ),
        (
            "expo_billable_hours",
            "EXPO",
            "billable_hours",
            "Exponent billable hours",
            "hours",
            4,
            "",
        ),
        (
            "expo_technical_fte",
            "EXPO",
            "technical_fte",
            "Exponent average technical FTEs",
            "employees",
            4,
            "",
        ),
    ]
    for key, sym, metric, display, unit, usefulness, notes in edgar_specs:
        series.append(
            S(
                key=key,
                source="edgar_consulting",
                fmp_symbol=sym,  # reuse field for ticker
                edgar_symbol=sym,
                edgar_metric=metric,
                label=display,
                official_name=f"SEC EDGAR — {sym} {metric}",
                short_name=display,
                display_name=display,
                frequency="quarterly",
                unit=unit,
                cadence="quarterly",
                access="scrape",
                as_of_semantics="period_end",
                usefulness=usefulness,
                notes=notes or None,
                derived=["yoy_pct"] if unit != "percent" else ["yoy_pct"],
            )
        )

    # ---- Bankruptcy / Indeed / Kaufman / USASpending ----
    series.append(
        S(
            key="us_business_bankruptcy_filings",
            source="us_courts_bankruptcy",
            bankruptcy_metric="business_all",
            label="US business bankruptcy filings (12m)",
            official_name="US Courts Table F-2 — business cases, all chapters, 12-month rolling",
            short_name="Business bankruptcies",
            display_name="US business bankruptcy filings (12-month)",
            frequency="quarterly",
            unit="filings",
            cadence="quarterly",
            access="scrape",
            usefulness=5,
            notes="Distress demand proxy for FTI corporate finance / restructuring.",
        )
    )
    series.append(
        S(
            key="us_business_chapter11_filings",
            source="us_courts_bankruptcy",
            bankruptcy_metric="business_chapter11",
            label="US business Chapter 11 filings (12m)",
            official_name="US Courts Table F-2 — business Chapter 11, 12-month rolling",
            short_name="Business Ch.11",
            display_name="US business Chapter 11 filings (12-month)",
            frequency="quarterly",
            unit="filings",
            cadence="quarterly",
            access="scrape",
            usefulness=5,
            notes="Restructuring / turnaround pipeline.",
        )
    )
    for key, sector, display, usefulness in [
        (
            "indeed_legal_postings",
            "Legal",
            "Indeed Legal job postings index",
            4,
        ),
        (
            "indeed_management_postings",
            "Management",
            "Indeed Management job postings index",
            3,
        ),
        (
            "indeed_project_management_postings",
            "Project Management",
            "Indeed Project Management job postings index",
            3,
        ),
    ]:
        series.append(
            S(
                key=key,
                source="indeed_hiring_lab",
                indeed_sector=sector,
                label=display,
                official_name=f"Indeed Hiring Lab job_postings_by_sector_US — {sector}",
                short_name=display.replace(" job postings index", ""),
                display_name=display,
                frequency="weekly",
                unit="index_feb2020_100",
                cadence="weekly",
                access="scrape",
                as_of_semantics="scrape_as_of",
                usefulness=usefulness,
                notes="Public GitHub CSV. Legal is the closest free hiring proxy for forensic / economic work.",
                derived=["yoy_pct", "wma4"],
            )
        )
    series.append(
        S(
            key="kaufman_hospital_operating_margin",
            source="kaufman_hall",
            label="Kaufman Hall hospital operating margin",
            official_name="Kaufman Hall National Hospital Flash Report — monthly operating margin",
            short_name="Hospital operating margin",
            display_name="US hospital operating margin (Kaufman Hall)",
            frequency="monthly",
            unit="percent",
            cadence="monthly",
            access="scrape",
            as_of_semantics="scrape_as_of",
            usefulness=4,
            notes="Huron healthcare demand proxy. Soft-fail if PDF layout changes.",
            derived=["yoy_pct"],
        )
    )
    series.append(
        S(
            key="hurn_federal_obligations",
            source="usaspending",
            recipient="Huron Consulting",
            label="USASpending obligations to Huron Consulting",
            official_name="USASpending monthly contract obligations — recipient Huron Consulting",
            short_name="Huron federal awards",
            display_name="Huron federal contract obligations",
            frequency="monthly",
            unit="usd",
            cadence="monthly",
            usefulness=3,
            notes="Public-sector advisory wins; incomplete month dropped.",
        )
    )

    # Drop None notes
    for s in series:
        if s.get("notes") is None:
            s.pop("notes", None)
        if s.get("exclude_dates") in (None, []):
            s.pop("exclude_dates", None)

    catalog = {
        "schema_version": 0,
        "pack": "professional_services_consulting",
        "description": (
            "Business Services '24: Professional Services Consulting — specialist "
            "advisory practice mix (Huron / FTI / Exponent / CRA / EPAM verticals), "
            "EDGAR utilization, NAICS 5416 employment, business bankruptcies, "
            "Indeed Legal/Management postings, Kaufman Hall hospital margin, "
            "talent sidebar (RHI / RGP / KFY). Reuses billable_hours pyramid series "
            "via attachments/source_pack. Differs from BS Jobs billable-hours pack."
        ),
        "series": series,
    }
    OUT.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} series={len(series)}")


if __name__ == "__main__":
    main()
