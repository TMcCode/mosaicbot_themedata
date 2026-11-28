"""EDGAR earnings exhibits — utilization / headcount for specialist consultancies.

Parses Form 8-K Item 2.02 exhibits (and Exponent 10-Q MD&A) for the metrics
the thesis watches that FMP does not publish: utilization, billable headcount,
and CRA's officer / senior / junior pyramid.

Companies: HURN, FCN, CRAI, EXPO. Soft history from whatever EDGAR returns
today; append each new print.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from typing import Any, Callable

UA = "mosaicbot_themedata/0.1 (research; sec-edgar read-only)"
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
ARCHIVES = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{name}"
INDEX = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json"

CIKS = {
    "HURN": 1289848,
    "FCN": 887936,
    "CRAI": 1053706,
    "EXPO": 851520,
}


def _get_bytes(url: str, *, retries: int = 4) -> bytes:
    last: Exception | None = None
    for i in range(retries):
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept": "*/*"}
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return resp.read()
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.1 * (i + 1))
    assert last is not None
    raise RuntimeError(f"EDGAR GET failed {url}: {last}") from last


def _get_json(url: str) -> Any:
    return json.loads(_get_bytes(url).decode("utf-8"))


def _html_to_text(raw: bytes) -> str:
    t = raw.decode("utf-8", errors="replace")
    t = re.sub(r"(?is)<script.*?>.*?</script>", " ", t)
    t = re.sub(r"(?is)<style.*?>.*?</style>", " ", t)
    t = re.sub(r"(?i)</tr>", "\n", t)
    t = re.sub(r"(?i)</t[dh]>", " | ", t)
    t = re.sub(r"(?i)<br\s*/?>", "\n", t)
    t = re.sub(r"(?i)</p>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    for a, b in (
        ("&nbsp;", " "),
        ("&#160;", " "),
        ("&amp;", "&"),
        ("&#8217;", "'"),
        ("&#8220;", '"'),
        ("&#8221;", '"'),
        ("&uuml;", "u"),
        ("&Uuml;", "U"),
    ):
        t = t.replace(a, b)
    t = re.sub(r"&#\d+;", " ", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return t


def _acc_nodash(acc: str) -> str:
    return str(acc).replace("-", "")


_MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}


def _period_end_from_text(text: str) -> str | None:
    """Prefer the fiscal quarter end named in the exhibit over the filing date."""
    pats = [
        r"(?:three|nine|six)\s+months\s+ended\s+([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})",
        r"(?:quarter|period)\s+ended\s+([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})",
        r"as of\s+([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})",
        r"ended\s+([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})",
    ]
    for pat in pats:
        m = re.search(pat, text, re.I)
        if not m:
            continue
        mon = _MONTHS.get(m.group(1).lower())
        if not mon:
            continue
        try:
            return date(int(m.group(3)), mon, int(m.group(2))).isoformat()
        except ValueError:
            continue
    return None


def _calendar_quarter_bucket(iso: str) -> str:
    """Map a period-end (or nearby date) onto Mar/Jun/Sep/Dec.

    Early-in-month fiscal ends (CRA Oct 3, Exponent Jul 3) belong to the
    prior calendar quarter, not the quarter that contains that calendar month.
    """
    d = date.fromisoformat(str(iso)[:10])
    if (d.month, d.day) in {(3, 31), (6, 30), (9, 30), (12, 31)}:
        return d.isoformat()
    if d.month in (1, 4, 7, 10) and d.day <= 15:
        if d.month == 1:
            return date(d.year - 1, 12, 31).isoformat()
        if d.month == 4:
            return date(d.year, 3, 31).isoformat()
        if d.month == 7:
            return date(d.year, 6, 30).isoformat()
        return date(d.year, 9, 30).isoformat()
    if d.month <= 3:
        return date(d.year, 3, 31).isoformat()
    if d.month <= 6:
        return date(d.year, 6, 30).isoformat()
    if d.month <= 9:
        return date(d.year, 9, 30).isoformat()
    return date(d.year, 12, 31).isoformat()


def _normalize_table_text(text: str) -> str:
    """Collapse HTML-table debris so ``Label | $ a | b% | c`` is one line."""
    t = text.replace("\r", "\n")
    t = re.sub(r"[ \t]*\n[ \t]*\|", " |", t)
    t = re.sub(r"\|[ \t]*\n[ \t]*", "| ", t)
    t = re.sub(r"[ \t]*\n[ \t]*", " ", t)
    t = re.sub(r"\s+\|\s+", " | ", t)
    # Empty cells leave ``| |`` — collapse to a single separator.
    t = re.sub(r"(?:\s*\|\s*){2,}", " | ", t)
    t = re.sub(r" +", " ", t)
    return t


def _list_filings(cik: int, forms: tuple[str, ...]) -> list[dict[str, str]]:
    sub = _get_json(SUBMISSIONS.format(cik=cik))
    out: list[dict[str, str]] = []
    files = list((sub.get("filings") or {}).get("files") or [])
    payloads = [sub]
    for fmeta in files[:2]:
        name = fmeta.get("name")
        if not name:
            continue
        try:
            payloads.append(
                _get_json(f"https://data.sec.gov/submissions/{name}")
            )
        except Exception:
            continue
        time.sleep(0.15)
    for payload in payloads:
        rec = (payload.get("filings") or {}).get("recent") or payload
        forms_l = rec.get("form") or []
        for i, form in enumerate(forms_l):
            if form not in forms:
                continue
            items = ""
            if "items" in rec and i < len(rec["items"] or []):
                items = str(rec["items"][i] or "")
            if form.startswith("8-K") and "2.02" not in items:
                continue
            out.append(
                {
                    "form": form,
                    "filing_date": str(rec["filingDate"][i])[:10],
                    "report_date": str(
                        (rec.get("reportDate") or [""])[i] or ""
                    )[:10],
                    "accession": rec["accessionNumber"][i],
                    "primary": (rec.get("primaryDocument") or [""])[i] or "",
                }
            )
    # Dedup by accession, newest first.
    seen: set[str] = set()
    uniq: list[dict[str, str]] = []
    for row in sorted(out, key=lambda r: r["filing_date"], reverse=True):
        if row["accession"] in seen:
            continue
        seen.add(row["accession"])
        uniq.append(row)
    return uniq


def _pick_exhibit(cik: int, accession: str, prefer: re.Pattern[str]) -> str | None:
    acc = _acc_nodash(accession)
    idx = _get_json(INDEX.format(cik=cik, acc=acc))
    names = [
        it.get("name")
        for it in ((idx.get("directory") or {}).get("item") or [])
        if isinstance(it, dict)
    ]
    htmls = [
        n
        for n in names
        if n
        and str(n).lower().endswith((".htm", ".html"))
        and "index" not in str(n).lower()
    ]
    ranked = sorted(
        htmls,
        key=lambda n: (
            0 if prefer.search(str(n)) else 1,
            0 if re.search(r"991|ex99_1|exh_991|ex99d1", str(n), re.I) else 1,
            len(str(n)),
        ),
    )
    return ranked[0] if ranked else None


def _fetch_exhibit_text(
    cik: int, accession: str, prefer: re.Pattern[str]
) -> tuple[str, str]:
    name = _pick_exhibit(cik, accession, prefer)
    if not name:
        return "", ""
    url = ARCHIVES.format(cik=cik, acc=_acc_nodash(accession), name=name)
    return _html_to_text(_get_bytes(url)), name


def _num(s: str) -> float | None:
    try:
        return float(str(s).replace(",", "").replace("%", "").strip())
    except (TypeError, ValueError):
        return None


def _parse_hurn(text: str) -> dict[str, float]:
    out: dict[str, float] = {}
    flat = _normalize_table_text(text)
    m = re.search(
        r"Consulting capability[^\n.]{0,60}(?:increased|decreased|was)\s+"
        r"(?:to\s+)?([\d.]+)\s*%",
        flat,
        re.I,
    )
    if not m:
        m = re.search(
            r"Full-time billable consultant utilization rate[^\n.]{0,40}"
            r"(?:was|of)\s+([\d.]+)\s*%",
            flat,
            re.I,
        )
    if m:
        v = _num(m.group(1))
        if v is not None:
            out["consulting_utilization"] = v

    m = re.search(
        r"Digital capability[^\n.]{0,60}(?:increased|decreased|was)\s+"
        r"(?:to\s+)?([\d.]+)\s*%",
        flat,
        re.I,
    )
    if m:
        v = _num(m.group(1))
        if v is not None:
            out["digital_utilization"] = v

    m = re.search(
        r"number of revenue-generating professionals[^\n.]{0,160}?"
        r"(?:increased|decreased|slightly increased)\s+"
        r"(?:[\d.]+%\s+)?to\s+([\d,]+)",
        flat,
        re.I,
    )
    if m:
        v = _num(m.group(1))
        if v is not None and v > 100:
            out["revenue_generating_professionals"] = v

    m = re.search(
        r"number of Managed Services professionals\s+"
        r"(?:increased|decreased)\s+(?:[\d.]+%\s+)?to\s+([\d,]+)",
        flat,
        re.I,
    )
    if m:
        v = _num(m.group(1))
        if v is not None and v > 100:
            out["managed_services_professionals"] = v
    return out


def _parse_fcn(text: str) -> dict[str, float]:
    """Parse the three-months segment KPI table from FTI's 8-K exhibit."""
    out: dict[str, float] = {}
    flat = _normalize_table_text(text)
    # Slice the first quarterly KPI block after the operating-results header.
    start = flat.lower().find("operating results by business segment")
    window = flat[start:] if start >= 0 else flat
    m = re.search(
        r"Three Months Ended[^.|]{0,80}?20\d{2}(?P<q>.*?)"
        r"(?:Three Months Ended|Nine Months Ended|CONDENSED CONSOLIDATED)",
        window,
        re.I | re.S,
    )
    body = m.group("q") if m else window
    segments = {
        "corporate_finance": r"Corporate Finance(?:\s*&\s*Restructuring)?",
        "forensic_litigation": r"Forensic and Litigation Consulting",
        "economic": r"Economic Consulting",
    }
    # Dollar signs and % often sit in their own cells: ``$ | 409,502``, ``63 | %``.
    sep = r"(?:\s*\|\s*)+"
    pct = r"\(?\s*([\d.]+)\s*\|?\s*%\s*\)?"
    for key, label in segments.items():
        # Corporate Finance | $ 424,365 | $ 102,845 | 24.2% | 58% | $ 550 | 2,458
        pat = (
            rf"{label}{sep}(?:\$\s*\|?\s*)?[\d,()-]+{sep}"
            rf"(?:\$\s*\|?\s*)?[\d,()-]+{sep}"
            rf"{pct}{sep}"
            rf"{pct}{sep}"
            rf"(?:\$\s*\|?\s*)?([\d,]+){sep}"
            rf"([\d,]+)"
        )
        mm = re.search(pat, body, re.I)
        if not mm:
            continue
        # groups: ebitda_margin, utilization, bill_rate, headcount
        vu, vr, vh = _num(mm.group(2)), _num(mm.group(3)), _num(mm.group(4))
        if vu is not None and 20 <= vu <= 100:
            out[f"{key}_utilization"] = vu
        if vr is not None and vr >= 100:
            out[f"{key}_bill_rate"] = vr
        if vh is not None and vh >= 50:
            out[f"{key}_billable_headcount"] = vh
    return out


