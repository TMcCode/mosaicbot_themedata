#!/usr/bin/env python3
"""v2 wire for Agentic Payments — FMP/transcripts + reuse attachments/boards."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = "Agentic Utilities '26: Agentic Payments"
SLUG = "agentic-utilities-26-agentic-payments"
PACK = "agentic_payments"
FORUMS = "agentic_payments_forums"

REUSE = [
    (
        "stablecoin_circulating_total",
        "crypto_brokerages",
        "Reuse total stablecoin circulating — broader rail than USDC-only",
    ),
    (
        "base_tvl",
        "crypto_brokerages",
        "Reuse Base TVL — COIN L2 settlement capacity for agent rails",
    ),
    (
        "coin_revenue",
        "crypto_brokerages",
        "Reuse Coinbase revenue — exchange + Base/USDC adjacency",
    ),
    (
        "hood_revenue",
        "crypto_brokerages",
        "Reuse Robinhood revenue — brokerage / event-contracts path",
    ),
    (
        "shop_revenue",
        "ai_resilient_software",
        "Reuse Shopify revenue — Shop Pay / agent checkout commerce",
    ),
    (
        "ag_transcript_keywords",
        "agent_governance_zt",
        "Reuse NHI/MCP/agent transcript keywords — auth layer for agent spend",
    ),
]

NEW_OWNED = [
    "visa_revenue",
    "mastercard_revenue",
    "paypal_revenue",
    "agentic_pay_transcript_keywords",
]

# Theme product stack: drop zero-hit shop_pay / smart_cash / near-dead arc.
THEME_PRODUCT_STACK = [
    "usdc_mentions",
    "x402_mentions",
    "base_mentions",
    "pyusd_mentions",
    "visa_direct_mentions",
    "ucp_mentions",
]


def _att(
    *,
    scope: str,
    series_key: str,
    ticker: str | None = None,
    notes: str | None = None,
) -> dict:
    row = {
        "scope": scope,
        "theme": THEME,
        "theme_slug": SLUG,
        "ticker": ticker,
        "series_key": series_key,
    }
    if notes:
        row["notes"] = notes
    return row


def main() -> None:
    themes_path = ROOT / "config" / "themes.json"
    themes = json.loads(themes_path.read_text())
    for t in themes["themes"]:
        if t.get("theme_slug") != SLUG:
            continue
        packs = list(t.get("packs") or [])
        for p in (
            PACK,
            FORUMS,
            "crypto_brokerages",
            "ai_resilient_software",
            "agent_governance_zt",
        ):
            if p not in packs:
                packs.append(p)
        t["packs"] = packs
        t["notes"] = (
            "v2: FRED retail/e-com/credit/fed funds + DefiLlama USDC + FMP "
            "V/MA/PYPL revenue + agentic-pay transcripts + Kalshi (chart-only). "
            "Reuses crypto_brokerages stablecoin total/Base TVL/COIN/HOOD, "
            "ai_resilient shop_revenue, agent_governance ag_transcript_keywords. "
            f"Forums: r/fintech+CryptoCurrency. Tickers V, GOOG, SHOP, HOOD, "
            "CRCL, JPM, COIN, PYPL. Skip Trends / paid card panels / Discord."
        )
        print("themes: updated")
        break

    themes_path.write_text(json.dumps(themes, indent=2) + "\n")

    # datasets from catalog
    ds_path = ROOT / "config" / "datasets.json"
    ds = json.loads(ds_path.read_text())
    ids = {d.get("id") for d in ds.get("datasets") or []}
    catalog = json.loads((ROOT / "config" / f"{PACK}_catalog.json").read_text())
    added = 0
    for s in catalog.get("series") or []:
        did = s.get("dataset_id") or s.get("key")
        if did in ids:
            continue
        ds["datasets"].append(
            {
                "id": did,
                "label": s.get("display_name") or s.get("short_name") or did,
                "name": s.get("display_name") or s.get("short_name") or did,
                "description": s.get("official_name") or s.get("label") or did,
                "status": "active",
                "license": "public",
                "provider": s.get("source"),
                "access": s.get("access") or "api",
                "cadence": s.get("cadence") or "weekly",
                "as_of_semantics": s.get("as_of_semantics") or "period_end",
                "pack": PACK,
                "series_keys": [s.get("key")],
            }
        )
        ids.add(did)
        added += 1
    ds_path.write_text(json.dumps(ds, indent=2) + "\n")
    print(f"datasets: added {added}")

    # attachments — additive ensure (do not drop existing v1 rows)
    att_path = ROOT / "config" / "series_attachments.json"
    doc = json.loads(att_path.read_text())
    atts: list[dict] = list(doc.get("attachments") or [])
    existing_keys = {
        (a.get("theme_slug"), a.get("scope"), a.get("ticker"), a.get("series_key"))
        for a in atts
    }

    def ensure(row: dict) -> None:
        key = (
            row.get("theme_slug"),
            row.get("scope"),
            row.get("ticker"),
            row.get("series_key"),
        )
        if key in existing_keys:
            return
        atts.append(row)
        existing_keys.add(key)

    for key in NEW_OWNED:
        ensure(_att(scope="theme", series_key=key))
    ensure(_att(scope="ticker", series_key="visa_revenue", ticker="V"))
    ensure(_att(scope="ticker", series_key="paypal_revenue", ticker="PYPL"))
    ensure(
        _att(
            scope="ticker",
            series_key="ucp_mentions",
            ticker="GOOG",
            notes="GOOG ticker pin for UCP lexicon",
        )
    )

    for series_key, _pack, note in REUSE:
        ensure(_att(scope="theme", series_key=series_key, notes=note))
    ensure(_att(scope="ticker", series_key="shop_revenue", ticker="SHOP"))
    ensure(_att(scope="ticker", series_key="coin_revenue", ticker="COIN"))
    ensure(_att(scope="ticker", series_key="hood_revenue", ticker="HOOD"))
    ensure(_att(scope="ticker", series_key="base_tvl", ticker="COIN"))

    doc["attachments"] = atts
    att_path.write_text(json.dumps(doc, indent=2) + "\n")
    print(
        "attachments: theme rows",
        sum(1 for a in atts if a.get("theme_slug") == SLUG),
    )

    # boards
    boards_path = ROOT / "config" / "default_boards.json"
    boards_doc = json.loads(boards_path.read_text())
    boards = boards_doc.get("boards") or []
    new_boards = [
        b for b in boards if b.get("theme_slug") != SLUG
    ]

    theme_recipes = [
        {
            "series_key": "retail_sales",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "bar",
            "why_it_matters": (
                "US retail sales growth sets the transaction pool that card "
                "networks, wallets, and agent checkout rails monetize."
            ),
        },
        {
            "series_key": "ecommerce_sales_share",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "why_it_matters": (
                "Rising e-commerce share expands digital checkout volume where "
                "autonomous agents can insert authentication and routing."
            ),
        },
        {
            "series_key": "usdc_circulating",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "bar",
            "why_it_matters": (
                "USDC supply growth tracks stablecoin infrastructure agents can "
                "use for machine-speed settlement."
            ),
        },
        {
            "series_key": "stablecoin_circulating_total",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "bar",
            "why_it_matters": (
                "Total stablecoin circulating broadens the programmable-money "
                "rail beyond USDC alone."
            ),
        },
        {
            "series_key": "consumer_credit",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "bar",
            "why_it_matters": (
                "Consumer credit outstanding shapes capacity for card-funded "
                "agent purchases."
            ),
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Card network revenue (Visa + Mastercard)",
            "series_keys": ["visa_revenue", "mastercard_revenue"],
            "why_it_matters": (
                "Visa + Mastercard revenue is the incumbent network take on "
                "checkout — the stack agents must route through or displace."
            ),
        },
        {
            "series_key": "paypal_revenue",
            "metric": "yoy_pct",
            "chart_type": "bar",
            "why_it_matters": (
                "PayPal growth tracks wallet / PYUSD rails competing for "
                "agent-mediated checkout."
            ),
        },
        {
            "series_key": "agentic_pay_transcript_keywords",
            "metric": "raw",
            "chart_type": "bar",
            "why_it_matters": (
                "Earnings-call language on agentic payments, stablecoins, and "
                "protocol rails shows issuer/network commitment."
            ),
        },
        {
            "series_key": "ag_transcript_keywords",
            "metric": "raw",
            "chart_type": "bar",
            "why_it_matters": (
                "NHI / MCP / agent-governance talk is the auth layer for "
                "trusted agent spend (chart-only)."
            ),
        },
        {
            "series_key": "base_tvl",
            "metric": "m3_avg_yoy_pct",
            "chart_type": "bar",
            "why_it_matters": (
                "Base TVL proxies L2 capacity for USDC settlement adjacent to "
                "Coinbase agent rails."
            ),
        },
        {
            "series_key": "fed_funds_rate",
            "metric": "raw",
            "chart_type": "line",
            "why_it_matters": (
                "Fed funds drives float / stablecoin reserve economics — chart-only."
            ),
        },
        {
            "series_key": "kalshi_bigtech_crypto_pay",
            "metric": "raw",
            "chart_type": "line",
            "why_it_matters": (
                "Odds on big-tech crypto acceptance track product/regulatory "
                "paths for agent commerce outside cards."
            ),
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Named product talk (weekly)",
            "series_keys": THEME_PRODUCT_STACK,
            "sum_series_key": "agentic_named_product_mentions",
            "why_it_matters": (
                "Named product mentions (USDC, x402, Base, PYUSD, Visa Direct, "
                "UCP) — dropped zero-hit Shop Pay / Smart Cash from the stack."
            ),
        },
        {
            "series_key": "agentic_category_mentions",
            "metric": "raw",
            "chart_type": "bar",
            "why_it_matters": (
                "Category heat for agentic payments / stablecoins separate "
                "from any one brand."
            ),
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Forum talk by community (weekly)",
            "series_keys": [
                "fintech_community_posts",
                "cryptocurrency_community_posts",
            ],
            "why_it_matters": (
                "Fintech versus crypto volume shows where agent-payment "
                "experimentation is debated."
            ),
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": "Agentic payments product sentiment (weekly)",
            "series_keys": ["agentic_brand_sentiment"],
            "why_it_matters": (
                "Product sentiment flags whether builders trust new rails for "
                "production agent spend."
            ),
        },
    ]
    new_boards.append(
        {
            "scope": "theme",
            "theme": THEME,
            "theme_slug": SLUG,
            "ticker": None,
            "recipes": theme_recipes,
        }
    )

    ticker_boards = {
        "V": [
            {"series_key": "visa_revenue", "metric": "yoy_pct", "chart_type": "bar"},
            {
                "series_key": "visa_direct_mentions",
                "metric": "raw",
                "chart_type": "bar",
            },
            {
                "series_key": "agentic_pay_transcript_keywords",
                "metric": "raw",
                "chart_type": "bar",
            },
            {
                "series_key": "usdc_circulating",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "ecommerce_sales_share",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
        "MA": None,  # not a theme ticker
        "PYPL": [
            {
                "series_key": "paypal_revenue",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
            {"series_key": "pyusd_mentions", "metric": "raw", "chart_type": "bar"},
            {
                "series_key": "usdc_circulating",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "ecommerce_sales_share",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
        "SHOP": [
            {"series_key": "shop_revenue", "metric": "yoy_pct", "chart_type": "bar"},
            {
                "series_key": "shop_pay_mentions",
                "metric": "raw",
                "chart_type": "bar",
            },
            {
                "series_key": "ecommerce_sales_share",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "retail_sales",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
        ],
        "COIN": [
            {"series_key": "coin_revenue", "metric": "yoy_pct", "chart_type": "bar"},
            {"series_key": "base_tvl", "metric": "m3_avg_yoy_pct", "chart_type": "bar"},
            {"series_key": "base_mentions", "metric": "raw", "chart_type": "bar"},
            {
                "series_key": "usdc_circulating",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
        ],
        "HOOD": [
            {"series_key": "hood_revenue", "metric": "yoy_pct", "chart_type": "bar"},
            {
                "series_key": "usdc_circulating",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "agentic_pay_transcript_keywords",
                "metric": "raw",
                "chart_type": "bar",
            },
            {
                "series_key": "ecommerce_sales_share",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
        "CRCL": [
            {
                "series_key": "usdc_circulating",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "stablecoin_circulating_total",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
            {"series_key": "usdc_mentions", "metric": "raw", "chart_type": "bar"},
            {
                "series_key": "ecommerce_sales_share",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
        ],
        "JPM": [
            {
                "series_key": "smart_cash_mentions",
                "metric": "raw",
                "chart_type": "bar",
            },
            {
                "series_key": "agentic_pay_transcript_keywords",
                "metric": "raw",
                "chart_type": "bar",
            },
            {
                "series_key": "usdc_circulating",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "retail_sales",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
        ],
        "GOOG": [
            {"series_key": "ucp_mentions", "metric": "raw", "chart_type": "bar"},
            {
                "series_key": "agentic_pay_transcript_keywords",
                "metric": "raw",
                "chart_type": "bar",
            },
            {
                "series_key": "ecommerce_sales_share",
                "metric": "yoy_pct",
                "chart_type": "bar",
            },
            {
                "series_key": "usdc_circulating",
                "metric": "m3_avg_yoy_pct",
                "chart_type": "bar",
            },
        ],
    }
    for ticker, recipes in ticker_boards.items():
        if not recipes:
            continue
        new_boards.append(
            {
                "scope": "ticker",
                "theme": THEME,
                "theme_slug": SLUG,
                "ticker": ticker,
                "recipes": recipes,
            }
        )

    boards_doc["boards"] = new_boards
    boards_path.write_text(json.dumps(boards_doc, indent=2) + "\n")
    print(
        "boards: theme+ticker",
        sum(1 for b in new_boards if b.get("theme_slug") == SLUG),
    )

    # keep scores in sync on both themes + scores arrays (no recipe change)
    print("scores: unchanged (still spend rails + USDC; FMP/forums chart-only)")


if __name__ == "__main__":
    main()
