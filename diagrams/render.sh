#!/usr/bin/env bash
# Render every diagram SVG to PNG (for review) and PDF (for print).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ../build/diagrams
shopt -s nullglob
for f in D*.svg; do
  base="${f%.svg}"
  rsvg-convert -f png -w 1600 "$f" -o "../build/diagrams/${base}.png"
  rsvg-convert -f pdf        "$f" -o "../build/diagrams/${base}.pdf"
  echo "rendered $base"
done
