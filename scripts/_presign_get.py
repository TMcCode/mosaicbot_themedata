#!/usr/bin/env python3
"""Print presigned GET URL for scheduler status (stdout only URL)."""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from lib.env import load_env, require_env

import boto3


def main() -> int:
    load_env()
    cfg = require_env(
        "R2_ENDPOINT_URL",
        "R2_ACCESS_KEY_ID",
        "R2_SECRET_ACCESS_KEY",
        "MOSAIC_THEMES_BUCKET",
    )
    client = boto3.client(
        "s3",
        endpoint_url=cfg["R2_ENDPOINT_URL"],
        aws_access_key_id=cfg["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=cfg["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
    )
    url = client.generate_presigned_url(
        "get_object",
        Params={"Bucket": cfg["MOSAIC_THEMES_BUCKET"], "Key": "themedata/scheduler/last_runs.json"},
        ExpiresIn=300,
    )
    print(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
