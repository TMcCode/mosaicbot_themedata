"""Trump Policy Long '26: US-China Technology Decoupling pack; publish to R2.

Theme slug: trump-policy-long-26-us-china-technology-decoupling.

Domestic WFE / AI-CPU / Xinchuang SW / Empyrean revenue + WFE margin +
NVDA/SNPS/CDNS/ASML/AMD China geo vacuum + WFE and Xinchuang deferred revenue
+ TE IT/software GDP, capacity util, industrial profits, FDI, PPI, exports YoY
+ GACC HS 8542 / 854231 IC imports + Wikipedia pageviews + Kalshi China EUV
+ Polymarket chip bills + LoongArch GitHub stars + BIS Entity List FR counts.
Reuses chinese_foundries SMIC / US-tool / export / IP / FAI series and
chinese_ai_compute US→CN processor exports via attachments (not republished).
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
from lib import fmp_pack as fmp_packlib  # noqa: E402
from lib import tradingeconomics as teapi  # noqa: E402
from lib import chinadata_trade as chinadata  # noqa: E402
from lib import kalshi_pack  # noqa: E402
from lib import polymarket as polymarketlib  # noqa: E402
from lib import github_releases as ghlibrary  # noqa: E402
from lib import federal_register_bis as frbis  # noqa: E402
from lib import theme_score as scores  # noqa: E402
from lib.pack_derived import apply_derived_sums, apply_derived_ratios  # noqa: E402

SCHEMA_VERSION = 0
PACK = "us_china_tech_decoupling"
R2_PREFIX = f"themedata/{PACK}"
_DEFAULT_OUT = _ROOT / "data" / PACK
_SCORES_OUT = _ROOT / "data" / "scores"
_CATALOG = _ROOT / "config" / "us_china_tech_decoupling_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_STARS_DIR = "github_stars"
UA_WIKI = "mosaicbot_themedata/0.1 (us_china_tech_decoupling; wiki pageviews)"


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
    out_dir: Path,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    start = f"{start_year:04d}-01-01"
    series_out: dict[str, Any] = {}
    errors: list[str] = []
    notes: list[str] = [
        "Domestic substitution winners + NVDA China vacuum; "
        "chinese_foundries SMIC/US-tools attached separately.",
    ]
    latest_date = ""

    fmp_caches = fmp_packlib.FmpCaches.from_catalog(catalog)
    te_ind_by_key: dict[str, dict[str, Any]] = {
        s["series_key"]: s for s in teapi.load_indicator_specs(pull_only=False)
    }
    stars_dir = out_dir / _STARS_DIR
    stars_dir.mkdir(parents=True, exist_ok=True)
    pm_dir = out_dir / "polymarket"
    pm_dir.mkdir(parents=True, exist_ok=True)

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
            elif src == "chinadata_trade":
                hs = str(meta.get("hs") or "")
                flow = str(meta.get("flow") or "import")
                if not hs:
                    raise RuntimeError("hs required")
                pts = [
                    p
                    for p in chinadata.fetch_hs_monthly(hs, flow=flow)
                    if p["date"] >= start
                ]
                notes.append(f"{key}: chinadata HS{hs} {flow} n={len(pts)}")
            elif src == "wikipedia_pageviews":
                art = str(meta.get("wiki_article") or "")
                pts = _wiki_monthly(art, start=start)
                time.sleep(0.2)
                notes.append(f"{key}: wiki {art} n={len(pts)}")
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
            elif src == "polymarket":
                slug = str(meta.get("polymarket_event_slug") or "")
                if not slug:
                    raise RuntimeError("polymarket_event_slug required")
                hist = pm_dir / f"{key}.jsonl"
                pts, mm = polymarketlib.fetch_daily_probability(
                    event_slug=slug,
                    question_contains=str(
                        meta.get("polymarket_question_contains") or ""
                    )
                    or None,
                    token_id=str(meta.get("polymarket_token_id") or "") or None,
                    history_path=hist,
                )
                pts = [p for p in pts if p["date"] >= start]
                notes.append(
                    f"{key}: Polymarket {mm.get('event_slug')} "
                    f"q={str(mm.get('question') or '')[:60]!r} n={len(pts)}"
                )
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
                    f"{key}: GitHub stars sum repos={len(per)} n={len(pts)} "
                    f"latest={pts[-1] if pts else None}"
                )
            elif src == "federal_register_bis":
                pts = [
                    p
                    for p in frbis.fetch_entity_list_monthly(start=start)
                    if p["date"] >= start
                ]
                notes.append(f"{key}: Federal Register BIS Entity List n={len(pts)}")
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
            # Soft-skip creative scrapes so FMP/TE core still publishes.
            if src in (
                "polymarket",
                "github_stars",
                "federal_register_bis",
                "wikipedia_pageviews",
                "kalshi",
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
            "FMP domestic WFE/AI-CPU/Xinchuang/Empyrean + WFE margin + "
            "NVDA/SNPS/CDNS/ASML/AMD China + deferred revenue + TE IT/SW GDP, "
            "capacity util, industrial profits, FDI, PPI, exports YoY + GACC "
            "IC imports + wiki + Kalshi China EUV + Polymarket chip bills + "
            "LoongArch GitHub stars + BIS Entity List FR counts"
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
        sync_recipe=True,
        prefer_remote_recipe=False,
    )
    payload["_theme_scores_detail"] = score_result.get("theme_scores") or []
    r2_uris: list[str] = []
    if not skip_r2:
        r2_uris.extend(_publish_r2(payload, out_dir))
        r2_uris.extend(score_result.get("r2_uris") or [])
        try:
            r2_uris.append(
                r2lib.put_json(
                    "themedata/series_attachments.json", payload["attachments"]
                )
            )
        except Exception:
            pass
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
    print(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
