#!/usr/bin/env python3
"""Collect the Yocto/Isar build statistics of one preset for the run summary.

usage: build_stats.py <build-dir> <out-file>

Reads the BitBake cooker log of the build below <build-dir> (the preset's
build directory, e.g. build/<preset>) and extracts the lines BitBake prints
at the end of a build:

    NOTE: Tasks Summary: Attempted 5123 tasks of which 4870 didn't need to
          be rerun and all succeeded.
    Sstate summary: Wanted 2163 Local 2093 Mirrors 0 Missed 70 Current 1210
                    (96% match, 97% complete)

The values are written as JSON to <out-file> and attached to the job's
timeline record (##vso[task.addattachment type=bspstats]), where summary.py
picks them up through the REST API. PRESET and ATTEMPT (environment) are
stored with them. Never fails the job: without a cooker log nothing is
attached.
"""

import glob
import json
import os
import re
import sys

ATTACHMENT_TYPE = "bspstats"

# tmp/ (Poky, Isar) or tmp-<libc>/ under the kas build dir "build/".
COOKER_GLOBS = (
    os.path.join("build", "tmp*", "log", "cooker", "*", "*.log"),
    os.path.join("tmp*", "log", "cooker", "*", "*.log"),
)

TASKS_RE = re.compile(
    r"Tasks Summary: Attempted (\d+) tasks of which (\d+) didn't need to be rerun"
    r" and (?:all succeeded|(\d+) failed)")
# "Network" before Yocto 4.x, "Mirrors" since.
SSTATE_RE = re.compile(
    r"Sstate summary: Wanted (\d+) Local (\d+) (?:Mirrors|Network) (\d+) Missed (\d+)"
    r" Current (\d+) \((\d+)% match, (\d+)% complete\)")


def cooker_logs(build_dir):
    """Cooker logs below *build_dir*, newest first."""
    logs = set()
    for pattern in COOKER_GLOBS:
        logs.update(glob.glob(os.path.join(build_dir, pattern)))
    return sorted(logs, key=os.path.getmtime, reverse=True)


def parse(text):
    """Statistics found in cooker log *text* (last occurrence wins), or {}."""
    stats = {}
    for m in TASKS_RE.finditer(text):
        attempted, cached, failed = m.groups()
        stats.update(tasks_attempted=int(attempted),
                     tasks_run=int(attempted) - int(cached),
                     tasks_failed=int(failed or 0))
    for m in SSTATE_RE.finditer(text):
        wanted, local, mirrors, missed, current, match, complete = map(int, m.groups())
        stats.update(sstate_wanted=wanted, sstate_local=local, sstate_mirrors=mirrors,
                     sstate_missed=missed, sstate_current=current,
                     sstate_match=match, sstate_complete=complete)
    return stats


def collect(build_dir):
    """Statistics of the newest cooker log that has any, or {}."""
    for path in cooker_logs(build_dir):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                stats = parse(f.read())
        except OSError:
            continue
        if stats:
            return stats
    return {}


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    build_dir, out_file = argv[1], os.path.abspath(argv[2])
    stats = collect(build_dir)
    if not stats:
        print(f"No BitBake statistics found below {build_dir}.")
        return 0
    preset = os.environ.get("PRESET") or os.path.basename(os.path.normpath(build_dir))
    try:
        attempt = int(os.environ.get("ATTEMPT") or 1)
    except ValueError:
        attempt = 1
    stats = dict(preset=preset, attempt=attempt, **stats)
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(stats, f)
    print(json.dumps(stats, indent=2))
    # Attachment names must be unique per record; the preset is.
    name = re.sub(r"[^A-Za-z0-9._-]", "_", f"{preset}.json")
    print(f"##vso[task.addattachment type={ATTACHMENT_TYPE};name={name}]{out_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
