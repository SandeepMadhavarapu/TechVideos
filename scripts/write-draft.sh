#!/usr/bin/env bash
set -euo pipefail
args=()
if [[ -n "${TOPIC:-}" ]]; then args+=("--topic=$TOPIC"); fi
if [[ "${AFRICA:-}" == true ]]; then args+=(--africa); fi
output=$(python write_story.py "${args[@]}")
story=$(tail -n 1 <<< "$output")
slug=$(basename -- "$story" .json)
if [[ ! "$slug" =~ ^[a-z0-9-]+$ || ! -s "stories/$slug.json" || "$story" != "$PWD/stories/$slug.json" && "$story" != "stories/$slug.json" ]]; then
  echo "::error::Draft generator did not return a valid story file."
  exit 1
fi
printf 'story=stories/%s.json\nslug=%s\n' "$slug" "$slug" >> "$GITHUB_OUTPUT"
