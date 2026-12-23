"""Federal Register — monthly document counts for free-text terms.

Generic helper for mandate/policy intensity proxies (e-invoicing, CSRD, BOI, …).
Public API, no key.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections import defaultdict
from typing import Any

UA = "mosaicbot_themedata/0.1 (+lib.federal_register_terms)"
API = "https://www.federalregister.gov/api/v1/documents.json"
FACET_MONTHLY_API = "https://www.federalregister.gov/api/v1/documents/facets/monthly"


def _get(url: str) -> dict[str, Any]:
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_terms_monthly_facet(
    terms: list[str],
    *,
    start: str = "2016-01-01",
    drop_incomplete_month: bool = True,
    agencies: list[str] | None = None,
    raw_term: str | None = None,
) -> list[dict[str, float]]:
    """Exact uncapped monthly document count via Federal Register facets API."""
    from datetime import date

    if raw_term and str(raw_term).strip():
        term_expr = str(raw_term).strip()
    else:
        cleaned = []
        for term in terms:
            t = str(term or "").strip()
            if not t:
                continue
            cleaned.append(t if '"' in t else f'"{t}"')
        if not cleaned:
            return []
        term_expr = " | ".join(cleaned)

    q_pairs: list[tuple[str, str]] = [
        ("conditions[term]", term_expr),
        ("conditions[publication_date][gte]", start[:10]),
    ]
    for ag in agencies or []:
        ag_s = str(ag or "").strip()
        if ag_s:
            q_pairs.append(("conditions[agencies][]", ag_s))
    params = urllib.parse.urlencode(q_pairs)
    data = _get(f"{FACET_MONTHLY_API}?{params}")
    today = date.today()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"
    pts: list[dict[str, float]] = []
    for d, row in sorted(data.items()):
        if not isinstance(row, dict) or "count" not in row:
            continue
        if len(d) < 10 or d < start[:10]:
            continue
        if drop_incomplete_month and d >= cur_month:
            continue
        pts.append({"date": d[:10], "value": float(row["count"])})
    return pts


def fetch_terms_monthly(
    terms: list[str],
    *,
    start: str = "2018-01-01",
    max_pages_per_term: int = 6,
) -> list[dict[str, float]]:
    """Monthly unique-document count across OR'd search terms (by document_number)."""
    by_month_docs: dict[str, set[str]] = defaultdict(set)
    for term in terms:
        t = str(term or "").strip()
        if not t:
            continue
        params = urllib.parse.urlencode(
            {
                "conditions[term]": t,
                "per_page": "100",
                "order": "newest",
            }
        )
        url: str | None = f"{API}?{params}"
        pages = 0
        while url and pages < max_pages_per_term:
            pages += 1
            data = _get(url)
            for doc in data.get("results") or []:
                pub = str(doc.get("publication_date") or "")[:10]
                if not pub or pub < start:
                    continue
                doc_id = str(
                    doc.get("document_number") or doc.get("html_url") or pub
                )
                by_month_docs[pub[:7] + "-01"].add(doc_id)
            url = data.get("next_page_url") or None
    return [
        {"date": d, "value": float(len(by_month_docs[d]))}
        for d in sorted(by_month_docs)
    ]
