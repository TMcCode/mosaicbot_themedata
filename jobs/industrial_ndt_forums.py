"""Industrial Asset Integrity & Nondestructive Testing Reddit forums sidecar.

Pack: industrial_ndt_forums.
Theme: Regulatory Testing '26: Industrial Asset Integrity & Nondestructive Testing.

Monitors r/nondestructivetesting + r/Welding via Arctic Shift (leaves
r/oilandgasworkers to land_contract_drillers_forums so volume stacks stay
cleanly differentiated). Sentiment stays concentrated on pure-play
r/nondestructivetesting.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.env import load_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib import pack_series as ps  # noqa: E402

SCHEMA_VERSION = 0
PACK = "industrial_ndt_forums"
R2_PREFIX = f"themedata/{PACK}"
UA = "mosaicbot_themedata/0.1 (+industrial_ndt_forums; arctic-shift read-only)"
ARCTIC = "https://arctic-shift.photon-reddit.com/api/posts/search"
_DEFAULT_OUT = _ROOT / "data" / PACK
_CATALOG = _ROOT / "config" / "industrial_ndt_forums_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_HISTORY = "weekly_history.jsonl"
_SERIES_FROM = "2024-01-01"

_PRIMARY_NDT_SUBS = ("nondestructivetesting",)
_WELDING_SUBS = ("welding",)
_WATCHED_SUBS = _PRIMARY_NDT_SUBS + _WELDING_SUBS
_VOLUME_SUBS = _WATCHED_SUBS

LEXICON: list[tuple[str, re.Pattern[str], str]] = [
    (
        "NDT methods & tech",
        re.compile(
            r"\bPAUT\b|\bTOFD\b|\bphased\s+array\b|\bultrasonic\b|\bUT\s+level\b|"
            r"\bdigital\s+radiography\b|\bradiograph\w*\b|\bX[- ]?ray\b|\bgamma\b|\bRT\b|"
            r"\beddy\s+current\b|\bET\b|\bmagnetic\s+particle\b|\bMT\b|\bPT\b|\bpenetrant\b|"
            r"\bacoustic\s+emission\b|\bautomated\s+defect\b|\bADR\b|"
            r"\brope\s+access\b|\bSPRAT\b|\bIRATA\b|\bcrawler\b|\bROV\b|"
            r"\bcalibration\b|\bISO\s*17025\b|\bPCMS\b|\bFluke\b|\bborescope\b|\bRVI\b|"
            r"\bcorrosion\s+map\w*\b|\bthickness\s+gauge\b|\bweld\s+inspect\w*\b",
            re.I,
        ),
        "ndt_methods_tech_mentions",
    ),
    (
        "Turnaround & tech staffing",
        re.compile(
            r"\bturnaround\w*\b|\boutage\w*\b|\bshutdown\w*\b|\brefinery\b|\bpetrochem\w*\b|"
            r"\bper\s+diem\b|\bcallout\w*\b|\bASNT\b|\bSNT[- ]TC[- ]1A\b|\bISO\s*9712\b|"
            r"\bLevel\s+(?:II|III|2|3)\b|\bCWI\b|\bAPI\s*(?:510|570|653)\b|\bASME\b|"
            r"\bMistras\b|\bAcuren\b|\bTIC\s+Solutions\b|\bTeam\s+Inc\b|\bTeam\s+Industrial\b|"
            r"\bOceaneering\b|\bTranscat\b|\bBureau\s+Veritas\b|\bIntertek\b|\bSGS\b|"
            r"\bwage\w*\b|\bpay\s+rate\b|\bhourly\s+rate\b|\bshortage\b|\bcertification\b",
            re.I,
        ),
        "ndt_turnaround_staffing_mentions",
    ),
]

_CATEGORY_COUNT_KEYS = ("ndt_methods_tech", "ndt_turnaround_staffing")
_NAME_TO_FIELD = {
    "NDT methods & tech": "ndt_methods_tech",
    "Turnaround & tech staffing": "ndt_turnaround_staffing",
}

_POS = re.compile(
    r"\b("
    r"raise|raises|hiring|busy|booked|overtime|great\s+pay|good\s+pay|solid|"
    r"passed|certified|promoted|demand|opportunity|bonus|per\s+diem|growing|clean|accurate"
    r")\b",
    re.I,
)
_NEG = re.compile(
    r"\b("
    r"slow|layoff|laid\s+off|cut|cuts|deferred|cancelled|canceled|underpaid|lowball|"
    r"burnout|toxic|backlog|failed|rejected|defect|crack|corrosion|leak|unsafe|"
    r"shortage|freeze|stalled|terrible|worst"
    r")\b",
    re.I,
)


def _sentiment(text: str) -> float:
    if not text:
        return 0.0
    pos = len(_POS.findall(text))
    neg = len(_NEG.findall(text))
    if pos == 0 and neg == 0:
        return 0.0
    return (pos - neg) / (pos + neg)


def _sentiment_label(score: float) -> str:
    if score >= 0.2:
        return "positive"
    if score <= -0.2:
        return "negative"
    return "neutral"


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


def _week_ending_sunday(d: date) -> str:
    days_ahead = (6 - d.weekday()) % 7
    return (d + timedelta(days=days_ahead)).isoformat()


def _http_get_json(url: str, *, timeout: int = 30) -> Any:
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    last_err: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (422, 429, 500, 502, 503, 504):
                time.sleep(3.0 * (attempt + 1))
                continue
            raise
        except Exception as e:
            last_err = e
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"GET {url} failed: {last_err}")


def _fetch_subreddit_posts(
    subreddit: str,
    *,
    after_ts: int,
    before_ts: int,
    max_pages: int = 50,
) -> list[dict[str, Any]]:
    posts: list[dict[str, Any]] = []
    seen: set[str] = set()
    cursor_before: int | None = None
    for _ in range(max_pages):
        params: dict[str, Any] = {
            "subreddit": subreddit,
            "limit": 100,
            "sort": "desc",
        }
        if cursor_before is not None:
            params["before"] = str(cursor_before)
        qs = urllib.parse.urlencode(params)
        try:
            data = _http_get_json(f"{ARCTIC}?{qs}")
        except urllib.error.HTTPError as e:
            if posts and e.code in (422, 429, 502, 503):
                break
            raise
        batch = data.get("data") if isinstance(data, dict) else None
        if not batch:
            break
        min_ts: int | None = None
        reached_cutoff = False
        for row in batch:
            pid = str(row.get("id") or "")
            if not pid or pid in seen:
                continue
            seen.add(pid)
            ts = int(row.get("created_utc") or 0)
            if min_ts is None or ts < min_ts:
                min_ts = ts
            if ts < after_ts:
                reached_cutoff = True
                continue
            if ts <= before_ts:
                posts.append(row)
        if len(batch) < 100 or reached_cutoff or min_ts is None:
            break
        if cursor_before is not None and min_ts >= cursor_before:
            break
        cursor_before = min_ts - 1
        time.sleep(1.0)
    return posts


def _load_history(path: Path) -> dict[str, dict[str, Any]]:
    by_week: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return by_week
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except Exception:
            continue
        wk = row.get("week")
        if wk:
            by_week[str(wk)] = row
    return by_week


def _save_history(path: Path, by_week: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(by_week[wk]) for wk in sorted(by_week)]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def _hydrate_history_from_r2(path: Path) -> None:
    if path.exists():
        return
    try:
        remote = r2lib.get_json(f"{R2_PREFIX}/history.json")
        if isinstance(remote, list):
            by_week = {str(r["week"]): r for r in remote if isinstance(r, dict) and r.get("week")}
            _save_history(path, by_week)
    except Exception:
        pass


def build_payload(
    *,
    days_back: int = 185,
    out_dir: Path = _DEFAULT_OUT,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    catalog = _load_json(_CATALOG)
    attachments = _load_attachments()
    hist_path = out_dir / _HISTORY
    _hydrate_history_from_r2(hist_path)
    history = _load_history(hist_path)

    now_utc = datetime.now(timezone.utc)
    # Once >=20 historical weeks are cached, weekly runs only need a 21-day tail refresh.
    effective_days = 21 if (len(history) >= 20 and days_back == 185) else days_back
    after_ts = int((now_utc - timedelta(days=effective_days)).timestamp())
    before_ts = int(now_utc.timestamp())
    current_week = _week_ending_sunday(now_utc.date())

    weekly: dict[str, dict[str, Any]] = {}
    digest_candidates: list[dict[str, Any]] = []
    errors: list[str] = []
    notes: list[str] = []

    cutoff_digest_ts = int((now_utc - timedelta(days=35)).timestamp())

    for sub in _WATCHED_SUBS:
        try:
            posts = _fetch_subreddit_posts(
                sub, after_ts=after_ts, before_ts=before_ts
            )
            notes.append(f"r/{sub}: fetched {len(posts)} posts")
        except Exception as e:
            errors.append(f"r/{sub}: {e}")
            continue

        for row in posts:
            ts = int(row.get("created_utc") or 0)
            if ts <= 0:
                continue
            d = datetime.fromtimestamp(ts, tz=timezone.utc).date()
            wk = _week_ending_sunday(d)
            bucket = weekly.setdefault(
                wk,
                {
                    "week": wk,
                    "sub_counts": {s: 0 for s in _VOLUME_SUBS},
                    "cat_counts": {k: 0 for k in _CATEGORY_COUNT_KEYS},
                    "sent_scores": [],
                    "total_posts": 0,
                },
            )
            bucket["total_posts"] += 1
            if sub in bucket["sub_counts"]:
                bucket["sub_counts"][sub] += 1

            title = str(row.get("title") or "").strip()
            body = str(row.get("selftext") or "").strip()
            text = f"{title}\n{body}"

            hits: list[str] = []
            for label, pat, _skey in LEXICON:
                if pat.search(text):
                    field = _NAME_TO_FIELD[label]
                    bucket["cat_counts"][field] += 1
                    hits.append(label)

            # Concentrate sentiment strictly on r/nondestructivetesting.
            if sub in _PRIMARY_NDT_SUBS and hits:
                sc = _sentiment(text)
                bucket["sent_scores"].append(sc)

            if ts >= cutoff_digest_ts and hits and title:
                sc = _sentiment(text)
                score_num = int(row.get("score") or 0)
                comments_num = int(row.get("num_comments") or 0)
                permalink = str(row.get("permalink") or "")
                url = (
                    f"https://www.reddit.com{permalink}"
                    if permalink.startswith("/")
                    else str(row.get("url") or "")
                )
                digest_candidates.append(
                    {
                        "date": d.isoformat(),
                        "subreddit": sub,
                        "title": title[:220],
                        "url": url,
                        "score": score_num,
                        "comments": comments_num,
                        "hits": hits,
                        "sentiment": _sentiment_label(sc),
                        "_rank": score_num + 2 * comments_num + (25 if sub in _PRIMARY_NDT_SUBS else 0),
                    }
                )

    # Merge into persistent weekly history (refresh current week, denser scrape wins past weeks).
    for wk, b in weekly.items():
        sent_list = b["sent_scores"]
        row_out = {
            "week": wk,
            "fetched_at": fetched_at,
            "total_posts": b["total_posts"],
            "sub_counts": b["sub_counts"],
            "cat_counts": b["cat_counts"],
            "ndt_field_sentiment": (
                round(sum(sent_list) / len(sent_list), 3) if sent_list else None
            ),
            "sent_n": len(sent_list),
        }
        prev = history.get(wk)
        if prev is None or wk == current_week or b["total_posts"] >= int(prev.get("total_posts") or 0):
            history[wk] = row_out

    _save_history(hist_path, history)

    pts_by_key: dict[str, list[dict[str, Any]]] = {
        "ndt_methods_tech_mentions": [],
        "ndt_turnaround_staffing_mentions": [],
        "ndt_sub_nondestructive_volume": [],
        "ndt_sub_welding_volume": [],
        "ndt_field_sentiment": [],
    }
    for wk in sorted(history):
        if wk < _SERIES_FROM:
            continue
        row = history[wk]
        cc = row.get("cat_counts") or {}
        sc = row.get("sub_counts") or {}
        pts_by_key["ndt_methods_tech_mentions"].append(
            {"date": wk, "value": float(cc.get("ndt_methods_tech") or 0)}
        )
        pts_by_key["ndt_turnaround_staffing_mentions"].append(
            {"date": wk, "value": float(cc.get("ndt_turnaround_staffing") or 0)}
        )
        pts_by_key["ndt_sub_nondestructive_volume"].append(
            {"date": wk, "value": float(sc.get("nondestructivetesting") or 0)}
        )
        pts_by_key["ndt_sub_welding_volume"].append(
            {"date": wk, "value": float(sc.get("welding") or 0)}
        )
        if row.get("ndt_field_sentiment") is not None:
            pts_by_key["ndt_field_sentiment"].append(
                {"date": wk, "value": float(row["ndt_field_sentiment"])}
            )

    series_out: dict[str, Any] = {}
    latest_date = ""
    for meta in catalog.get("series") or []:
        key = meta.get("key")
        pts = pts_by_key.get(key) or []
        if not pts:
            notes.append(f"{key}: no points")
            continue
        series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
        latest = series_out[key]["raw"]["latest"]
        if latest and latest.get("date"):
            latest_date = max(latest_date, str(latest["date"]))

    digest_candidates.sort(key=lambda x: x["_rank"], reverse=True)
    digest = [
        {k: v for k, v in item.items() if k != "_rank"}
        for item in digest_candidates[:40]
    ]

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "fetched_at": fetched_at,
        "as_of": latest_date or fetched_at[:10],
        "catalog": catalog,
        "attachments": attachments,
        "series": series_out,
        "digest": digest,
        "history": [history[wk] for wk in sorted(history)],
        "errors": errors,
        "notes": notes,
    }


def _write_local(out_dir: Path, payload: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    slim_payload = {k: v for k, v in payload.items() if k != "history"}
    (out_dir / "latest.json").write_text(
        json.dumps(slim_payload, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "catalog.json").write_text(
        json.dumps(payload["catalog"], indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "attachments.json").write_text(
        json.dumps(payload["attachments"], indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "digest.json").write_text(
        json.dumps(payload["digest"], indent=2) + "\n", encoding="utf-8"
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
    slim_payload = {k: v for k, v in payload.items() if k != "history"}
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", slim_payload),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", payload["attachments"]),
        r2lib.put_json(f"{R2_PREFIX}/digest.json", payload["digest"]),
        r2lib.put_json(f"{R2_PREFIX}/history.json", payload.get("history") or []),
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
            k: {
                "raw": ser["raw"]["latest"],
                "derived": {
                    dk: dv.get("latest")
                    for dk, dv in (ser.get("derived") or {}).items()
                },
            }
            for k, ser in (payload.get("series") or {}).items()
        },
    }
    uris.append(r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", slim))
    return uris


def run(
    *,
    days_back: int = 185,
    out_dir: Path = _DEFAULT_OUT,
    dry_run: bool = False,
    skip_r2: bool = False,
) -> dict:
    load_env()
    payload = build_payload(days_back=days_back, out_dir=out_dir)
    if dry_run:
        return payload
    _write_local(out_dir, payload)
    r2_uris: list[str] = []
    if not skip_r2:
        r2_uris.extend(_publish_r2(payload))
    payload["r2"] = r2_uris
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Run Industrial Asset Integrity & NDT Reddit forums sidecar"
    )
    ap.add_argument("--days-back", type=int, default=185)
    ap.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-r2", action="store_true")
    args = ap.parse_args()

    res = run(
        days_back=args.days_back,
        out_dir=args.out_dir,
        dry_run=args.dry_run,
        skip_r2=args.skip_r2,
    )
    summary = {
        "pack": res["pack"],
        "as_of": res["as_of"],
        "series": len(res["series"]),
        "digest": len(res.get("digest") or []),
        "errors": res["errors"],
        "r2_count": len(res.get("r2") or []),
        "notes": res["notes"],
    }
    print(json.dumps(summary, indent=2))
    return 1 if res["errors"] and not res["series"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
