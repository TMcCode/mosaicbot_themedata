#!/usr/bin/env python3
"""Append series_attachments rows from config/kalshi_cc_theme_map.json (dry-run default)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_MAP = _ROOT / "config" / "kalshi_cc_theme_map.json"
_GENERIC = _ROOT / "scripts" / "apply_kalshi_metric_theme_map.py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="Update series_attachments.json")
    args = ap.parse_args()
    cmd = [sys.executable, str(_GENERIC), "--map", str(_MAP)]
    if args.write:
        cmd.append("--write")
    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())