def _parse_crai(text: str) -> dict[str, float]:
    out: dict[str, float] = {}
    flat = _normalize_table_text(text)
    m = re.search(
        r"(?:company[- ]wide\s+)?utilization(?:\s+was|\s*:)?\s*([\d.]+)\s*%",
        flat,
        re.I,
    )
    if m:
        v = _num(m.group(1))
        if v is not None and 20 <= v <= 100:
            out["utilization"] = v
    m = re.search(
        r"which consists of\s+([\d,]+)\s+officers,?\s+([\d,]+)\s+other senior staff"
        r",?\s+and\s+([\d,]+)\s+junior staff",
        flat,
        re.I,
    )
    if m:
        o, s, j = _num(m.group(1)), _num(m.group(2)), _num(m.group(3))
        if o is not None:
            out["officers"] = o
        if s is not None:
            out["senior_staff"] = s
        if j is not None:
            out["junior_staff"] = j
    else:
        for key, label in (
            ("officers", r"Officers"),
            ("senior_staff", r"Other Senior Staff"),
            ("junior_staff", r"Junior Staff"),
        ):
            mm = re.search(rf"{label}\s*\|\s*([\d,]+)", flat, re.I)
            if mm:
                v = _num(mm.group(1))
                if v is not None and v >= 10:
                    out[key] = v
    m = re.search(
        r"Consultant headcount[^\n|]{0,100}?fiscal\s+20\d{2}\s+([\d,]+)",
        flat,
        re.I,
    )
    if not m:
        m = re.search(
            r"Consultant headcount[^\n|]{0,80}?([\d,]{1,3}(?:,\d{3})+)",
            flat,
            re.I,
        )
    if m:
        v = _num(m.group(1))
        if v is not None and v >= 100:
            out["consultant_headcount"] = v
    elif all(k in out for k in ("officers", "senior_staff", "junior_staff")):
        out["consultant_headcount"] = (
            out["officers"] + out["senior_staff"] + out["junior_staff"]
        )
    return out


