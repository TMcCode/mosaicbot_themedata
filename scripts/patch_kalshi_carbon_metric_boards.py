#!/usr/bin/env python3
"""Patch default_boards from all Kalshi Carbon metric theme maps."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_GENERIC = _ROOT / "scripts" / "patch_kalshi_metric_boards.py"
_MAPS = (
    _ROOT / "config" / "kalshi_cc_theme_map.json",
    _ROOT / "config" / "kalshi_ft_theme_map.json",
    _ROOT / "config" / "kalshi_pos_theme_map.json",
    _ROOT / "config" / "kalshi_app_theme_map.json",
)


def main() -> int:
    write = "--write" in sys.argv
    rc = 0
    for m in _MAPS:
        cmd = [sys.executable, str(_GENERIC), "--map", str(m)]
        if write:
            cmd.append("--write")
        rc = max(rc, subprocess.call(cmd))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())