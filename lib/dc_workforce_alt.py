"""Alt fetchers for the data-center workforce training pack.

Student starts from UTI / Lincoln earnings calls, IPEDS completions,
OEWS occupation stock and wages, College Scorecard campus enrollment,
and half-year revenue for August-fiscal Hong Kong education operators.
"""

from __future__ import annotations

import csv
import io
import re
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from lib import fmp as fmplib

UA = "Mozilla/5.0 (compatible; mosaicbot_themedata/0.1; +dc_workforce)"
_ROOT = Path(__file__).resolve().parents[1]
CACHE = _ROOT / "data" / "dc_workforce" / "cache"

IPEDS_CIPS = {
    "46.0302": "electrician",
    "47.0201": "hvac",
}
OEWS_OCC = {
    "47-2111": "electrician",
    "49-9021": "hvac",
}
SCORECARD_RAW = (
    "https://ed-public-download.scorecard.network/downloads/"
    "College_Scorecard_Raw_Data_11022026.zip"
)


def _get(url: str, *, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _cache_bytes(name: str, url: str, *, max_age_s: float = 14 * 86400) -> bytes:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / name
    if path.exists() and (time.time() - path.stat().st_mtime) < max_age_s:
        return path.read_bytes()
    data = _get(url, timeout=180)
    path.write_bytes(data)
    return data


def _num(raw: str | None) -> float | None:
    if raw is None:
        return None
    s = str(raw).strip().replace(",", "")
    if not s or s in {".", "-", "NA", "PrivacySuppressed", "**"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\u00a0", " "))


def _lead(text: str, start: int, end: int, pad: int = 90) -> str:
    """Text leading into a figure, plus the match itself. Ignore the next sentence."""
    return text[max(0, start - pad) : end]


def _is_guidance(ctx: str) -> bool:
    return bool(
        re.search(
            r"\b(expect(?:ed|s|ing)?|guidance|outlook|forecast|anticipat\w*|"
            r"range between|between\s+[\d,]+|to be between)\b",
            ctx,
            re.I,
        )
    )


def _is_full_year(ctx: str, *, counts: bool = False) -> bool:
    pat = r"full[- ]year|for the year|fiscal year|for fiscal|first half|nine months"
    if not counts:
        pat += r"|year-to-date"
    return bool(re.search(pat, ctx, re.I))


def _is_pct_range(text: str, end: int) -> bool:
    return bool(re.match(r"\s*(?:%?\s*)?(?:to|-|–)\s*[\d.]+\s*%", text[end : end + 16]))


def parse_uti_quarter_starts(text: str, quarter: int | None = None) -> float | None:
    """Quarterly UTI new-student starts; skip full-year totals and guidance."""
    del quarter
    text = _norm(text)
    pats = [
        r"total new student starts increased\s+[\d.]+%\s+to\s+([\d,]+)",
        r"new student starts increased\s+[\d.]+%\s+year[- ]+over[- ]+year to\s+([\d,]+)",
        r"new student starts increased\s+[\d.]+%\s+to\s+([\d,]+)",
        r"new student starts grew\s+[\d.]+%\s+to\s+([\d,]+)",
        r"new student starts were\s+([\d,]+)",
        r"(?:we had|delivered)\s+([\d,]+)\s+(?:total\s+)?(?:new student )?starts",
        r"total starts(?: for the quarter)? were\s+([\d,]+)",
        r"total new student starts were\s+([\d,]+)",
        r"([\d,]+)\s+new students began school",
        r"started\s+([\d,]+)\s+new students",
        r"new student starts in the fourth quarter increased[\d.%\s\w,-]{0,80}?for a total of\s+([\d,]+)",
    ]
    cands: list[tuple[int, float]] = []
    for rank, pat in enumerate(pats):
        for m in re.finditer(pat, text, re.I):
            val = _num(m.group(1))
            if val is None or val < 1000 or val > 16000:
                continue
            ctx = _lead(text, m.start(), m.end())
            if _is_guidance(ctx) or _is_full_year(ctx, counts=True):
                continue
            if re.search(r"\bdivision\b", ctx, re.I) and val < 4000:
                continue
            cands.append((rank, val))
    if not cands:
        return None
    cands.sort()
    return cands[0][1]


def parse_uti_avg_students(text: str, quarter: int | None = None) -> float | None:
    del quarter
    text = _norm(text)
    pats = [
        r"total average full-time active students grew\s+[\d.]+%\s+"
        r"(?:year[- ]+over[- ]+year\s+)?to\s+([\d,]+)",
        r"average full-time active students(?: increased| grew| rose)"
        r".{0,40}?to\s+([\d,]+)",
        r"average student enrollment for the .{0,20} quarter.{0,40}?([\d,]+)",
        r"ended the quarter with about\s+([\d,]+)\s+students",
    ]
    for pat in pats:
        for m in re.finditer(pat, text, re.I):
            val = _num(m.group(1))
            if val is None or val < 8000 or val > 40000:
                continue
            ctx = _lead(text, m.start(), m.end(), pad=60)
            if _is_guidance(ctx) or _is_full_year(ctx, counts=True):
                continue
            if re.search(r"\bdivision\b", ctx, re.I):
                continue
            return val
    return None


def parse_linc_quarter_starts(text: str, quarter: int | None = None) -> float | None:
    del quarter
    text = _norm(text)
    pats = [
        r"starts for the quarter were approximately\s+([\d,]+)",
        r"student starts for the quarter (?:were|came in) approximately\s+([\d,]+)",
        r"student starts for the quarter were approximately\s+([\d,]+)",
        r"enrolled\s+(?:nearly |approximately |about |over |more than )?([\d,]+)\s+"
        r"(?:new )?students",
        r"(?:more than|over|nearly|approximately)\s+([\d,]+)\s+new students starting",
        r"welcomed\s+(?:nearly |approximately |about |over |more than )?([\d,]+)\s+"
        r"new students",
        r"([\d,]+)\s+new students start(?:ed)? at Lincoln",
        r"student starts for the (?:third|fourth|first|second) quarter continued "
        r".{0,40}?approximately\s+([\d,]+)",
    ]
    for pat in pats:
        for m in re.finditer(pat, text, re.I):
            val = _num(m.group(1))
            if val is None or val < 2000 or val > 12000:
                continue
            ctx = _lead(text, m.start(), m.end(), pad=70)
            if _is_guidance(ctx) or _is_full_year(ctx, counts=True):
                continue
            if re.search(r"East Point", ctx, re.I):
                continue
            return val
    return None


def _signed_pct(val: float, ctx: str) -> float:
    if re.search(r"decreas|declin|fell|down", ctx, re.I):
        return -abs(val)
    return val


_QWORDS = {1: "first", 2: "second", 3: "third", 4: "fourth"}


def parse_linc_start_growth(text: str, quarter: int | None = None) -> float | None:
    text = _norm(text)
    scored: list[tuple[int, float]] = []
    pats = [
        (
            0,
            r"student starts increased\s+(?:approximately |about |nearly )?([\d.]+)\s*%"
            r"(?:\s+during the quarter|\s+in the quarter)?",
        ),
        (
            1,
            r"(?:third|fourth|first|second) quarter student start growth of\s+"
            r"(?:nearly |approximately |about )?([\d.]+)\s*%",
        ),
        (
            1,
            r"start growth for the quarter was(?: an impressive)?\s+([\d.]+)\s*%",
        ),
        (
            2,
            r"generating a\s+([\d.]+)\s*% increase over the prior year",
        ),
        (
            3,
            r"overall student starts grew\s+(?:an impressive |nearly |approximately )?"
            r"([\d.]+)\s*%",
        ),
        (
            4,
            r"student start growth of\s+(?:nearly |approximately |about )?([\d.]+)\s*%",
        ),
        (
            5,
            r"([\d.]+)\s*% student start growth",
        ),
        (
            6,
            r"student starts grew\s+(?:nearly |approximately |about |an impressive )?"
            r"([\d.]+)\s*%",
        ),
        (
            7,
            r"starts increasing by\s+([\d.]+)\s*%",
        ),
        (
            8,
            r"students start growth during the .{0,20} quarter surpassed\s+([\d.]+)\s*%",
        ),
    ]
    other_q = []
    if quarter in _QWORDS:
        other_q = [w for q, w in _QWORDS.items() if q != quarter]
    for rank, pat in pats:
        for m in re.finditer(pat, text, re.I):
            val = _num(m.group(1))
            if val is None or val > 80:
                continue
            if _is_pct_range(text, m.end()):
                continue
            ctx = _lead(text, m.start(), m.end(), pad=90)
            near = _lead(text, m.start(), m.end(), pad=28)
            if _is_guidance(ctx) or _is_full_year(ctx):
                continue
            if re.search(
                r"organic|same[- ]campus|first quarter of this year|"
                r"prior year quarter|guidance of",
                ctx,
                re.I,
            ):
                continue
            if re.search(r"after realizing", near, re.I):
                continue
            cur = _QWORDS.get(quarter or 0, "")
            match_txt = m.group(0)
            if (
                other_q
                and re.search(
                    r"during (?:our |the )?(?:" + "|".join(other_q) + r") quarter",
                    ctx,
                    re.I,
                )
                and not (cur and re.search(rf"\b{cur} quarter\b", match_txt, re.I))
            ):
                continue
            scored.append((rank, _signed_pct(val, ctx)))
    if not scored:
        return None
    scored.sort()
    return scored[0][1]


def parse_linc_avg_population_growth(
    text: str, quarter: int | None = None
) -> float | None:
    del quarter
    text = _norm(text)
    pats = [
        r"([\d.]+)\s*% (?:growth|increase) in (?:our )?average student population",
        r"average student population(?: grew| increased| rose)(?: by)?"
        r"(?: nearly| approximately| about)?\s+([\d.]+)\s*%",
        r"([\d.]+)\s*% increase in average student population",
        r"growth in (?:our )?average student population of\s+([\d.]+)\s*%",
        r"average student population, up\s+([\d.]+)\s*%",
    ]
    for pat in pats:
        for m in re.finditer(pat, text, re.I):
            val = _num(m.group(1))
            if val is None or val > 80:
                continue
            ctx = _lead(text, m.start(), m.end())
            if _is_guidance(ctx) or re.search(r"quarter[- ]over[- ]quarter", ctx, re.I):
                continue
            return _signed_pct(val, ctx)
    return None


def fetch_transcript_metrics(
    symbol: str,
    parsers: dict[str, Any],
    *,
    limit: int = 40,
    sleep_s: float = 0.08,
) -> dict[str, list[dict[str, Any]]]:
    """Parse several metrics from each call so transcripts are fetched once."""
    dates = fmplib.list_transcript_dates(symbol)[: max(int(limit), 1)]
    buckets: dict[str, dict[str, float]] = {k: {} for k in parsers}
    for row in dates:
        year = int(row.get("fiscalYear") or row.get("year") or 0)
        quarter = int(row.get("quarter") or 0)
        if not year or not quarter:
            continue
        tr = fmplib.fetch_transcript(symbol, year=year, quarter=quarter)
        if sleep_s:
            time.sleep(sleep_s)
        if not tr:
            continue
        text = str(tr.get("content") or "")
        call_d = str(row.get("date") or tr.get("date") or "")[:10]
        if not call_d:
            continue
        period = fmplib.transcript_period_end(call_d)
        for name, parser in parsers.items():
            try:
                val = parser(text, quarter=quarter)
            except TypeError:
                val = parser(text)
            if val is None:
                continue
            buckets[name][period] = float(val)
    return {
        name: [{"date": d, "value": pts[d]} for d in sorted(pts)]
        for name, pts in buckets.items()
    }


def fetch_transcript_metric_points(
    symbol: str,
    parser,
    *,
    limit: int = 40,
    sleep_s: float = 0.08,
) -> list[dict[str, Any]]:
    return fetch_transcript_metrics(
        symbol, {"metric": parser}, limit=limit, sleep_s=sleep_s
    )["metric"]


def _ipeds_completions_zip(year: int) -> bytes | None:
    """Current NCES complete-data-files first; older vintages stay on datacenter."""
    urls = (
        (
            f"ipeds_C{year}_A.zip",
            f"https://nces.ed.gov/ipeds/complete-data-files/C{year}_A.zip",
        ),
        (
            f"ipeds_C{year}_A_legacy.zip",
            f"https://nces.ed.gov/ipeds/datacenter/data/C{year}_A.zip",
        ),
    )
    for name, url in urls:
        try:
            blob = _cache_bytes(name, url, max_age_s=60 * 86400)
        except Exception:
            continue
        if blob[:2] == b"PK":
            return blob
        path = CACHE / name
        if path.exists():
            path.unlink()
    return None


def fetch_ipeds_completions(
    cip: str,
    *,
    start_year: int = 2015,
    end_year: int | None = None,
) -> list[dict[str, Any]]:
    """National first-major awards for one 6-digit CIP. Date = June 30 of file year."""
    from datetime import datetime, timezone

    pts: list[dict[str, Any]] = []
    cip = str(cip).strip()
    last = int(end_year or datetime.now(timezone.utc).year)
    for year in range(int(start_year), last + 1):
        blob = _ipeds_completions_zip(year)
        if blob is None:
            continue
        z = zipfile.ZipFile(io.BytesIO(blob))
        names = [
            n
            for n in z.namelist()
            if n.lower().endswith(".csv") and "_rv" not in n.lower()
        ]
        if not names:
            continue
        total = 0
        hit = False
        with z.open(names[0]) as fh:
            reader = csv.DictReader(
                io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")
            )
            for row in reader:
                if str(row.get("CIPCODE") or "").strip() != cip:
                    continue
                if str(row.get("MAJORNUM") or "").strip() != "1":
                    continue
                n = _num(row.get("CTOTALT"))
                if n is None:
                    continue
                total += int(n)
                hit = True
        if hit:
            pts.append({"date": f"{year:04d}-06-30", "value": float(total)})
    pts.sort(key=lambda p: p["date"])
    return pts


def _xlsx_rows(blob: bytes) -> tuple[list[str], list[tuple]]:
    z = zipfile.ZipFile(io.BytesIO(blob))
    xname = next(n for n in z.namelist() if n.lower().endswith(".xlsx"))
    wb = load_workbook(io.BytesIO(z.read(xname)), read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    it = ws.iter_rows(values_only=True)
    header = [str(c).strip() if c is not None else "" for c in next(it)]
    return header, list(it)


def fetch_oews_national(
    *,
    start_year: int = 2019,
    end_year: int | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """May OEWS national employment and annual mean wage for electrician / HVAC."""
    out: dict[str, list[dict[str, Any]]] = {
        "electrician_employment": [],
        "hvac_employment": [],
        "electrician_annual_wage": [],
        "hvac_annual_wage": [],
    }
    from datetime import datetime, timezone

    last = int(end_year or datetime.now(timezone.utc).year)
    for year in range(int(start_year), last + 1):
        yy = f"{year % 100:02d}"
        url = f"https://www.bls.gov/oes/special-requests/oesm{yy}nat.zip"
        try:
            blob = _cache_bytes(f"oesm{yy}nat.zip", url, max_age_s=30 * 86400)
        except Exception:
            continue
        if blob[:2] != b"PK":
            continue
        header, rows = _xlsx_rows(blob)
        idx = {h.upper(): i for i, h in enumerate(header)}
        occ_i = idx.get("OCC_CODE")
        emp_i = idx.get("TOT_EMP")
        wage_i = idx.get("A_MEAN")
        if occ_i is None or emp_i is None:
            continue
        for row in rows:
            occ = str(row[occ_i] or "").strip()
            kind = OEWS_OCC.get(occ)
            if not kind:
                continue
            emp = _num(row[emp_i])
            wage = _num(row[wage_i]) if wage_i is not None else None
            d = f"{year:04d}-05-01"
            if emp is not None:
                out[f"{kind}_employment"].append({"date": d, "value": emp})
            if wage is not None:
                out[f"{kind}_annual_wage"].append({"date": d, "value": wage})
    for key in out:
        out[key].sort(key=lambda p: p["date"])
    return out


def _is_uti_campus(name: str) -> bool:
    return "universal technical institute" in name.lower()


def _is_linc_campus(name: str) -> bool:
    n = name.lower()
    if "pike-lincoln" in n:
        return False
    return "lincoln technical institute" in n or "lincoln college of technology" in n


def fetch_scorecard_enrollment(
    *,
    start_year: int = 2016,
) -> dict[str, list[dict[str, Any]]]:
    """Sum fall undergraduate headcount across UTI and Lincoln campuses."""
    blob = _cache_bytes(
        "College_Scorecard_Raw_Data_11022026.zip",
        SCORECARD_RAW,
        max_age_s=30 * 86400,
    )
    z = zipfile.ZipFile(io.BytesIO(blob))
    uti: list[dict[str, Any]] = []
    linc: list[dict[str, Any]] = []
    for name in z.namelist():
        base = name.split("/")[-1]
        m = re.fullmatch(r"MERGED(\d{4})_(\d{2})_PP\.csv", base)
        if not m:
            continue
        year = int(m.group(1))
        if year < int(start_year):
            continue
        uti_sum = 0.0
        linc_sum = 0.0
        uti_n = linc_n = 0
        with z.open(name) as fh:
            reader = csv.DictReader(
                io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace")
            )
            for row in reader:
                inst = str(row.get("INSTNM") or row.get("instnm") or "")
                ugds = _num(row.get("UGDS") or row.get("ugds"))
                if ugds is None:
                    continue
                if _is_uti_campus(inst):
                    uti_sum += ugds
                    uti_n += 1
                elif _is_linc_campus(inst):
                    linc_sum += ugds
                    linc_n += 1
        d = f"{year:04d}-10-01"
        if uti_n:
            uti.append({"date": d, "value": uti_sum})
        if linc_n:
            linc.append({"date": d, "value": linc_sum})
    uti.sort(key=lambda p: p["date"])
    linc.sort(key=lambda p: p["date"])
    return {"uti": uti, "linc": linc}


def _income_rows(symbol: str, *, period: str, limit: int) -> list[dict[str, Any]]:
    rows = fmplib._get(
        "income-statement",
        {"symbol": str(symbol).upper(), "period": period, "limit": int(limit)},
    )
    if not isinstance(rows, list):
        raise RuntimeError(
            f"FMP income-statement unexpected for {symbol} {period}: {type(rows)}"
        )
    return [r for r in rows if isinstance(r, dict)]


def _rev_by_date(rows: list[dict[str, Any]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for row in rows:
        d = str(row.get("date") or "")[:10]
        rev = row.get("revenue")
        if not d or rev is None or rev == "":
            continue
        out[d] = float(rev)
    return out


def _feb_end(year: int) -> str:
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    return f"{year:04d}-02-29" if leap else f"{year:04d}-02-28"


def fetch_hk_aug_semiannual_revenue(
    symbol: str,
    *,
    limit: int = 40,
    scale: float = 1e9,
    to_usd: bool = True,
) -> list[dict[str, Any]]:
    """Half-year revenue for HK operators with an August fiscal year.

    FMP quarterly rows for 0839.HK / 1890.HK / 2001.HK repeat half of the
    reported first-half amount on the November and February labels. The
    February print doubled is the filed first-half revenue. Second-half
    revenue is annual revenue minus that first half, dated 31 August.
    """
    qrows = _income_rows(symbol, period="quarter", limit=limit)
    arows = _income_rows(symbol, period="annual", limit=max(20, int(limit)))
    q_by = _rev_by_date(qrows)
    a_by = _rev_by_date(arows)
    years = sorted(
        {
            int(d[:4])
            for d in q_by
            if d[5:7] == "02" and d[8:10] in ("28", "29")
        }
        | {
            int(d[:4])
            for d in a_by
            if d[5:7] == "08" and d[8:10] == "31"
        }
    )
    cny_pts: list[dict[str, Any]] = []
    for year in years:
        feb = _feb_end(year)
        feb_rev = q_by.get(feb)
        if feb_rev is None:
            feb_rev = q_by.get(f"{year:04d}-02-28") or q_by.get(f"{year:04d}-02-29")
            if feb_rev is not None:
                feb = f"{year:04d}-02-28" if f"{year:04d}-02-28" in q_by else f"{year:04d}-02-29"
        if feb_rev is None:
            continue
        nov = f"{year - 1:04d}-11-30"
        nov_rev = q_by.get(nov)
        if nov_rev is not None and abs(nov_rev - feb_rev) / max(abs(feb_rev), 1.0) <= 0.02:
            h1 = nov_rev + feb_rev
        elif nov_rev is None:
            # These three names currently split the half across Nov and Feb.
            h1 = 2.0 * feb_rev
        else:
            raise RuntimeError(
                f"{symbol} Feb {feb} revenue {feb_rev} does not match Nov {nov} {nov_rev}"
            )
        cny_pts.append({"date": feb, "value": h1})

        aug = f"{year:04d}-08-31"
        annual = a_by.get(aug)
        may = q_by.get(f"{year:04d}-05-31")
        aug_q = q_by.get(aug)
        h2 = None
        if annual is not None:
            h2 = annual - h1
        elif may is not None and aug_q is not None and abs(may - aug_q) / max(abs(aug_q), 1.0) <= 0.03:
            h2 = may + aug_q
        elif aug_q is not None and (may is None or aug_q > may * 1.5):
            h2 = aug_q
        if h2 is None:
            continue
        if h2 <= 0:
            raise RuntimeError(f"{symbol} {aug} second-half revenue non-positive ({h2})")
        cny_pts.append({"date": aug, "value": h2})

    ccy = fmplib._reported_currency(qrows or arows)
    rates = None
    if to_usd and ccy != "USD":
        from lib import fx_usd as fxl

        rates = fxl.latest_rates([ccy])

    pts: list[dict[str, Any]] = []
    for p in sorted(cny_pts, key=lambda r: r["date"]):
        val = float(p["value"])
        if to_usd and ccy != "USD":
            from lib import fx_usd as fxl

            val = fxl.to_usd(val, ccy, rates=rates)
        pts.append(
            {
                "date": p["date"],
                "value": round(val / scale, 4) if scale else round(val, 4),
            }
        )
    return pts
