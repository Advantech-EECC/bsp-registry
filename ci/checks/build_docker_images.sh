#!/usr/bin/env bash
#
# build_docker_images.sh
#
# Builds Dockerfile.ubuntu, Dockerfile.debian and Dockerfile.isar.debian to prove they still build,
# then removes the test images. Fails if any image fails to build.
# Run from the repository root on a host with a usable Docker daemon.

set -uo pipefail

echo "Building Docker images to validate they can be built successfully..."
echo ""

FAILED=0
BUILT=0

# build <dockerfile> <tag> [docker build args...]
build() {
  local dockerfile="$1" tag="$2"
  shift 2
  [ -f "$dockerfile" ] || return 0
  echo "=========================================="
  echo "Building: $dockerfile"
  echo "=========================================="
  if docker build -f "$dockerfile" "$@" -t "$tag" .; then
    echo "✓ Successfully built $dockerfile"
    BUILT=$((BUILT + 1))
  else
    echo "✗ Failed to build $dockerfile"
    FAILED=$((FAILED + 1))
  fi
  echo ""
}

build Dockerfile.ubuntu test-kas-ubuntu:latest \
  --build-arg DISTRO=ubuntu:20.04 \
  --build-arg KAS_VERSION=4.7
build Dockerfile.debian test-kas-debian:latest
build Dockerfile.isar.debian test-kas-isar-debian:latest

# Remove the test images to free space.
docker rmi test-kas-ubuntu:latest 2>/dev/null || true
docker rmi test-kas-debian:latest 2>/dev/null || true
docker rmi test-kas-isar-debian:latest 2>/dev/null || true

echo "=========================================="
echo "Docker Build Summary"
echo "=========================================="
echo "Successfully built: $BUILT"
echo "Failed to build: $FAILED"
echo ""

if [ $FAILED -gt 0 ]; then
  echo "❌ Docker image build validation failed!"
  exit 1
fi
echo "✅ All Docker images built successfully!"
