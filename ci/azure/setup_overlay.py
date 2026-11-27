#!/usr/bin/env python3
"""Register the CI overlay "ci" for azure-pipelines.yml.

usage: setup_overlay.py <sources-dir> <config-file>

Writes a bsp-registry-tools overlays config (BSP_OVERLAYS_CONFIG) holding one
overlay named "ci" and exports BSP_OVERLAYS_CONFIG to the following steps, so
every bsp command can run with "--overlay ci" without touching the agent
user's ~/.config/bsp/overlays.yaml.

When BSP_CACHE_ROOT is set (pipeline parameter "cacheRoot"), the overlay
merges ci/azure/overlay/registry.yaml, which moves DL_DIR/SSTATE_DIR below
that directory. Otherwise the registry's cache paths are used.

REPO_OVERRIDES (pipeline parameter "repoOverrides") holds kas repo override
specs separated by whitespace or commas, e.g.
"meta-modular-bsp-nxp@feature/x meta-imx=https://host/meta-imx.git@tag:v2".
Each is added with 'bsp overlay set-repo ci <spec>', so the syntax and its
validation are bsp-registry-tools' own.

When BSP_PREPROD is true (pipeline parameter "preprod") and BSP_NAME names
the preset of a build job, every repo of ci/azure/overlay/preprod-repos.yaml
that the preset uses is fetched from its pre-production (Azure Repos) URL,
keeping the registry's branch/commit pins (see preprod_repos.py). Repo
overrides are applied on top; '<repo>@<ref>' keeps the pre-production URL.

The config is written as JSON, which is valid YAML, so no PyYAML is needed.
"""

import json
import os
import re
import subprocess
import sys

import preprod_repos

OVERLAY_NAME = "ci"
OVERLAY_REGISTRY = os.path.join("ci", "azure", "overlay", "registry.yaml")
# Registry files 'bsp --local' looks for, in its order.
LOCAL_REGISTRIES = ("bsp-registry.yaml", "bsp-registry.yml")


def cache_root(env):
    """Normalised BSP_CACHE_ROOT, or "" when unset/blank."""
    root = (env.get("BSP_CACHE_ROOT") or "").strip()
    return root.rstrip("/") or ("/" if root else "")


def repo_overrides(env):
    """Repo override specs from REPO_OVERRIDES, in order, without duplicates."""
    specs = []
    for spec in re.split(r"[\s,]+", env.get("REPO_OVERRIDES") or ""):
        if spec and spec not in specs:
            specs.append(spec)
    return specs


def preprod_overrides(sources_dir, env):
    """{repo: URL} pre-production overrides for the preset BSP_NAME.

    Empty when pre-production fetching is off or the job builds no preset.
    """
    if not preprod_repos.enabled(env):
        return {}
    preset = (env.get("BSP_NAME") or "").strip()
    if not preset:
        print("Pre-production repositories: no preset in this job (BSP_NAME unset), skipped.")
        return {}
    preprod = preprod_repos.load_list(os.path.join(sources_dir, preprod_repos.PREPROD_LIST))
    registry = next((os.path.join(sources_dir, n) for n in LOCAL_REGISTRIES
                     if os.path.isfile(os.path.join(sources_dir, n))), None)
    if registry is None:
        raise ValueError(f"no {' or '.join(LOCAL_REGISTRIES)} in {sources_dir}")
    used = preprod_repos.kas_repo_names(preprod_repos.preset_kas_files(preset, registry), sources_dir)
    urls = preprod_repos.overrides_for(preprod, used)
    if urls:
        print(f"Pre-production repositories for {preset}: {', '.join(urls)}")
    else:
        print(f"Pre-production repositories: {preset} uses none of {', '.join(sorted(preprod))}.")
    return urls


def overlay_config(sources_dir, env):
    """The overlays config document for *env*."""
    entry = {"name": OVERLAY_NAME, "description": "azure-pipelines.yml CI overlay", "repos": {}}
    if cache_root(env):
        # bsp-registry-tools does not resolve relative registry paths.
        entry["registry"] = os.path.abspath(os.path.join(sources_dir, OVERLAY_REGISTRY))
    return {"overlays": [entry]}


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    sources_dir, config_file = argv[1], argv[2]
    config = overlay_config(sources_dir, os.environ)
    os.makedirs(os.path.dirname(os.path.abspath(config_file)), exist_ok=True)
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    root = cache_root(os.environ)
    print(f"Overlay '{OVERLAY_NAME}' written to {config_file}")
    print(f"Cache root: {root or '(registry default)'}")

    try:
        preprod = preprod_overrides(sources_dir, os.environ)
    except (OSError, ValueError) as e:
        print(f"##vso[task.logissue type=error]Pre-production repositories: {e}")
        return 1

    sys.stdout.flush()  # keep the log in order with bsp's own output
    bsp_env = dict(os.environ, BSP_OVERLAYS_CONFIG=os.path.abspath(config_file))
    user_specs = repo_overrides(os.environ)
    specs = preprod_repos.merge_specs(preprod, user_specs)
    for spec in specs:
        result = subprocess.run(["bsp", "--no-color", "overlay", "set-repo", OVERLAY_NAME, spec],
                                env=bsp_env, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"##vso[task.logissue type=error]Invalid repo override '{spec}': "
                  f"{(result.stderr or result.stdout).strip()}")
            return 1
    if preprod:
        print(f"##vso[task.logissue type=warning]Building with pre-production repositories: {' '.join(preprod)}")
    if user_specs:
        print(f"##vso[task.logissue type=warning]Building with repo overrides: {' '.join(user_specs)}")
    if specs:
        subprocess.run(["bsp", "--no-color", "overlay", "show", OVERLAY_NAME], env=bsp_env)
    print(f"##vso[task.setvariable variable=BSP_OVERLAYS_CONFIG]{os.path.abspath(config_file)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
