#!/usr/bin/env python3
"""Pull site icons for providers in config/provider_domains.json.

For each provider without a logo in config/provider_logos.json, fetch its
homepage, collect declared icons (apple-touch-icon, <link rel=icon>, favicon,
Google's favicon service as last resort) and keep the largest raster as
assets/provider_logos/<slug>.png. Writes a review report; only touches
config/provider_logos.json with --apply (review the contact sheet first).

Requires Pillow + beautifulsoup4 (not in the pack venv; run with MosaicBotMain's
mosenv). SVG icons are rasterized with macOS ``qlmanage``.

Usage:
  python scripts/fetch_provider_logos.py                 # fetch + report + contact sheet
  python scripts/fetch_provider_logos.py --only "Kpler"  # one provider
  python scripts/fetch_provider_logos.py --apply         # also add reviewed results to the index
"""

from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageChops, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[1]
DOMAINS_PATH = ROOT / "config" / "provider_domains.json"
INDEX_PATH = ROOT / "config" / "provider_logos.json"
ASSET_DIR = ROOT / "assets" / "provider_logos"
REPORT_PATH = ROOT / "data" / "provider_logos_fetch_report.json"
SHEET_PATH = ROOT / "data" / "provider_logos_fetch_sheet.png"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Safari/605.1.15"
)
# UI tiles are 40x22 CSS px (80x44 on retina), so 48px icons still render crisply.
MIN_PX = 48
# Wikimedia rate-limits browser-looking UAs; its policy wants a descriptive one.
WIKI_UA = "StockthemesProviderLogos/0.1 (https://stockthemes.ai; logo lookup for data-provider registry)"
MAX_PX = 256


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.replace("&", "and").lower()).strip("-")


def _get(url: str, timeout: int = 12, ua: str = UA) -> Optional[requests.Response]:
    try:
        r = requests.get(url, headers={"User-Agent": ua}, timeout=timeout, allow_redirects=True)
        return r if r.ok and r.content else None
    except requests.RequestException:
        return None