def _parse_expo(text: str) -> dict[str, float]:
    out: dict[str, float] = {}
    flat = _normalize_table_text(text)
    m = re.search(
        r"(?:Our\s+)?utilization(?:\s+increased|\s+decreased|\s+was)?\s*"
        r"(?:to\s+)?([\d.]+)\s*%",
        flat,
        re.I,
    )
    if not m:
        m = re.search(r"([\d.]+)\s*%\s*utilization", flat, re.I)
    if m:
        v = _num(m.group(1))
        if v is not None and 20 <= v <= 100:
            out["utilization"] = v
    m = re.search(
        r"billable hours(?:\s+increased|\s+decreased)?[^\n.]{0,40}?to\s+([\d,]+)",
        flat,
        re.I,
    )
    if m:
        v = _num(m.group(1))
        if v is not None and v >= 1000:
            out["billable_hours"] = v
    m = re.search(
        r"Average technical full-time equivalent employees"
        r"(?:\s+increased|\s+decreased)?[^\n.]{0,40}?to\s+([\d,]+)",
        flat,
        re.I,
    )
    if m:
        v = _num(m.group(1))
        if v is not None and v >= 100:
            out["technical_fte"] = v
    m = re.search(
        r"realized rate[^\n.]{0,60}(?:approximately\s+)?([\d.]+)\s*%",
        flat,
        re.I,
    )
    if m:
        v = _num(m.group(1))
        if v is not None and v < 50:
            out["realized_rate_yoy_pct"] = v
    return out


