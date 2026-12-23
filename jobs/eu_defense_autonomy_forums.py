"""Geopolitical Realignment '24: EU Defense Autonomy Reddit forums sidecar.

Pack: eu_defense_autonomy_forums.
Theme: Geopolitical Realignment '24: EU Defense Autonomy.

Monitors r/CredibleDefense, r/WarCollege, and r/EuropeanFederalists via Arctic Shift
(cleanly differentiated from eu_canada_strategic_integration_forums which monitors
r/canadianforces + r/EuropeanDefense + r/CriticalMinerals). Sentiment stays
concentrated on r/CredibleDefense European-defense threads.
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
PACK = "eu_defense_autonomy_forums"
R2_PREFIX = f"themedata/{PACK}"
UA = "mosaicbot_themedata/0.1 (+eu_defense_autonomy_forums; arctic-shift read-only)"
ARCTIC = "https://arctic-shift.photon-reddit.com/api/posts/search"
_DEFAULT_OUT = _ROOT / "data" / PACK
_CATALOG = _ROOT / "config" / "eu_defense_autonomy_forums_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_HISTORY = "weekly_history.jsonl"
_SERIES_FROM = "2024-01-01"

_SENTIMENT_SUBS = ("credibledefense", "warcollege", "europeanfederalists")
_WATCHED_SUBS = ("credibledefense", "warcollege", "europeanfederalists")
_VOLUME_SUBS = _WATCHED_SUBS

LEXICON: list[tuple[str, re.Pattern[str], str]] = [
    (
        "EU sovereign programs",
        re.compile(
            r"\bRheinmetall\b|\bHensoldt\b|\bKongsberg\b|\bRENK\b|\bChemring\b|"
            r"\bLeonardo\b|\bThales\b|\bSafran\b|\bBAE\s+Systems\b|\bFincantieri\b|"
            r"\bSaab\b|\bKNDS\b|\bMBDA\b|\bNammo\b|\bDiehl\b|\bAirbus\s+Defen[cs]e\b|"
            r"\bIRIS[- ]T\b|\bSAMP/T\b|\bNASAMS\b|\bTRML[- ]4D\b|\bCV90\b|\bFCAS\b|\bGCAP\b|\bTempest\b|"
            r"\bLeopard\s*2\b|\bPanther\s+KF51\b|\bBoxer\b|\bPuma\s+IFV\b|\bChallenger\s*[23]\b|\bLeclerc\b|"
            r"\bSkyranger\b|\bGripen\b|\bEurofighter\b|\bTyphoon\b|\bRafale\b|\bTaurus\b|\bStorm\s+Shadow\b|\bSCALP\b|\bMeteor\s+missile\b|"
            r"\bCaesar\b|\bArcher\s+artillery\b|\bPzH\s*2000\b|\bType\s+26\b|\bFREMM\b|\bGlobalEye\b|"
            r"\bNaval\s+Strike\s+Missile\b|\b155\s*mm\b|\bnitrocellulose\b|\benergetics\b|"
            r"\bartillery\s+shell\w*\b|\bammunition\s+(?:production|shortage|stockpile|plant|factory)\b|\bair\s+defen[cs]e\b",
            re.I,
        ),
        "eudef_sovereign_programs_mentions",
    ),
    (
        "EU autonomy & funding policy",
        re.compile(
            r"\bEDIP\b|\bEDIS\b|\bEuropean\s+Defen[cs]e\b|\bEU\s+defen[cs]e\b|\bEuropean\s+army\b|\bEU\s+army\b|"
            r"\bReArm\s+Europe\b|\bSAFE\s+(?:loan|fund|facility|defen[cs]e)\b|\bSky\s+Shield\b|\bESSI\b|"
            r"\bZeitenwende\b|\bSonderverm[oö]gen\b|\bBundeswehr\b|\bdefen[cs]e\s+spending\b|\bdefen[cs]e\s+budget\w*\b|"
            r"\bNATO\b|\bburden[- ]sharing\b|\bArticle\s+5\b|\btransatlantic\b|"
            r"\bITAR[- ]free\b|\bsovereign\s+defen[cs]e\b|\bstrategic\s+autonomy\b|"
            r"\bEuropean\s+rearmament\b|\brearmament\b|\bjoint\s+procurement\b|\bEurobonds?\b|\bdefen[cs]e\s+industry\b|\bmilitary\s+aid\b",
            re.I,
        ),
        "eudef_autonomy_policy_mentions",
    ),
]

_CATEGORY_COUNT_KEYS = ("sovereign_programs", "autonomy_policy")
_NAME_TO_FIELD = {
    "EU sovereign programs": "sovereign_programs",
    "EU autonomy & funding policy": "autonomy_policy",
}

_POS = re.compile(
    r"\b("
    r"approved|signed|awarded|ordered|ramp(?:ing|ed)?|expand(?:ing|ed)?|surge|surging|"
    r"record|backlog|breakthrough|delivered|deliveries|commissioned|funded|boost|"
    r"joint\s+venture|interoperable|sovereign|moderniz\w*|production\s+up|scaling"
    r")\b",
    re.I,
)
_NEG = re.compile(
    r"\b("
    r"delay\w*|stall\w*|shortage\w*|bottleneck\w*|deficit|cut\w*|cancel\w*|"
    r"veto\w*|fragment\w*|gridlock|overrun|behind\s+schedule|underfunded|"
    r"blocked|dispute|reluctant|dependent|reliance|failure|failed|weak"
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
        time.sleep(0.9)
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
            by_week = {
                str(r["week"]): r
                for r in remote
                if isinstance(r, dict) and r.get("week")
            }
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
            bucket["sub_counts"][sub] = bucket["sub_counts"].get(sub, 0) + 1
            bucket["total_posts"] += 1

            title = str(row.get("title") or "").strip()
            body = str(row.get("selftext") or "").strip()
            text = f"{title}\n{body}"

            hits: list[str] = []
            for label, rx, _ in LEXICON:
                if rx.search(text):
                    hits.append(label)
                    fld = _NAME_TO_FIELD[label]
                    bucket["cat_counts"][fld] = bucket["cat_counts"].get(fld, 0) + 1

            sent = _sentiment(text)
            if sub in _SENTIMENT_SUBS and hits:
                bucket["sent_scores"].append(sent)

            if ts >= cutoff_digest_ts and hits:
                permalink = str(row.get("permalink") or "")
                url = (
                    f"https://www.reddit.com{permalink}"
                    if permalink.startswith("/")
                    else str(row.get("url") or "")
                )
                digest_candidates.append(
                    {
                        "id": str(row.get("id") or ""),
                        "subreddit": f"r/{sub}",
                        "created_utc": ts,
                        "date": d.isoformat(),
                        "title": title[:220],
                        "url": url,
                        "score": int(row.get("score") or 0),
                        "num_comments": int(row.get("num_comments") or 0),
                        "hits": hits,
                        "sentiment": round(sent, 3),
                        "sentiment_label": _sentiment_label(sent),
                    }
                )

    for wk, b in weekly.items():
        scores_list = b.pop("sent_scores", [])
        b["sentiment"] = (
            round(sum(scores_list) / len(scores_list), 4)
            if scores_list
            else None
        )
        b["sentiment_n"] = len(scores_list)
        b["fetched_at"] = fetched_at
        prev = history.get(wk)
        if prev is None or wk == current_week or b["total_posts"] >= prev.get("total_posts", 0):
            history[wk] = b

    _save_history(hist_path, history)

    ordered_weeks = [wk for wk in sorted(history) if wk >= _SERIES_FROM]

    def _pts(fn) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for wk in ordered_weeks:
            v = fn(history[wk])
            if v is None:
                continue
            out.append({"date": wk, "value": float(v)})
        return out

    key_extractors = {
        "eudef_sovereign_programs_mentions": lambda r: (r.get("cat_counts") or {}).get("sovereign_programs", 0),
        "eudef_autonomy_policy_mentions": lambda r: (r.get("cat_counts") or {}).get("autonomy_policy", 0),
        "eudef_credibledefense_sentiment": lambda r: r.get("sentiment"),
        "eudef_sub_credibledefense_volume": lambda r: (r.get("sub_counts") or {}).get("credibledefense", 0),
        "eudef_sub_warcollege_volume": lambda r: (r.get("sub_counts") or {}).get("warcollege", 0),
        "eudef_sub_eufederalists_volume": lambda r: (r.get("sub_counts") or {}).get("europeanfederalists", 0),
    }

    series_out: dict[str, Any] = {}
    latest_date = ""
    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key or key not in key_extractors:
            continue
        pts = _pts(key_extractors[key])
        if not pts:
            errors.append(f"{key}: no points")
            continue
        series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
        lt = series_out[key]["raw"]["latest"]
        if lt and lt.get("date"):
            latest_date = max(latest_date, str(lt["date"]))

    digest_candidates.sort(
        key=lambda r: (
            len(r.get("hits") or []) > 0,
            r.get("score", 0) + 2 * r.get("num_comments", 0),
            r.get("created_utc", 0),
        ),
        reverse=True,
    )
    digest = digest_candidates[:40]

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
    pub = {k: v for k, v in payload.items() if k != "history"}
    (out_dir / "latest.json").write_text(
        json.dumps(pub, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "catalog.json").write_text(
        json.dumps(payload["catalog"], indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "attachments.json").write_text(
        json.dumps(payload["attachments"], indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "digest.json").write_text(
        json.dumps(payload.get("digest") or [], indent=2) + "\n", encoding="utf-8"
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
    pub = {k: v for k, v in payload.items() if k != "history"}
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", pub),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", payload["attachments"]),
        r2lib.put_json(f"{R2_PREFIX}/digest.json", payload.get("digest") or []),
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
        description="Run Geopolitical Realignment '24: EU Defense Autonomy forums sidecar"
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
        "r2": len(res.get("r2", [])),
        "notes": res["notes"],
    }
    print(json.dumps(summary, indent=2))
    return 1 if res["errors"] and not res["series"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
