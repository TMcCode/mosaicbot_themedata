#!/usr/bin/env python3
"""Build dc_workforce_forums weekly history from Arctic Shift monthly dumps.

Used when the live Arctic Shift API is down. Streams RS_YYYY-MM.zst files,
keeps r/HVAC + r/electricians + r/datacenter submissions, and writes the
same weekly_history.jsonl buckets the forums job already publishes.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jobs import dc_workforce_forums as forums  # noqa: E402

WANTED = {s.lower(): s for s in forums._WATCHED_SUBS}


def _iter_zst_lines(path: Path) -> Iterator[str]:
    proc = subprocess.Popen(
        ["zstd", "-dc", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1 << 20,
    )
    assert proc.stdout is not None
    try:
        for line in proc.stdout:
            yield line
    finally:
        proc.stdout.close()
        err = proc.stderr.read() if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"zstd failed for {path}: {err.strip() or rc}")


def extract_posts(paths: list[Path]) -> dict[str, list[dict[str, Any]]]:
    by_sub: dict[str, list[dict[str, Any]]] = {s: [] for s in forums._WATCHED_SUBS}
    seen: dict[str, set[str]] = {s: set() for s in forums._WATCHED_SUBS}
    for path in paths:
        n_keep = 0
        n_lines = 0
        print(f"scanning {path.name}", flush=True)
        for line in _iter_zst_lines(path):
            n_lines += 1
            line = line.strip()
            if not line:
                continue
            try:
                post = json.loads(line)
            except json.JSONDecodeError:
                continue
            raw_sub = str(post.get("subreddit") or "")
            sub = WANTED.get(raw_sub.lower())
            if not sub:
                continue
            pid = str(post.get("id") or "")
            if not pid or pid in seen[sub]:
                continue
            seen[sub].add(pid)
            by_sub[sub].append(post)
            n_keep += 1
            if n_lines % 2_000_000 == 0:
                print(f"  {path.name}: {n_lines:,} lines, kept {n_keep:,}", flush=True)
        print(
            f"  {path.name}: done lines={n_lines:,} kept={n_keep:,} "
            + " ".join(f"{s}={len(by_sub[s])}" for s in forums._WATCHED_SUBS),
            flush=True,
        )
    return by_sub


def merge_history(by_sub: dict[str, list[dict[str, Any]]], history_path: Path) -> int:
    by = forums._load_history(history_path)
    for sub, posts in by_sub.items():
        weeks = forums.aggregate_weeks(posts, sub=sub)
        for we, row in weeks.items():
            row["_week_bodies"] = True
            by[f"{sub}|{we}"] = row
        print(f"{sub}: {len(posts)} posts, {len(weeks)} weeks", flush=True)
    forums._write_history(history_path, by)
    return len(by)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dumps", nargs="+", type=Path)
    p.add_argument(
        "--history",
        type=Path,
        default=ROOT / "data" / forums.PACK / forums._HISTORY,
    )
    args = p.parse_args(argv)
    missing = [str(x) for x in args.dumps if not x.exists()]
    if missing:
        print("missing dumps: " + ", ".join(missing), file=sys.stderr)
        return 2
    by_sub = extract_posts(args.dumps)
    n = merge_history(by_sub, args.history)
    print(f"wrote {args.history} rows={n}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
