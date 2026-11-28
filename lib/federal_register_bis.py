"""Federal Register — BIS Entity List document counts (monthly).

Free public API (no key). Counts Industry and Security Bureau documents whose
title mentions ``Entity List`` (incl. ``Revisions to the Entity List``). Sparse
but thesis-aligned decoupling intensity proxy.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections import defaultdict
from typing import Any

UA = "mosaicbot_themedata/0.1 (+lib.federal_register_bis)"
API = "https://www.federalregister.gov/api/v1/documents.json"


def _get(url: str) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_entity_list_monthly(
    *,
    start: str = "2018-01-01",
    max_pages: int = 8,
) -> list[dict[str, float]]:
    """Monthly count of BIS documents with ``Entity List`` in the title."""
    params = urllib.parse.urlencode(
        {
            "conditions[term]": '"Entity List"',
            "conditions[agencies][]": "industry-and-security-bureau",
            "conditions[type][]": "RULE",
            "per_page": "100",
            "order": "newest",
        }
    )
    url: str | None = f"{API}?{params}"
    by_month: dict[str, int] = defaultdict(int)
    pages = 0
    while url and pages < max_pages:
        pages += 1
        data = _get(url)
        for doc in data.get("results") or []:
            title = str(doc.get("title") or "")
            if "entity list" not in title.lower():
                continue
            pub = str(doc.get("publication_date") or "")[:10]
            if not pub or pub < start:
                continue
            by_month[pub[:7] + "-01"] += 1
        url = data.get("next_page_url") or None
    return [{"date": d, "value": float(by_month[d])} for d in sorted(by_month)]
