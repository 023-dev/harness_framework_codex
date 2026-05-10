#!/bin/sh
set -eu

repo_root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$repo_root" ]; then
  echo "error: .git directory not found; run this inside the repository." >&2
  exit 1
fi

cd "$repo_root"

if [ ! -f ".githooks/pre-commit" ]; then
  echo "error: .githooks/pre-commit not found." >&2
  exit 1
fi

chmod +x .githooks/pre-commit
git config core.hooksPath .githooks

echo "installed git hooks: core.hooksPath=.githooks"