_PARSERS: dict[str, Callable[[str], dict[str, float]]] = {
    "HURN": _parse_hurn,
    "FCN": _parse_fcn,
    "CRAI": _parse_crai,
    "EXPO": _parse_expo,
}

_PREFER = {
    "HURN": re.compile(r"exh?991|ex99", re.I),
    "FCN": re.compile(r"ex99_1|ex99d1|exh991", re.I),
    "CRAI": re.compile(r"992|xcfore|ex99", re.I),
    "EXPO": re.compile(r"10-q|expo-\d|exh_991", re.I),
}


def _series_date(filing: dict[str, str], text: str) -> str:
    # Prefer the quarter named in the exhibit; filing/report dates are often
    # weeks after period end and would bucket into the next quarter.
    for cand in (
        _period_end_from_text(text),
        filing.get("report_date"),
        filing.get("filing_date"),
    ):
        if cand and re.match(r"20\d{2}-\d{2}-\d{2}", str(cand)):
            return _calendar_quarter_bucket(str(cand)[:10])
    return _calendar_quarter_bucket(
        datetime.now(timezone.utc).date().isoformat()
    )


def fetch_company_metrics(
    symbol: str,
    *,
    start: str = "2018-01-01",
    max_filings: int = 40,
) -> tuple[dict[str, list[dict[str, float]]], dict[str, Any]]:
    """Return ``{metric_key: [{date,value}, ...]}`` for one ticker."""
    sym = symbol.upper()
    cik = CIKS[sym]
    parser = _PARSERS[sym]
    prefer = _PREFER[sym]
    forms = ("10-Q", "10-Q/A") if sym == "EXPO" else ("8-K", "8-K/A")
    filings = _list_filings(cik, forms)[: max(8, int(max_filings))]
    by_metric: dict[str, dict[str, float]] = {}
    used = 0
    for fil in filings:
        time.sleep(0.18)
        try:
            if sym == "EXPO":
                # Primary 10-Q document has the MD&A utilization paragraph.
                url = ARCHIVES.format(
                    cik=cik,
                    acc=_acc_nodash(fil["accession"]),
                    name=fil["primary"],
                )
                text = _html_to_text(_get_bytes(url))
                name = fil["primary"]
            else:
                text, name = _fetch_exhibit_text(cik, fil["accession"], prefer)
        except Exception:
            continue
        if not text:
            continue
        parsed = parser(text)
        if not parsed:
            continue
        d = _series_date(fil, text)
        if d < start[:10]:
            continue
        used += 1
        for mk, val in parsed.items():
            by_metric.setdefault(mk, {})[d] = float(val)
    series = {
        mk: [{"date": d, "value": by_metric[mk][d]} for d in sorted(by_metric[mk])]
        for mk in by_metric
    }
    meta = {
        "symbol": sym,
        "cik": cik,
        "filings_scanned": len(filings),
        "prints_used": used,
        "metrics": sorted(series.keys()),
    }
    return series, meta


def fetch_metric(
    symbol: str,
    metric: str,
    *,
    start: str = "2018-01-01",
    max_filings: int = 40,
) -> tuple[list[dict[str, float]], dict[str, Any]]:
    series, meta = fetch_company_metrics(
        symbol, start=start, max_filings=max_filings
    )
    pts = series.get(metric) or []
    meta = {**meta, "metric": metric, "n": len(pts)}
    return pts, meta
