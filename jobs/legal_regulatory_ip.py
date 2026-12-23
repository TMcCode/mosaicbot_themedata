#!/usr/bin/env python3
"""Data Owners '25: Legal, Regulatory & IP Information pack.

Theme slug: data-owners-25-legal-regulatory-ip-information.

Recurring data-owner stack + TRI/RELX/WKL spine + ESG/Dow Jones/DISCO/Tyler
segments + Federal Register mandate docs + USASpending + transcripts + wiki.
Reuses legal_software + legal_forums via attachments. Forums separate.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.env import load_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import fred as fredlib  # noqa: E402
from lib import usaspending as usa  # noqa: E402
from lib import federal_register_terms as frlib  # noqa: E402
from lib import uspto_dashboard as usptolib  # noqa: E402
from lib import sec_compliance_efts as seclib  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "legal_regulatory_ip"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "legal_regulatory_ip_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
UA_WIKI = "mosaicbot_themedata/0.1 (https://stockcontext.info; legal_regulatory_ip pageviews)"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_attachments() -> dict:
    attachments = (
        _load_json(_ATTACHMENTS) if _ATTACHMENTS.exists() else {"attachments": []}
    )
    try:
        remote = r2lib.get_json("themedata/series_attachments.json")
        if isinstance(remote, dict) and isinstance(remote.get("attachments"), list):
            attachments = remote
    except Exception:
        pass
    return attachments


def _wiki_monthly(article: str, *, start: str) -> list[dict[str, Any]]:
    end = datetime.now(timezone.utc).strftime("%Y%m%d")
    start_d = start.replace("-", "")[:8]
    if len(start_d) < 8:
        start_d = "20150101"
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{urllib.parse.quote(article, safe='')}/"
        f"monthly/{start_d}/{end}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA_WIKI})
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pts: list[dict[str, Any]] = []
    for row in data.get("items") or []:
        ts = str(row.get("timestamp") or "")
        if len(ts) < 8:
            continue
        d = f"{ts[:4]}-{ts[4:6]}-01"
        if d < start:
            continue
        pts.append({"date": d, "value": float(row.get("views") or 0)})
    pts.sort(key=lambda p: p["date"])
    return pts


def build_pack(
    *,
    catalog: dict,
    attachments: dict,
    start_year: int,
    out_dir: Path,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    start = f"{start_year:04d}-01-01"
    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = [
        "Legal/Regulatory/IP — recurring data-owner stack + research spine + "
        "Federal Register + USPTO allowances + EDGAR compliance/SD + USASpending.",
    ]
    latest_date = ""
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key:
            continue
        src = meta.get("source")
        if src in ("derived_sum", "derived_ratio"):
            continue
        try:
            if src == "fred":
                sid = str(meta["fred_id"])
                pts = [
                    {"date": d if len(d) == 10 else d[:10], "value": v}
                    for d, v in fredlib.fetch_series(sid)
                    if d >= start
                ]
                notes.append(f"{key}: FRED {sid} ({len(pts)} pts)")
            elif src == "wikipedia_pageviews":
                art = str(meta.get("wiki_article") or "")
                pts = _wiki_monthly(art, start=start)
                time.sleep(0.2)
                notes.append(f"{key}: wiki {art} n={len(pts)}")
            elif src == "usaspending":
                keywords = list(meta.get("keywords") or [])
                pts = usa.fetch_monthly_obligations(
                    keywords=keywords or None,
                    start_date=start,
                )
                notes.append(
                    f"{key}: USASpending keywords={keywords or None} n={len(pts)}"
                )
            elif src == "federal_register":
                terms = [str(t) for t in (meta.get("fr_terms") or []) if t]
                if not terms:
                    raise RuntimeError("fr_terms required")
                pts = frlib.fetch_terms_monthly(terms, start=start)
                notes.append(
                    f"{key}: Federal Register terms={terms} n={len(pts)}"
                )
            elif src == "uspto_dashboard":
                metric = str(meta.get("uspto_metric") or "allowances")
                uspto_start = str(meta.get("history_start") or start)
                if metric == "filings":
                    pts, mm = usptolib.monthly_serialized_filings(
                        start=max(start, uspto_start)
                    )
                else:
                    pts, mm = usptolib.monthly_upr_allowances(
                        start=max(start, uspto_start)
                    )
                notes.append(
                    f"{key}: USPTO dashboard {mm.get('metric')} "
                    f"n={len(pts)} raw={mm.get('raw_points')}"
                )
            elif src == "sec_efts_compliance":
                sec_start = str(meta.get("sec_start") or start)
                q = meta.get("sec_query")
                forms = str(meta.get("sec_forms") or seclib.DEFAULT_FORMS)
                pts, mm = seclib.monthly_filing_counts(
                    q=str(q) if q else seclib.DEFAULT_COMPLIANCE_Q,
                    forms=forms,
                    start=max(start, sec_start),
                )
                notes.append(
                    f"{key}: SEC EFTS compliance n={len(pts)} "
                    f"forms={mm.get('forms')}"
                )
            elif src == "sec_efts_form_sd":
                sec_start = str(meta.get("sec_start") or start)
                pts, mm = seclib.monthly_form_sd_counts(
                    start=max(start, sec_start)
                )
                notes.append(f"{key}: SEC Form SD n={len(pts)}")
            elif fmp_packlib.is_fmp_source(src):
                pts, note = fmp_caches.resolve(meta, start=start)
                for n in fmp_caches.notes:
                    if n not in notes:
                        notes.append(n)
                fmp_caches.notes.clear()
                notes.append(note)
            else:
                raise RuntimeError(f"unknown source {src}")
            if not pts:
                raise RuntimeError("no points")
            series_out[key] = ps.series_shell(
                meta, points=pts, fetched_at=fetched_at
            )
            latest = series_out[key]["raw"]["latest"]
            if latest and latest.get("date"):
                latest_date = max(latest_date, str(latest["date"]))
        except Exception as e:
            errors.append(f"{key}: {e}")

    derived_latest = apply_derived_sums(
        catalog,
        series_out,
        notes=notes,
        errors=errors,
        fetched_at=fetched_at,
    )
    if derived_latest:
        latest_date = max(latest_date, derived_latest)
    ratio_latest = apply_derived_ratios(
        catalog,
        series_out,
        notes=notes,
        errors=errors,
        fetched_at=fetched_at,
    )
    if ratio_latest:
        latest_date = max(latest_date, ratio_latest)

    if not series_out:
        raise RuntimeError("no series built: " + "; ".join(errors))

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "source": (
            "FMP BR/CLVT/DOCU/VERX/WK recurring + TRI/RELX/WKL + MSCI ESG + "
            "NWSA Dow Jones + LAW/TYL/NOTE + Federal Register + USPTO allowances + "
            "EDGAR compliance/SD + USASpending + transcripts + Wikipedia"
        ),
        "fetched_at": fetched_at,
        "as_of": latest_date,
        "catalog": catalog,
        "attachments": attachments,
        "series": series_out,
        "errors": errors,
        "notes": notes,
    }


def _write_local(out_dir: Path, payload: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "latest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "catalog.json").write_text(
        json.dumps(payload["catalog"], indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "attachments.json").write_text(
        json.dumps(payload["attachments"], indent=2) + "\n", encoding="utf-8"
    )
    raw_dir = out_dir / "raw"
    der_dir = out_dir / "derived"
    raw_dir.mkdir(exist_ok=True)
    der_dir.mkdir(exist_ok=True)
    for key, ser in (payload.get("series") or {}).items():
        (raw_dir / f"{key}.json").write_text(
            json.dumps(
                {
                    "key": key,
                    "label": ser.get("label"),
                    "display_name": ser.get("display_name"),
                    "frequency": ser.get("frequency"),
                    "unit": ser.get("unit"),
                    "points": ser["raw"]["points"],
                    "latest": ser["raw"]["latest"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (der_dir / f"{key}.json").write_text(
            json.dumps({"key": key, "derived": ser.get("derived")}, indent=2)
            + "\n",
            encoding="utf-8",
        )


def _publish_r2(payload: dict) -> list[str]:
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", payload["attachments"]),
    ]
    for key, ser in (payload.get("series") or {}).items():
        uris.append(
            r2lib.put_json(
                f"{R2_PREFIX}/raw/{key}.json",
                {
                    "key": key,
                    "label": ser.get("label"),
                    "display_name": ser.get("display_name"),
                    "frequency": ser.get("frequency"),
                    "unit": ser.get("unit"),
                    "points": ser["raw"]["points"],
                    "latest": ser["raw"]["latest"],
                },
            )
        )
        uris.append(
            r2lib.put_json(
                f"{R2_PREFIX}/derived/{key}.json",
                {"key": key, "derived": ser.get("derived")},
            )
        )
    slim = {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "fetched_at": payload.get("fetched_at"),
        "as_of": payload.get("as_of"),
        "metrics": {
            key: {
                "raw_latest": ser["raw"]["latest"],
                "derived_latest": {
                    name: meta.get("latest")
                    for name, meta in (ser.get("derived") or {}).items()
                },
            }
            for key, ser in (payload.get("series") or {}).items()
        },
    }
    uris.append(r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", slim))
    return uris


def run(
    *,
    out_dir: Path,
    start_year: int = 2018,
    dry_run: bool = False,
    skip_r2: bool = False,
) -> dict[str, Any]:
    load_env()
    catalog = _load_json(_CATALOG)
    attachments = _load_attachments()
    payload = build_pack(
        catalog=catalog,
        attachments=attachments,
        start_year=start_year,
        out_dir=out_dir,
    )
    if dry_run:
        return payload
    _write_local(out_dir, payload)
    r2_uris: list[str] = []
    if not skip_r2:
        r2_uris.extend(_publish_r2(payload))
        try:
            r2_uris.append(
                r2lib.put_json(
                    "themedata/series_attachments.json", payload["attachments"]
                )
            )
        except Exception:
            pass
        try:
            detail = scores.recompute_and_publish(
                payload,
                scores_dir=_SCORES_OUT,
                skip_r2=False,
                sync_recipe=True,
                prefer_remote_recipe=False,
            )
            payload["_theme_scores_detail"] = detail
            r2_uris.extend(detail.get("r2_uris") or [])
        except Exception as e:
            payload.setdefault("errors", []).append(f"theme_scores: {e}")
    payload["_r2_uris"] = r2_uris
    return payload


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    p.add_argument("--start-year", type=int, default=2018)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-r2", action="store_true")
    args = p.parse_args(argv)
    try:
        payload = run(
            out_dir=args.out_dir,
            start_year=args.start_year,
            dry_run=args.dry_run,
            skip_r2=args.skip_r2,
        )
    except Exception as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1
    summary = {
        "pack": PACK,
        "as_of": payload.get("as_of"),
        "fetched_at": payload.get("fetched_at"),
        "series": list((payload.get("series") or {}).keys()),
        "errors": payload.get("errors") or [],
        "theme_scores": payload.get("_theme_scores_detail")
        or payload.get("theme_scores"),
        "r2": payload.get("_r2_uris") or [],
        "notes": payload.get("notes") or [],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
