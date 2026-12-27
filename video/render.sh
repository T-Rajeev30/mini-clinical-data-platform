#!/bin/sh
# Renders the explainer. The cache settings are here because ~/.cache/hyperframes points to an external drive.
cd "$(dirname "$0")"; K="$PWD/.cache"
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_BROWSER_PATH=/usr/bin/google-chrome HYPERFRAMES_CACHE_DIR="$K/main" \
  HYPERFRAMES_FONT_CACHE_DIR="$K/fonts" HYPERFRAMES_FONT_SEED_CACHE_DIR="$K/seed" HYPERFRAMES_RENDER_LOCK_DIR="$K/locks" HYPERFRAMES_GSAP_VENDOR_DIR="$K/gsap"
cd film && node ~/.claude/skills/hyperframes/scripts/plugin-cli.mjs render --quality delivery -o ../explainer.mp4
