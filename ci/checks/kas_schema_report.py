#!/usr/bin/env python3
"""Report which KAS schema versions ('header: version:') are in use.

Informational only: always exits 0. Run from the repository root.
"""

import glob

import yaml

EXCLUDED_DIRS = (".git/", "venv/", "build", "archived/", "layers/")


def main():
    yaml_files = set()
    for pattern in ("*.yml", "*.yaml"):
        yaml_files.update(glob.glob(pattern))
        yaml_files.update(glob.glob(f"**/{pattern}", recursive=True))
    yaml_files = sorted(f for f in yaml_files if not f.startswith(EXCLUDED_DIRS))

    version_stats = {}
    files_with_version = []
    files_without_version = []

    for yaml_file in yaml_files:
        try:
            with open(yaml_file, "r") as f:
                data = yaml.safe_load(f)
            if data and isinstance(data, dict) and "header" in data:
                if "version" in data["header"]:
                    version = data["header"]["version"]
                    files_with_version.append((yaml_file, version))
                    version_stats[version] = version_stats.get(version, 0) + 1
                else:
                    files_without_version.append(yaml_file)
        except Exception as e:
            print(f"Warning: Could not parse {yaml_file}: {e}")

    print("=" * 60)
    print("KAS Schema Version Report")
    print("=" * 60)
    print()

    if version_stats:
        print("Version Distribution:")
        for version in sorted(version_stats, key=str):
            print(f"  Version {version}: {version_stats[version]} file(s)")
        print()

    if files_without_version:
        print(f"Files without version header: {len(files_without_version)}")
        for f in files_without_version:
            print(f"  - {f}")
        print()

    print(f"Total files with KAS header: {len(files_with_version)}")
    print(f"Total files checked: {len(yaml_files)}")
    print()
    print("✅ KAS schema version check complete!")


if __name__ == "__main__":
    main()
