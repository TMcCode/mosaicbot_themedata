#!/usr/bin/env python3
"""Pull published themedata packs + scores from R2 into a target directory.

Used by mosaicbot_themedata_web ``scripts/sync-themedata.mjs`` so local/dev
builds prefer R2 over stale sibling ``data/`` copies.

Usage:
  .venv/bin/python scripts/sync_r2_to_dir.py --out /path/to/.cache/themedata
  .venv/bin/python scripts/sync_r2_to_dir.py --out data --also-local-data
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.env import load_env  # noqa: E402
from lib import r2 as r2lib  # noqa: E402


def _write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def _pack_ids() -> list[str]:
    sched = json.loads((_ROOT / "config" / "update_schedule.json").read_text(encoding="utf-8"))
    return sorted({p["id"] for p in (sched.get("packs") or []) if p.get("enabled", True)})


def sync_packs(out: Path) -> tuple[int, int]:
    ok = miss = 0
    for pid in _pack_ids():
        try:
            remote = r2lib.get_json(f"themedata/{pid}/latest.json")
        except Exception:
            miss += 1
            continue
        if not isinstance(remote, dict):
            miss += 1
            continue
        _write_json(out / pid / "latest.json", remote)
        ok += 1
    return ok, miss


def sync_scores(out: Path) -> int:
    idx = r2lib.get_json("themedata/scores/latest.json")
    if not isinstance(idx, dict):
        return 0
    _write_json(out / "scores" / "latest.json", idx)
    n = 0
    for t in idx.get("themes") or []:
        slug = t.get("theme_slug")
        if not slug:
            continue
        path = t.get("path") or f"themes/{slug}.json"
        detail = r2lib.get_json(f"themedata/scores/{path}")
        if not isinstance(detail, dict):
            continue
        _write_json(out / "scores" / "themes" / f"{slug}.json", detail)
        n += 1
    return n


def sync_editorial(out: Path) -> None:
    mapping = [
        ("config/series_attachments.json", "series_attachments.json"),
        ("config/themes.json", "themes.json"),
        ("config/default_boards.json", "boards.json"),
    ]
    # Prefer R2 editorial when present
    r2_keys = {
        "series_attachments.json": "themedata/series_attachments.json",
        "boards.json": "themedata/boards.json",
    }
    for src_rel, dest_name in mapping:
        remote_key = r2_keys.get(dest_name)
        if remote_key:
            try:
                remote = r2lib.get_json(remote_key)
                if isinstance(remote, dict):
                    _write_json(out / dest_name, remote)
                    continue
            except Exception:
                pass
        src = _ROOT / src_rel
        if src.exists():
            dest = out / dest_name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="Target directory (e.g. web .cache/themedata)")
    p.add_argument(
        "--also-local-data",
        action="store_true",
        help="Also mirror packs+scores into mosaicbot_themedata/data/",
    )
    args = p.parse_args(argv)

    load_env()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    packs_ok, packs_miss = sync_packs(out)
    scores_n = sync_scores(out)
    sync_editorial(out)

    if args.also_local_data:
        data = _ROOT / "data"
        # packs
        for pid in _pack_ids():
            src = out / pid / "latest.json"
            if src.exists():
                dest = data / pid / "latest.json"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
        # scores
        scores_src = out / "scores"
        if scores_src.exists():
            scores_dest = data / "scores"
            if scores_dest.exists():
                shutil.rmtree(scores_dest)
            shutil.copytree(scores_src, scores_dest)

    print(
        json.dumps(
            {
                "out": str(out),
                "packs_ok": packs_ok,
                "packs_missing": packs_miss,
                "score_themes": scores_n,
            }
        )
    )
    return 0 if packs_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
