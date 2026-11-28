"""US Courts Table F-2 — quarterly business bankruptcy filings.

Index: https://www.uscourts.gov/data-table-numbers/f-2
Each quarterly PDF is a 12-month rolling total ending on the quarter date.
We keep the national ``Total`` row's business ``All Chapters`` count (and
Chapter 11) as distress demand proxies for restructuring / forensic advisory.
"""

from __future__ import annotations

import re
import time
import urllib.error
import urllib.request
from io import BytesIO
from typing import Any

from pypdf import PdfReader

UA = "mosaicbot_themedata/0.1 (+us_courts_bankruptcy)"
INDEX_URL = "https://www.uscourts.gov/data-table-numbers/f-2"
BASE = "https://www.uscourts.gov"


def _get(url: str, *, retries: int = 4) -> bytes:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return resp.read()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.0 * (i + 1))
    assert last is not None
    raise RuntimeError(f"US Courts GET failed: {last}") from last


def _period_from_pdf_path(path: str) -> str | None:
    """Parse ``bf_f2_0930.2026.pdf`` / ``bf_f2_1231.2025.pdf`` → ISO date."""
    m = re.search(r"bf_f2[_-]?(?:0)?(\d{2})(\d{2})[._-](20\d{2})", path, re.I)
    if not m:
        return None
    mo, day, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if mo < 1 or mo > 12 or day < 1 or day > 31:
        return None
    return f"{year:04d}-{mo:02d}-{day:02d}"


def _pdf_urls(html: str) -> list[tuple[str, str]]:
    """Return [(period_end_iso, absolute_pdf_url), ...] newest first."""
    out: list[tuple[str, str]] = []
    for path in re.findall(
        r'href="(/sites/default/files/[^"]*bf_f2[^"]+\.pdf)"', html, re.I
    ):
        if re.search(r"f2\.1|f2_1|one.?month", path, re.I):
            continue
        pe = _period_from_pdf_path(path)
        if not pe:
            continue
        out.append((pe, BASE + path))
    seen: set[str] = set()
    uniq: list[tuple[str, str]] = []
    for pe, url in out:
        if pe in seen:
            continue
        seen.add(pe)
        uniq.append((pe, url))
    uniq.sort(key=lambda x: x[0], reverse=True)
    return uniq


def _parse_total_row(text: str) -> tuple[float | None, float | None]:
    """Return (business_all_chapters, business_chapter_11) from Total row."""
    m = re.search(r"^Total\s+((?:[\d,]+(?:\s+|$)){10,})", text, re.M)
    if not m:
        return None, None
    nums = [float(x.replace(",", "")) for x in re.findall(r"[\d,]+", m.group(1))]
    # Layout: AllCh, Ch7, Ch11, Ch13, Other, BizAll, Biz7, Biz11, Biz13, BizOther, ...
    if len(nums) < 8:
        return None, None
    return nums[5], nums[7]


def quarterly_business_filings(
    *,
    start: str = "2016-01-01",
    max_pdfs: int = 40,
) -> tuple[list[dict[str, float]], list[dict[str, float]], dict[str, Any]]:
    """Return (business_all points, chapter11 points, meta)."""
    html = _get(INDEX_URL).decode("utf-8", errors="replace")
    urls = _pdf_urls(html)
    if not urls:
        raise RuntimeError("no F-2 PDF links on US Courts index")
    biz: dict[str, float] = {}
    ch11: dict[str, float] = {}
    used = 0
    for pe, url in urls[: max(4, int(max_pdfs))]:
        if pe < start[:10]:
            continue
        time.sleep(0.2)
        try:
            raw = _get(url)
            pages = PdfReader(BytesIO(raw)).pages
            text = "\n".join((p.extract_text() or "") for p in pages)
        except Exception:
            continue
        b, c = _parse_total_row(text)
        if b is None:
            continue
        biz[pe] = b
        if c is not None:
            ch11[pe] = c
        used += 1
    biz_pts = [{"date": d, "value": biz[d]} for d in sorted(biz)]
    ch11_pts = [{"date": d, "value": ch11[d]} for d in sorted(ch11)]
    meta = {
        "source": INDEX_URL,
        "pdfs_listed": len(urls),
        "prints_used": used,
        "latest": biz_pts[-1] if biz_pts else None,
        "note": "12-month rolling totals ending on the quarter date",
    }
    if not biz_pts:
        raise RuntimeError("no business bankruptcy points parsed from F-2 PDFs")
    return biz_pts, ch11_pts, meta
