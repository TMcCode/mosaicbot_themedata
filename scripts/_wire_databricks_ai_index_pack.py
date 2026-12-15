#!/usr/bin/env python3
"""Wire Databricks AI Index pack into datasets, schedule, attachments, scores, boards."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PACK = "databricks_ai_index"
CATALOG = ROOT / "config" / f"{PACK}_catalog.json"

THEME_ATTACH: dict[str, tuple[str, list[str]]] = {
    "ai-26-mizuho-most-ai-resilient-software": (
        "AI '26: Mizuho Most AI-Resilient Software",
        [
            "dbx_ai_user_spend_p50",
            "dbx_ai_user_spend_p90",
            "dbx_ai_open_weight_token_share",
            "dbx_ai_proprietary_token_share",
            "dbx_ai_multi_provider_2plus_pct",
            "dbx_ai_anthropic_token_share",
            "dbx_ai_openai_token_share",
            "dbx_ai_other_prop_token_share",
            "dbx_ai_anthropic_wallet_share",
            "dbx_ai_openai_wallet_share",
        ],
    ),
    "megatech-26-anthropic-ecosystem": (
        "MegaTech '26: Anthropic Ecosystem",
        [
            "dbx_ai_anthropic_token_share",
            "dbx_ai_anthropic_wallet_share",
            "dbx_ai_openai_token_share",
            "dbx_ai_openai_wallet_share",
            "dbx_ai_open_weight_token_share",
            "dbx_ai_multi_provider_2plus_pct",
            "dbx_ai_user_spend_p50",
        ],
    ),
    "ai-25-model-developers-platforms": (
        "AI '25: Model Developers & Platforms",
        [
            "dbx_ai_open_weight_token_share",
            "dbx_ai_proprietary_token_share",
            "dbx_ai_anthropic_token_share",
            "dbx_ai_openai_token_share",
            "dbx_ai_other_prop_token_share",
            "dbx_ai_anthropic_wallet_share",
            "dbx_ai_openai_wallet_share",
            "dbx_ai_multi_provider_2plus_pct",
            "dbx_ai_multi_provider_4plus_pct",
            "dbx_ai_user_spend_p50",
            "dbx_ai_user_spend_p90",
            "dbx_ai_user_spend_p99",
            "dbx_ai_zhipu_token_share",
            "dbx_ai_deepseek_token_share",
            "dbx_ai_moonshot_token_share",
            "dbx_ai_other_ow_token_share",
        ],
    ),
    "tech-trends-26-open-source-commercialization": (
        "Tech Trends '26: Open-Source Commercialization",
        [
            "dbx_ai_open_weight_token_share",
            "dbx_ai_proprietary_token_share",
            "dbx_ai_zhipu_token_share",
            "dbx_ai_deepseek_token_share",
            "dbx_ai_moonshot_token_share",
            "dbx_ai_other_ow_token_share",
            "dbx_ai_multi_provider_2plus_pct",
        ],
    ),
    "ai-26-data-sovereignty": (
        "AI '26: Data Sovereignty",
        [
            "dbx_ai_open_weight_token_share",
            "dbx_ai_proprietary_token_share",
            "dbx_ai_multi_provider_2plus_pct",
            "dbx_ai_zhipu_token_share",
            "dbx_ai_deepseek_token_share",
            "dbx_ai_moonshot_token_share",
        ],
    ),
    "china-26-chinese-ai-compute": (
        "China '26: Chinese AI Compute",
        [
            "dbx_ai_zhipu_token_share",
            "dbx_ai_deepseek_token_share",
            "dbx_ai_moonshot_token_share",
            "dbx_ai_other_ow_token_share",
            "dbx_ai_open_weight_token_share",
        ],
    ),
    "enterprise-software-24-developer-tools-devops-observability": (
        "Enterprise Software '24: Developer Tools, DevOps & Observability",
        [
            "dbx_ai_user_spend_p50",
            "dbx_ai_user_spend_p90",
            "dbx_ai_user_spend_p99",
            "dbx_ai_multi_provider_2plus_pct",
            "dbx_ai_open_weight_token_share",
        ],
    ),
}


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p: Path, obj):
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def wire_datasets():
    catalog = _load(CATALOG)
    p = ROOT / "config" / "datasets.json"
    d = _load(p)
    rows = d["datasets"] if isinstance(d, dict) and "datasets" in d else d
    by_id = {r["id"]: i for i, r in enumerate(rows) if isinstance(r, dict) and "id" in r}

    for s in catalog.get("series") or []:
        did = s["dataset_id"]
        rec = {
            "id": did,
            "license": "free",
            "status": "pull",
            "access": s.get("access", "scrape"),
            "cadence": s.get("cadence", "weekly"),
            "sector": "ai_software",
            "data_type": "enterprise_llm_usage",
            "region": "global",
            "description": s.get("official_name") or s.get("label"),
            "source": "databricks",
            "pack": PACK,
            "series_keys": [s["key"]],
            "as_of_semantics": s.get("as_of_semantics", "vendor_as_of"),
            "provider": "Databricks AI Index",
            "aliases": (
                "Databricks AI Index; Unity Gateway; enterprise AI tokenomics; "
                + str(s.get("short_name") or "")
            ),
        }
        if did in by_id:
            rows[by_id[did]].update(rec)
        else:
            by_id[did] = len(rows)
            rows.append(rec)
    _save(p, d)


def wire_schedule():
    p = ROOT / "config" / "update_schedule.json"
    d = _load(p)
    packs = d.get("packs") or []
    entry = {
        "id": PACK,
        "job": f"jobs/{PACK}.py",
        "enabled": True,
        "hosts": ["vps", "any"],
        "cadence": "weekly",
        "due": {"weekdays": ["Wed"], "max_age_days": 8},
        "freshness": {
            "r2_key": f"themedata/{PACK}/metrics_latest.json",
            "as_of_field": "as_of",
            "local_relative": f"data/{PACK}/latest.json",
        },
        "description": (
            "Weekly Databricks AI Index (GitHub industry.json) — "
            "Unity Gateway token/wallet share, open-weight mix, multi-provider, spend."
        ),
    }
    found = False
    for i, row in enumerate(packs):
        if row.get("id") == PACK:
            packs[i] = entry
            found = True
            break
    if not found:
        idx = next(
            (i for i, r in enumerate(packs) if r.get("id") == "ai_resilient_software"),
            None,
        )
        if idx is None:
            packs.append(entry)
        else:
            packs.insert(idx + 1, entry)
    d["packs"] = packs
    _save(p, d)


def wire_themes():
    p = ROOT / "config" / "themes.json"
    d = _load(p)
    items = d["themes"] if isinstance(d, dict) and "themes" in d else d
    for slug in THEME_ATTACH:
        for row in items:
            if row.get("theme_slug") != slug:
                continue
            packs = list(row.get("packs") or [])
            if PACK not in packs:
                packs.append(PACK)
                row["packs"] = packs
            notes = str(row.get("notes") or "")
            tag = "Databricks AI Index"
            if tag not in notes:
                row["notes"] = (notes + f" Reuses {PACK} ({tag}).").strip()
            break
    _save(p, d)


def wire_attachments():
    p = ROOT / "config" / "series_attachments.json"
    d = _load(p)
    atts = d.get("attachments") or []
    existing = {
        (a.get("theme_slug"), a.get("series_key"), a.get("scope"), a.get("ticker"))
        for a in atts
    }
    added = 0
    for slug, (theme, keys) in THEME_ATTACH.items():
        for key in keys:
            sig = (slug, key, "theme", None)
            if sig in existing:
                continue
            atts.append(
                {
                    "series_key": key,
                    "scope": "theme",
                    "theme": theme,
                    "theme_slug": slug,
                    "ticker": None,
                }
            )
            existing.add(sig)
            added += 1
    d["attachments"] = atts
    _save(p, d)
    print(f"attachments added={added}")


def _upsert_score_comp(components: list[dict], comp: dict) -> None:
    key = comp["series_key"]
    for i, row in enumerate(components):
        if row.get("series_key") == key and row.get("source_pack") == comp.get(
            "source_pack"
        ):
            components[i] = {**row, **comp}
            return
    components.append(comp)


def _set_weight(components: list[dict], series_key: str, weight: float) -> None:
    for row in components:
        if row.get("series_key") == series_key:
            row["weight"] = weight


def wire_scores():
    p = ROOT / "config" / "theme_scores.json"
    d = _load(p)
    for theme in d.get("themes") or []:
        slug = theme.get("theme_slug")
        comps = theme.get("components") or []
        if slug == "ai-26-mizuho-most-ai-resilient-software":
            _set_weight(comps, "ramp_ai_adoption", 0.1)
            _set_weight(comps, "ramp_ai_spend_pepm", 0.08)
            _upsert_score_comp(
                comps,
                {
                    "series_key": "dbx_ai_user_spend_p50",
                    "metric": "w13_pct_chg",
                    "weight": 0.22,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": PACK,
                    "exclude_incomplete_month": False,
                    "as_of": "latest",
                    "rationale": (
                        "Databricks median weekly AI user spend rising (13w %) "
                        "→ enterprise AI wallet intensity (Unity Gateway)."
                    ),
                },
            )
            _upsert_score_comp(
                comps,
                {
                    "series_key": "dbx_ai_multi_provider_2plus_pct",
                    "metric": "wma4",
                    "weight": 0.12,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": PACK,
                    "exclude_incomplete_month": False,
                    "as_of": "latest",
                    "rationale": (
                        "More enterprises on 2+ model providers → multi-AI "
                        "platform demand for resilient software."
                    ),
                },
            )
            sig = theme.setdefault("signal", {})
            sig["note"] = (
                "Software IPP + IT/software + productivity + Info openings + "
                "Databricks AI Index spend/multi-provider + Ramp (secondary); "
                "±12 clip + 3M score smooth."
            )
            theme["notes"] = (
                "v2: Databricks AI Index primary for wallet intensity; "
                "Ramp secondary. Forums not in score."
            )
        elif slug == "megatech-26-anthropic-ecosystem":
            _set_weight(comps, "openrouter_anthropic_share_pct", 0.08)
            _set_weight(comps, "ramp_anthropic_adoption", 0.12)
            _upsert_score_comp(
                comps,
                {
                    "series_key": "dbx_ai_anthropic_token_share",
                    "metric": "wma4",
                    "weight": 0.25,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": PACK,
                    "exclude_incomplete_month": False,
                    "as_of": "latest",
                    "rationale": (
                        "Databricks Unity Gateway Anthropic token share rising "
                        "→ enterprise Claude competitive share."
                    ),
                },
            )
            sig = theme.setdefault("signal", {})
            sig["note"] = (
                "Partner stack + Databricks Anthropic share + Ramp/OpenRouter "
                "(secondary) + SNOW Product + software IPP."
            )
            theme["notes"] = (
                "v2: Databricks Anthropic token share primary vs OpenRouter; "
                "transcripts/forums chart-only."
            )
        elif slug == "ai-25-model-developers-platforms":
            _set_weight(comps, "openrouter_total_tokens", 0.25)
            _upsert_score_comp(
                comps,
                {
                    "series_key": "dbx_ai_open_weight_token_share",
                    "metric": "wma4",
                    "weight": 0.45,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": PACK,
                    "exclude_incomplete_month": False,
                    "as_of": "latest",
                    "rationale": (
                        "Open-weight share of Unity Gateway tokens rising → "
                        "model/platform mix broadening beyond closed frontier."
                    ),
                },
            )
            _upsert_score_comp(
                comps,
                {
                    "series_key": "dbx_ai_multi_provider_2plus_pct",
                    "metric": "wma4",
                    "weight": 0.35,
                    "polarity": 1.0,
                    "enabled": True,
                    "source_pack": PACK,
                    "exclude_incomplete_month": False,
                    "as_of": "latest",
                    "rationale": (
                        "Multi-provider enterprise adoption rising → "
                        "platform/gateway demand for model choice."
                    ),
                },
            )
            theme["notes"] = (
                "Positive: cloud/lab revenue + FCF + IPP + Databricks open-weight/"
                "multi-provider + OpenRouter (secondary). Negative: CapEx intensity."
            )
        theme["components"] = comps
    _save(p, d)


def _insert_recipes_after(
    recipes: list[dict], *, after_series_key: str, new_recipes: list[dict]
) -> list[dict]:
    out: list[dict] = []
    inserted = False
    for r in recipes:
        out.append(r)
        keys = set(r.get("series_keys") or [])
        if r.get("series_key") == after_series_key or after_series_key in keys:
            if not inserted:
                out.extend(new_recipes)
                inserted = True
    if not inserted:
        out.extend(new_recipes)
    return out


def wire_boards():
    p = ROOT / "config" / "default_boards.json"
    d = _load(p)
    boards = d.get("boards") or d
    if isinstance(d, dict) and "boards" in d:
        boards = d["boards"]
    else:
        boards = d if isinstance(d, list) else []

    mizuho_charts = [
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": "Databricks AI Index — weekly user spend (P50/P90)",
            "series_keys": ["dbx_ai_user_spend_p50", "dbx_ai_user_spend_p90"],
            "why_it_matters": (
                "Unity Gateway spend percentiles show enterprise AI wallet depth "
                "beyond card PEPM — rising median spend supports AI add-ons inside "
                "incumbent software."
            ),
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Databricks AI Index — open-weight vs proprietary tokens",
            "series_keys": [
                "dbx_ai_open_weight_token_share",
                "dbx_ai_proprietary_token_share",
            ],
            "why_it_matters": (
                "Open-weight vs proprietary mix on Unity Gateway tracks whether "
                "enterprises diversify beyond closed labs — fragmentation favors "
                "neutral platforms embedded in resilient apps."
            ),
        },
        {
            "series_key": "dbx_ai_multi_provider_2plus_pct",
            "metric": "raw",
            "chart_type": "line",
            "why_it_matters": (
                "Share of enterprises on 2+ model providers is a multi-AI adoption "
                "pulse — supports orchestration and systems-of-record integration."
            ),
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Databricks AI Index — proprietary token share by lab",
            "series_keys": [
                "dbx_ai_anthropic_token_share",
                "dbx_ai_openai_token_share",
                "dbx_ai_other_prop_token_share",
            ],
            "why_it_matters": (
                "Anthropic vs OpenAI vs other proprietary token mix shows which "
                "frontier stack enterprises standardize on inside Unity Gateway."
            ),
        },
    ]

    anthropic_charts = [
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": "Databricks AI Index — Anthropic vs OpenAI token share",
            "series_keys": [
                "dbx_ai_anthropic_token_share",
                "dbx_ai_openai_token_share",
            ],
            "why_it_matters": (
                "Unity Gateway proprietary token share is a cleaner enterprise "
                "Claude vs GPT read than OpenRouter hobby/API mix."
            ),
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": "Databricks AI Index — Anthropic vs OpenAI wallet share",
            "series_keys": [
                "dbx_ai_anthropic_wallet_share",
                "dbx_ai_openai_wallet_share",
            ],
            "why_it_matters": (
                "List-price wallet share weights expensive frontier models — "
                "Claude share here supports partner GTM monetization."
            ),
        },
        {
            "series_key": "dbx_ai_open_weight_token_share",
            "metric": "raw",
            "chart_type": "line",
            "why_it_matters": (
                "Open-weight share rising is competitive pressure on closed labs "
                "and partner stacks that only wrap proprietary APIs."
            ),
        },
    ]

    mdp_charts = [
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Databricks AI Index — open-weight vs proprietary",
            "series_keys": [
                "dbx_ai_open_weight_token_share",
                "dbx_ai_proprietary_token_share",
            ],
            "why_it_matters": (
                "Hosted token mix between open-weight and proprietary models is "
                "the enterprise adoption split for model platforms."
            ),
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Databricks AI Index — proprietary tokens by lab",
            "series_keys": [
                "dbx_ai_anthropic_token_share",
                "dbx_ai_openai_token_share",
                "dbx_ai_other_prop_token_share",
            ],
            "why_it_matters": (
                "Frontier lab mix on Unity Gateway complements hyperscaler cloud "
                "revenue as a demand pulse for model platforms."
            ),
        },
        {
            "chart_type": "stacked_bar",
            "metric": "raw",
            "display_name": "Databricks AI Index — open-weight tokens by lab",
            "series_keys": [
                "dbx_ai_zhipu_token_share",
                "dbx_ai_deepseek_token_share",
                "dbx_ai_moonshot_token_share",
                "dbx_ai_other_ow_token_share",
            ],
            "why_it_matters": (
                "GLM / DeepSeek / Kimi mix shows which open-weight stacks win "
                "enterprise Unity Gateway traffic."
            ),
        },
        {
            "series_key": "dbx_ai_multi_provider_2plus_pct",
            "metric": "raw",
            "chart_type": "line",
            "why_it_matters": (
                "Multi-provider adoption validates platform/gateway value for "
                "model choice without lock-in."
            ),
        },
        {
            "chart_type": "multi_line",
            "metric": "raw",
            "display_name": "Databricks AI Index — weekly user spend percentiles",
            "series_keys": [
                "dbx_ai_user_spend_p50",
                "dbx_ai_user_spend_p90",
                "dbx_ai_user_spend_p99",
            ],
            "why_it_matters": (
                "Spend distribution shows how concentrated enterprise AI budgets "
                "are — relevant for platform ARPU and routing products."
            ),
        },
    ]

    for board in boards:
        if board.get("scope") != "theme":
            continue
        slug = board.get("theme_slug")
        recipes = board.get("recipes") or []
        # skip if already wired
        blob = json.dumps(recipes)
        if "dbx_ai_" in blob:
            continue
        if slug == "ai-26-mizuho-most-ai-resilient-software":
            board["recipes"] = _insert_recipes_after(
                recipes, after_series_key="ramp_ai_spend_pepm", new_recipes=mizuho_charts
            )
        elif slug == "megatech-26-anthropic-ecosystem":
            board["recipes"] = _insert_recipes_after(
                recipes,
                after_series_key="openrouter_anthropic_share_pct",
                new_recipes=anthropic_charts,
            )
        elif slug == "ai-25-model-developers-platforms":
            board["recipes"] = _insert_recipes_after(
                recipes,
                after_series_key="openrouter_total_tokens",
                new_recipes=mdp_charts,
            )

    if isinstance(d, dict) and "boards" in d:
        d["boards"] = boards
        _save(p, d)
    else:
        _save(p, boards)


def main() -> int:
    wire_datasets()
    wire_schedule()
    wire_themes()
    wire_attachments()
    wire_scores()
    wire_boards()
    print("wired databricks_ai_index")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
