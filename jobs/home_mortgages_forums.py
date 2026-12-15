#!/usr/bin/env python3
"""Buying a House '26: Home Mortgages forums sidecar (Arctic Shift)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from lib import pack_series as ps
from lib import r2 as r2lib
from lib.pack_derived import apply_derived_sums

PACK = "home_mortgages_forums"
R2_PREFIX = f"themedata/{PACK}"
CATALOG_PATH = ROOT / "config" / f"{PACK}_catalog.json"
OUT_DIR = ROOT / "data" / PACK

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info)"
SUBREDDITS = ["Mortgages", "FirstTimeHomeBuyer"]

PATTERNS = {
    "hm_named_brand_mentions": re.compile(
        r"\b(rocket\s+mortgage|rocket\s+companies|\brkt\b|uwm|united\s+wholesale|"
        r"pennymac|\bpfsi\b|loandepot|loan\s*depot|\bbetr\b|better\.com|"
        r"mr\.?\s*cooper|roundpoint|enact|mgic|essent|\bnmih\b|radian|"
        r"private\s+mortgage\s+insurance|\bpmi\b|heloc|home\s+equity\s+line)\b",
        re.I,
    ),
    "hm_rate_afford_mentions": re.compile(
        r"\b(mortgage\s+rate|30[\s-]?year|affordabilit(?:y|ies)|lock[\s-]?in|"
        r"rate\s+lock|gain[\s-]?on[\s-]?sale|debt[\s-]?to[\s-]?income|\bdti\b|"
        r"down[\s-]?payment|pre[\s-]?approv|heloc|closed[\s-]?end\s+second|"
        r"cash[\s-]?out\s+refi|private\s+mortgage\s+insurance|\bpmi\b|"
        r"first[\s-]?time\s+(?:home\s*)?buyer|conforming\s+loan)\b",
        re.I,
    ),
}

POS_RE = re.compile(
    r"\b(approved|closed|great\s+rate|lower(?:ed)?\s+rate|helpful|smooth|"
    r"affordable|pre[\s-]?approved|locked\s+in)\b",
    re.I,
)
NEG_RE = re.compile(
    r"\b(denied|rejected|scam|ripoff|rip-?off|terrible|awful|overpriced|"
    r"unaffordable|stuck|nightmare|predatory|fees?\s+too\s+high)\b",
    re.I,
)


def _arctic_get(params: dict[str, Any], *, max_tries: int = 6) -> list[dict[str, Any]] | None:
    url = "https://arctic-shift.photon-reddit.com/api/posts/search?" + urllib.parse.urlencode(
        params
    )
    for attempt in range(max_tries):
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return (json.loads(resp.read().decode("utf-8")) or {}).get("data") or []
        except urllib.error.HTTPError as exc:
            if exc.code in (422, 429, 500, 502, 503):
                time.sleep(4 * (attempt + 1))
                continue
            print(f"arctic-shift HTTP {exc.code}: {params.get('subreddit')}", file=sys.stderr)
            return None
        except Exception as exc:
            print(f"arctic-shift error: {exc}", file=sys.stderr)
            time.sleep(4 * (attempt + 1))
    return None


def _fetch_subreddit_posts(
    sub: str, *, after_epoch: int, limit: int, max_pages: int = 40
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    before: int | None = None
    pages = 0
    while len(out) < limit and pages < max_pages:
        params: dict[str, Any] = {
            "subreddit": sub,
            "after": after_epoch,
            "limit": min(100, limit - len(out)),
            "sort": "desc",
        }
        if before is not None:
            params["before"] = before
        rows = _arctic_get(params)
        pages += 1
        if rows is None:
            print(
                f"arctic-shift: gave up paging {sub} after {len(out)} posts",
                file=sys.stderr,
            )
            break
        if not rows:
            break
        out.extend(rows)
        oldest = min(int(r.get("created_utc") or 0) for r in rows)
        if oldest <= after_epoch or (before is not None and oldest >= before):
            break
        before = oldest - 1
        time.sleep(1.5)
    print(
        f"arctic-shift {sub}: {len(out)} posts ({pages} pages)",
        file=sys.stderr,
    )
    return out


def _week_start(ts: float) -> str:
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    mon = dt - timedelta(days=dt.weekday())
    return mon.strftime("%Y-%m-%d")


def _sentiment(text: str) -> float:
    pos = len(POS_RE.findall(text))
    neg = len(NEG_RE.findall(text))
    if pos == 0 and neg == 0:
        return 0.0
    return (pos - neg) / float(pos + neg)


def build_pack(*, weeks: int = 21) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    fetched_at = datetime.now(timezone.utc).isoformat()
    now = datetime.now(timezone.utc)
    after_ts = int((now - timedelta(weeks=weeks)).timestamp())

    weekly_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    weekly_sent: dict[str, list[float]] = defaultdict(list)
    digest_candidates: list[dict[str, Any]] = []

    for sub in SUBREDDITS:
        posts = _fetch_subreddit_posts(sub, after_epoch=after_ts, limit=4000)
        for p in posts:
            ts = float(p.get("created_utc") or 0)
            if ts <= 0:
                continue
            wk = _week_start(ts)
            if sub == "Mortgages":
                weekly_counts["hm_sub_mortgages_volume"][wk] += 1
            elif sub == "FirstTimeHomeBuyer":
                weekly_counts["hm_sub_fthb_volume"][wk] += 1

            title = str(p.get("title") or "")
            body = str(p.get("selftext") or "")
            text = f"{title}\n{body}"

            hits: list[str] = []
            for k, rx in PATTERNS.items():
                if rx.search(text):
                    weekly_counts[k][wk] += 1
                    hits.append(k)

            if "hm_named_brand_mentions" in hits:
                weekly_sent[wk].append(_sentiment(text))

            if hits and (now.timestamp() - ts) <= 35 * 86400:
                permalink = str(p.get("permalink") or "")
                digest_candidates.append(
                    {
                        "title": title[:200],
                        "url": (
                            f"https://www.reddit.com{permalink}"
                            if permalink.startswith("/")
                            else permalink
                        ),
                        "subreddit": sub,
                        "date": datetime.fromtimestamp(ts, tz=timezone.utc).strftime(
                            "%Y-%m-%d"
                        ),
                        "score": int(p.get("score") or 0),
                        "comments": int(p.get("num_comments") or 0),
                        "hits": hits,
                    }
                )

    vol_keys = ["hm_sub_mortgages_volume", "hm_sub_fthb_volume"]
    shared = (
        set.intersection(*[set(weekly_counts[k].keys()) for k in vol_keys])
        if all(weekly_counts[k] for k in vol_keys)
        else set()
    )
    if shared:
        min_shared = min(shared)
        for k in vol_keys:
            weekly_counts[k] = {
                w: c for w, c in weekly_counts[k].items() if w >= min_shared
            }

    sent_by_week: dict[str, float] = {
        wk: round(sum(vals) / len(vals), 3)
        for wk, vals in weekly_sent.items()
        if vals
    }

    series_out: dict[str, Any] = {}
    notes: list[str] = []
    errors: list[str] = []

    for meta in catalog.get("series") or []:
        key = meta["key"]
        if meta.get("source") == "derived_sum":
            continue
        if key == "hm_sentiment":
            pts = [{"date": wk, "value": v} for wk, v in sorted(sent_by_week.items())]
        else:
            pts = [
                {"date": wk, "value": int(v)}
                for wk, v in sorted(weekly_counts.get(key, {}).items())
            ]
        if not pts:
            notes.append(f"{key}: no points")
            continue
        series_out[key] = ps.series_shell(meta, points=pts, fetched_at=fetched_at)

    apply_derived_sums(
        catalog=catalog,
        series_out=series_out,
        fetched_at=fetched_at,
        notes=notes,
        errors=errors,
    )

    digest_candidates.sort(key=lambda x: (x["score"] + 2 * x["comments"]), reverse=True)
    digest = digest_candidates[:25]

    as_of = ""
    for s in series_out.values():
        pts = (s.get("raw") or {}).get("points") or s.get("points") or []
        if pts:
            d = str(pts[-1].get("date") or "")[:10]
            if d > as_of:
                as_of = d
    if not as_of:
        as_of = fetched_at[:10]

    payload = {
        "pack": PACK,
        "theme_slug": "buying-a-house-26-home-mortgages",
        "generated_at": fetched_at,
        "as_of": as_of,
        "series": series_out,
        "digest": digest,
        "notes": notes,
        "errors": errors,
    }
    return payload, digest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-r2", action="store_true")
    ap.add_argument("--weeks", type=int, default=21)
    args = ap.parse_args()

    payload, digest = build_pack(weeks=args.weeks)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "latest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "digest.json").write_text(
        json.dumps(digest, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "catalog.json").write_text(
        CATALOG_PATH.read_text(encoding="utf-8"), encoding="utf-8"
    )

    if not args.no_r2:
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload)
        r2lib.put_json(f"{R2_PREFIX}/digest.json", digest)
        r2lib.put_json(
            f"{R2_PREFIX}/catalog.json",
            json.loads(CATALOG_PATH.read_text(encoding="utf-8")),
        )

    print(
        f"[{PACK}] series={len(payload['series'])} digest={len(digest)} "
        f"errors={len(payload['errors'])} as_of={payload['as_of']} "
        f"r2={'off' if args.no_r2 else 'ok'}"
    )


if __name__ == "__main__":
    main()
