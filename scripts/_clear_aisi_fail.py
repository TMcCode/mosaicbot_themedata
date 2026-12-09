#!/usr/bin/env python3
"""One-shot: mark aisi_weekly ok in scheduler last_runs after manual recovery."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from lib.env import load_env
from lib import r2 as r2lib

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    load_env()
    status = r2lib.get_json("themedata/scheduler/last_runs.json") or {
        "schema_version": 0,
        "packs": {},
    }
    now = datetime.now(timezone.utc).isoformat()
    row = status.setdefault("packs", {}).setdefault("aisi_weekly", {})
    row.update(
        {
            "last_attempt_at": now,
            "last_started_at": now,
            "last_exit_code": 0,
            "last_reason": "manual recovery after Dec 6 parse fail; page still week_ending 2026-11-28",
            "host": "local",
            "as_of": "2026-11-28",
            "ok": True,
            "last_success_at": now,
            "tail": "OK pack=aisi_weekly as_of=2026-11-28 history_weeks=9 (manual recovery)\n",
        }
    )
    uri = r2lib.put_json("themedata/scheduler/last_runs.json", status)
    local = ROOT / "data" / "scheduler" / "last_runs.json"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    fails = [
        k
        for k, v in status.get("packs", {}).items()
        if isinstance(v, dict) and v.get("ok") is False
    ]
    print("updated", uri)
    print("aisi ok", status["packs"]["aisi_weekly"]["ok"])
    print("remaining fails", fails)


if __name__ == "__main__":
    main()
