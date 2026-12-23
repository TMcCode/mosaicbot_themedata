"""Video Games '25: Premium PC & Console Publishers Reddit forums sidecar.

Pack: premium_games_forums.
Theme: Video Games '25: Premium PC & Console Publishers.

Monitors r/Games, r/pcgaming, r/GTA6, r/NintendoSwitch2, and r/patientgamers
via Arctic Shift. Tracks named premium publisher / tentpole mentions,
$70/$80 pricing & monetization / AAA optimization pushback chatter,
community volume by subreddit, and lexicon sentiment.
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
PACK = "premium_games_forums"
R2_PREFIX = f"themedata/{PACK}"
UA = "mosaicbot_themedata/0.1 (+premium_games_forums; arctic-shift read-only)"
ARCTIC = "https://arctic-shift.photon-reddit.com/api/posts/search"
_DEFAULT_OUT = _ROOT / "data" / PACK
_CATALOG = _ROOT / "config" / "premium_games_forums_catalog.json"
_ATTACHMENTS = _ROOT / "config" / "series_attachments.json"
_HISTORY = "weekly_history.json"
_SERIES_FROM = "2024-01-01"

_WATCHED_SUBS = ("games", "pcgaming", "gta6", "nintendoswitch2", "patientgamers")

BRAND_LEXICON: list[tuple[str, re.Pattern[str], str]] = [
    (
        "GTA VI / Take-Two",
        re.compile(
            r"\bGTA\s*(?:6|VI|5|V|Online)\b|\bGrand\s+Theft\s+Auto\b|\bRockstar\b|"
            r"\bTake-?Two\b|\bTTWO\b|\bRed\s+Dead\b|\bCivilization\s*(?:7|VII)\b|"
            r"\bBorderlands\s*4\b|\bNBA\s*2K\b|\bMafia\b",
            re.I,
        ),
        "gta_rockstar",
    ),
    (
        "Nintendo / Switch 2",
        re.compile(
            r"\bNintendo\b|\bSwitch\s*2\b|\bMario\s+Kart\b|\bZelda\b|"
            r"\bMetroid\b|\bDonkey\s+Kong\b|\bSplatoon\b|\bXenoblade\b|\bFire\s+Emblem\b",
            re.I,
        ),
        "nintendo_switch2",
    ),
    (
        "PlayStation & Xbox",
        re.compile(
            r"\bPlayStation\b|\bPS5(?:\s+Pro)?\b|\bPS6\b|\bSony\b|\bXbox\b|"
            r"\bGame\s*Pass\b|\bActivision\b|\bBlizzard\b|\bBethesda\b|\bCall\s+of\s+Duty\b",
            re.I,
        ),
        "sony_xbox",
    ),
    (
        "Japan AAA (Capcom/SE/Bandai)",
        re.compile(
            r"\bCapcom\b|\bMonster\s+Hunter\b|\bResident\s+Evil\b|\bStreet\s+Fighter\b|"
            r"\bSquare\s+Enix\b|\bFinal\s+Fantasy\b|\bDragon\s+Quest\b|\bBandai\s+Namco\b|"
            r"\bFromSoftware\b|\bElden\s+Ring\b|\bSega\b|\bAtlus\b|\bPersona\b|\bYakuza\b|"
            r"\bKonami\b|\bSilent\s+Hill\b|\bMetal\s+Gear\b|\bKoei\s+Tecmo\b",
            re.I,
        ),
        "japan_aaa",
    ),
    (
        "European PC & AA Publishers",
        re.compile(
            r"\bCD\s*Projekt\b|\bCDPR\b|\bWitcher\s*(?:3|4|IV)\b|\bCyberpunk\s*2077\b|"
            r"\bUbisoft\b|\bAssassin'?s?\s+Creed\b|\bParadox\b|\bHearts\s+of\s+Iron\b|"
            r"\bStellaris\b|\bEuropa\s+Universalis\b|\bCities:\s*Skylines\b|"
            r"\bRemedy\b|\bAlan\s+Wake\b|\bControl\s*2\b|\bEmbracer\b|\b11\s*bit\b|"
            r"\bFrostpunk\b|\bFrontier\s+Developments\b|\bPlanet\s+(?:Zoo|Coaster)\b|"
            r"\bTeam17\b|\bEverplay\b|\bLies\s+of\s+P\b|\bStellar\s+Blade\b|\bShift\s+Up\b",
            re.I,
        ),
        "euro_pc",
    ),
]

PRICING_PUSHBACK_RE = re.compile(
    r"\b("
    r"\$70|\$80|\$90|\$100|80\s*dollars?|70\s*dollars?|price\s+(?:hike|increase|tag|jump)|"
    r"overpriced|too\s+expensive|wait\s+for\s+(?:a\s+)?sale|deep\s+discount|"
    r"microtransaction\w*|battle\s*pass|season\s*pass|live\s*service\s+fatigue|"
    r"denuvo|drm|piracy|crack(?:ed)?|unoptimized|stutter\w*|shader\s+compil\w*|"
    r"layoff\w*|studio\s+clos\w*|cancel(?:led|ed)|delayed|development\s+hell|"
    r"bloated\s+budget|budget\s+balloon\w*|ai\s+slop|tariff\w*"
    r")\b",
    re.I,
)

_POS = re.compile(
    r"\b("
    r"masterpiece|incredible|amazing|awesome|loved|fantastic|goty|game\s+of\s+the\s+year|"
    r"worth\s+(?:every\s+penny|it)|hyped|excited|can'?t\s+wait|day\s+one|pre-?ordered|"
    r"runs\s+(?:great|smoothly|butter)|optimized|polished|best\s+game|peak|phenomenal|gem"
    r")\b",
    re.I,
)
_NEG = re.compile(
    r"\b("
    r"overpriced|ripoff|rip-?off|greedy|scam|unoptimized|broken|buggy|crash(?:es|ing)?|"
    r"stutter\w*|terrible|awful|disappoint\w*|flop|bombed|dead\s+on\s+arrival|boycott|"
    r"refund\w*|skip(?:ping)?|layoff\w*|cancel(?:led|ed)|delayed|trash|garbage|bloated|"
    r"anti-?consumer|predatory|microtransaction\w*|paywall|denuvo"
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
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept": "application/json"}
        )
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


def _load_history(
    path: Path, r2_key: str, *, use_r2: bool
) -> dict[str, dict[str, Any]]:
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


def _save_history(
    path: Path, rows: dict[str, dict[str, Any]], r2_key: str, *, publish_r2: bool
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = {w: rows[w] for w in sorted(rows)}
    path.write_text(json.dumps(ordered, indent=2) + "\n", encoding="utf-8")
    if publish_r2:
        r2lib.put_json(r2_key, ordered)


def run(
    *, out_dir: Path, publish_r2: bool, lookback_weeks: int = 26
) -> dict[str, Any]:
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

    week_buckets: dict[str, dict[str, Any]] = {}
    recent_digest_candidates: list[dict[str, Any]] = []
    cutoff_30d = int((now_dt - timedelta(days=30)).timestamp())

    def _wk(w: str) -> dict[str, Any]:
        if w not in week_buckets:
            week_buckets[w] = {
                "week": w,
                "fetched_at": fetched_at,
                "total_posts": 0,
                "gta_rockstar": 0,
                "nintendo_switch2": 0,
                "sony_xbox": 0,
                "japan_aaa": 0,
                "euro_pc": 0,
                "pricing_pushback": 0,
                "sub_games": 0,
                "sub_pcgaming": 0,
                "sub_gta6": 0,
                "sub_nintendoswitch2": 0,
                "sub_patientgamers": 0,
                "_brand_sent_vals": [],
                "_pricing_sent_vals": [],
            }
        return week_buckets[w]

    seen_ids: set[str] = set()
    for sub in _WATCHED_SUBS:
        max_p = {
            "games": 80,
            "pcgaming": 60,
            "gta6": 220,
            "nintendoswitch2": 40,
            "patientgamers": 12,
        }.get(sub, 8)
        posts = _fetch_sub_posts(
            sub, after_utc=after_utc, before_utc=before_utc, max_pages=max_p
        )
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
                matched = bool(pat.search(text))
                if not matched and sub == "gta6" and field == "gta_rockstar":
                    matched = True
                elif (
                    not matched
                    and sub == "nintendoswitch2"
                    and field == "nintendo_switch2"
                ):
                    matched = True
                if matched:
                    wb[field] += 1
                    hit_brands.append(label)

            hit_pricing = bool(PRICING_PUSHBACK_RE.search(text))
            if hit_pricing:
                wb["pricing_pushback"] += 1

            sc = _sentiment(text)
            if hit_brands:
                wb["_brand_sent_vals"].append(sc)
            if hit_pricing:
                wb["_pricing_sent_vals"].append(sc)

            if utc >= cutoff_30d and title and (hit_brands or hit_pricing):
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
                        "pricing_flag": hit_pricing,
                        "sentiment": _sentiment_label(sc),
                    }
                )

    for w, wb in week_buckets.items():
        b_vals = wb.pop("_brand_sent_vals")
        p_vals = wb.pop("_pricing_sent_vals")
        wb["brands_sentiment"] = round(sum(b_vals) / len(b_vals), 4) if b_vals else 0.0
        wb["pricing_sentiment"] = (
            round(sum(p_vals) / len(p_vals), 4) if p_vals else 0.0
        )
        prev = history.get(w)
        if (
            prev is None
            or w == cur_week
            or wb["total_posts"] >= int(prev.get("total_posts") or 0)
        ):
            history[w] = wb

    _save_history(hist_path, history, hist_r2, publish_r2=publish_r2)

    sorted_weeks = [
        w for w in sorted(history) if int(history[w].get("total_posts") or 0) >= 10
    ]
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

    recent_digest_candidates.sort(
        key=lambda x: (x["score"] + 2 * x["comments"], 1 if x["pricing_flag"] else 0),
        reverse=True,
    )
    digest = recent_digest_candidates[:25]

    as_of = sorted_weeks[-1] if sorted_weeks else date.today().isoformat()
    attachments_obj: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "attachments": [],
    }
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
        "notes": [
            f"weeks={len(sorted_weeks)}",
            f"unique_posts_fetched={len(seen_ids)}",
            f"digest={len(digest)}",
        ],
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
    (out_dir / "latest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "metrics_latest.json").write_text(
        json.dumps(metrics_latest, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "digest.json").write_text(
        json.dumps({"digest": digest}, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "catalog.json").write_text(
        json.dumps(catalog, indent=2) + "\n", encoding="utf-8"
    )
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
    ap = argparse.ArgumentParser(
        description="Run premium_games_forums sidecar pack"
    )
    ap.add_argument("--out-dir", type=Path, default=_DEFAULT_OUT)
    ap.add_argument("--skip-r2", "--no-r2", dest="no_r2", action="store_true")
    ap.add_argument("--lookback-weeks", type=int, default=26)
    args = ap.parse_args()
    res = run(
        out_dir=args.out_dir,
        publish_r2=not args.no_r2,
        lookback_weeks=args.lookback_weeks,
    )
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
