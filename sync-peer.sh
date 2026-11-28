#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${AGY_STATUSLINE_REPO:-$HOME/.gemini/antigravity-cli/agy-statusline}"
BRANCH="${AGY_STATUSLINE_BRANCH:-main}"
CACHE_DIR="$HOME/.cache/agy-statusline-sync"
LAST_SHA_FILE="$CACHE_DIR/last_sha"
LOCK_FILE="$CACHE_DIR/lock"
ENV_FILE="$HOME/.config/agy-statusline-sync.env"

mkdir -p "$CACHE_DIR"

if [ -f "$ENV_FILE" ]; then
  # shellcheck disable=SC1090
  source "$ENV_FILE"
fi

MODE="${1:-push-notify}"

exec 9>"$LOCK_FILE"
flock -n 9 || exit 0

case "$MODE" in
  push-notify)
    PEER="${AGY_STATUSLINE_PEER:-}"
    [ -n "$PEER" ] || exit 0

    LOCAL_SHA="$(git -C "$REPO_DIR" rev-parse "refs/remotes/origin/${BRANCH}" 2>/dev/null || true)"
    [ -n "$LOCAL_SHA" ] || exit 0

    LAST_SHA="$(cat "$LAST_SHA_FILE" 2>/dev/null || true)"
    if [ "$LOCAL_SHA" = "$LAST_SHA" ]; then
      exit 0
    fi

    REMOTE_CMD="mkdir -p ~/.cache/agy-statusline-sync && printf '%s\n' '${LOCAL_SHA}' > ~/.cache/agy-statusline-sync/last_sha && git -C ~/.gemini/antigravity-cli/agy-statusline pull --ff-only origin '${BRANCH}'"
    if ssh -o BatchMode=yes -o ConnectTimeout=20 "$PEER" "$REMOTE_CMD"; then
      printf '%s\n' "$LOCAL_SHA" > "$LAST_SHA_FILE"
    fi
    ;;

  pull)
    [ -d "$REPO_DIR/.git" ] || exit 0
    # Skip if local uncommitted changes exist
    if [ -n "$(git -C "$REPO_DIR" status --porcelain 2>/dev/null)" ]; then
      exit 0
    fi
    git -C "$REPO_DIR" fetch -q origin "$BRANCH" || exit 0
    REMOTE_SHA="$(git -C "$REPO_DIR" rev-parse "refs/remotes/origin/${BRANCH}" 2>/dev/null || true)"
    HEAD_SHA="$(git -C "$REPO_DIR" rev-parse HEAD 2>/dev/null || true)"
    if [ -n "$REMOTE_SHA" ] && [ "$REMOTE_SHA" != "$HEAD_SHA" ]; then
      printf '%s\n' "$REMOTE_SHA" > "$LAST_SHA_FILE"
      git -C "$REPO_DIR" pull --ff-only -q origin "$BRANCH"
    fi
    ;;

  *)
    echo "Usage: $0 [push-notify|pull]" >&2
    exit 1
    ;;
esac
