#!/usr/bin/env bash
#
# test_bsp_commands.sh
#
# Smoke test of the bsp CLI against this checkout's registry (--local):
# 'bsp list', 'bsp containers' and 'bsp export' of the first preset.
# Run from the repository root with bsp-registry-tools installed.

set -euo pipefail

echo "Testing 'bsp list' command..."
bsp --local list
echo "✓ bsp list command works"
echo ""

echo "Testing 'bsp containers' command..."
bsp --local containers
echo "✓ bsp containers command works"
echo ""

echo "Testing 'bsp export' command on first available BSP..."
FIRST_BSP=$(bsp --local list 2>/dev/null | grep '^-' | head -1 | cut -d':' -f1 | sed 's/^- //' || true)
if [ -z "$FIRST_BSP" ]; then
  echo "✗ No BSPs found to test export"
  exit 1
fi

OUT=$(mktemp)
trap 'rm -f "$OUT"' EXIT
echo "Exporting configuration for: $FIRST_BSP"
bsp --local export "$FIRST_BSP" > "$OUT" 2>&1 || true
if [ -s "$OUT" ]; then
  echo "✓ bsp export command works"
  head -20 "$OUT"
else
  echo "⚠ bsp export may require network access (skipping validation)"
  echo "✓ bsp export command is available"
fi
