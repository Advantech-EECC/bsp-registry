#!/usr/bin/env python3
"""Structural check of the KAS configuration files.

Every YAML file with a top-level 'header:' section is treated as a KAS file.
Fails when a local include of such a file does not exist. Run from the
repository root. Used by GitHub Actions and Azure Pipelines.
"""

import os
import sys

import yaml

SKIPPED_DIRS = {".git", "venv", "build", "layers"}
REMOTE_PREFIXES = ("http://", "https://", "git://", "ssh://", "ftp://")


def find_kas_configs():
    kas_configs = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS]
        for file in files:
            if not file.endswith((".yml", ".yaml")):
                continue
            filepath = os.path.join(root, file)
            try:
                with open(filepath, "r") as fh:
                    data = yaml.safe_load(fh)
                if isinstance(data, dict) and "header" in data:
                    kas_configs.append(filepath)
            except yaml.YAMLError:
                pass
            except Exception as e:
                print(f"Warning: Could not parse {filepath}: {e}")
    return sorted(kas_configs)


def main():
    kas_configs = find_kas_configs()
    if not kas_configs:
        print("No KAS configuration files found!")
        return 1

    print(f"Found {len(kas_configs)} KAS configuration files")
    print()

    failed = 0
    passed = 0
    warnings = 0

    for config_file in kas_configs:
        print(f"Validating: {config_file}")
        try:
            with open(config_file, "r") as f:
                config = yaml.safe_load(f)

            header = config["header"]

            if "version" not in header:
                print("  ⚠ Warning: Missing 'version' in header")
                warnings += 1
            else:
                print(f"  ✓ Version: {header['version']}")

            if "includes" in header:
                includes = header["includes"]
                print(f"  ✓ Includes: {len(includes)} file(s)")
                for include in includes:
                    if isinstance(include, str):
                        # Only local includes (not a URL/URI) can be checked.
                        if include.startswith(REMOTE_PREFIXES) or "@" in include:
                            continue
                        if not os.path.exists(include):
                            print(f"    ✗ Missing include file: {include}")
                            failed += 1
                        else:
                            print(f"    ✓ Include exists: {include}")
                    elif isinstance(include, dict) and "file" in include:
                        print(f"    ⊘ Remote include: {include.get('repo', 'unknown')}/{include['file']}")
            else:
                print("  ⚠ Warning: No includes found (standalone config)")
                warnings += 1

            if "repos" in config:
                print(f"  ✓ Has 'repos' section with {len(config['repos'])} repo(s)")
            if "machine" in config:
                print(f"  ✓ Machine: {config['machine']}")
            if "distro" in config:
                print(f"  ✓ Distro: {config['distro']}")

            passed += 1
            print()
        except Exception as e:
            print(f"  ✗ Unexpected error: {e}")
            failed += 1
            print()

    print("=" * 60)
    print("Validation Summary")
    print("=" * 60)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Warnings: {warnings}")
    print()

    if failed > 0:
        print("❌ KAS configuration validation failed!")
        return 1
    print("✅ All KAS configurations are structurally valid!")
    if warnings > 0:
        print(f"⚠  {warnings} warning(s) found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
