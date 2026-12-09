"""Alt scrapes for Board & Card Games — Wikipedia pageviews + BGG hobby basket.

Soft-fail callers should keep history when a scrape is blocked.
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

UA = "mosaicbot_themedata/0.1 (+board_card_games_alt; research read-only)"
WIKI_UA = "mosaicbot_themedata/0.1 (https://stockcontext.info; board-card-games pageviews)"

WIKI_ARTICLES: list[tuple[str, str]] = [
    ("mtg", "Magic:_The_Gathering"),
    ("dnd", "Dungeons_&_Dragons"),
    ("warhammer", "Warhammer_40,000"),
    ("catan", "Catan"),
    ("ticket_to_ride", "Ticket_to_Ride_(board_game)"),
    # Competitive TCG heat (share-of-voice pressure on Magic / Asmodee distribution).
    ("lorcana", "Disney_Lorcana"),
    ("swu", "Star_Wars:_Unlimited"),
]

# Kickstarter Atom is public; Discover JSON is Cloudflare-blocked.
# Snapshot: of the newest ~50 launches, how many look tabletop.
KS_ATOM = "https://www.kickstarter.com/projects/feed.atom"
KS_TABLETOP_RX = re.compile(
    r"\b("
    r"board\s*games?|tabletop|card\s*games?|trading\s*card|\btcg\b|"
    r"miniatures?|wargam(?:e|ing)|warhammer|dungeons?\s*&?\s*dragons|"
    r"\bdnd\b|\brpg\b|role[\s-]*playing|dice\s*game|deck[\s-]*build|"
    r"chess|meeple|kickstarter\s*exclusive\s*edition"
    r")\b",
    re.I,
)

# Hobby / designer / TCG-adjacent BGG object ids (own-count basket).
BGG_HOBBY_GAMES: list[tuple[str, int]] = [
    ("catan", 13),
    ("ticket_to_ride", 9209),
    ("wingspan", 266192),
    ("gloomhaven", 174430),
    ("terraforming_mars", 167791),
    ("brass_birmingham", 224517),
    ("ark_nova", 342942),
    ("magic", 463),
]

BGG_HOBBY_HOT_RX = re.compile(
    r"\b("
    r"wingspan|gloomhaven|terraforming\s*mars|catan|settlers|"
    r"brass|ark\s*nova|everdell|dune|root|twilight\s*imperium|"
    r"warhammer|magic|mtg|ticket\s*to\s*ride|cascadia|azimuth|"
    r"sky\s*team|apiary|finalize|final\s*girl"
    r")\b",
    re.I,
)


def _week_ending_sunday(d: date | None = None) -> str:
    d = d or datetime.now(timezone.utc).date()
    return (d + timedelta(days=(6 - d.weekday()))).isoformat()


def _month_start(ts: str) -> str:
    s = str(ts)[:8]
    return f"{s[:4]}-{s[4:6]}-01"


def _http_json(url: str, *, headers: dict[str, str] | None = None, timeout: int = 60) -> Any:
    h = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _upsert_jsonl_by_date(path: Path, row: dict[str, Any], *, date_key: str = "date") -> None:
    rows = _load_jsonl(path)
    d = str(row.get(date_key) or "")
    out = [r for r in rows if str(r.get(date_key) or "") != d]
    out.append(row)
    out.sort(key=lambda r: str(r.get(date_key) or ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in out),
        encoding="utf-8",
    )


def fetch_wiki_monthly(
    article: str,
    *,
    start: date,
    end: date,
) -> list[dict[str, float]]:
    art = urllib.parse.quote(article, safe="")
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{art}/monthly/"
        f"{start.strftime('%Y%m%d')}/{end.strftime('%Y%m%d')}"
    )
    data = _http_json(url, headers={"User-Agent": WIKI_UA})
    pts: list[dict[str, float]] = []
    for item in data.get("items") or []:
        ts = item.get("timestamp")
        views = item.get("views")
        if not ts or views is None:
            continue
        pts.append({"date": _month_start(str(ts)), "value": float(views)})
    pts.sort(key=lambda p: p["date"])
    return pts


def wikipedia_brand_and_basket(
    *,
    start_year: int = 2018,
) -> tuple[dict[str, list[dict[str, float]]], list[dict[str, float]], list[str]]:
    end = datetime.now(timezone.utc).date() - timedelta(days=2)
    start = date(start_year, 1, 1)
    by_brand: dict[str, list[dict[str, float]]] = {}
    notes: list[str] = []
    by_month: dict[str, float] = defaultdict(float)
    for key, article in WIKI_ARTICLES:
        try:
            pts = fetch_wiki_monthly(article, start=start, end=end)
            by_brand[key] = pts
            for p in pts:
                by_month[str(p["date"])] += float(p["value"])
            notes.append(f"wiki_{key}: {article} n={len(pts)}")
        except Exception as e:
            notes.append(f"wiki_{key}: ERR {e}")
        time.sleep(0.25)
    basket = [{"date": d, "value": v} for d, v in sorted(by_month.items())]
    return by_brand, basket, notes


def bgg_own_count(object_id: int) -> int:
    url = (
        "https://api.geekdo.com/api/collections"
        f"?objectid={int(object_id)}&objecttype=thing&subtype=boardgame"
        "&stattype=own&pagelength=1"
    )
    data = _http_json(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
            "Referer": "https://boardgamegeek.com/",
        },
    )
    return int((data.get("config") or {}).get("numitems") or 0)


def bgg_hotness_items() -> list[dict[str, Any]]:
    url = "https://api.geekdo.com/api/hotness?objecttype=thing&showall=1"
    data = _http_json(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
            "Referer": "https://boardgamegeek.com/",
        },
    )
    return list(data.get("items") or [])


def scrape_bgg(history_path: Path) -> tuple[dict[str, Any], list[str]]:
    notes: list[str] = []
    we = _week_ending_sunday()
    try:
        owns: dict[str, int] = {}
        total_own = 0
        for key, oid in BGG_HOBBY_GAMES:
            n = bgg_own_count(oid)
            owns[key] = n
            total_own += n
            time.sleep(0.35)
        hot = bgg_hotness_items()
        hobby_hot = 0
        for it in hot:
            name = str(it.get("name") or "")
            if BGG_HOBBY_HOT_RX.search(name):
                hobby_hot += 1
        row = {
            "date": we,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "hobby_own_sum": total_own,
            "hobby_hot_count": hobby_hot,
            "hot_list_size": len(hot),
            "owns": owns,
        }
        _upsert_jsonl_by_date(history_path, row)
        notes.append(
            f"bgg: hobby_own_sum={total_own} hobby_hot={hobby_hot}/{len(hot)}"
        )
        return row, notes
    except Exception as e:
        notes.append(f"bgg: ERR {e}")
        return {"date": we, "error": str(e)}, notes


def bgg_points_from_history(
    history_path: Path, *, field: str
) -> list[dict[str, float]]:
    pts = [
        {"date": str(r["date"]), "value": float(r.get(field) or 0)}
        for r in _load_jsonl(history_path)
        if r.get("date") and r.get(field) is not None
    ]
    pts.sort(key=lambda p: p["date"])
    return pts


def scrape_kickstarter_atom(
    history_path: Path,
) -> tuple[dict[str, Any], list[str]]:
    """Weekly share of newest Kickstarter launches that look tabletop.

    Discover JSON is Cloudflare-blocked; Atom ``/projects/feed.atom`` stays
    public. Not dollar pledged — launch-mix signal for crowdfunding heat.
    """
    notes: list[str] = []
    we = _week_ending_sunday()
    try:
        req = urllib.request.Request(
            KS_ATOM,
            headers={"User-Agent": UA, "Accept": "application/atom+xml,application/xml"},
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw = resp.read()
        root = ET.fromstring(raw)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        entries = root.findall("a:entry", ns)
        hit = 0
        sample: list[str] = []
        for e in entries:
            title = (e.findtext("a:title", default="", namespaces=ns) or "").strip()
            content = (e.findtext("a:content", default="", namespaces=ns) or "").strip()
            blob = f"{title}\n{content}"
            if KS_TABLETOP_RX.search(blob):
                hit += 1
                if len(sample) < 8:
                    sample.append(title[:120])
        n = len(entries)
        share = (100.0 * hit / n) if n else 0.0
        row = {
            "date": we,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "feed_n": n,
            "tabletop_n": hit,
            "tabletop_share_pct": round(share, 4),
            "sample_titles": sample,
        }
        _upsert_jsonl_by_date(history_path, row)
        notes.append(f"kickstarter_atom: week={we} tabletop={hit}/{n} share={share:.1f}%")
        return row, notes
    except Exception as e:
        notes.append(f"kickstarter_atom: ERR {e}")
        return {"date": we, "error": str(e)}, notes


def kickstarter_points_from_history(
    history_path: Path, *, field: str
) -> list[dict[str, float]]:
    pts = [
        {"date": str(r["date"]), "value": float(r.get(field) or 0)}
        for r in _load_jsonl(history_path)
        if r.get("date") and r.get(field) is not None and "error" not in r
    ]
    pts.sort(key=lambda p: p["date"])
    return pts
