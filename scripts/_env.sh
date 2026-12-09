#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — load KEY=VALUE pairs from the repo-root .env into the environment.
# Existing environment variables win. Never echoes values.
load_dotenv() {
  local file="$1"
  [ -f "$file" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    [[ -z "$line" || "$line" == \#* || "$line" != *=* ]] && continue
    local key="${line%%=*}" val="${line#*=}"
    key="$(echo "$key" | tr -d '[:space:]')"
    val="${val%\"}"; val="${val#\"}"; val="${val%\'}"; val="${val#\'}"
    [ -z "$val" ] && continue
    if [ -z "${!key:-}" ]; then export "$key=$val"; fi
  done < "$file"
}
