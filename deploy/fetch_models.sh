#!/bin/sh
# Runs only in a temporary container with its own cache and loopback.
set -eu
ollama=/opt/ollama/bin/ollama
"$ollama" serve >/tmp/ollama.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
tries=0
until "$ollama" list >/dev/null 2>&1; do
  tries=$((tries+1))
  [ "$tries" -lt 30 ] || exit 1
  sleep 1
done
for tag in "$@"; do "$ollama" pull "$tag"; done
