"""China '26: Chinese AI Compute pack; publish to R2.

Theme slug: china-26-chinese-ai-compute.

Optics + Montage + AI servers/ODM + JCET + ACMR packaging segments +
GDS/VNET IDC + BABA AI Cloud + CapEx + chinadata/Census HS + TE FAI/IP +
wiki + GitHub frameworks + OpenRouter China tokens + Kalshi + transcripts.
Reuses chinese_foundries + us_china_tech_decoupling via attachments.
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

from lib.env import load_env, require_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import pack_series as ps  # noqa: E402
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import tradingeconomics as teapi  # noqa: E402
from lib import census_trade as census  # noqa: E402
from lib import chinadata_trade as chinadata  # noqa: E402
from lib import kalshi_pack  # noqa: E402
from lib import github_releases as ghlibrary  # noqa: E402
from lib import openrouter_rankings as orlib  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "chinese_ai_compute"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "chinese_ai_compute_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_STARS_DIR = "github_stars"
UA_WIKI = "mosaicbot_themedata/0.1 (chinese_ai_compute; wiki pageviews)"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_attachments() -> dict:
    attachments = (
        _load_json(_ATTACHMENTS) if _ATTACHMENTS.exists() else {"attachments": []}
    )
    try:
        remote = r2lib.get_json("themedata/series_attachments.json")
        if isinstance(remote, dict) and isinstance(remote.get("attachments"), list):
            # Prefer local seed when richer (avoid stale R2 wipe).
            local_n = len(attachments.get("attachments") or [])
            remote_n = len(remote.get("attachments") or [])
            if remote_n >= local_n:
                attachments = remote
    except Exception:
        pass
    return attachments


def _sum_aligned(
    series_map: dict[str, list[dict[str, float]]],
) -> list[dict[str, float]]:
    dates: set[str] = set()
    for pts in series_map.values():
        dates.update(str(p["date"]) for p in pts if p.get("date"))
    out: list[dict[str, float]] = []
    for d in sorted(dates):
        total = 0.0
        hit = 0
        for pts in series_map.values():
            by = {str(p["date"]): float(p["value"]) for p in pts if p.get("date")}
            if d in by:
                total += by[d]
                hit += 1
        if hit:
            out.append({"date": d, "value": total})
    return out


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
    end_year: int,
    out_dir: Path,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    start = f"{start_year:04d}-01-01"
    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = [
        "Chinese AI compute stack — optics/servers/IDC/packaging/cloud; "
        "foundries + decoupling attached separately.",
    ]
    latest_date = ""

    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)
    te_ind_by_key: dict[str, dict[str, Any]] = {
        s["series_key"]: s for s in teapi.load_indicator_specs(pull_only=False)
    }
    stars_dir = out_dir / _STARS_DIR
    stars_dir.mkdir(parents=True, exist_ok=True)

    need_census = any(
        m.get("source") == "census_exports" for m in (catalog.get("series") or [])
    )
    census_key = ""
    if need_census:
        census_key = require_env("CENSUS_API_KEY")["CENSUS_API_KEY"]
    census_cache: dict[tuple[str, str], list[dict[str, float]]] = {}

    openrouter_buckets: dict[str, list[dict[str, float]]] | None = None
    need_or = any(
        m.get("source") == "openrouter_rankings"
        for m in (catalog.get("series") or [])
    )
    if need_or:
        if not orlib.api_key():
            errors.append("openrouter_rankings: OPENROUTER_API_KEY not set")
        else:
            try:
                rows, meta = orlib.fetch_rankings_daily()
                openrouter_buckets = orlib.weekly_author_buckets(
                    rows, extra_authors=("deepseek", "qwen")
                )
                notes.append(
                    "openrouter: "
                    + orlib.citation(meta)
                    + f" weeks={len(openrouter_buckets.get('total') or [])}"
                )
            except Exception as e:
                errors.append(f"openrouter_rankings: {e}")
                openrouter_buckets = None

    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key:
            continue
        src = meta.get("source")
        if src in ("derived_sum", "derived_ratio"):
            continue
        try:
            if src == "te_indicator":
                te_key = str(meta.get("te_series_key") or key)
                spec = te_ind_by_key.get(te_key)
                if not spec:
                    raise RuntimeError(
                        f"te_symbols.json indicators missing {te_key!r}"
                    )
                rows = teapi.indicator_historical(
                    str(spec["country"]),
                    str(spec["indicator"]),
                    d1=f"{start_year:04d}-01-01",
                )
                pts = [
                    p
                    for p in teapi.indicator_to_points(rows)
                    if p["date"] >= start
                ]
                pts = [
                    {"date": p["date"][:8] + "01", "value": p["value"]} for p in pts
                ]
                by = {p["date"]: p["value"] for p in pts}
                pts = [{"date": d, "value": by[d]} for d in sorted(by)]
                notes.append(
                    f"{key}: TE {spec.get('symbol')} "
                    f"{spec.get('country')}/{spec.get('indicator')} n={len(pts)}"
                )
            elif src == "census_exports":
                hs = str(meta.get("hs6") or "")
                cty = str(meta.get("census_cty") or census.CTY_CHINA)
                if not hs:
                    raise RuntimeError("hs6 required")
                cache_k = (hs, cty)
                if cache_k not in census_cache:
                    census_cache[cache_k] = census.fetch_hs6_exports_monthly(
                        hs,
                        start_year=start_year,
                        end_year=end_year,
                        api_key=census_key,
                        cty_code=cty,
                    )
                pts = [p for p in census_cache[cache_k] if p["date"] >= start]
                notes.append(
                    f"{key}: Census exports HS{hs} cty={cty} n={len(pts)}"
                )
            elif src == "chinadata_trade":
                hs = str(meta.get("hs") or "")
                flow = str(meta.get("flow") or "import")
                if not hs:
                    raise RuntimeError("hs required")
                try:
                    pts = [
                        p
                        for p in chinadata.fetch_hs_monthly(hs, flow=flow)
                        if p["date"] >= start
                    ]
                    notes.append(
                        f"{key}: chinadata HS{hs} {flow} n={len(pts)}"
                    )
                except Exception as e:
                    notes.append(f"{key}: chinadata soft-fail: {e}")
                    continue
            elif src == "wikipedia_pageviews":
                art = str(meta.get("wiki_article") or "")
                pts = _wiki_monthly(art, start=start)
                time.sleep(0.15)
                notes.append(f"{key}: wiki {art} n={len(pts)}")
            elif src == "github_stars":
                repos = [str(r) for r in (meta.get("github_repos") or []) if r]
                if not repos:
                    raise RuntimeError("github_repos required")
                per: dict[str, list[dict[str, float]]] = {}
                for repo in repos:
                    safe = repo.replace("/", "__")
                    hist = stars_dir / f"{safe}.json"
                    try:
                        per[repo] = ghlibrary.append_weekly_stars(hist, repo)
                    except Exception as e:
                        errors.append(f"{key}/{repo}: {e}")
                if not per:
                    raise RuntimeError("no star series")
                pts = _sum_aligned(per)
                notes.append(
                    f"{key}: GitHub stars sum repos={len(per)} n={len(pts)}"
                )
            elif src == "openrouter_rankings":
                if openrouter_buckets is None:
                    raise RuntimeError("OpenRouter rankings unavailable")
                bucket = str(meta.get("openrouter_bucket") or "china")
                pts = list(openrouter_buckets.get(bucket) or [])
                pts = [p for p in pts if p["date"] >= start]
                notes.append(f"{key}: OpenRouter {bucket} n={len(pts)}")
            elif src == "kalshi":
                pts, note = kalshi_pack.fetch_from_meta(
                    meta,
                    out_dir=out_dir,
                    r2_prefix=R2_PREFIX,
                    catalog_path=_CATALOG,
                    fetched_at=fetched_at,
                    start=start,
                )
                notes.append(note)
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
            if src in (
                "wikipedia_pageviews",
                "github_stars",
                "openrouter_rankings",
                "kalshi",
                "chinadata_trade",
            ):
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
            "FMP optics/servers/IDC/packaging/cloud + CapEx + chinadata/Census HS "
            "+ TE FAI/IP + wiki + GitHub + OpenRouter China + Kalshi + transcripts"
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


def _publish_r2(payload: dict, out_dir: Path) -> list[str]:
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
    end_year: int | None = None,
    dry_run: bool = False,
    skip_r2: bool = False,
) -> dict[str, Any]:
    load_env()
    if end_year is None:
        end_year = datetime.now(timezone.utc).year
    catalog = _load_json(_CATALOG)
    attachments = _load_attachments()
    payload = build_pack(
        catalog=catalog,
        attachments=attachments,
        start_year=start_year,
        end_year=end_year,
        out_dir=out_dir,
    )
    if dry_run:
        scores.recompute_and_publish(
            payload,
            scores_dir=_SCORES_OUT,
            skip_r2=True,
            prefer_remote_recipe=False,
        )
        return payload
    _write_local(out_dir, payload)
    score_result = scores.recompute_and_publish(
        payload,
        scores_dir=_SCORES_OUT,
        skip_r2=skip_r2,
        prefer_remote_recipe=False,
        sync_recipe=True,
    )
    payload["theme_scores"] = score_result
    if not skip_r2:
        uris = _publish_r2(payload, out_dir)
        payload["r2_uris"] = uris
    return payload


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    p.add_argument("--start-year", type=int, default=2018)
    p.add_argument("--end-year", type=int, default=None)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-r2", action="store_true")
    args = p.parse_args(argv)
    payload = run(
        out_dir=args.out_dir,
        start_year=args.start_year,
        end_year=args.end_year,
        dry_run=args.dry_run,
        skip_r2=args.skip_r2,
    )
    print(
        json.dumps(
            {
                "pack": PACK,
                "as_of": payload.get("as_of"),
                "series": sorted((payload.get("series") or {}).keys()),
                "errors": payload.get("errors"),
                "notes": payload.get("notes"),
            },
            indent=2,
        )
    )
    return 0 if not payload.get("errors") else 0  # soft scrapes OK


if __name__ == "__main__":
    raise SystemExit(main())
