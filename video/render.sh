#!/bin/sh
# Usage: render.sh FOLDER OUTPUT.mp4 [draft]   (or: render.sh FOLDER check)
# The cache settings are here because ~/.cache/hyperframes points to an external drive.
cd "$(dirname "$0")"; ROOT="$PWD"; K="$ROOT/.cache"; mkdir -p "$K/main" "$K/fonts" "$K/seed" "$K/locks" "$K/gsap"
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_BROWSER_PATH=/usr/bin/google-chrome HYPERFRAMES_CACHE_DIR="$K/main" \
  HYPERFRAMES_FONT_CACHE_DIR="$K/fonts" HYPERFRAMES_FONT_SEED_CACHE_DIR="$K/seed" HYPERFRAMES_RENDER_LOCK_DIR="$K/locks" HYPERFRAMES_GSAP_VENDOR_DIR="$K/gsap"
cd "$1"; HF="node $HOME/.claude/skills/hyperframes/scripts/plugin-cli.mjs"
if [ "$2" = check ]; then $HF check --json; else $HF render --quality "${3:-delivery}" -o "$ROOT/$2"; fi
