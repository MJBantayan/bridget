#!/usr/bin/env bash
# Installs Bridget's pre-commit hook into this repo's .git/hooks/.
# Run once after cloning:
#
#   bash scripts/install-hooks.sh
#
set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
HOOKS_DIR="$REPO_ROOT/.git/hooks"
SRC="$REPO_ROOT/scripts/pre-commit"
DEST="$HOOKS_DIR/pre-commit"

if [ ! -d "$HOOKS_DIR" ]; then
    echo "error: $HOOKS_DIR not found -- is this a git repo?" >&2
    exit 1
fi

if [ -e "$DEST" ] && [ ! -L "$DEST" ]; then
    echo "warning: $DEST already exists and isn't managed by this script." >&2
    echo "         back it up or remove it, then re-run this installer." >&2
    exit 1
fi

cp "$SRC" "$DEST"
chmod +x "$DEST"
echo "Installed pre-commit hook -> $DEST"
echo "Every commit will now be size-checked against GitHub's limits before it's allowed."
