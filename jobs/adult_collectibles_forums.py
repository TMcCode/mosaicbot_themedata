"""Consumer Behavior '25: Adult Collectibles & Kidulting Reddit forums sidecar.

Pack: adult_collectibles_forums.
Theme: Consumer Behavior '25: Adult Collectibles & Kidulting.

Monitors r/vinyltoys, r/PopMartCollectors, r/SonnyAngel, r/Gunpla, and r/funkopop
via Arctic Shift (cleanly differentiated from trad_toys_forums and
board_card_games_forums). Tracks named adult-collectible brand mentions,
secondary-resale / scalping / counterfeit chatter, community volume by subreddit,
and lexicon sentiment.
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

from lib import pack_series as ps  # noqa: E402
from lib import r2 as r2lib  # noqa: E402
from lib.env import load_env  # noqa: E402

SCHEMA_VERSION = 0
PACK = "adult_collectibles_forums"
R2_PREFIX = f"themedata/{PACK}"
UA = "mosaicbot_themedata/0.1 (+adult_collectibles_forums; arctic-shift read-only)"
ARCTIC = "https://arctic-shift.photon-reddit.com/api/posts/search"
_DEFAULT_OUT = _ROOT / "data" / PACK
_CATALOG = _ROOT / "config" / "adult_collectibles_forums_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_HISTORY = "weekly_history.json"
_SERIES_FROM = "2024-01-01"

_WATCHED_SUBS = ("vinyltoys", "popmartcollectors", "sonnyangel", "gunpla", "funkopop")

BRAND_LEXICON: list[tuple[str, re.Pattern[str], str]] = [
    (
        "Pop Mart / Labubu",
        re.compile(
            r"\bPop\s*Mart\b|\bLabubu\b|\bSkullpanda\b|\bCrybaby\b|\bDimoo\b|"
            r"\bHirono\b|\bSpace\s+Molly\b|\bMega\s+Molly\b|\bZimomo\b|\bThe\s+Monsters\b|"
            r"\bTwinkle\s+Twinkle\b|\bPucky\b|\bKub[o0]\b|\bHacipupu\b",
            re.I,
        ),
        "popmart_labubu",
    ),
    (
        "Sonny Angel",
        re.compile(
            r"\bSonny\s*Angel\w*\b|\bSmiski\w*\b|\bHipper\w*\b|\bDreams\s+Inc\b|\bRobbie\s+Angel\b",
            re.I,
        ),
        "sonny_angel",
    ),
    (
        "Gunpla / Bandai",
        re.compile(
            r"\bGunpla\b|\bGundam\b|\bBandai\b|\bP-?Bandai\b|\bTamagotchi\b|"
            r"\bMaster\s+Grade\b|\bReal\s+Grade\b|\bPerfect\s+Grade\b|\bHigh\s+Grade\b|"
            r"\bMGEX\b|\bRG\s+(?:Nu|Hi-Nu|Sazabi|God|Epyon|Grandpa|RX-?78)\b|\bHGUC\b|\bPGU\b|\bZaku\b|\bBarbatos\b|\bAerial\b",
            re.I,
        ),
        "gunpla_bandai",
    ),
    (
        "Funko / Loungefly",
        re.compile(
            r"\bFunko\w*\b|\bPop\s*!?\s*Vinyl\b|\bLoungefly\b|\bFunko\s+Soda\b|"
            r"\bMondo\b|\bBitty\s+Pop\b|\bChase\s+Pop\b|\bNFT\s+Pop\b",
            re.I,
        ),
        "funko_loungefly",
    ),
    (
        "Sanrio / Hello Kitty",
        re.compile(
            r"\bSanrio\b|\bHello\s+Kitty\b|\bKuromi\b|\bCinnamoroll\b|"
            r"\bMy\s+Melody\b|\bPompompurin\b|\bPochacco\b|\bKeroppi\b|\bBadtz[- ]Maru\b|\bHangyodon\b",
            re.I,
        ),
        "sanrio_hk",
    ),
]

RESALE_FATIGUE_RE = re.compile(
    r"\b("
    r"resale|resell\w*|scalp\w*|flipper\w*|below\s+retail|under\s+retail|"
    r"shelf\s*warmer\w*|clearance|markdown|liquidation|price\s+drop|tanking|"
    r"fake\w*|counterfeit\w*|knockoff\w*|bootleg\w*|lafufu|replica\w*|"
    r"oversaturat\w*|fatigue|burned\s+out|burnt\s+out|hype\s+(?:is\s+)?(?:dead|over|dying)|"
    r"sold\s*out|restock\w*|bot(?:s|ted)?|raffle|drop\s+day|artificial\s+scarcity|"
    r"secondary\s+market|aftermarket|eBay\s+prices?|StockX|Whatnot|Mercari"
    r")\b",
    re.I,
)

_POS = re.compile(
    r"\b("
    r"love|loved|amazing|gorgeous|cute|adorable|grails?|mint|pulled\s+the\s+secret|"
    r"secret\s+rare|chase|awesome|clean|crisp|great\s+quality|worth\s+it|"
    r"happy|obsessed|favorite|favourite|masterpiece|incredible|scored|lucky|beautiful|stunner"
    r")\b",
    re.I,
)
_NEG = re.compile(
    r"\b("
    r"scalp\w*|fake\w*|counterfeit\w*|bootleg\w*|lafufu|overpriced|ripoff|rip-?off|"
    r"qc\s+issue\w*|quality\s+control|defect\w*|broken|damaged|scam\w*|"
    r"bot(?:s|ted)?|impossible\s+to\s+get|exhausted|fatigue|oversaturat\w*|"
    r"below\s+retail|shelf\s*warmer\w*|trash|disappoint\w*|ugly|ruined|unacceptable|hype\s+dead"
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


def _monday_of(dt: datetime) -> str:
    d = dt.date()
    return (d - timedelta(days=d.weekday())).isoformat()


def _fetch_sub_posts(
    sub: str,
    *,
    after_utc: int,
    before_utc: int,
    max_pages: int = 8,
) -> list[dict[str, Any]]:
    posts: list[dict[str, Any]] = []
    cur_before = before_utc
    for _ in range(max_pages):
        params = urllib.parse.urlencode(
            {
                "subreddit": sub,
                "after": str(after_utc),
                "before": str(cur_before),
                "limit": "100",
                "sort": "desc",
            }
        )
        url = f"{ARCTIC}?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        batch: list[dict[str, Any]] = []
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    batch = data.get("data") or []
                    break
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
                time.sleep(1.0 * (attempt + 1))
        if not batch:
            break
        posts.extend(batch)
        oldest = min(int(p.get("created_utc") or cur_before) for p in batch)
        if oldest >= cur_before or oldest <= after_utc or len(batch) < 95:
            break
        cur_before = oldest - 1
        time.sleep(0.15)
    return posts


def _load_history(path: Path, r2_key: str, *, use_r2: bool) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    if path.exists():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                rows = raw
        except Exception:
            pass
    elif use_r2:
        try:
            remote = r2lib.get_json(r2_key)
            if isinstance(remote, dict):
                rows = remote
        except Exception:
            pass
    return rows


def _save_history(path: Path, rows: dict[str, dict[str, Any]], r2_key: str, *, publish_r2: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = {w: rows[w] for w in sorted(rows)}
    path.write_text(json.dumps(ordered, indent=2) + "\n", encoding="utf-8")
    if publish_r2:
        r2lib.put_json(r2_key, ordered)


def run(*, out_dir: Path, publish_r2: bool, lookback_weeks: int = 26) -> dict[str, Any]:
    load_env()
    catalog = json.loads(_CATALOG.read_text(encoding="utf-8"))
    fetched_at = datetime.now(timezone.utc).isoformat()
    now_dt = datetime.now(timezone.utc)
    cur_week = _monday_of(now_dt)

    hist_path = out_dir / _HISTORY
    hist_r2 = f"{R2_PREFIX}/{_HISTORY}"
    history = _load_history(hist_path, hist_r2, use_r2=publish_r2)

    after_dt = now_dt - timedelta(weeks=lookback_weeks)
    after_utc = int(after_dt.timestamp())
    before_utc = int(now_dt.timestamp())

    # Bucket posts by ISO week (Monday)
    week_buckets: dict[str, dict[str, Any]] = {}
    recent_digest_candidates: list[dict[str, Any]] = []
    cutoff_30d = int((now_dt - timedelta(days=30)).timestamp())

    def _wk(w: str) -> dict[str, Any]:
        if w not in week_buckets:
            week_buckets[w] = {
                "week": w,
                "fetched_at": fetched_at,
                "total_posts": 0,
                "popmart_labubu": 0,
                "sonny_angel": 0,
                "gunpla_bandai": 0,
                "funko_loungefly": 0,
                "sanrio_hk": 0,
                "resale_fatigue": 0,
                "sub_vinyltoys": 0,
                "sub_popmartcollectors": 0,
                "sub_sonnyangel": 0,
                "sub_gunpla": 0,
                "sub_funkopop": 0,
                "_brand_sent_vals": [],
                "_resale_sent_vals": [],
            }
        return week_buckets[w]

    seen_ids: set[str] = set()
    for sub in _WATCHED_SUBS:
        # Cap pages per sub to keep run ~20-35s while covering deep history on niche subs
        max_p = 10 if sub in ("vinyltoys", "popmartcollectors", "sonnyangel") else 8
        posts = _fetch_sub_posts(sub, after_utc=after_utc, before_utc=before_utc, max_pages=max_p)
        for p in posts:
            pid = str(p.get("id") or "")
            if pid and pid in seen_ids:
                continue
            if pid:
                seen_ids.add(pid)
            utc = int(p.get("created_utc") or 0)
            if utc <= 0:
                continue
            dt = datetime.fromtimestamp(utc, tz=timezone.utc)
            w = _monday_of(dt)
            if w < _SERIES_FROM:
                continue
            title = str(p.get("title") or "").strip()
            body = str(p.get("selftext") or "").strip()
            text = f"{title}\n{body}"

            wb = _wk(w)
            wb["total_posts"] += 1
            wb[f"sub_{sub}"] += 1

            hit_brands: list[str] = []
            for label, pat, field in BRAND_LEXICON:
                # Implicit subreddit match for pure-play brand subs so brand volume is accurate
                matched = bool(pat.search(text))
                if not matched and sub == "popmartcollectors" and field == "popmart_labubu":
                    matched = True
                elif not matched and sub == "sonnyangel" and field == "sonny_angel":
                    matched = True
                elif not matched and sub == "gunpla" and field == "gunpla_bandai":
                    matched = True
                elif not matched and sub == "funkopop" and field == "funko_loungefly":
                    matched = True
                if matched:
                    wb[field] += 1
                    hit_brands.append(label)

            hit_resale = bool(RESALE_FATIGUE_RE.search(text))
            if hit_resale:
                wb["resale_fatigue"] += 1

            sc = _sentiment(text)
            if hit_brands:
                wb["_brand_sent_vals"].append(sc)
            if hit_resale:
                wb["_resale_sent_vals"].append(sc)

            if utc >= cutoff_30d and title and (hit_brands or hit_resale):
                permalink = str(p.get("permalink") or "")
                url = (
                    f"https://www.reddit.com{permalink}"
                    if permalink.startswith("/")
                    else str(p.get("url") or "")
                )
                recent_digest_candidates.append(
                    {
                        "date": dt.date().isoformat(),
                        "subreddit": f"r/{p.get('subreddit') or sub}",
                        "title": title[:180],
                        "url": url,
                        "score": int(p.get("score") or 0),
                        "comments": int(p.get("num_comments") or 0),
                        "brands": hit_brands,
                        "resale_flag": hit_resale,
                        "sentiment": _sentiment_label(sc),
                    }
                )

    # Finalize weekly averages & merge into history (denser scrape wins for past weeks; always refresh current week)
    for w, wb in week_buckets.items():
        b_vals = wb.pop("_brand_sent_vals")
        r_vals = wb.pop("_resale_sent_vals")
        wb["brands_sentiment"] = round(sum(b_vals) / len(b_vals), 4) if b_vals else 0.0
        wb["resale_sentiment"] = round(sum(r_vals) / len(r_vals), 4) if r_vals else 0.0
        prev = history.get(w)
        if prev is None or w == cur_week or wb["total_posts"] >= int(prev.get("total_posts") or 0):
            history[w] = wb

    _save_history(hist_path, history, hist_r2, publish_r2=publish_r2)

    # Keep only weeks with meaningful coverage (drop ultra-sparse oldest partial boundary week if < 10 posts)
    sorted_weeks = [w for w in sorted(history) if int(history[w].get("total_posts") or 0) >= 10]
    raw_points: dict[str, list[dict[str, float]]] = {}
    series_out: dict[str, dict[str, Any]] = {}

    for meta in catalog["series"]:
        if meta["source"] != "arctic_shift":
            continue
        mf = meta["metric_field"]
        pts = [{"date": w, "value": float(history[w].get(mf) or 0.0)} for w in sorted_weeks]
        raw_points[meta["key"]] = pts
        series_out[meta["key"]] = ps.series_shell(
            meta, points=pts, fetched_at=fetched_at
        )

    for meta in catalog["series"]:
        if meta["source"] != "derived_sum":
            continue
        keys = list(meta["sum_of"])
        pts = []
        for w in sorted_weeks:
            tot = sum(
                next((p["value"] for p in raw_points.get(k, []) if p["date"] == w), 0.0)
                for k in keys
            )
            pts.append({"date": w, "value": float(tot)})
        raw_points[meta["key"]] = pts
        series_out[meta["key"]] = ps.series_shell(
            meta, points=pts, fetched_at=fetched_at
        )

    # Top 25 thin digest posts (last 30d, ranked by score + 2*comments)
    recent_digest_candidates.sort(
        key=lambda x: (x["score"] + 2 * x["comments"], 1 if x["resale_flag"] else 0),
        reverse=True,
    )
    digest = recent_digest_candidates[:25]

    as_of = sorted_weeks[-1] if sorted_weeks else date.today().isoformat()
    attachments_obj: dict[str, Any] = {"schema_version": SCHEMA_VERSION, "attachments": []}
    if _ATTACHMENTS.exists():
        attachments_obj = json.loads(_ATTACHMENTS.read_text(encoding="utf-8"))

    payload = {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "as_of": as_of,
        "fetched_at": fetched_at,
        "catalog": catalog,
        "series": series_out,
        "digest": digest,
        "attachments": attachments_obj,
        "errors": [],
        "notes": [f"weeks={len(sorted_weeks)}", f"unique_posts_fetched={len(seen_ids)}", f"digest={len(digest)}"],
    }
    metrics_latest = {
        "schema_version": SCHEMA_VERSION,
        "pack": PACK,
        "fetched_at": fetched_at,
        "as_of": as_of,
        "metrics": {
            k: {
                "raw": ser["raw"]["latest"],
                "derived": {
                    dk: dv.get("latest")
                    for dk, dv in (ser.get("derived") or {}).items()
                },
            }
            for k, ser in series_out.items()
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "latest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    (out_dir / "metrics_latest.json").write_text(
        json.dumps(metrics_latest, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "digest.json").write_text(json.dumps({"digest": digest}, indent=2) + "\n", encoding="utf-8")
    (out_dir / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    (out_dir / "attachments.json").write_text(
        json.dumps(attachments_obj, indent=2) + "\n", encoding="utf-8"
    )

    if publish_r2:
        r2lib.put_json(f"{R2_PREFIX}/latest.json", payload)
        r2lib.put_json(f"{R2_PREFIX}/metrics_latest.json", metrics_latest)
        r2lib.put_json(f"{R2_PREFIX}/digest.json", {"digest": digest})
        r2lib.put_json(f"{R2_PREFIX}/catalog.json", catalog)
        r2lib.put_json(f"{R2_PREFIX}/attachments.json", attachments_obj)

    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="Run adult_collectibles_forums sidecar pack")
    ap.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--skip-r2", "--no-r2", dest="no_r2", action="store_true")
    ap.add_argument("--lookback-weeks", type=int, default=26)
    args = ap.parse_args()
    res = run(out_dir=args.out_dir, publish_r2=not args.no_r2, lookback_weeks=args.lookback_weeks)
    print(
        json.dumps(
            {
                "pack": PACK,
                "as_of": res["as_of"],
                "series_count": len(res["series"]),
                "digest_count": len(res["digest"]),
                "notes": res["notes"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
