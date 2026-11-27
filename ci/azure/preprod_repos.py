"""Pre-production repository overrides for the CI overlay.

Used by setup_overlay.py when BSP_PREPROD is true (pipeline parameter
"preprod"). ci/azure/overlay/preprod-repos.yaml maps kas repo names to Azure
Repos URLs. Only the repos the built preset (BSP_NAME) actually uses become
overrides: the overlay fragment is merged into every kas configuration, and
kas would add a repo the preset does not know to its build.

The repos of a preset are read from its kas files and their local includes,
which bsp-registry-tools resolves without fetching anything.

Needs PyYAML and bsp-registry-tools (the pipeline's venv provides both).
"""

import os
import re

PREPROD_LIST = os.path.join("ci", "azure", "overlay", "preprod-repos.yaml")

# git@ssh.dev.azure.com:v3/<org>/<project>/<repo>
_AZURE_SSH_RE = re.compile(r"^(?:ssh://)?git@ssh\.dev\.azure\.com[:/]v3/([^/]+)/([^/]+)/([^/]+?)/?$")


def enabled(env):
    """True when BSP_PREPROD asks for pre-production repositories."""
    return (env.get("BSP_PREPROD") or "").strip().lower() in ("true", "1", "yes")


def https_url(url):
    """Azure Repos SSH clone URL as HTTPS URL; other URLs unchanged.

    CI authenticates over HTTPS with System.AccessToken (netrc), so it needs
    no SSH key in the build container.
    """
    m = _AZURE_SSH_RE.match(url.strip())
    if not m:
        return url.strip()
    org, project, repo = m.groups()
    return f"https://dev.azure.com/{org}/{project}/_git/{repo}"


def load_list(path):
    """{repo name: URL} from the pre-production list file."""
    import yaml

    with open(path, encoding="utf-8") as f:
        doc = yaml.safe_load(f) or {}
    repos = doc.get("repos") or {}
    if not isinstance(repos, dict) or not all(isinstance(v, str) and v.strip() for v in repos.values()):
        raise ValueError(f"{path}: 'repos' must map repo names to URLs")
    return {str(k): v.strip() for k, v in repos.items()}


def _local_includes(doc):
    """Local include paths of a kas document (repo includes are skipped)."""
    header = doc.get("header") if isinstance(doc, dict) else None
    for inc in (header or {}).get("includes") or []:
        if isinstance(inc, str):
            yield inc
        elif isinstance(inc, dict) and not inc.get("repo") and inc.get("file"):
            yield inc["file"]


def kas_repo_names(kas_files, root):
    """Names of all repos defined by *kas_files* and their local includes.

    Paths are relative to *root* (the registry checkout), like kas resolves
    them. Missing files are skipped: kas reports them itself.
    """
    import yaml

    names, seen = set(), set()
    pending = list(kas_files)
    while pending:
        path = os.path.normpath(os.path.join(root, pending.pop()))
        if path in seen or not os.path.isfile(path):
            continue
        seen.add(path)
        with open(path, encoding="utf-8") as f:
            doc = yaml.safe_load(f) or {}
        if not isinstance(doc, dict):
            continue
        names.update((doc.get("repos") or {}).keys())
        pending.extend(_local_includes(doc))
    return names


def preset_kas_files(preset, registry):
    """kas files of *preset* in *registry*, as resolved by bsp-registry-tools."""
    import logging

    from bsp.bsp_manager import BspManager

    level = logging.getLogger().level
    logging.getLogger().setLevel(logging.WARNING)  # bsp logs every load at INFO
    try:
        manager = BspManager(registry)
        manager.initialize()
        resolved, _ = manager.resolver.resolve_preset(preset)
    except SystemExit as e:
        raise ValueError(f"cannot resolve preset '{preset}' in {registry}") from e
    finally:
        logging.getLogger().setLevel(level)
    return list(resolved.kas_files)


def overrides_for(preprod, used):
    """{repo: CI URL} for the listed repos in *used*, sorted by name."""
    return {name: https_url(preprod[name]) for name in sorted(preprod) if name in used}


def merge_specs(preprod_urls, specs):
    """'set-repo' specs: pre-production URLs first, then user *specs*.

    'bsp overlay set-repo' replaces a repo's whole entry, so a user spec that
    only changes the refspec of a pre-production repo ('<repo>@<ref>') is
    rewritten to keep the pre-production URL. Specs with their own URL win.
    """
    merged = [f"{name}={url}" for name, url in preprod_urls.items()]
    for spec in specs:
        name, sep, ref = spec.partition("@")
        if sep and "=" not in name and "://" not in name and name in preprod_urls:
            spec = f"{name}={preprod_urls[name]}@{ref}"
        merged.append(spec)
    return merged
