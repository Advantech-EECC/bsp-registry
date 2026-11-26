#!/usr/bin/env python3
"""Check that every *.yml / *.yaml file in the repository parses.

Run from the repository root. Used by GitHub Actions
(.github/workflows/validate-kas-configs.yml) and Azure Pipelines
(azure-pipelines.yml, job "Validate").
"""

import os
import sys

import yaml

SKIPPED_DIRS = {".git", "venv", "build", "layers"}


def main():
    yaml_files = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS]
        for file in files:
            if file.endswith((".yml", ".yaml")):
                yaml_files.append(os.path.join(root, file))

    print(f"Validating YAML syntax for {len(yaml_files)} files...")
    failed = 0

    for yaml_file in sorted(yaml_files):
        try:
            with open(yaml_file, "r") as f:
                yaml.safe_load(f)
            print(f"✓ {yaml_file}")
        except Exception as e:  # yaml.YAMLError, OSError, UnicodeDecodeError
            print(f"✗ {yaml_file}: {e}")
            failed += 1

    if failed > 0:
        print(f"\n❌ {failed} file(s) failed validation")
        return 1
    print("\n✅ All YAML files have valid syntax")
    return 0


if __name__ == "__main__":
    sys.exit(main())
