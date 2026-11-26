#!/usr/bin/env bash
#
# lint_dockerfiles.sh
#
# hadolint over the top-level Dockerfile.* files, failing on warnings.
# Uses a local hadolint when installed, otherwise the pinned hadolint Docker
# image (same version as hadolint/hadolint-action@v3.1.0). Ignored rules are
# in .hadolint.yaml. Lints every file before failing. Run from the
# repository root.

set -uo pipefail

HADOLINT_IMAGE="hadolint/hadolint:v2.12.0"
FAILED=0

mapfile -t DOCKERFILES < <(find . -maxdepth 1 -name "Dockerfile.*" -type f | sort)

for dockerfile in "${DOCKERFILES[@]}"; do
  echo "=== hadolint $dockerfile"
  if command -v hadolint >/dev/null 2>&1; then
    hadolint --config .hadolint.yaml --no-color --failure-threshold warning \
      "$dockerfile" || FAILED=1
  else
    docker run --rm -v "$PWD:/mnt:ro" -w /mnt "$HADOLINT_IMAGE" \
      hadolint --config .hadolint.yaml --no-color --failure-threshold warning \
      "$dockerfile" || FAILED=1
  fi
done

exit "$FAILED"
