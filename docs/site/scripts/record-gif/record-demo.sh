#!/usr/bin/env bash
# Record docs/site/assets/img/demo.gif: a captioned browser walkthrough of the
# jaffle_shop demo site, built from the committed test fixtures.
#
# Needs: ffmpeg, the uv env (`task install`) and the Playwright browser
# (`task frontend:install frontend:e2e:install`).
set -euo pipefail

REPO=$(cd "$(dirname "$0")/../../../.." && pwd)
OUT=${OUT:-$REPO/docs/site/assets/img/demo.gif}
PORT=${PORT:-8798}
WORK=$(mktemp -d)
cd "$REPO"

.venv/bin/dbdocs -c docs/site/dbdocs-demo.yml deploy --version 1.0 --alias latest
.venv/bin/dbdocs -c docs/site/dbdocs-demo.yml serve -p "$PORT" >/dev/null 2>&1 &
SERVER=$!
trap 'kill "$SERVER" 2>/dev/null || true' EXIT
until curl -sf "http://127.0.0.1:$PORT/latest/" >/dev/null; do
  kill -0 "$SERVER"
  sleep 0.3
done

LEAD_IN=$(node docs/site/scripts/record-gif/demo.mjs "http://127.0.0.1:$PORT/latest" "$WORK")

ffmpeg -loglevel error -y -ss "$LEAD_IN" -i "$WORK"/*.webm -filter_complex \
  "fps=8,scale=880:-2:flags=lanczos,split[x][y];\
[x]palettegen=max_colors=64:stats_mode=diff[p];\
[y][p]paletteuse=dither=none:diff_mode=rectangle" \
  "$OUT"

echo "Wrote $OUT ($(du -h "$OUT" | cut -f1))"
