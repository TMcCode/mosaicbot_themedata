#!/usr/bin/env python3
"""Recompute Chinese AI Compute score after month-end history-grid fix."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    import sys

    sys.path.insert(0, str(ROOT))
    from lib.env import load_env
    from lib import theme_score as scores

    load_env()
    payload = json.loads((ROOT / "data/chinese_ai_compute/latest.json").read_text())
    scores.recompute_and_publish(
        payload,
        scores_dir=ROOT / "data/scores",
        skip_r2=False,
        prefer_remote_recipe=False,
        sync_recipe=True,
    )
    s = json.loads(
        (ROOT / "data/scores/themes/china-26-chinese-ai-compute.json").read_text()
    )
    h = s["history"]
    by_y: dict[str, int] = defaultdict(int)
    for p in h:
        by_y[p["date"][:4]] += 1
    print("score", s["score"], "as_of", s["as_of"], "n_hist", len(h))
    print("by year", dict(by_y))
    print("2026", [p for p in h if p["date"].startswith("2026")])


if __name__ == "__main__":
    main()
