#!/usr/bin/env python3
"""Viking river pricing snapshot (PROTOTYPE, not yet wired to schedule/catalog).

Weekly scrape of public itinerary pages for 2027 departures. Records what the
site actually exposes without a login:

- advertised "From $" fare per itinerary
- promo banner text (free / reduced airfare, special fares, deposit)
- "Save up to $X per couple" headline and pay-in-full deadlines
- whether the pricing page shows a per-departure table or "call for availability"

Per-departure fares / cabin availability are NOT in the public HTML (the pricing
table is JS-rendered and shows "Please call for availability"), so they are not
captured here. History is appended going forward (access=scrape, cadence=weekly,
as_of_semantics=scrape_as_of).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
PACK = "viking_river_pricing"
_OUT = _ROOT / "data" / PACK
BASE = "https://www.vikingrivercruises.com/cruise-destinations/europe/"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/122 Safari/537.36"

ITINERARIES = {
    "rhine_getaway": "rhine-getaway/2027-basel-amsterdam/index.html",
    "romantic_danube": "romantic-danube/2027-budapest-regensburg/index.html",
    "danube_waltz": "danube-waltz/2027-budapest-passau/index.html",
    "grand_european_tour": "grand-european-tour/2027-budapest-amsterdam/index.html",
}


def _get(url: str) -> str:
    out = subprocess.run(
        ["curl", "-sL", "-m", "60", "-A", UA, url], capture_output=True, text=True
    )
    return out.stdout


def _lines(raw: str) -> list[str]:
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
    txt = html.unescape(re.sub(r"<[^>]+>", "\n", body))
    return [re.sub(r"\s+", " ", ln).strip() for ln in txt.split("\n") if ln.strip()]


def parse_page(raw: str) -> dict:
    lines = _lines(raw)
    from_price = next(
        (int(m.group(1).replace(",", "")) for ln in lines if (m := re.fullmatch(r"From \$([\d,]+)", ln))),
        None,
    )
    promo = next(
        (ln for ln in lines if re.search(r"(Airfare|Special Fares|Reduced Fares).*Deposit", ln, re.I) and len(ln) < 160),
        None,
    )
    save = next((m.group(1) for ln in lines if (m := re.search(r"Save up to \$([\d,]+) per Couple", ln))), None)
    deadlines = [
        m.group(1)
        for ln in lines
        if (m := re.search(r"Pay in full by ([A-Z][a-z]+ \d{1,2}, \d{4})", ln))
    ]
    return {
        "from_price_usd": from_price,
        "promo_banner": promo,
        "save_up_to_per_couple_usd": int(save.replace(",", "")) if save else None,
        "pay_in_full_deadlines": deadlines,
        "free_air_in_banner": bool(promo and re.search(r"free", promo, re.I)),
        "two_for_one_air_in_banner": bool(promo and re.search(r"2-for-1", promo, re.I)),
        "call_for_availability": "Please call for availability" in raw,
    }


def run(out: Path) -> dict:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    for key, path in ITINERARIES.items():
        rec = parse_page(_get(BASE + path))
        rec.update({"itinerary": key, "url": BASE + path, "fetched_at": now})
        rows.append(rec)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "history.jsonl").open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    (out / "latest.json").write_text(
        json.dumps({"pack": PACK, "fetched_at": now, "rows": rows}, indent=2), encoding="utf-8"
    )
    return {"rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=_OUT)
    args = ap.parse_args()
    res = run(args.out)
    for r in res["rows"]:
        print(r["itinerary"], r["from_price_usd"], r["promo_banner"], r["save_up_to_per_couple_usd"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