def _svg_to_image(data: bytes) -> Optional[Image.Image]:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "icon.svg"
        src.write_bytes(data)
        subprocess.run(
            ["qlmanage", "-t", "-s", "512", "-o", tmp, str(src)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
        out = Path(tmp) / "icon.svg.png"
        if not out.is_file():
            return None
        im = Image.open(out)
        im.load()
        return im


def _load_image(data: bytes, content_type: str) -> Optional[Image.Image]:
    head = data[:200].lstrip().lower()
    if "svg" in content_type or head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in data[:2000]):
        return _svg_to_image(data)
    if head.startswith(b"<"):
        return None
    try:
        im = Image.open(io.BytesIO(data))
        if im.format == "ICO":
            sizes = sorted(im.info.get("sizes") or [im.size], key=lambda s: s[0] * s[1])
            im.size = sizes[-1]
        im.load()
        return im
    except Exception:
        return None


def _candidates(home: requests.Response) -> List[Tuple[str, str]]:
    base = home.url
    out: List[Tuple[int, str, str]] = []
    try:
        soup = BeautifulSoup(home.text, "html.parser")
    except Exception:
        soup = None
    if soup is not None:
        for link in soup.find_all("link", href=True):
            rel = " ".join(link.get("rel") or []).lower()
            if "icon" not in rel or "mask-icon" in rel:
                continue
            sizes = str(link.get("sizes") or "")
            m = re.search(r"(\d+)x\d+", sizes)
            px = int(m.group(1)) if m else (180 if "apple" in rel else 0)
            if "svg" in str(link.get("type") or "") or link["href"].lower().endswith(".svg"):
                px = max(px, 400)
            out.append((px, urljoin(base, link["href"]), f"link:{rel}"))
    out.sort(key=lambda t: -t[0])
    cands = [(u, src) for _, u, src in out]
    for path in ("/apple-touch-icon.png", "/favicon.ico"):
        cands.append((urljoin(base, path), f"default:{path}"))
    return cands


def _title(home: requests.Response) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", home.text or "", re.I | re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip()[:90] if m else ""


def _trim(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)
    # qlmanage renders SVGs onto an opaque canvas; crop solid borders too.
    bg = Image.new("RGBA", im.size, im.getpixel((0, 0)))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 24 else 0)
    bbox = diff.getbbox()
    if bbox and (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]) < im.size[0] * im.size[1] * 0.9:
        pad = max(2, (bbox[2] - bbox[0]) // 20)
        im = im.crop(
            (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(im.width, bbox[2] + pad), min(im.height, bbox[3] + pad))
        )
    im.thumbnail((MAX_PX, MAX_PX), Image.LANCZOS)
    return _backdrop_if_white(im)


def _backdrop_if_white(im: Image.Image) -> Image.Image:
    """White-only marks vanish on the white UI tile; bake in a dark rounded backdrop."""
    alpha = im.getchannel("A")
    if alpha.getextrema()[0] == 255:
        return im
    lum = im.convert("L")
    opaque = [l for l, a in zip(lum.getdata(), alpha.getdata()) if a > 128]
    if not opaque or sum(opaque) / len(opaque) < 225:
        return im
    pad = max(4, max(im.size) // 10)
    tile = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle([0, 0, tile.width - 1, tile.height - 1], radius=pad, fill="#1f2329")
    tile.paste(im, (pad, pad), im)
    return tile


def _visible(im: Image.Image) -> bool:
    """False for blank renders (e.g. a white SVG wordmark on qlmanage's white canvas)."""
    rgba = im.convert("RGBA")
    for color in ("white", "black"):
        bg = Image.new("RGBA", rgba.size, color)
        bg.alpha_composite(rgba)
        if ImageStat.Stat(bg.convert("L")).stddev[0] > 8:
            return True
    return False


def _header_logos(home: requests.Response, provider: str, domain: str) -> List[Tuple[str, str]]:
    """Site-logo <img> tags (usually a wordmark), skipping customer-logo carousels.

    An image counts only when it sits in <header>/<nav> or its src/alt names the company.
    """
    try:
        soup = BeautifulSoup(home.text, "html.parser")
    except Exception:
        return []
    tokens = [t for t in re.split(r"[^a-z0-9]+", f"{provider} {domain.split('.')[0]}".lower()) if len(t) >= 3]
    named, in_header = [], []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        if not src or src.startswith("data:"):
            continue
        attrs = " ".join([src, str(img.get("alt") or ""), " ".join(img.get("class") or []), str(img.get("id") or "")]).lower()
        if "logo" not in attrs:
            continue
        if any(t in attrs for t in tokens):
            named.append((urljoin(home.url, src), "header_logo"))
        elif img.find_parent(["header", "nav"]) is not None:
            in_header.append((urljoin(home.url, src), "header_logo"))
    return (named + in_header)[:4]


def _wikipedia_logo(page: str) -> Optional[Tuple[Image.Image, str]]:
    """Infobox ``logo`` file of an English Wikipedia article, rendered to PNG."""
    r = _get(
        "https://en.wikipedia.org/w/api.php?action=parse&prop=wikitext&section=0&format=json&redirects=1&page="
        + requests.utils.quote(page),
        ua=WIKI_UA,
    )
    if r is None:
        return None
    try:
        wikitext = r.json()["parse"]["wikitext"]["*"]
    except (ValueError, KeyError):
        return None
    m = re.search(r"\|\s*logo\s*=\s*(?:\[\[)?(?:File:|Image:)?([^\n|\]{}]+)", wikitext)
    if not m or not m.group(1).strip():
        return None
    url = "https://en.wikipedia.org/wiki/Special:FilePath/" + requests.utils.quote(m.group(1).strip()) + "?width=500"
    img = _get(url, ua=WIKI_UA)
    im = _load_image(img.content, img.headers.get("content-type", "")) if img is not None else None
    return (im, url) if im is not None and _visible(im) else None


def fetch_one(provider: str, domain: str, wiki_page: Optional[str] = None) -> Dict[str, Any]:
    rec: Dict[str, Any] = {"provider": provider, "domain": domain, "slug": slugify(provider)}
    if wiki_page:
        hit = _wikipedia_logo(wiki_page)
        if hit is not None:
            im, url = hit
            rec.update(final_url=f"https://en.wikipedia.org/wiki/{wiki_page}", title=wiki_page, icon_url=url,
                       icon_source="wikipedia", px=max(MIN_PX, min(im.size)), status="ok")
            _trim(im).save(ASSET_DIR / f"{rec['slug']}.png", optimize=True)
            rec["file"] = f"assets/provider_logos/{rec['slug']}.png"
            return rec
    home = _get(f"https://{domain}") or _get(f"https://www.{domain}")
    cands: List[Tuple[str, str]] = []
    if home is not None:
        rec["final_url"] = home.url
        rec["title"] = _title(home)
        cands = _candidates(home)
    else:
        rec["final_url"] = ""
        rec["title"] = ""
    cands.append((f"https://www.google.com/s2/favicons?domain={domain}&sz=256", "google_s2"))

    best: Optional[Tuple[int, Image.Image, str, str]] = None
    seen = set()
    for url, src in cands:
        if url in seen:
            continue
        seen.add(url)
        r = _get(url, timeout=10)
        if r is None:
            continue
        im = _load_image(r.content, r.headers.get("content-type", ""))
        if im is None or not _visible(im):
            continue
        px = min(im.size)
        if best is None or px > best[0]:
            best = (px, im, url, src)
        if px >= 180:
            break

    if (best is None or best[0] < MIN_PX) and home is not None:
        for url, src in _header_logos(home, provider, domain):
            r = _get(url, timeout=10)
            im = _load_image(r.content, r.headers.get("content-type", "")) if r is not None else None
            # Wordmarks are wide and short: judge by width, not the short side.
            if im is not None and im.size[0] >= 120 and im.size[1] >= 16 and _visible(im):
                best = (max(MIN_PX, min(im.size)), im, url, src)
                break

    if best is None:
        rec["status"] = "no_icon"
        return rec
    px, im, url, src = best
    rec.update(icon_url=url, icon_source=src, px=px, status="ok" if px >= MIN_PX else "low_res")
    out = _trim(im)
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    out.save(ASSET_DIR / f"{rec['slug']}.png", optimize=True)
    rec["file"] = f"assets/provider_logos/{rec['slug']}.png"
    return rec


def contact_sheet(recs: List[Dict[str, Any]], path: Path) -> None:
    cell_w, cell_h, cols = 220, 120, 8
    rows = (len(recs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, max(rows, 1) * cell_h), "white")
    draw = ImageDraw.Draw(sheet)
    for i, rec in enumerate(recs):
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        if rec.get("file"):
            im = Image.open(ROOT / rec["file"]).convert("RGBA")
            im.thumbnail((cell_w - 20, cell_h - 40))
            sheet.paste(im, (x + (cell_w - im.width) // 2, y + 8), im)
        label = f"{i + 1}. {rec['provider'][:24]}"
        if rec.get("status") != "ok":
            label += f" [{rec.get('status')}]"
        draw.text((x + 6, y + cell_h - 28), label, fill="black")
        draw.text((x + 6, y + cell_h - 15), f"{rec.get('px', 0)}px {rec['domain'][:22]}", fill="gray")
        draw.rectangle([x, y, x + cell_w - 1, y + cell_h - 1], outline="#ddd")
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def apply_to_index(recs: List[Dict[str, Any]], aliases: Dict[str, str]) -> int:
    doc = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    base = doc["base_url"].rstrip("/")
    added = 0
    for rec in recs:
        if rec.get("status") != "ok":
            continue
        doc["providers"][rec["provider"]] = {
            "slug": rec["slug"],
            "file": rec["file"],
            "url": f"{base}/{rec['slug']}.png",
            "source": "site_icon",
            "domain": rec["domain"],
        }
        added += 1
    for alias, target in aliases.items():
        if target in doc["providers"]:
            doc["aliases"][alias] = target
    doc["providers"] = dict(sorted(doc["providers"].items(), key=lambda kv: kv[0].lower()))
    doc["aliases"] = dict(sorted(doc["aliases"].items(), key=lambda kv: kv[0].lower()))
    INDEX_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return added


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", action="append", default=[], help="Provider name (repeatable)")
    ap.add_argument("--force", action="store_true", help="Refetch providers that already have a logo")
    ap.add_argument("--skip", action="append", default=[], help="Provider to leave out of --apply (repeatable)")
    ap.add_argument("--apply", action="store_true", help="Add ok results from the last report to the index")
    args = ap.parse_args()

    cfg = json.loads(DOMAINS_PATH.read_text(encoding="utf-8"))
    index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))

    if args.apply:
        recs = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        recs = [r for r in recs if r["provider"] not in set(args.skip)]
        print(f"added {apply_to_index(recs, cfg.get('aliases') or {})} providers to {INDEX_PATH.name}")
        return 0

    todo = {
        p: d
        for p, d in (cfg.get("domains") or {}).items()
        if (args.force or p not in index["providers"]) and (not args.only or p in args.only)
    }
    wiki = cfg.get("wikipedia") or {}
    print(f"fetching {len(todo)} providers…", flush=True)
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        recs = list(
            pool.map(
                lambda kv: fetch_one(kv[0], kv[1], wiki.get(kv[0])),
                sorted(todo.items(), key=lambda kv: kv[0].lower()),
            )
        )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(recs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    contact_sheet(recs, SHEET_PATH)
    by_status: Dict[str, int] = {}
    for r in recs:
        by_status[r.get("status", "?")] = by_status.get(r.get("status", "?"), 0) + 1
    print(f"status: {by_status}")
    print(f"report -> {REPORT_PATH}\nsheet  -> {SHEET_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
