#!/usr/bin/env bash
# Stop hook: if apps/ has uncommitted changes, run `make check-fast`.
# On failure, block the stop and hand the output back to Claude to fix.
set -uo pipefail

input=$(cat)
root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root"

[ -z "$(git status --porcelain -- apps 2>/dev/null)" ] && exit 0

if output=$(make -s check-fast 2>&1); then
  exit 0
fi

tail_out=$(printf '%s' "$output" | tail -40)
# Avoid an endless loop: if we already blocked once this turn, warn instead.
if [ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false')" = "true" ]; then
  jq -n --arg m "$(printf "make check-fast is still failing:\n%s" "$tail_out")" '{systemMessage: $m}'
  exit 0
fi
jq -n --arg r "$(printf "make check-fast failed. Fix these before finishing:\n%s" "$tail_out")" \
  '{decision: "block", reason: $r}'
