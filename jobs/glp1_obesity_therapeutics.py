#!/usr/bin/env python3
"""GLP-1 Long '24: GLP-1 Producers & Obesity Therapeutics pack.

Theme slug: glp-1-long-24-glp-1-producers-obesity-therapeutics.

LLY Cardiometabolic + LLY/NVO spine; Innovent; ClinicalTrials + FAERS;
Wikipedia GLP brands; transcripts. Forums sidecar separate.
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
from lib import clinicaltrials as ctlib  # noqa: E402
from lib import openfda_faers as faerslib  # noqa: E402
from lib import glp1_obesity_alt as alt  # noqa: E402
from lib.pack_derived import apply_derived_sums  # noqa: E402

SCHEMA_VERSION = 0
PACK = "glp1_obesity_therapeutics"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "glp1_obesity_therapeutics_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_SOFT_FAIL = frozenset(
    {
        "amgn_revenue",
        "azn_revenue",
        "pfe_revenue",
        "vktx_revenue",
        "gpcr_revenue",
        "alt_revenue",
        "innovent_revenue",
        "zeal_revenue",
        "rx_drugs_cpi",
    }
)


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
        "GLP-1 obesity therapeutics — LLY cardiometabolic + LLY/NVO; "
        "ClinicalTrials + FAERS; wiki; transcripts.",
    ]
    latest_date = ""
    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)
    out_dir.mkdir(parents=True, exist_ok=True)

    wiki_brands: dict[str, list] = {}
    wiki_basket: list = []
    if any(
        m.get("source") == "wikipedia_pageviews" for m in (catalog.get("series") or [])
    ):
        wiki_brands, wiki_basket, wiki_notes = alt.wikipedia_brand_and_basket(
            start_year=max(start_year, 2018)
        )
        notes.extend(wiki_notes)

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
            elif src == "clinicaltrials":
                term = str(meta.get("clinicaltrials_term") or "").strip() or None
                cstart = str(meta.get("clinicaltrials_start") or f"{start_year:04d}-01")
                pts, mm = ctlib.monthly_first_post_counts(term=term, start=cstart)
                pts = [p for p in pts if p["date"] >= start]
                notes.append(
                    f"{key}: ClinicalTrials n={mm.get('months')} "
                    f"errors={len(mm.get('errors') or [])}"
                )
            elif src == "openfda_faers":
                search = str(meta.get("faers_search") or "").strip() or None
                fstart = str(meta.get("faers_start") or "20180101")
                pts, mm = faerslib.monthly_ae_counts(search=search, start=fstart)
                pts = [p for p in pts if p["date"] >= start]
                notes.append(
                    f"{key}: FAERS months={mm.get('months')} "
                    f"day_buckets={mm.get('day_buckets')}"
                )
                for n in mm.get("notes") or []:
                    notes.append(n)
            elif src == "wikipedia_pageviews":
                field = str(meta.get("metric_field") or "basket")
                pts = wiki_basket if field == "basket" else (wiki_brands.get(field) or [])
                pts = [p for p in pts if str(p["date"]) >= start]
                notes.append(f"{key}: wiki {field} n={len(pts)}")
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
            if key in _SOFT_FAIL:
                notes.append(f"{key}: soft-fail {e}")
                errors.append(f"{key}: {e}")
            else:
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

    if not series_out:
        raise RuntimeError("no series built: " + "; ".join(errors))

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "source": (
            "FMP LLY cardiometabolic + LLY/NVO + ClinicalTrials.gov + openFDA FAERS "
            "+ Wikipedia + transcripts"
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
    metrics = {
        k: (payload["series"][k]["raw"]["latest"])
        for k in (payload.get("series") or {})
    }
    uris.append(r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", metrics))
    return uris


def run(
    *,
    out_dir: Path,
    dry_run: bool = False,
    skip_r2: bool = False,
    start_year: int = 2018,
) -> dict:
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
    score_result = scores.recompute_and_publish(
        payload,
        scores_dir=_SCORES_OUT,
        skip_r2=skip_r2,
        prefer_remote_recipe=False,
        sync_recipe=True,
    )
    payload["theme_scores"] = score_result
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
            boards = json.loads(
                (_ROOT / "config" / "default_boards.json").read_text(encoding="utf-8")
            )
            r2_uris.append(r2lib.put_json("themedata/boards.json", boards))
        except Exception as e:
            payload.setdefault("errors", []).append(f"boards_publish: {e}")
    payload["_r2_uris"] = r2_uris
    return payload


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-r2", action="store_true")
    p.add_argument("--start-year", type=int, default=2018)
    args = p.parse_args(argv)
    try:
        payload = run(
            out_dir=args.out_dir,
            dry_run=args.dry_run,
            skip_r2=args.skip_r2,
            start_year=args.start_year,
        )
    except Exception as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1
    summary = {
        "pack": PACK,
        "as_of": payload.get("as_of"),
        "series": sorted(payload.get("series") or {}),
        "errors": payload.get("errors") or [],
        "notes": payload.get("notes") or [],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
