#!/usr/bin/env python3
"""Elder Care '26: Senior Living & Nursing Operators pack.

Theme slug: elder-care-26-senior-living-nursing-operators.

BKD / ENSG / SNDA / NHC segments + PACS / EXE.TO / SIA.TO / Amvis / Charm Care;
FRED/BLS NAICS 623 wages, ECI, employment, SNF PPI, healthcare construction;
Wikipedia; earnings transcript keywords. Forums sidecar separate.
"""

from __future__ import annotations

import argparse
import json
import sys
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
from lib import elder_care_alt as alt  # noqa: E402
from lib.pack_derived import apply_derived_sums  # noqa: E402

SCHEMA_VERSION = 0
PACK = "elder_care"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "elder_care_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_SOFT_FAIL = frozenset({"exe_revenue", "sia_revenue", "amvis_revenue", "charm_care_revenue", "healthcare_construction"})


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_attachments() -> dict:
    attachments = (
        _load_json(_ATTACHMENTS) if _ATTACHMENTS.exists() else {"attachments": []}
    )
    try:
        remote = r2lib.get_json("themedata/series_attachments.json")
        if isinstance(remote, dict) and isinstance(remote.get("attachments"), list):
            if len(remote.get("attachments") or []) > len(
                attachments.get("attachments") or []
            ):
                attachments = remote
    except Exception:
        pass
    return attachments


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
        "Elder Care '26 — BKD/ENSG/SNDA/NHC segments + PACS/EXE/SIA/Amvis/Charm Care; "
        "FRED/BLS NAICS 623 wages/ECI/employment/SNF PPI/healthcare construction; wiki; transcripts.",
    ]
    latest_date = ""

    wiki_cache: dict[str, Any] = {}
    cms_cache: dict[str, Any] = {}

    def _get_wiki():
        if "data" not in wiki_cache:
            wiki_cache["data"] = alt.wikipedia_brand_and_basket(start_year=start_year)
        return wiki_cache["data"]

    def _get_cms():
        if "data" not in cms_cache:
            cms_cache["data"] = alt.cms_snf_history_and_append(
                out_dir / "cms_snf_history.json", fetched_at=fetched_at
            )
        return cms_cache["data"]

    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)

    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key:
            continue
        src = meta.get("source")
        if src == "derived_sum":
            continue
        try:
            pts: list[dict[str, Any]] = []
            if src == "fred":
                fid = str(meta.get("fred_id") or "").strip()
                raw_pts = fredlib.fetch_series(fid, observation_start=start)
                pts = [
                    {"date": p[0], "value": p[1]} if isinstance(p, (tuple, list)) else p
                    for p in raw_pts
                ]
                notes.append(f"{key}: FRED {fid} n={len(pts)}")
            elif src == "wikipedia_pageviews":
                by_slug, basket, _ = _get_wiki()
                slug = str(meta.get("wiki_slug") or "").strip()
                pts = basket if slug == "basket" else (by_slug.get(slug) or [])
                pts = [p for p in pts if p["date"] >= start]
                notes.append(f"{key}: wiki {slug} n={len(pts)}")
            elif src == "cms_care_compare":
                cms_series, snap = _get_cms()
                pts = cms_series.get(key) or []
                notes.append(
                    f"{key}: CMS Care Compare n={len(pts)} "
                    f"facilities={snap.get('facilities')} as_of={snap.get('date')}"
                )
            elif fmp_packlib.is_fmp_source(src):
                pts, note = fmp_caches.resolve(meta, start=start)
                notes.append(f"{key}: {note}")
            else:
                notes.append(f"{key}: unsupported source={src!r} (skipped)")
                continue

            if not pts:
                msg = f"{key}: empty series"
                if key in _SOFT_FAIL:
                    notes.append(f"{msg} (soft-skipped)")
                else:
                    errors.append(msg)
                continue

            shell = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
            series_out[key] = shell
            d = (shell.get("raw") or {}).get("latest", {}).get("date") or ""
            if d > latest_date:
                latest_date = d
        except Exception as exc:
            msg = f"{key}: {exc}"
            if key in _SOFT_FAIL:
                notes.append(f"{msg} (soft-skipped)")
            else:
                errors.append(msg)

    apply_derived_sums(
        catalog=catalog,
        series_out=series_out,
        fetched_at=fetched_at,
        notes=notes,
        errors=errors,
    )
    for shell in series_out.values():
        d = (shell.get("raw") or {}).get("latest", {}).get("date") or ""
        if d > latest_date:
            latest_date = d

    pack_keys = set(series_out.keys())
    pack_attachments = [
        a for a in (attachments.get("attachments") or []) if a.get("series_key") in pack_keys
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "generated_at": fetched_at,
        "as_of": latest_date or fetched_at[:10],
        "series": series_out,
        "attachments": pack_attachments,
        "notes": notes,
        "errors": errors,
    }


def write_local(
    payload: dict[str, Any], catalog: dict, out_dir: Path
) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "raw").mkdir(exist_ok=True)
    (out_dir / "derived").mkdir(exist_ok=True)
    written: dict[str, Path] = {}

    def _dump(rel: str, obj: Any) -> None:
        p = out_dir / rel
        p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
        written[rel] = p

    _dump("latest.json", payload)
    _dump("catalog.json", catalog)
    _dump("attachments.json", {"attachments": payload.get("attachments") or []})

    metrics_latest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "generated_at": payload["generated_at"],
        "as_of": payload["as_of"],
        "metrics": {},
    }
    for key, s in (payload.get("series") or {}).items():
        _dump(f"raw/{key}.json", s.get("raw") or {})
        _dump(f"derived/{key}.json", s.get("derived") or {})
        metrics_latest["metrics"][key] = {
            "latest": (s.get("raw") or {}).get("latest"),
            "derived_latest": {
                dk: (dv.get("latest") if isinstance(dv, dict) else (dv[-1] if dv else None))
                for dk, dv in (s.get("derived") or {}).items()
            },
        }
    _dump("metrics_latest.json", metrics_latest)
    return written


def publish_r2(written: dict[str, Path]) -> list[str]:
    uris: list[str] = []
    for rel, path in written.items():
        obj = json.loads(path.read_text(encoding="utf-8"))
        uris.append(r2lib.put_json(f"{R2_PREFIX}/{rel}", obj))
    return uris


def main() -> int:
    load_env()
    ap = argparse.ArgumentParser(description="Build & publish Elder Care pack.")
    ap.add_argument("--start-year", type=int, default=2018)
    ap.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--publish", action="store_true")
    args = ap.parse_args()

    catalog = _load_json(_CATALOG)
    attachments = _load_attachments()
    payload = build_pack(
        catalog=catalog,
        attachments=attachments,
        start_year=args.start_year,
        out_dir=args.out_dir,
    )
    written = write_local(payload, catalog, args.out_dir)
    print(
        f"[{PACK}] wrote {len(written)} files under {args.out_dir} "
        f"(series={len(payload['series'])}, errors={len(payload['errors'])})"
    )
    for n in payload["notes"]:
        print(f"  note: {n}")
    for e in payload["errors"]:
        print(f"  ERROR: {e}", file=sys.stderr)

    if args.publish:
        uris = publish_r2(written)
        print(f"[{PACK}] published {len(uris)} objects to R2 under {R2_PREFIX}/")

    try:
        scores.recompute_and_publish(
            payload,
            scores_dir=_SCORES_OUT,
            skip_r2=not args.publish,
            prefer_remote_recipe=False,
            sync_recipe=True,
        )
    except Exception as exc:
        print(f"[{PACK}] score recompute warning: {exc}", file=sys.stderr)

    return 1 if payload["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
