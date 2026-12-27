#!/usr/bin/env bash
# Back up / restore stockthemes chart-card canvases between Cursor's per-machine
# canvases folder and chart_cards/ in this repo.
#   scripts/chart_cards.sh backup   # canvases -> chart_cards/ (branded cards only)
#   scripts/chart_cards.sh restore  # chart_cards/ -> canvases
# Override the canvases folder with CANVASES_DIR=... if Cursor's project slug differs.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
slug="$(printf '%s' "${repo#/}" | sed 's/[^A-Za-z0-9]/-/g')"
canvases="${CANVASES_DIR:-$HOME/.cursor/projects/$slug/canvases}"
store="$repo/chart_cards"

case "${1:-}" in
  backup)
    mkdir -p "$store"
    n=0
    for f in "$canvases"/*.canvas.tsx; do
      [ -e "$f" ] || continue
      grep -q 'STOCKTHEMES_ICON =' "$f" || continue
      cp -p "$f" "$store/"
      n=$((n + 1))
    done
    echo "Backed up $n chart cards from $canvases to $store"
    ;;
  restore)
    mkdir -p "$canvases"
    n=0
    for f in "$store"/*.canvas.tsx; do
      [ -e "$f" ] || continue
      cp -p "$f" "$canvases/"
      n=$((n + 1))
    done
    echo "Restored $n chart cards from $store to $canvases"
    ;;
  *)
    echo "usage: $0 backup|restore" >&2
    exit 2
    ;;
esac
