#!/usr/bin/env python3
"""MegaTech '25: Nvidia GPU Complex forums sidecar (Arctic Shift weekly scrape)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

import urllib.parse
import urllib.request

from lib import pack_series as ps
from lib import r2 as r2lib
from lib.pack_derived import apply_derived_sums

_UA = "MosaicBot-ThemeData/1.0 (https://stockcontext.info)"


def _arctic_get(params: dict[str, Any], *, max_tries: int = 6) -> list[dict[str, Any]] | None:
    """GET one Arctic Shift page. Arctic Shift answers 422 'Timeout, slow down' when rate-limited;
    back off and retry instead of silently truncating the history."""
    import time

    url = "https://arctic-shift.photon-reddit.com/api/posts/search?" + urllib.parse.urlencode(params)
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


def _fetch_subreddit_posts(sub: str, *, after_epoch: int, limit: int = 1500) -> list[dict[str, Any]]:
    import time

    out: list[dict[str, Any]] = []
    before: int | None = None
    while len(out) < limit:
        params: dict[str, Any] = {
            "subreddit": sub,
            "after": after_epoch,
            "limit": min(100, limit - len(out)),
            "sort": "desc",
        }
        if before is not None:
            params["before"] = before
        rows = _arctic_get(params)
        if rows is None:
            print(f"arctic-shift: gave up paging {sub} after {len(out)} posts", file=sys.stderr)
            break
        if not rows:
            break
        out.extend(rows)
        oldest = min(int(r.get("created_utc") or 0) for r in rows)
        if oldest <= after_epoch or (before is not None and oldest >= before):
            break
        before = oldest - 1
        time.sleep(1.5)  # stay under Arctic Shift's rate limit between pages
    print(f"arctic-shift {sub}: {len(out)} posts", file=sys.stderr)
    return out

PACK = "nvidia_gpu_complex_forums"
CATALOG_PATH = ROOT / "config" / f"{PACK}_catalog.json"
OUT_DIR = ROOT / "data" / PACK
HISTORY_PATH = OUT_DIR / "history.json"

SUBREDDITS = ["hardware", "datacenter", "nvidia"]
VOLUME_SUBS = ["hardware", "datacenter", "nvidia"]

PATTERNS = {
    "nvda_blackwell_rubin_mentions": re.compile(
        r"\b(blackwell|gb200|gb300|b200|b300|vera\s+rubin|rubin\s+nvl|nvl72|nvlink|spectrum-x)\b",
        re.I,
    ),
    "nvda_odm_server_mentions": re.compile(
        r"\b(supermicro|smci|vertiv|liebert|dell\s+poweredge|poweredge\s+xe|foxconn|hon\s+hai|quanta|wistron|delta\s+electronics)\b",
        re.I,
    ),
    "nvda_supply_chain_mentions": re.compile(
        r"\b(tsmc|cowos|sk\s+hynix|hynix|micron|astera\s+labs|coherent|lumentum|fabrinet|innolight|ibiden|unimicron|advantest|marvell)\b",
        re.I,
    ),
    "nvda_rack_infra_category_mentions": re.compile(
        r"\b(800v|liquid\s+cool|direct-to-chip|cdu|hbm3e|hbm4|1\.6t|800g\s+transceiver|co-packaged\s+optics|rack-scale|ai\s+factory|substation|interconnect\s+queue)\b",
        re.I,
    ),
}

POS_RE = re.compile(
    r"\b(breakthrough|record|strong|demand|ramping|sold\s+out|massive|efficient|faster|upgrade|scaling|milestone|beat|surge)\b",
    re.I,
)
NEG_RE = re.compile(
    r"\b(delay|shortage|bottleneck|overheat|leak|fire|squeeze|margin|tariff|export\s+control|ban|cancel|downtime|defect|recall|expensive)\b",
    re.I,
)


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


def build_pack(*, weeks: int = 20) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    fetched_at = datetime.now(timezone.utc).isoformat()
    now = datetime.now(timezone.utc)
    after_ts = int((now - timedelta(weeks=weeks)).timestamp())

    weekly_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    weekly_sent: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    digest_candidates: list[dict[str, Any]] = []

    for sub in SUBREDDITS:
        posts = _fetch_subreddit_posts(sub, after_epoch=after_ts, limit=10000)
        vol_key = f"nvda_sub_{sub}_volume"
        for p in posts:
            ts = float(p.get("created_utc") or 0)
            if ts <= 0:
                continue
            wk = _week_start(ts)
            weekly_counts[vol_key][wk] += 1
            title = str(p.get("title") or "")
            body = str(p.get("selftext") or "")
            text = f"{title}\n{body}"

            hits: list[str] = []
            named_hit = False
            for k, rx in PATTERNS.items():
                if rx.search(text):
                    weekly_counts[k][wk] += 1
                    hits.append(k)
                    if k != "nvda_rack_infra_category_mentions":
                        named_hit = True

            s_val = _sentiment(text)
            if named_hit:
                weekly_sent["nvda_complex_sentiment"][wk].append(s_val)
            if "nvda_rack_infra_category_mentions" in hits:
                weekly_sent["nvda_rack_infra_sentiment"][wk].append(s_val)

            if hits and (now.timestamp() - ts) <= 35 * 86400:
                score = int(p.get("score") or 0)
                comments = int(p.get("num_comments") or 0)
                permalink = str(p.get("permalink") or "")
                digest_candidates.append(
                    {
                        "title": title[:200],
                        "url": f"https://www.reddit.com{permalink}" if permalink.startswith("/") else permalink,
                        "subreddit": sub,
                        "date": datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d"),
                        "score": score,
                        "comments": comments,
                        "hits": hits,
                        "sentiment": "positive" if s_val > 0.1 else ("negative" if s_val < -0.1 else "neutral"),
                    }
                )

    # Clip volume subs to shared window so stacked volume doesn't step up
    sub_week_sets = [set(weekly_counts[f"nvda_sub_{s}_volume"].keys()) for s in VOLUME_SUBS]
    shared_weeks = set.intersection(*sub_week_sets) if all(sub_week_sets) else set()
    if shared_weeks:
        min_shared = min(shared_weeks)
        for s in VOLUME_SUBS:
            vk = f"nvda_sub_{s}_volume"
            weekly_counts[vk] = {w: c for w, c in weekly_counts[vk].items() if w >= min_shared}

    series_out: dict[str, Any] = {}
    notes: list[str] = []
    errors: list[str] = []

    for meta in catalog.get("series") or []:
        key = meta["series_key"]
        if meta.get("source") == "derived_sum":
            continue
        if key in weekly_sent:
            pts = [
                {"date": wk, "value": round(sum(vals) / len(vals), 3)}
                for wk, vals in sorted(weekly_sent[key].items())
                if vals
            ]
        else:
            pts = [{"date": wk, "value": int(v)} for wk, v in sorted(weekly_counts[key].items())]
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

    latest_dates = [s["points"][-1]["date"] for s in series_out.values() if s.get("points")]
    as_of = max(latest_dates) if latest_dates else fetched_at[:10]

    payload = {
        "pack": PACK,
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
    ap.add_argument("--weeks", type=int, default=20)
    args = ap.parse_args()

    payload, digest = build_pack(weeks=args.weeks)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "latest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    (OUT_DIR / "digest.json").write_text(json.dumps(digest, indent=2), encoding="utf-8")
    (OUT_DIR / "catalog.json").write_text(CATALOG_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    if not args.no_r2:
        r2lib.put_json(f"themedata/{PACK}/latest.json", payload)
        r2lib.put_json(f"themedata/{PACK}/digest.json", digest)
        r2lib.put_json(f"themedata/{PACK}/catalog.json", json.loads(CATALOG_PATH.read_text(encoding="utf-8")))

    print(
        f"[{PACK}] series={len(payload['series'])} digest={len(digest)} "
        f"errors={len(payload['errors'])} as_of={payload['as_of']} r2={'off' if args.no_r2 else 'ok'}"
    )


if __name__ == "__main__":
    main()
