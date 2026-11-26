#!/usr/bin/env bash
#
# lint_shell.sh [files...]
#
# 'bash -n' and shellcheck over the CI shell scripts (default: ci/azure/*.sh
# and ci/checks/*.sh). Uses a local shellcheck when installed, otherwise the
# pinned koalaman/shellcheck Docker image. Run from the repository root.

set -euo pipefail

SHELLCHECK_IMAGE="koalaman/shellcheck:v0.10.0"

if [ "$#" -eq 0 ]; then
  set -- ci/azure/*.sh ci/checks/*.sh
fi

echo "Syntax check (bash -n): $*"
for f in "$@"; do
  bash -n "$f"
done

if command -v shellcheck >/dev/null 2>&1; then
  shellcheck --version | sed -n 2p
  shellcheck "$@"
else
  echo "shellcheck not installed; using $SHELLCHECK_IMAGE"
  docker run --rm -v "$PWD:/mnt:ro" -w /mnt "$SHELLCHECK_IMAGE" "$@"
fi
echo "✅ Shell scripts passed"
