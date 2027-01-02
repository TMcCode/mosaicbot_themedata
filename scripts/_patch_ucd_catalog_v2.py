#!/usr/bin/env python3
"""Append v2 series to us_china_tech_decoupling catalog (idempotent)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "config" / "us_china_tech_decoupling_catalog.json"

DESCRIPTION = (
    "Trump Policy Long '26: US-China Technology Decoupling — domestic WFE "
    "(NAURA/AMEC/Piotech/Hwatsing) + AI/CPU (Cambricon/Hygon/Loongson) + "
    "Xinchuang SW (Kingdee/Kingsoft) + Empyrean EDA + WFE/software deferred "
    "revenue + NVDA/SNPS/CDNS/ASML/AMD China vacuum + TE IT/SW GDP, capacity "
    "util, industrial profits, FDI, PPI, exports YoY + GACC HS8542/854231 IC "
    "imports + wiki + Kalshi EUV + Polymarket chip bills + LoongArch GitHub "
    "stars + BIS Entity List. Reuses chinese_foundries and "
    "chinese_ai_compute processor exports via attachments. Moore Threads "
    "map_only until FMP. Forums separate."
)


def _base(**kwargs):
    row = {
        "frequency": "quarterly",
        "derived": ["yoy_pct"],
        "chart_type": "bar",
        "access": "api",
        "cadence": "weekly",
        "as_of_semantics": "period_end",
        "scope_default": "theme",
    }
    row.update(kwargs)
    return row


NEW = [
    _base(
        key="snps_china_revenue",
        source="fmp_revenue_segment",
        fmp_symbol="SNPS",
        fmp_period="quarter",
        fmp_limit=40,
        segment_aliases=["China", "CHINA"],
        segment_dimension="geographic",
        skip_segment_sum_guard=True,
        label="Synopsys China geographic revenue",
        official_name="FMP geographic segment — SNPS China",
        short_name="SNPS China",
        display_name="Synopsys China revenue",
        unit="usd_billions",
        usefulness=5,
        notes="EDA export-control vacuum vs Empyrean domestic substitution.",
        dataset_id="snps_china_revenue",
    ),
    _base(
        key="cdns_china_revenue",
        source="fmp_revenue_segment",
        fmp_symbol="CDNS",
        fmp_period="quarter",
        fmp_limit=40,
        segment_aliases=["China", "CHINA"],
        segment_dimension="geographic",
        skip_segment_sum_guard=True,
        label="Cadence China geographic revenue",
        official_name="FMP geographic segment — CDNS China",
        short_name="CDNS China",
        display_name="Cadence China revenue",
        unit="usd_billions",
        usefulness=5,
        notes="Second EDA incumbent China print; stack with Synopsys.",
        dataset_id="cdns_china_revenue",
    ),
    _base(
        key="eda_incumbent_china_revenue",
        source="derived_sum",
        sum_of=["snps_china_revenue", "cdns_china_revenue"],
        require_all=True,
        label="Synopsys + Cadence China revenue",
        official_name="Derived sum — SNPS China + CDNS China",
        short_name="EDA China",
        display_name="Synopsys + Cadence China revenue",
        unit="usd_billions",
        usefulness=5,
        access="derived",
        notes="Incumbent EDA dollars still flowing into China vs Empyrean.",
        dataset_id="eda_incumbent_china_revenue",
    ),
    _base(
        key="asml_china_revenue",
        source="fmp_revenue_segment",
        fmp_symbol="ASML",
        fmp_period="annual",
        fmp_limit=12,
        fmp_to_usd=True,
        segment_aliases=["China", "CHINA"],
        segment_dimension="geographic",
        skip_segment_sum_guard=True,
        label="ASML China geographic revenue (annual)",
        official_name="FMP geographic segment — ASML China annual @ latest FX→USD",
        short_name="ASML China",
        display_name="ASML China revenue (annual)",
        frequency="annual",
        unit="usd_billions",
        usefulness=5,
        notes="Lithography fill into China — DUV still shipping even as EUV stays blocked.",
        dataset_id="asml_china_revenue",
    ),
    _base(
        key="amd_china_revenue",
        source="fmp_revenue_segment",
        fmp_symbol="AMD",
        fmp_period="annual",
        fmp_limit=12,
        segment_aliases=["China", "CHINA"],
        segment_dimension="geographic",
        skip_segment_sum_guard=True,
        label="AMD China geographic revenue (annual)",
        official_name="FMP geographic segment — AMD China annual",
        short_name="AMD China",
        display_name="AMD China revenue (annual)",
        frequency="annual",
        unit="usd_billions",
        usefulness=4,
        notes="CPU/GPU China print complementary to NVIDIA quarterly China.",
        dataset_id="amd_china_revenue",
    ),
    _base(
        key="naura_deferred_revenue",
        source="fmp_balance_field_ticker",
        fmp_symbol="002371.SZ",
        fmp_balance_field="deferredRevenue",
        fmp_to_usd=True,
        fmp_limit=40,
        label="NAURA deferred revenue (USD)",
        official_name="FMP balance sheet — 002371.SZ deferredRevenue @ latest FX→USD",
        short_name="NAURA deferred",
        display_name="NAURA deferred revenue (USD)",
        unit="usd_billions",
        usefulness=4,
        notes="Customer advances / tool backlog proxy.",
        dataset_id="naura_deferred_revenue",
    ),
    _base(
        key="amec_deferred_revenue",
        source="fmp_balance_field_ticker",
        fmp_symbol="688012.SS",
        fmp_balance_field="deferredRevenue",
        fmp_to_usd=True,
        fmp_limit=40,
        label="AMEC deferred revenue (USD)",
        official_name="FMP balance sheet — 688012.SS deferredRevenue @ latest FX→USD",
        short_name="AMEC deferred",
        display_name="AMEC deferred revenue (USD)",
        unit="usd_billions",
        usefulness=4,
        notes="Etch tool backlog proxy.",
        dataset_id="amec_deferred_revenue",
    ),
    _base(
        key="piotech_deferred_revenue",
        source="fmp_balance_field_ticker",
        fmp_symbol="688072.SS",
        fmp_balance_field="deferredRevenue",
        fmp_to_usd=True,
        fmp_limit=40,
        label="Piotech deferred revenue (USD)",
        official_name="FMP balance sheet — 688072.SS deferredRevenue @ latest FX→USD",
        short_name="Piotech deferred",
        display_name="Piotech deferred revenue (USD)",
        unit="usd_billions",
        usefulness=4,
        notes="Deposition tool backlog proxy.",
        dataset_id="piotech_deferred_revenue",
    ),
    _base(
        key="hwatsing_deferred_revenue",
        source="fmp_balance_field_ticker",
        fmp_symbol="688120.SS",
        fmp_balance_field="deferredRevenue",
        fmp_to_usd=True,
        fmp_limit=40,
        label="Hwatsing deferred revenue (USD)",
        official_name="FMP balance sheet — 688120.SS deferredRevenue @ latest FX→USD",
        short_name="Hwatsing deferred",
        display_name="Hwatsing deferred revenue (USD)",
        unit="usd_billions",
        usefulness=4,
        notes="CMP tool backlog proxy.",
        dataset_id="hwatsing_deferred_revenue",
    ),
    _base(
        key="china_wfe_deferred_revenue",
        source="derived_sum",
        sum_of=[
            "naura_deferred_revenue",
            "amec_deferred_revenue",
            "piotech_deferred_revenue",
            "hwatsing_deferred_revenue",
        ],
        require_all=True,
        label="China domestic WFE deferred revenue",
        official_name="Derived sum — NAURA+AMEC+Piotech+Hwatsing deferredRevenue",
        short_name="CN WFE deferred",
        display_name="China domestic WFE deferred revenue",
        unit="usd_billions",
        usefulness=5,
        access="derived",
        notes="Order-book / tender visibility for domestic tools.",
        dataset_id="china_wfe_deferred_revenue",
    ),
    _base(
        key="kingsoft_office_deferred_revenue",
        source="fmp_balance_field_ticker",
        fmp_symbol="688111.SS",
        fmp_balance_field="deferredRevenue",
        fmp_to_usd=True,
        fmp_limit=40,
        label="Kingsoft Office deferred revenue (USD)",
        official_name="FMP balance sheet — 688111.SS deferredRevenue @ latest FX→USD",
        short_name="WPS deferred",
        display_name="Kingsoft Office deferred revenue (USD)",
        unit="usd_billions",
        usefulness=4,
        notes="Prepaid WPS / subscription stickiness under Xinchuang.",
        dataset_id="kingsoft_office_deferred_revenue",
    ),
    _base(
        key="kingdee_deferred_revenue",
        source="fmp_balance_field_ticker",
        fmp_symbol="0268.HK",
        fmp_balance_field="deferredRevenue",
        fmp_to_usd=True,
        fmp_limit=40,
        label="Kingdee deferred revenue (USD)",
        official_name="FMP balance sheet — 0268.HK deferredRevenue @ latest FX→USD",
        short_name="Kingdee deferred",
        display_name="Kingdee deferred revenue (USD)",
        unit="usd_billions",
        usefulness=4,
        notes="Prepaid ERP / Cloud Cosmic contract liabilities.",
        dataset_id="kingdee_deferred_revenue",
    ),
    _base(
        key="china_ic_imports",
        source="chinadata_trade",
        hs="8542",
        flow="import",
        label="China integrated-circuit imports (HS 8542)",
        official_name="GACC HS 8542 — Electronic integrated circuits — China imports",
        short_name="CN IC imports",
        display_name="China integrated-circuit imports (HS 8542)",
        frequency="monthly",
        unit="usd",
        derived=["yoy_pct", "m3_avg_yoy_pct"],
        usefulness=5,
        access="scrape",
        cadence="monthly",
        notes="China customs IC import bill — substitution vs still-importing leading-edge.",
        dataset_id="china_ic_imports",
    ),
    _base(
        key="china_processor_imports",
        source="chinadata_trade",
        hs="854231",
        flow="import",
        label="China processor/controller imports (HS 854231)",
        official_name="GACC HS 854231 — Processors and controllers — China imports",
        short_name="CN processor imports",
        display_name="China processor/controller imports (HS 854231)",
        frequency="monthly",
        unit="usd",
        derived=["yoy_pct", "m3_avg_yoy_pct"],
        usefulness=4,
        access="scrape",
        cadence="monthly",
        notes="CPU/GPU/controller import bill into China.",
        dataset_id="china_processor_imports",
    ),
    _base(
        key="china_exports_yoy",
        source="te_indicator",
        te_series_key="china_exports_yoy",
        label="China exports YoY",
        official_name="Trading Economics — China exports YoY",
        short_name="CN exports YoY",
        display_name="China exports YoY",
        frequency="monthly",
        unit="pct",
        derived=[],
        chart_type="line",
        usefulness=3,
        cadence="monthly",
        notes="Headline export growth — capital backdrop, not a localization print.",
        dataset_id="china_exports_yoy",
    ),
]


def main() -> None:
    cat = json.loads(CATALOG.read_text(encoding="utf-8"))
    cat["description"] = DESCRIPTION
    existing = {s.get("key") for s in cat.get("series") or []}
    added = 0
    for row in NEW:
        if row["key"] in existing:
            continue
        cat.setdefault("series", []).append(row)
        existing.add(row["key"])
        added += 1
    CATALOG.write_text(json.dumps(cat, indent=2) + "\n", encoding="utf-8")
    print("catalog series", len(cat["series"]), "added", added)


if __name__ == "__main__":
    main()
