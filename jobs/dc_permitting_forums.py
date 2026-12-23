"""Data Center Permitting & Environmental Compliance Reddit forums sidecar.

Pack: dc_permitting_forums.
Theme: Data Centers '26: Permitting & Environmental Compliance.

Permitting/siting/water/air-permit/moratorium talk on r/datacenter +
r/environmental_science. Engineering consultancy workload/backlog/utilization
talk stays on r/civilengineering and is not blended into siting sentiment.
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
PACK = "dc_permitting_forums"
R2_PREFIX = f"themedata/{PACK}"
UA = "mosaicbot_themedata/0.1 (+dc_permitting_forums; arctic-shift read-only)"
ARCTIC = "https://arctic-shift.photon-reddit.com/api/posts/search"
_DEFAULT_OUT = _ROOT / "data" / PACK
_CATALOG = _ROOT / "config" / "dc_permitting_forums_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_HISTORY = "weekly_history.jsonl"
_SERIES_FROM = "2024-01-01"

_SITING_SUBS = ("datacenter", "environmental_science")
_CONSULT_SUBS = ("civilengineering",)
_WATCHED_SUBS = _SITING_SUBS + _CONSULT_SUBS
_VOLUME_SUBS = _WATCHED_SUBS

LEXICON: list[tuple[str, re.Pattern[str], str]] = [
    (
        "Siting & permitting",
        re.compile(
            r"\bNEPA\b|\bTitle\s+V\b|\bClean\s+Water\s+Act\b|\bSection\s+404\b|"
            r"\bNSR\b|\bPSD\b|\bair\s+permit\w*\b|\bwater\s+(?:permit|usage|consumption|scarcity|cooling)\b|"
            r"\bclosed[- ]loop\b|\bmoratorium\b|\bzoning\b|\bNIMBY\b|\bsetback\b|"
            r"\bacoustic\w*\b|\bnoise\s+(?:ordinance|complaint|study|mitigation)\b|"
            r"\binterconnection\s+queue\b|\bbehind[- ]the[- ]meter\b|\bmicrogrid\b|"
            r"\bbackup\s+generator\w*\b|\bdiesel\s+generator\w*\b|"
            r"\benvironmental\s+impact\b|\bEIS\b|\bfatal\s+flaw\b|\bpermitting\b",
            re.I,
        ),
        "dcp_siting_permitting_mentions",
    ),
    (
        "Consultancy workload",
        re.compile(
            r"\bTetra\s+Tech\b|\bAECOM\b|\bJacobs\b|\bStantec\b|\bWSP\b|"
            r"\bMontrose\b|\bBowman\b|\bArcadis\b|\bPOWER\s+Engineers\b|"
            r"\bdata\s+center\w*\b|\bpermitting\b|\bstormwater\b|\bland\s+dev(?:elopment)?\b|"
            r"\butilization\s+rate\b|\bbacklog\b|\bbillable\b|\bsite\s+civil\b|"
            r"\benvironmental\s+consult\w*\b|\bNEPA\b|\bSection\s+404\b",
            re.I,
        ),
        "dcp_consultancy_backlog_mentions",
    ),
]

_CATEGORY_COUNT_KEYS = ("siting_permitting", "consultancy_workload")
_NAME_TO_FIELD = {
    "Siting & permitting": "siting_permitting",
    "Consultancy workload": "consultancy_workload",
}

_POS = re.compile(
    r"\b("
    r"approved|approval|cleared|streamlined|fast[- ]track|bullish|growing|"
    r"expanding|hiring|solid|strong|record\s+backlog|great|good|opportunity|solved"
    r")\b",
    re.I,
)
_NEG = re.compile(
    r"\b("
    r"moratorium|ban|banned|blocked|denied|rejected|lawsuit|sued|opposition|"
    r"protest|pushback|delay|delayed|bottleneck|stuck|nightmare|burnout|"
    r"layoff|freeze|underpaid|toxic|complaint|noise|violation|penalty"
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


def _blob(post: dict[str, Any]) -> str:
    return f"{post.get('title') or ''}\n{post.get('selftext') or ''}"


def _hits(text: str) -> list[str]:
    return [name for name, pat, _ in LEXICON if pat.search(text)]


def _arctic_get(params: dict[str, Any], *, retries: int = 4) -> dict[str, Any]:
    url = f"{ARCTIC}?{urllib.parse.urlencode(params)}"
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except Exception as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
    raise last_err or RuntimeError("Arctic Shift request failed")


def fetch_subreddit(sub: str, *, max_posts: int = 600) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    before: float | None = None
    while len(out) < max_posts:
        params: dict[str, Any] = {
            "subreddit": sub,
            "limit": 100,
            "sort": "desc",
        }
        if before is not None:
            params["before"] = str(int(before))
        try:
            data = _arctic_get(params)
        except urllib.error.HTTPError as e:
            if out and e.code in (422, 429, 502, 503):
                break
            raise
        batch = data.get("data") or []
        if not batch:
            break
        out.extend(batch)
        before = min(
            float(p["created_utc"])
            for p in batch
            if p.get("created_utc") is not None
        )
        time.sleep(0.45)
        if len(batch) < 100:
            break
    seen: set[str] = set()
    uniq: list[dict[str, Any]] = []
    for p in out:
        pid = str(p.get("id") or "")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        uniq.append(p)
    return uniq


def _last_closed_week_ending(today: date | None = None) -> date:
    today = today or datetime.now(timezone.utc).date()
    we_today = date.fromisoformat(_week_ending_sunday(today))
    if we_today >= today:
        return we_today - timedelta(days=7)
    return we_today


def _week_window_ts(we: date) -> tuple[float, float]:
    week_start = we - timedelta(days=6)
    after_ts = datetime(
        week_start.year, week_start.month, week_start.day, tzinfo=timezone.utc
    ).timestamp()
    before_ts = (
        datetime(we.year, we.month, we.day, 23, 59, 59, tzinfo=timezone.utc).timestamp()
        + 1.0
    )
    return after_ts, before_ts


def fetch_posts_in_window(
    sub: str,
    *,
    after_ts: float,
    before_ts: float,
    max_pages: int = 50,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    before = before_ts
    for _ in range(max_pages):
        params: dict[str, Any] = {
            "subreddit": sub,
            "limit": 100,
            "sort": "desc",
            "after": str(int(after_ts)),
            "before": str(int(before)),
        }
        try:
            data = _arctic_get(params)
        except urllib.error.HTTPError as e:
            if out and e.code in (422, 429, 502, 503):
                break
            raise
        batch = data.get("data") or []
        if not batch:
            break
        out.extend(batch)
        created = [
            float(p["created_utc"])
            for p in batch
            if p.get("created_utc") is not None
        ]
        if not created:
            break
        before = min(created)
        time.sleep(0.3)
        if len(batch) < 100 or before <= after_ts:
            break
    seen: set[str] = set()
    uniq: list[dict[str, Any]] = []
    for p in out:
        pid = str(p.get("id") or "")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        uniq.append(p)
    return uniq


def count_posts_in_window(
    sub: str,
    *,
    after_ts: float,
    before_ts: float,
    max_pages: int = 50,
) -> int:
    total = 0
    before = before_ts
    for _ in range(max_pages):
        params: dict[str, Any] = {
            "subreddit": sub,
            "limit": 100,
            "sort": "desc",
            "after": str(int(after_ts)),
            "before": str(int(before)),
        }
        try:
            data = _arctic_get(params)
        except urllib.error.HTTPError as e:
            if total and e.code in (422, 429, 502, 503):
                break
            raise
        batch = data.get("data") or []
        if not batch:
            break
        total += len(batch)
        created = [
            float(p["created_utc"])
            for p in batch
            if p.get("created_utc") is not None
        ]
        if not created:
            break
        before = min(created)
        time.sleep(0.3)
        if len(batch) < 100 or before <= after_ts:
            break
    return total


def backfill_weekly_volume(
    by: dict[str, dict[str, Any]],
    *,
    subs: tuple[str, ...],
    n_weeks: int = 26,
) -> list[str]:
    notes: list[str] = []
    last_closed = _last_closed_week_ending()
    for sub in subs:
        filled = 0
        skipped_cached = 0
        for i in range(max(1, int(n_weeks))):
            we = last_closed - timedelta(days=7 * i)
            key = f"{sub}|{we.isoformat()}"
            prev = by.get(key)
            if prev and prev.get("_week_bodies"):
                skipped_cached += 1
                filled += 1
                continue
            after_ts, before_ts = _week_window_ts(we)
            try:
                n = count_posts_in_window(sub, after_ts=after_ts, before_ts=before_ts)
            except Exception as e:
                notes.append(f"{sub} volume week {we.isoformat()}: {e}")
                break
            row = prev or _empty_bucket(we.isoformat(), sub)
            if n >= int(row.get("total_posts") or 0):
                row["total_posts"] = n
            by[key] = row
            filled += 1
        notes.append(
            f"{sub}: weekly volume backfill weeks={filled} "
            f"(reused_bodies={skipped_cached}) through {last_closed.isoformat()}"
        )
    return notes


def backfill_weekly_bodies(
    by: dict[str, dict[str, Any]],
    *,
    subs: tuple[str, ...],
    n_weeks: int = 26,
) -> list[str]:
    notes: list[str] = []
    last_closed = _last_closed_week_ending()
    for sub in subs:
        filled = 0
        skipped = 0
        failures = 0
        for i in range(max(1, int(n_weeks))):
            we = last_closed - timedelta(days=7 * i)
            key = f"{sub}|{we.isoformat()}"
            prev = by.get(key)
            if prev and prev.get("_week_bodies"):
                skipped += 1
                filled += 1
                continue
            after_ts, before_ts = _week_window_ts(we)
            posts: list[dict[str, Any]] | None = None
            last_err: Exception | None = None
            for attempt in range(4):
                try:
                    posts = fetch_posts_in_window(
                        sub, after_ts=after_ts, before_ts=before_ts
                    )
                    last_err = None
                    break
                except Exception as e:
                    last_err = e
                    time.sleep(1.5 * (attempt + 1))
            if posts is None:
                failures += 1
                notes.append(f"{sub} body week {we.isoformat()}: {last_err}")
                if failures >= 5:
                    notes.append(
                        f"{sub}: aborting body backfill after {failures} failures"
                    )
                    break
                continue
            weeks = aggregate_weeks(posts, sub=sub)
            row = weeks.get(we.isoformat()) or _empty_bucket(we.isoformat(), sub)
            if prev and int(prev.get("total_posts") or 0) > int(
                row.get("total_posts") or 0
            ):
                row["total_posts"] = int(prev["total_posts"])
            row["_week_bodies"] = True
            by[key] = row
            filled += 1
            print(
                f"  body {sub} {we.isoformat()}: posts={len(posts)} "
                f"siting={row.get('siting_permitting')} "
                f"consult={row.get('consultancy_workload')}",
                flush=True,
            )
        notes.append(
            f"{sub}: weekly body backfill weeks={filled} "
            f"(skipped_cached={skipped}, failures={failures}) "
            f"through {last_closed.isoformat()}"
        )
    return notes


def _volume_common_start(rows: list[dict[str, Any]]) -> str | None:
    first: dict[str, str] = {}
    for r in rows:
        sub = str(r.get("subreddit") or "")
        we = str(r.get("week_ending") or "")
        if sub not in _VOLUME_SUBS or not we or we < _SERIES_FROM:
            continue
        if int(r.get("total_posts") or 0) < 5:
            continue
        if sub not in first or we < first[sub]:
            first[sub] = we
    if len(first) < len(_VOLUME_SUBS):
        return None
    return max(first.values())


def _mention_common_start(rows: list[dict[str, Any]]) -> str | None:
    first: dict[str, str] = {}
    for r in rows:
        if not r.get("_week_bodies"):
            continue
        sub = str(r.get("subreddit") or "")
        we = str(r.get("week_ending") or "")
        if sub not in _WATCHED_SUBS or not we or we < _SERIES_FROM:
            continue
        if sub not in first or we < first[sub]:
            first[sub] = we
    if len(first) < len(_WATCHED_SUBS):
        return None
    return max(first.values())


def _post_ts(post: dict[str, Any]) -> datetime | None:
    t = post.get("created_utc")
    if t is None:
        return None
    return datetime.fromtimestamp(float(t), tz=timezone.utc)


def _empty_bucket(we: str, sub: str) -> dict[str, Any]:
    row: dict[str, Any] = {
        "week_ending": we,
        "subreddit": sub,
        "total_posts": 0,
        "lexicon_hits": 0,
        "_sent_lexicon": [],
        "_sent_siting": [],
        "_sent_consult": [],
        "digest_candidates": [],
    }
    for k in _CATEGORY_COUNT_KEYS:
        row[k] = 0
    return row


def aggregate_weeks(
    posts: list[dict[str, Any]],
    *,
    sub: str,
) -> dict[str, dict[str, Any]]:
    weeks: dict[str, dict[str, Any]] = {}
    for p in posts:
        dt = _post_ts(p)
        if not dt:
            continue
        we = _week_ending_sunday(dt.date())
        bucket = weeks.setdefault(we, _empty_bucket(we, sub))
        bucket["total_posts"] += 1
        text = _blob(p)
        tags = _hits(text)
        if not tags:
            continue
        sent = _sentiment(text)
        bucket["lexicon_hits"] += 1
        bucket["_sent_lexicon"].append(sent)
        for tag in tags:
            field = _NAME_TO_FIELD.get(tag)
            if field:
                bucket[field] = int(bucket.get(field) or 0) + 1
        if "Siting & permitting" in tags:
            bucket["_sent_siting"].append(sent)
        if "Consultancy workload" in tags:
            bucket["_sent_consult"].append(sent)
        title = (p.get("title") or "").strip()
        if not title:
            continue
        permalink = p.get("permalink") or ""
        url = (
            f"https://www.reddit.com{permalink}"
            if permalink.startswith("/")
            else (permalink or None)
        )
        bucket["digest_candidates"].append(
            {
                "date": dt.date().isoformat(),
                "title": title[:160],
                "score": int(p.get("score") or 0),
                "comments": int(p.get("num_comments") or 0),
                "hits": tags,
                "brands": [],
                "sentiment": round(sent, 3),
                "sentiment_label": _sentiment_label(sent),
                "url": url,
                "flair": p.get("link_flair_text"),
            }
        )
    for bucket in weeks.values():
        for field, acc in (
            ("lexicon_sentiment", "_sent_lexicon"),
            ("dcp_siting_permitting_sentiment", "_sent_siting"),
            ("dcp_consultancy_sentiment", "_sent_consult"),
        ):
            vals = bucket.pop(acc, [])
            bucket[field] = round(sum(vals) / len(vals), 4) if vals else None
        cands = bucket.pop("digest_candidates")
        cands.sort(
            key=lambda x: (
                1
                if (
                    "Siting & permitting" in (x.get("hits") or [])
                    or "Consultancy workload" in (x.get("hits") or [])
                )
                else 0,
                x.get("score") or 0,
                x.get("comments") or 0,
            ),
            reverse=True,
        )
        bucket["digest"] = cands[:8]
    return weeks


def _load_history(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    by: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        key = f"{row.get('subreddit')}|{row.get('week_ending')}"
        by[key] = row
    return by


def _write_history(path: Path, by: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = sorted(
        by.values(),
        key=lambda r: (r.get("subreddit") or "", r.get("week_ending") or ""),
    )
    path.write_text(
        "\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""),
        encoding="utf-8",
    )


def _sub_ok(row_sub: str, target: str) -> bool:
    if target == "ALL":
        return row_sub in _WATCHED_SUBS
    if target == "SITING":
        return row_sub in _SITING_SUBS
    return row_sub == target


def _points_from_history(
    rows: list[dict[str, Any]],
    *,
    sub: str,
    field: str,
    start_date: str | None = None,
) -> list[dict[str, float]]:
    by_week: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        we = r.get("week_ending")
        if not we or we < _SERIES_FROM:
            continue
        if start_date and we < start_date:
            continue
        if not _sub_ok(str(r.get("subreddit") or ""), sub):
            continue
        by_week.setdefault(we, []).append(r)

    pts: list[dict[str, float]] = []
    is_sent = field.endswith("_sentiment")
    sparse_counts = field in _CATEGORY_COUNT_KEYS
    for we, grp in sorted(by_week.items()):
        if is_sent:
            vals = [float(r[field]) for r in grp if r.get(field) is not None]
            if not vals:
                continue
            pts.append({"date": we, "value": round(sum(vals) / len(vals), 4)})
        else:
            total = float(sum(int(r.get(field) or 0) for r in grp))
            if sparse_counts and total <= 0:
                continue
            pts.append({"date": we, "value": total})
    pts.sort(key=lambda p: p["date"])
    return pts


def build_pack(
    *,
    catalog: dict,
    attachments: dict,
    out_dir: Path,
    backfill_posts: int,
    history_only: bool = False,
    volume_weeks: int = 26,
    mention_weeks: int = 26,
) -> dict[str, Any]:
    fetched_at = datetime.now(timezone.utc).isoformat()
    history_path = out_dir / _HISTORY
    by = _load_history(history_path)
    errors: list[str] = []
    notes: list[str] = []

    if history_only:
        notes.append("history_only: skipped Arctic Shift fetch")
    else:
        for sub in _WATCHED_SUBS:
            n = max(400, int(backfill_posts))
            try:
                posts = fetch_subreddit(sub, max_posts=n)
                weeks = aggregate_weeks(posts, sub=sub)
                for we, row in weeks.items():
                    key = f"{sub}|{we}"
                    prev = by.get(key)
                    prev_complete = prev and all(
                        k in prev for k in _CATEGORY_COUNT_KEYS
                    )
                    if (
                        prev_complete
                        and we != _week_ending_sunday(datetime.now(timezone.utc).date())
                        and int(prev.get("total_posts") or 0)
                        > int(row.get("total_posts") or 0)
                    ):
                        continue
                    by[key] = row
                notes.append(
                    f"{sub}: fetched {len(posts)} posts, {len(weeks)} week buckets"
                )
            except Exception as e:
                errors.append(f"{sub}: {e}")

    if mention_weeks > 0:
        try:
            notes.extend(
                backfill_weekly_bodies(
                    by, subs=_WATCHED_SUBS, n_weeks=max(4, int(mention_weeks))
                )
            )
        except Exception as e:
            errors.append(f"weekly_body_backfill: {e}")
    if volume_weeks > 0:
        try:
            notes.extend(
                backfill_weekly_volume(
                    by, subs=_VOLUME_SUBS, n_weeks=max(4, int(volume_weeks))
                )
            )
        except Exception as e:
            errors.append(f"weekly_volume_backfill: {e}")

    _write_history(history_path, by)
    rows = list(by.values())

    volume_keys = {
        "dcp_sub_datacenter_volume",
        "dcp_sub_envsci_volume",
        "dcp_sub_civileng_volume",
    }
    mention_keys = {
        "dcp_siting_permitting_mentions",
        "dcp_siting_permitting_sentiment",
        "dcp_consultancy_backlog_mentions",
    }
    volume_start = _volume_common_start(rows)
    if volume_start:
        notes.append(
            f"community volume truncated to shared dense window start={volume_start}"
        )
    mention_start = _mention_common_start(rows)
    if mention_start:
        notes.append(
            f"mentions/sentiment truncated to week-body start={mention_start}"
        )

    series_map = {
        "dcp_siting_permitting_mentions": ("SITING", "siting_permitting"),
        "dcp_consultancy_backlog_mentions": ("civilengineering", "consultancy_workload"),
        "dcp_sub_datacenter_volume": ("datacenter", "total_posts"),
        "dcp_sub_envsci_volume": ("environmental_science", "total_posts"),
        "dcp_sub_civileng_volume": ("civilengineering", "total_posts"),
        "dcp_siting_permitting_sentiment": ("SITING", "dcp_siting_permitting_sentiment"),
    }
    series_out: dict[str, Any] = {}
    latest_date = ""
    for meta in catalog.get("series") or []:
        key = meta.get("key")
        if not key or key not in series_map:
            continue
        sub, field = series_map[key]
        start = None
        if key in volume_keys:
            start = volume_start
        elif key in mention_keys:
            start = mention_start
        pts = _points_from_history(rows, sub=sub, field=field, start_date=start)
        if not pts:
            errors.append(f"{key}: no points")
            continue
        series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)
        latest = series_out[key]["raw"]["latest"]
        if latest and latest.get("date"):
            latest_date = max(latest_date, str(latest["date"]))

    digest_weeks: list[dict[str, Any]] = []
    week_ends = sorted(
        {r.get("week_ending") for r in rows if r.get("week_ending")}, reverse=True
    )[:4]
    for we in week_ends:
        entries = []
        for r in rows:
            if r.get("week_ending") != we:
                continue
            for item in r.get("digest") or []:
                entries.append({**item, "subreddit": r.get("subreddit")})
        entries.sort(
            key=lambda x: (x.get("score") or 0, x.get("comments") or 0), reverse=True
        )
        digest_weeks.append(
            {
                "week_ending": we,
                "top_posts": entries[:10],
                "counts": {
                    r.get("subreddit"): {
                        "lexicon_hits": r.get("lexicon_hits"),
                        "total_posts": r.get("total_posts"),
                        "siting_permitting": r.get("siting_permitting"),
                        "consultancy_workload": r.get("consultancy_workload"),
                    }
                    for r in rows
                    if r.get("week_ending") == we
                },
            }
        )

    if not series_out and errors:
        notes.append(
            "soft-fail: Arctic Shift unavailable — publishing empty shell; retry later"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "source": (
            "Arctic Shift — r/datacenter + r/environmental_science permitting/water/"
            "moratorium talk; r/civilengineering consultancy backlog kept separate"
        ),
        "fetched_at": fetched_at,
        "as_of": latest_date or fetched_at[:10],
        "catalog": catalog,
        "attachments": attachments,
        "series": series_out,
        "digest": digest_weeks,
        "errors": errors,
        "notes": notes,
        "provenance_notes": (
            "Best-effort scrape via Arctic Shift; not official Reddit API. "
            "Weekly mention counts + thin titles/links only. Not in theme scores."
        ),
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
    (out_dir / "digest.json").write_text(
        json.dumps(
            {
                "pack": PACK,
                "fetched_at": payload.get("fetched_at"),
                "as_of": payload.get("as_of"),
                "digest": payload.get("digest") or [],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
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
    print(f"wrote {out_dir / 'latest.json'}")


def _publish_r2(payload: dict) -> list[str]:
    uris = [
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload),
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", payload["catalog"]),
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", payload["attachments"]),
        r2lib.put_json(
            f"{R2_PREFIX}/digest.json",
            {
                "pack": PACK,
                "fetched_at": payload.get("fetched_at"),
                "as_of": payload.get("as_of"),
                "digest": payload.get("digest") or [],
            },
        ),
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
            key: {"raw_latest": ser["raw"]["latest"]}
            for key, ser in (payload.get("series") or {}).items()
        },
    }
    uris.append(r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", slim))
    return uris


def run(
    *,
    out_dir: Path,
    dry_run: bool = False,
    skip_r2: bool = False,
    backfill_posts: int = 1800,
    history_only: bool = False,
    volume_weeks: int = 26,
    mention_weeks: int = 26,
) -> dict:
    load_env()
    catalog = _load_json(_CATALOG)
    attachments = _load_attachments()
    payload = build_pack(
        catalog=catalog,
        attachments=attachments,
        out_dir=out_dir,
        backfill_posts=backfill_posts,
        history_only=history_only,
        volume_weeks=volume_weeks,
        mention_weeks=mention_weeks,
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
    payload["_r2_uris"] = r2_uris
    return payload


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-r2", action="store_true")
    p.add_argument("--history-only", action="store_true")
    p.add_argument("--backfill-posts", type=int, default=1800)
    p.add_argument("--volume-weeks", type=int, default=26)
    p.add_argument("--mention-weeks", type=int, default=26)
    args = p.parse_args(argv)
    try:
        payload = run(
            out_dir=args.out_dir,
            dry_run=args.dry_run,
            skip_r2=args.skip_r2,
            backfill_posts=args.backfill_posts,
            history_only=args.history_only,
            volume_weeks=args.volume_weeks,
            mention_weeks=args.mention_weeks,
        )
    except Exception as e:
        print(f"FAILED: {e}", file=sys.stderr)
        return 1

    summary = {
        "pack": PACK,
        "as_of": payload.get("as_of"),
        "series": {
            k: payload["series"][k]["raw"]["latest"]
            for k in (payload.get("series") or {})
        },
        "digest_weeks": len(payload.get("digest") or []),
        "errors": payload.get("errors") or [],
        "notes": payload.get("notes") or [],
        "r2": len(payload.get("_r2_uris") or []),
    }
    print(json.dumps(summary, indent=2))
    return 1 if payload.get("errors") else 0


if __name__ == "__main__":
    raise SystemExit(main())
