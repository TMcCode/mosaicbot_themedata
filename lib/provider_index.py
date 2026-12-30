"""Build a reviewable provider directory from datasets.json.

Does not rewrite datasets.json, logos, or watchlist matching. Paid map names
stay as their own rows. Free/public aliases such as ``fred`` and ``BLS / FRED``
fold into one display name. Internal pulls (FMP, derived series) stay off.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATASETS_PATH = ROOT / "config" / "datasets.json"
LOGOS_PATH = ROOT / "config" / "provider_logos.json"
DOMAINS_PATH = ROOT / "config" / "provider_domains.json"
INDEX_PATH = ROOT / "config" / "providers.json"

# Display names for free/public sources. Keys are normalized.
_FREE_CANONICAL: dict[str, list[str]] = {
    "FRED": [
        "fred",
        "federal reserve economic data",
        "federal reserve bank of st louis",
        "federal reserve bank of st. louis",
        "st louis fed",
        "st. louis fed",
        "alfred",
        "federal reserve / fred",
        "federal reserve/fred",
    ],
    "BLS": [
        "bls",
        "bureau of labor statistics",
        "u.s. bureau of labor statistics",
        "us bureau of labor statistics",
        "bls qcew open",
        "bls / fred",
        "bls via fred",
    ],
    "U.S. Census Bureau": [
        "census",
        "census bureau",
        "u.s. census bureau",
        "us census bureau",
        "united states census bureau",
        "u.s. census",
        "us census",
        "census trade",
        "census exports",
        "census hs sum",
        "census share",
        "census c30 dc",
        "census / fred",
        "fred / u.s. census bureau",
    ],
    "EIA": [
        "eia",
        "eia weekly",
        "eia 860m",
        "eia 860m planned",
        "eia ng monthly",
        "eia pet weekly",
        "energy information administration",
        "u.s. energy information administration",
    ],
    "BEA": [
        "bea",
        "bureau of economic analysis",
        "u.s. bureau of economic analysis",
        "bea / fred",
    ],
    "SEC": [
        "sec",
        "sec edgar",
        "edgar",
        "sec efts compliance",
        "sec efts form sd",
        "sec efts monthly",
        "sec item105",
        "u.s. securities and exchange commission",
        "edgar consulting",
        "edgar_consulting",
    ],
    "CMS": [
        "cms",
        "cms care compare",
        "cms ma contracts",
        "cms ma enrollment",
        "cms ma penetration",
        "cms medicaid enrollment",
        "centers for medicare & medicaid services",
        "centers for medicare and medicaid services",
    ],
    "USASpending.gov": ["usaspending", "usaspending.gov", "usa spending"],
    "TSA": ["tsa", "transportation security administration"],
    "USDA": [
        "usda",
        "usda ams",
        "usda agricultural marketing service",
        "u.s. department of agriculture",
    ],
    "FDA": [
        "fda",
        "openfda",
        "openfda 510k",
        "openfda pma",
        "openfda cosmetics",
        "openfda faers",
        "u.s. food and drug administration",
    ],
    "Reddit": [
        "reddit",
        "arctic shift",
        "arctic_shift",
        "arctic shift / reddit",
        "arctic shift reddit",
        "reddit arctic shift",
        "reddit via arctic shift",
    ],
    "GitHub": ["github", "github releases", "github stars", "github cuda stars"],
    "Wikipedia": [
        "wikipedia",
        "wikimedia",
        "wikipedia pageviews",
        "wikipedia pageviews basket",
    ],
    "Kalshi": ["kalshi"],
    "Polymarket": ["polymarket", "polymarket gpu pirp"],
    "Manifold": ["manifold"],
    "Eurostat": ["eurostat"],
    "Trading Economics": [
        "trading economics",
        "trading_economics",
        "tradingeconomics",
        "te indicator",
        "trading economics / korea customs",
        "trading economics / taiwan customs",
    ],
    "TeleGeography": ["telegeography"],
    "Cloudflare Radar": ["cloudflare radar", "cloudflare_radar"],
    "Indeed Hiring Lab": ["indeed hiring lab", "indeed_hiring_lab"],
    "Stack Overflow": ["stack overflow", "stackexchange"],
    "UK Office for National Statistics": ["uk office for national statistics", "ons", "ons revolut"],
    "CISA": ["cisa", "cisa kev"],
    "ClinicalTrials.gov": ["clinicaltrials", "clinicaltrials.gov"],
    "PubMed": ["pubmed"],
    "China Customs": ["china data", "chinadata", "chinadata trade"],
    "AISI": ["aisi"],
    "CFTC": ["cftc"],
    "OpenRouter": [
        "openrouter",
        "openrouter models",
        "openrouter rankings",
        "openrouter model pricing",
    ],
    "Abicom": ["abicom parity"],
    "Association of Equipment Manufacturers": ["aem tractor combine", "aem"],
    "Amazon": ["amazon bestsellers"],
    "ANP": ["anp presalt field", "anp santos bulletin"],
    "Artemis": ["artemis", "artemis public"],
    "BoardGameGeek": ["bgg"],
    "California Department of Justice": ["ca ag breaches"],
    "CDC": ["cdc nis frvm", "cdc overdose"],
    "CoinGecko": ["coingecko"],
    "CPSC": ["cpsc recalls"],
    "DefiLlama": ["defillama"],
    "EU TED": ["eu ted"],
    "FAA": ["faa part137"],
    "Federal Register": ["federal register", "federal register bis"],
    "FedRAMP": ["fedramp marketplace"],
    "Gassco": ["gassco exit"],
    "GemRate": ["gemrate"],
    "PortMiami": ["gmcvb portmiami"],
    "Caldara-Iacoviello GPR": ["gpr"],
    "Have I Been Pwned": ["hibp breaches"],
    "Hong Kong Census and Statistics Department": ["hk csd"],
    "Apple": ["itunes ratings"],
    "Kaufman Hall": ["kaufman hall"],
    "Kickstarter": ["kickstarter atom"],
    "Launch Library": ["launch library"],
    "MTA": ["mta ridership"],
    "nflverse": ["nflverse", "nflverse schedule"],
    "NHS England": ["nhs oap", "nhs rtt"],
    "NIH RePORTER": ["nih reporter"],
    "Norwegian Offshore Directorate": ["nod field"],
    "npm": ["npm downloads"],
    "NRC": ["nrc nuclear outages"],
    "openfootball": ["openfootball", "openfootball cl", "openfootball euro", "openfootball pl", "openfootball wc"],
    "Ornn": ["ornn"],
    "Port of Seattle": ["port of seattle tableau"],
    "PortCount": ["portcount"],
    "IMF PortWatch": ["portwatch chokepoint", "straits live", "hormuz transits"],
    "PriceCharting": ["pricecharting"],
    "ransomware.live": ["ransomware live"],
    "Scryfall": ["scryfall"],
    "Shopify": ["shopify app store"],
    "Shopify storefronts": ["shopify dtc"],
    "SIPRI": ["sipri"],
    "Statistics Canada": ["statcan"],
    "Steam": ["steam top100"],
    "SteamCharts": ["steamcharts"],
    "StockX": ["stockx", "stockx blindbox"],
    "TCGdex": ["tcgdex"],
    "Tonies": ["tonies catalog"],
    "Taiwan Stock Exchange": ["twse monthly revenue"],
    "UK Contracts Finder": ["uk contracts finder"],
    "UK DESNZ": ["uk et31"],
    "U.S. Courts": ["us courts bankruptcy"],
    "U.S. Drought Monitor": ["usdm"],
    "USGS": ["usgs mcs"],
    "USPTO": ["uspto dashboard"],
    "Ramp": ["ramp", "ramp economics lab", "ramp / census btos"],
    "TrendForce": [
        "trendforce",
        "dramexchange",
        "dramexchange / trendforce (public board)",
    ],
    "NAHB": [
        "nahb",
        "national association of home builders (nahb) / wells fargo",
        "national association of home builders nahb / wells fargo",
    ],
}

_INTERNAL_PREFIXES = ("fmp", "derived")
_INTERNAL_EXACT = {
    "fmp",
    "derived",
    "curated",
    "company",
    "manual annual",
    "manual_annual",
    "mnso overseas geo",
    "mnso_overseas_geo",
}

def _norm_key(text: str) -> str:
    s = str(text or "").strip().lower().replace("&", " and ")
    s = s.replace("_", " ").replace(".", " ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_ALIAS_TO_CANON: dict[str, str] = {}
for _canon, _aliases in _FREE_CANONICAL.items():
    _ALIAS_TO_CANON[_norm_key(_canon)] = _canon
    for _alias in _aliases:
        _ALIAS_TO_CANON[_norm_key(_alias)] = _canon


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.replace("&", "and").lower()).strip("-")


def normalize_paid_name(name: str) -> str:
    return name.replace("˚", "°").strip()


def is_internal_name(name: str) -> bool:
    key = _norm_key(name)
    if not key:
        return True
    if key in _INTERNAL_EXACT or key.replace(" ", "_") in _INTERNAL_EXACT:
        return True
    compact = key.replace(" ", "_")
    return compact == "fmp" or compact.startswith("fmp ") or compact.startswith("fmp_") or compact.startswith("derived")


def canonical_free_name(name: str) -> str | None:
    key = _norm_key(name)
    if not key:
        return None
    if key in _ALIAS_TO_CANON:
        return _ALIAS_TO_CANON[key]
    # "University of Michigan / FRED" → FRED when one side is a known free source.
    parts = [p.strip() for p in re.split(r"\s*/\s*|\s+via\s+", name, flags=re.I) if p.strip()]
    mapped = [_ALIAS_TO_CANON.get(_norm_key(p)) for p in parts]
    mapped = [m for m in mapped if m]
    if len(mapped) == 1:
        return mapped[0]
    return None


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _kind_for(licenses: set[str], paid: bool) -> str:
    if paid and licenses - {"paid"}:
        return "mixed"
    if paid:
        return "paid"
    return "free"


def _clean(value: Any) -> str:
    return str(value or "").strip()


def map_alias_parts(raw: Any) -> list[str]:
    text = _clean(raw)
    if not text:
        return []
    return [part.strip() for part in re.split(r"\s*[,;]\s*", text) if part.strip()]


def dataset_summary(row: dict[str, Any]) -> dict[str, Any]:
    panel = _clean(row.get("panel"))
    if panel.lower().startswith("no reliable public panel-size"):
        panel = ""
    description = re.sub(r"\s*\(aliases:\s*.*?\)\s*$", "", _clean(row.get("description"))).strip()
    summary = {
        "id": _clean(row.get("id")),
        "data_type": _clean(row.get("data_type")) or None,
        "canonical_data_type": _clean(row.get("canonical_data_type")) or None,
        "sector": _clean(row.get("sector")) or None,
        "region": _clean(row.get("region")) or None,
        "description": description or None,
        "panel": panel or None,
    }
    return {k: v for k, v in summary.items() if v}


def dataset_in_themedata(row: dict[str, Any]) -> bool:
    """True when the registry row is an ingested themedata series, not a map-only placeholder."""
    if str(row.get("status") or "").strip() == "map_only":
        return False
    if str(row.get("pack") or "").strip():
        return True
    keys = row.get("series_keys")
    if isinstance(keys, list) and any(str(k).strip() for k in keys):
        return True
    return str(row.get("status") or "").strip() in {"pull", "active"}


def build_provider_index(
    datasets_doc: dict[str, Any] | None = None,
    logos_doc: dict[str, Any] | None = None,
    domains_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    datasets_doc = datasets_doc or _load_json(DATASETS_PATH)
    logos_doc = logos_doc or (_load_json(LOGOS_PATH) if LOGOS_PATH.is_file() else {})
    domains_doc = domains_doc or (_load_json(DOMAINS_PATH) if DOMAINS_PATH.is_file() else {})

    rows = [r for r in (datasets_doc.get("datasets") or []) if isinstance(r, dict)]
    logo_providers = logos_doc.get("providers") if isinstance(logos_doc.get("providers"), dict) else {}
    logo_aliases = logos_doc.get("aliases") if isinstance(logos_doc.get("aliases"), dict) else {}
    domains = domains_doc.get("domains") if isinstance(domains_doc.get("domains"), dict) else {}

    paid_names = {
        normalize_paid_name(str(r.get("provider") or "").strip())
        for r in rows
        if r.get("license") == "paid" and str(r.get("provider") or "").strip()
    }

    buckets: dict[str, dict[str, Any]] = {}
    skipped_internal = 0
    skipped_blank = 0

    def bucket_for(name: str, *, paid: bool) -> dict[str, Any]:
        rec = buckets.get(name)
        if rec is None:
            rec = {
                "id": slugify(name),
                "name": name,
                "aliases": set(),
                "paid": paid,
                "licenses": set(),
                "dataset_ids": [],
                "datasets": [],
                "sources": set(),
                "in_themedata": False,
                "provider_description": "",
                "sectors": set(),
                "canonical_data_types": set(),
                "data_types": set(),
            }
            buckets[name] = rec
        rec["paid"] = rec["paid"] or paid
        return rec

    for row in rows:
        raw_provider = str(row.get("provider") or "").strip()
        source = str(row.get("source") or "").strip()
        paid = row.get("license") == "paid"
        label = raw_provider or source
        if not label:
            skipped_blank += 1
            continue
        if is_internal_name(label) or is_internal_name(source):
            skipped_internal += 1
            continue

        if paid and raw_provider:
            display = normalize_paid_name(raw_provider)
        else:
            display = canonical_free_name(raw_provider) or canonical_free_name(source) or raw_provider or source
            if is_internal_name(display):
                skipped_internal += 1
                continue

        rec = bucket_for(display, paid=paid or display in paid_names or raw_provider in paid_names)
        if raw_provider and raw_provider != display:
            rec["aliases"].add(raw_provider)
        source_canon = canonical_free_name(source) if source else None
        if (
            source
            and source != display
            and _norm_key(source) != _norm_key(display)
            and (source_canon is None or source_canon == display)
        ):
            rec["aliases"].add(source)
        rec["licenses"].add(str(row.get("license") or ""))
        rec["in_themedata"] = rec["in_themedata"] or dataset_in_themedata(row)
        for alias in map_alias_parts(row.get("aliases")):
            if _norm_key(alias) != _norm_key(display):
                rec["aliases"].add(alias)
        if not rec["provider_description"]:
            rec["provider_description"] = _clean(row.get("provider_description"))
        sector = _clean(row.get("sector"))
        if sector:
            rec["sectors"].add(sector)
        canonical = _clean(row.get("canonical_data_type"))
        if canonical:
            rec["canonical_data_types"].add(canonical)
        data_type = _clean(row.get("data_type"))
        if data_type:
            rec["data_types"].add(data_type)
        ds_id = str(row.get("id") or "").strip()
        if ds_id and ds_id not in rec["dataset_ids"]:
            rec["dataset_ids"].append(ds_id)
            rec["datasets"].append(dataset_summary(row))
        if source:
            rec["sources"].add(source)

    providers: list[dict[str, Any]] = []
    for name, rec in buckets.items():
        logo_key = name if name in logo_providers else logo_aliases.get(name)
        if not logo_key:
            for alias in rec["aliases"]:
                if alias in logo_providers:
                    logo_key = alias
                    break
                if alias in logo_aliases:
                    logo_key = logo_aliases[alias]
                    break
        logo = logo_providers.get(logo_key) if logo_key else None
        domain = None
        if isinstance(logo, dict):
            domain = logo.get("domain")
        domain = domain or domains.get(name) or next((domains.get(a) for a in rec["aliases"] if a in domains), None)
        licenses = {x for x in rec["licenses"] if x}
        providers.append(
            {
                "id": rec["id"],
                "name": name,
                "aliases": sorted(rec["aliases"], key=str.lower),
                "kind": _kind_for(licenses, rec["paid"] or name in paid_names),
                "status": "tracked",
                "dataset_count": len(rec["dataset_ids"]),
                "dataset_ids": rec["dataset_ids"],
                "datasets": rec["datasets"],
                "licenses": sorted(licenses),
                "sources": sorted(rec["sources"]),
                "in_themedata": bool(rec["in_themedata"]),
                "provider_description": rec["provider_description"] or None,
                "sectors": sorted(rec["sectors"], key=str.lower),
                "canonical_data_types": sorted(rec["canonical_data_types"], key=str.lower),
                "data_types": sorted(rec["data_types"], key=str.lower),
                "domain": domain,
                "logo_url": logo.get("url") if isinstance(logo, dict) else None,
            }
        )

    providers.sort(key=lambda r: (0 if r["kind"] == "paid" else 1 if r["kind"] == "mixed" else 2, r["name"].lower()))
    return {
        "schema_version": 0,
        "description": (
            "Provider directory for TimBot. Built from datasets.json. "
            "Does not replace datasets.json. Paid map names stay distinct; "
            "free/public aliases fold into one display name. Internal FMP and derived rows are omitted."
        ),
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "counts": {
            "providers": len(providers),
            "paid": sum(1 for p in providers if p["kind"] == "paid"),
            "mixed": sum(1 for p in providers if p["kind"] == "mixed"),
            "free": sum(1 for p in providers if p["kind"] == "free"),
            "with_logo": sum(1 for p in providers if p.get("logo_url")),
            "in_themedata": sum(1 for p in providers if p.get("in_themedata")),
            "skipped_internal_rows": skipped_internal,
            "skipped_blank_rows": skipped_blank,
        },
        "providers": providers,
    }


def write_provider_index(path: Path = INDEX_PATH) -> dict[str, Any]:
    doc = build_provider_index()
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc
