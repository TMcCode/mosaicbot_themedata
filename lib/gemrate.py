"""GemRate PSA card-grading volume & monthly eBay Pokemon GMV scraper.

Cloudflare blocks plain urllib on GemRate. Headless Chrome ``--dump-dom``
renders both pages cleanly and exposes full embedded JSON datasets:
  1. ``https://www.gemrate.com/`` -> ``var datasets``:
     - ``mdf``: complete monthly PSA total cards graded (69+ months, 2021-03+)
     - ``category_df``: trailing-30d PSA grading volume by category (TCG vs. sports),
       appended weekly to local/R2 JSONL history
  2. ``https://www.gemrate.com/sales-trends-pokemon`` -> ``var RowData``:
     - Monthly eBay dollar sales volume across 1,000+ Pokemon characters (2025-01+)
     - Blue-chip Top-5 character share % (Charizard, Pikachu, Gengar, Mew, Umbreon)

  3. ``https://www.gemrate.com/<month>-<year>-recap`` -> monthly grading recap text:
     cards graded per grader (PSA, CGC, Beckett, SGC, TAG). Parsed from the headline
     bullets, appended to a JSONL history (one row per completed month), backfilled
     from Jan 2024. Publishes all-grader total, non-PSA volume and PSA share.

Soft-fails gracefully if Chrome is unavailable while preserving prior JSONL history.
"""

from __future__ import annotations

import calendar
import html as _html
import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from lib import stockx

_MONTH_NUM: dict[str, int] = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

_TOP5_POKEMON = frozenset({"charizard", "pikachu", "gengar", "mew", "umbreon"})


def _week_ending_sunday(d: date | None = None) -> str:
    d = d or datetime.now(timezone.utc).date()
    return (d + timedelta(days=(6 - d.weekday()))).isoformat()


def _dump_dom(url: str, *, chrome: str, virtual_time_ms: int = 12000) -> str:
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        f"--virtual-time-budget={int(virtual_time_ms)}",
        f"--user-agent={stockx.UA}",
        "--dump-dom",
        url,
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=max(50, virtual_time_ms // 1000 + 30),
    )
    return proc.stdout or ""


def _parse_month_label(label: str) -> str | None:
    """Parse 'Mar 2021' -> '2021-03-01'."""
    parts = str(label or "").strip().split()
    if len(parts) != 2:
        return None
    m = _MONTH_NUM.get(parts[0][:3].lower())
    try:
        y = int(parts[1])
    except ValueError:
        return None
    if not m or y < 2015 or y > 2040:
        return None
    return f"{y:04d}-{m:02d}-01"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def _upsert_jsonl_by_date(path: Path, row: dict[str, Any]) -> None:
    rows = _load_jsonl(path)
    d = str(row.get("date") or "")
    out = [r for r in rows if str(r.get("date") or "") != d]
    out.append(row)
    out.sort(key=lambda r: str(r.get("date") or ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in out),
        encoding="utf-8",
    )


def _decode_embedded_json(raw: str) -> Any:
    return json.loads(raw.replace('\\"', '"').replace("\\\\", "\\"))


def scrape_gemrate_bundle(
    tcg_history_path: Path,
) -> tuple[dict[str, list[dict[str, float]]], list[str]]:
    """Scrape GemRate homepage + eBay Pokemon sales trends.

    Returns ``(series_by_key, notes)``.
    """
    notes: list[str] = []
    out: dict[str, list[dict[str, float]]] = {}
    chrome = stockx.find_chrome()
    today = datetime.now(timezone.utc).date()
    cur_month = f"{today.year:04d}-{today.month:02d}-01"
    we = _week_ending_sunday(today)

    if chrome:
        # 1. Homepage: monthly PSA grading volume (mdf) + trailing-30d TCG category share
        try:
            html = _dump_dom("https://www.gemrate.com/", chrome=chrome)
            m_ds = re.search(r"var datasets\s*=\s*\{", html)
            if m_ds:
                block = html[m_ds.start() : m_ds.start() + 650000]
                m_mdf = re.search(r"mdf:\s*JSON\.parse\('(.*?)'\)", block)
                if m_mdf:
                    arr = _decode_embedded_json(m_mdf.group(1))
                    pts: list[dict[str, float]] = []
                    for r in arr:
                        d = _parse_month_label(r.get("month") or "")
                        v = r.get("diff_1")
                        # Drop current incomplete calendar month so YoY/latest aren't clipped
                        if d and d < cur_month and v is not None and float(v) > 0:
                            pts.append({"date": d, "value": round(float(v), 0)})
                    pts.sort(key=lambda p: p["date"])
                    out["psa_monthly_grades"] = pts
                    notes.append(f"gemrate: psa_monthly_grades n={len(pts)}")

                m_cat = re.search(r"category_df:\s*JSON\.parse\('(.*?)'\)", block)
                if m_cat:
                    cats = _decode_embedded_json(m_cat.group(1))
                    tcg_30 = 0.0
                    tot_30 = 0.0
                    for r in cats:
                        val = float(r.get("diff_30") or 0.0)
                        if val > 0:
                            tot_30 += val
                            if str(r.get("category") or "").strip().lower() == "tcg":
                                tcg_30 += val
                    if tcg_30 > 0 and tot_30 > 0:
                        row = {
                            "date": we,
                            "fetched_at": datetime.now(timezone.utc).isoformat(),
                            "psa_tcg_30d_grades": round(tcg_30, 0),
                            "psa_total_30d_grades": round(tot_30, 0),
                            "psa_tcg_share_pct": round(100.0 * tcg_30 / tot_30, 2),
                        }
                        _upsert_jsonl_by_date(tcg_history_path, row)
                        notes.append(
                            f"gemrate: tcg_30d={int(tcg_30):,} ({row['psa_tcg_share_pct']}% of PSA)"
                        )
        except Exception as e:
            notes.append(f"gemrate home: ERR {e}")

        # 2. eBay Pokemon monthly dollar sales volume
        try:
            html_pk = _dump_dom("https://www.gemrate.com/sales-trends-pokemon", chrome=chrome)
            m_rd = re.search(r"var RowData\s*=\s*(\[.*?\]);", html_pk, re.S)
            if m_rd:
                rows = json.loads(m_rd.group(1))
                if rows:
                    month_cols = [
                        k for k in rows[0].keys() if re.match(r"^[a-z]{3}_20\d\d$", k)
                    ]
                    gmv_pts: list[dict[str, float]] = []
                    top5_pts: list[dict[str, float]] = []
                    for col in month_cols:
                        mon_s, yr_s = col.split("_")
                        mn = _MONTH_NUM.get(mon_s)
                        if not mn:
                            continue
                        d = f"{int(yr_s):04d}-{mn:02d}-01"
                        if d >= cur_month:
                            continue
                        tot = 0.0
                        top5 = 0.0
                        for r in rows:
                            v = float(r.get(col) or 0.0)
                            if v <= 0:
                                continue
                            tot += v
                            name = str(
                                r.get("name") or r.get("character") or r.get("player") or ""
                            ).strip().lower()
                            if name in _TOP5_POKEMON:
                                top5 += v
                        if tot > 0:
                            gmv_pts.append({"date": d, "value": round(tot / 1e6, 2)})
                            if top5 > 0:
                                top5_pts.append(
                                    {"date": d, "value": round(100.0 * top5 / tot, 2)}
                                )
                    gmv_pts.sort(key=lambda p: p["date"])
                    top5_pts.sort(key=lambda p: p["date"])
                    out["ebay_pokemon_monthly_gmv"] = gmv_pts
                    if top5_pts:
                        out["ebay_pokemon_top5_share_pct"] = top5_pts
                    notes.append(
                        f"gemrate: ebay_pokemon_gmv n={len(gmv_pts)} rows={len(rows)}"
                    )
        except Exception as e:
            notes.append(f"gemrate pokemon sales: ERR {e}")
    else:
        notes.append("gemrate: Chrome not found (using cached weekly TCG history only)")

    # Hydrate weekly TCG grading history series from JSONL
    hist = _load_jsonl(tcg_history_path)
    out["psa_tcg_30d_grades"] = [
        {"date": str(r["date"]), "value": float(r["psa_tcg_30d_grades"])}
        for r in hist
        if r.get("date") and r.get("psa_tcg_30d_grades") is not None
    ]
    out["psa_tcg_share_pct"] = [
        {"date": str(r["date"]), "value": float(r["psa_tcg_share_pct"])}
        for r in hist
        if r.get("date") and r.get("psa_tcg_share_pct") is not None
    ]
    return out, notes


# ---------------------------------------------------------------------------
# Monthly grading recap (all graders)
# ---------------------------------------------------------------------------

RECAP_GRADERS = ("PSA", "CGC", "Beckett", "SGC", "TAG")
# SGC/CGC/Beckett/PSA are in every recap since Jan 2024; TAG only appears later
# (tiny), so it is optional. A month missing any REQUIRED grader is stored but not
# published (publishing a partial total would understate volume and skew PSA share).
RECAP_REQUIRED = ("PSA", "CGC", "Beckett", "SGC")
RECAP_START = (2024, 1)

_GRADER_RE = re.compile(
    r"\b(PSA|CGC|Beckett|SGC|TAG)\b[\s*]*graded\s+([\d.,]+)\s*([mk])\b"
)


def recap_slug(year: int, month: int) -> str:
    return f"{calendar.month_name[month].lower()}-{year}-recap"


def _html_to_text(html: str) -> str:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", _html.unescape(t)).strip()


def parse_recap_text(text: str) -> dict[str, Any] | None:
    """Parse per-grader cards graded from a recap page's headline bullets.

    Wording varies month to month, so only the stable ``<GRADER> graded <n>[mk]``
    phrase inside the headline block (before the first ``Grading Summary``) is used.
    Returns ``{"counts": {grader: int}, "complete": bool}`` or ``None`` when the page
    has no recap headline (not published yet / error page).
    """
    i = text.find("Grading Recap Published")
    if i < 0:
        return None
    j = text.find("Grading Summary", i)
    head = text[i : j if j > 0 else i + 3000]
    counts: dict[str, int] = {}
    for m in _GRADER_RE.finditer(head):
        g = m.group(1)
        if g in counts:
            continue  # first mention is the headline figure
        try:
            n = float(m.group(2).replace(",", ""))
        except ValueError:
            continue
        counts[g] = int(round(n * (1_000_000 if m.group(3) == "m" else 1_000), -3))
    if not counts:
        return None
    complete = all(g in counts for g in RECAP_REQUIRED) and "not included" not in head
    return {"counts": counts, "complete": complete}


def _recap_rows_to_series(
    rows: list[dict[str, Any]],
) -> dict[str, list[dict[str, float]]]:
    total: list[dict[str, float]] = []
    non_psa: list[dict[str, float]] = []
    share: list[dict[str, float]] = []
    for r in sorted(rows, key=lambda r: str(r.get("date") or "")):
        if not r.get("complete") or not r.get("date"):
            continue
        counts = {g: int(r.get(g.lower()) or 0) for g in RECAP_GRADERS}
        tot = sum(counts.values())
        if tot <= 0 or counts["PSA"] <= 0:
            continue
        d = str(r["date"])
        total.append({"date": d, "value": float(tot)})
        non_psa.append({"date": d, "value": float(tot - counts["PSA"])})
        share.append({"date": d, "value": round(100.0 * counts["PSA"] / tot, 2)})
    return {
        "grading_total_all_graders": total,
        "grading_non_psa_volume": non_psa,
        "psa_share_of_grading_pct": share,
    }


def scrape_recap_bundle(
    history_path: Path,
    *,
    start: tuple[int, int] = RECAP_START,
    refetch_recent: int = 2,
) -> tuple[dict[str, list[dict[str, float]]], list[str]]:
    """Append monthly all-grader recap rows to ``history_path`` and build series.

    Fetches only months missing from history (plus the last ``refetch_recent``
    completed months, in case GemRate revises them). A month whose recap page is not
    up yet is simply retried next run. Soft-fails without Chrome (cached history only).
    """
    notes: list[str] = []
    today = datetime.now(timezone.utc).date()
    last_y, last_m = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    months: list[tuple[int, int]] = []
    y, m = start
    while (y, m) <= (last_y, last_m):
        months.append((y, m))
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)

    have = {str(r.get("date")) for r in _load_jsonl(history_path)}
    recent = {f"{yy:04d}-{mm:02d}-01" for yy, mm in months[-max(refetch_recent, 0) :]}
    todo = [(yy, mm) for yy, mm in months if f"{yy:04d}-{mm:02d}-01" not in have or f"{yy:04d}-{mm:02d}-01" in recent]

    chrome = stockx.find_chrome() if todo else None
    if todo and not chrome:
        notes.append("gemrate recap: Chrome not found (using cached history only)")
    elif todo:
        ok = bad = 0
        for yy, mm in todo:
            d = f"{yy:04d}-{mm:02d}-01"
            try:
                html = _dump_dom(
                    f"https://www.gemrate.com/{recap_slug(yy, mm)}",
                    chrome=chrome,
                    virtual_time_ms=5000,
                )
                parsed = parse_recap_text(_html_to_text(html))
            except Exception as e:  # network / chrome hiccup: retry next run
                notes.append(f"gemrate recap {d}: ERR {e}")
                continue
            if not parsed:
                bad += 1  # not published yet (or unparseable); retried next run
                continue
            row: dict[str, Any] = {
                "date": d,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "complete": parsed["complete"],
            }
            for g, n in parsed["counts"].items():
                row[g.lower()] = n
            _upsert_jsonl_by_date(history_path, row)
            ok += 1
        notes.append(f"gemrate recap: fetched ok={ok} unavailable={bad} of {len(todo)}")

    rows = _load_jsonl(history_path)
    out = _recap_rows_to_series(rows)
    notes.append(
        "gemrate recap: "
        + ", ".join(f"{k} n={len(v)}" for k, v in out.items())
        + f" (rows={len(rows)}, incomplete={sum(1 for r in rows if not r.get('complete'))})"
    )
    return out, notes
