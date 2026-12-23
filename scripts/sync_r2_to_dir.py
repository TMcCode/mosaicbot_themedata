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


def sync_packs(out: Path, *, quick: bool = False) -> tuple[int, int, int]:
    """Pull pack latest.json from R2.

    ``quick``: only fetch packs missing locally (dev refresh for new themes).
    Full sync re-pulls every enabled pack. Returns (ok, miss, skipped).
    """
    ok = miss = skipped = 0
    for pid in _pack_ids():
        dest = out / pid / "latest.json"
        if quick and dest.exists():
            skipped += 1
            continue
        try:
            remote = r2lib.get_json(f"themedata/{pid}/latest.json")
        except Exception:
            miss += 1
            continue
        if not isinstance(remote, dict):
            miss += 1
            continue
        _write_json(dest, remote)
        ok += 1
    return ok, miss, skipped


def sync_scores(out: Path, *, quick: bool = False) -> tuple[int, int]:
    """Pull score index + per-theme payloads. Returns (pulled, skipped)."""
    idx = r2lib.get_json("themedata/scores/latest.json")
    if not isinstance(idx, dict):
        return 0, 0
    local_idx_path = out / "scores" / "latest.json"
    local_by_slug: dict[str, dict] = {}
    if quick and local_idx_path.exists():
        try:
            prev = json.loads(local_idx_path.read_text(encoding="utf-8"))
            if isinstance(prev, dict):
                for t in prev.get("themes") or []:
                    if isinstance(t, dict) and t.get("theme_slug"):
                        local_by_slug[str(t["theme_slug"])] = t
        except Exception:
            local_by_slug = {}
    _write_json(local_idx_path, idx)
    n = skipped = 0
    for t in idx.get("themes") or []:
        slug = t.get("theme_slug")
        if not slug:
            continue
        dest = out / "scores" / "themes" / f"{slug}.json"
        if quick and dest.exists():
            prev = local_by_slug.get(str(slug)) or {}
            if (
                str(prev.get("score")) == str(t.get("score"))
                and str(prev.get("as_of") or "") == str(t.get("as_of") or "")
                and int(prev.get("history_points") or -1)
                == int(t.get("history_points") or -2)
            ):
                skipped += 1
                continue
        path = t.get("path") or f"themes/{slug}.json"
        detail = r2lib.get_json(f"themedata/scores/{path}")
        if not isinstance(detail, dict):
            continue
        _write_json(dest, detail)
        n += 1
    return n, skipped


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
        "themes.json": "themedata/themes.json",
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
    p.add_argument(
        "--quick",
        action="store_true",
        help=(
            "Dev refresh path: always pull editorial+scores; only re-pull packs "
            "that are missing or whose as_of changed."
        ),
    )
    args = p.parse_args(argv)

    load_env()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    packs_ok, packs_miss, packs_skipped = sync_packs(out, quick=bool(args.quick))
    scores_n, scores_skipped = sync_scores(out, quick=bool(args.quick))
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
                "packs_skipped": packs_skipped,
                "score_themes": scores_n,
                "score_themes_skipped": scores_skipped,
                "quick": bool(args.quick),
            }
        )
    )
    return 0 if packs_ok or packs_skipped else 1


if __name__ == "__main__":
    raise SystemExit(main())
