#!/usr/bin/env bash
#
# check_dockerfiles.sh
#
# Informative best-practice checks of the top-level Dockerfile* files.
# Never fails. Run from the repository root.

set -uo pipefail

echo "Validating Dockerfile syntax and best practices..."
echo "Note: This validation is informative only and will not fail the build"
echo ""

mapfile -t DOCKERFILES < <(find . -maxdepth 1 -name "Dockerfile*" -type f | sort)

if [ "${#DOCKERFILES[@]}" -eq 0 ]; then
  echo "No Dockerfiles found!"
  exit 0
fi

echo "Found Dockerfiles:"
printf '%s\n' "${DOCKERFILES[@]}"
echo ""

ISSUES=0
PASSED=0

for dockerfile in "${DOCKERFILES[@]}"; do
  echo "=========================================="
  echo "Validating: $dockerfile"
  echo "=========================================="

  if grep -q "^FROM " "$dockerfile"; then
    echo "✓ Has FROM instruction"
  else
    echo "⚠ Missing FROM instruction"
    ISSUES=$((ISSUES + 1))
  fi

  if grep -q "apt-get update" "$dockerfile" && grep -q "apt-get install" "$dockerfile"; then
    echo "✓ Uses apt-get for package management"
  fi

  if grep -q "rm -rf /var/lib/apt/lists/" "$dockerfile" || grep -q "apt-get clean" "$dockerfile"; then
    echo "✓ Cleans up apt cache"
  fi

  if grep -q 'RUN.*&&.*\\$' "$dockerfile"; then
    echo "✓ Uses multi-line RUN commands properly"
  fi

  PASSED=$((PASSED + 1))
  echo ""
done

echo "=========================================="
echo "Dockerfile Validation Summary (Informative)"
echo "=========================================="
echo "Files checked: $PASSED"
echo "Issues found: $ISSUES"
echo ""

if [ $ISSUES -gt 0 ]; then
  echo "⚠ Found $ISSUES issue(s) in Dockerfiles (informative only)"
else
  echo "✅ All Dockerfiles passed validation checks!"
fi
exit 0
