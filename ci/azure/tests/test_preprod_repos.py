"""Unit tests for ci/azure/preprod_repos.py and the pre-production list."""

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import preprod_repos as pr  # noqa: E402
import setup_overlay as so  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

# Pre-production repos listed ahead of the registry (no kas file defines
# them yet); anything else in the list must be a registry repo name.
NOT_YET_IN_REGISTRY = set()


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class HttpsUrlTest(unittest.TestCase):
    def test_azure_ssh_converted(self):
        self.assertEqual(pr.https_url("git@ssh.dev.azure.com:v3/Org/Proj/preprod-meta-x"),
                         "https://dev.azure.com/Org/Proj/_git/preprod-meta-x")
        self.assertEqual(pr.https_url("ssh://git@ssh.dev.azure.com/v3/Org/Proj/meta-x/"),
                         "https://dev.azure.com/Org/Proj/_git/meta-x")

    def test_other_urls_unchanged(self):
        for url in ("https://dev.azure.com/Org/Proj/_git/meta-x", "https://github.com/o/meta-x.git"):
            self.assertEqual(pr.https_url(f" {url} "), url)


class EnabledTest(unittest.TestCase):
    def test_values(self):
        self.assertTrue(pr.enabled({"BSP_PREPROD": "True"}))
        for env in ({}, {"BSP_PREPROD": "False"}, {"BSP_PREPROD": " "}):
            self.assertFalse(pr.enabled(env))


class KasRepoNamesTest(unittest.TestCase):
    def test_follows_local_includes_only(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "a.yml", "header:\n  version: 14\n  includes:\n    - sub/b.yml\n"
                              "    - repo: meta-x\n      file: kas/x.yml\n"
                              "repos:\n  poky:\n    url: u\n")
            write(d, "sub/b.yml", "header:\n  version: 14\n  includes:\n    - a.yml\n"
                                  "repos:\n  meta-modular-bsp-nxp:\n    url: u\n")
            names = pr.kas_repo_names(["a.yml", "missing.yml"], d)
        self.assertEqual(names, {"poky", "meta-modular-bsp-nxp"})


class MergeSpecsTest(unittest.TestCase):
    URLS = {"meta-a": "https://dev.azure.com/O/P/_git/preprod-meta-a"}

    def test_preprod_url_kept_for_ref_override(self):
        self.assertEqual(pr.merge_specs(self.URLS, ["meta-a@feat/x", "meta-b@y"]),
                         [f"meta-a={self.URLS['meta-a']}",
                          f"meta-a={self.URLS['meta-a']}@feat/x",
                          "meta-b@y"])

    def test_explicit_url_wins(self):
        specs = ["meta-a=https://h/a.git@x", "https://h/meta-a.git@y"]
        self.assertEqual(pr.merge_specs(self.URLS, specs)[1:], specs)

    def test_nothing(self):
        self.assertEqual(pr.merge_specs({}, ["meta-a@x"]), ["meta-a@x"])


class PreprodListTest(unittest.TestCase):
    """The shipped list matches the registry."""

    def setUp(self):
        self.preprod = pr.load_list(os.path.join(ROOT, pr.PREPROD_LIST))

    def test_urls_become_azure_https(self):
        for name, url in self.preprod.items():
            self.assertTrue(pr.https_url(url).startswith("https://dev.azure.com/"), name)

    def test_keys_are_registry_repo_names(self):
        kas_files = []
        for top in ("vendors", "features", "yocto", "isar"):
            for dirpath, _, files in os.walk(os.path.join(ROOT, top)):
                kas_files += [os.path.relpath(os.path.join(dirpath, f), ROOT)
                              for f in files if f.endswith((".yml", ".yaml"))]
        names = pr.kas_repo_names(kas_files, ROOT)
        self.assertFalse(set(self.preprod) - names - NOT_YET_IN_REGISTRY,
                         "unknown repo names in preprod-repos.yaml")
        # Drop a name from NOT_YET_IN_REGISTRY once the registry uses it.
        self.assertFalse(NOT_YET_IN_REGISTRY & names, "NOT_YET_IN_REGISTRY is stale")


class PipelineResourcesTest(unittest.TestCase):
    """azure-pipelines.yml declares and uses exactly the listed repositories.

    With "Protect access to repositories in YAML pipelines" System.AccessToken
    only reaches repositories the run references.
    """

    def test_resources_and_uses_match_list(self):
        import re

        with open(os.path.join(ROOT, "azure-pipelines.yml"), encoding="utf-8") as f:
            text = f.read()
        expected = {}
        for url in pr.load_list(os.path.join(ROOT, pr.PREPROD_LIST)).values():
            m = re.search(r"/_git/([^/]+)$", pr.https_url(url))
            self.assertIsNotNone(m, url)
            expected[m.group(1).replace("-", "_")] = m.group(1)
        declared = dict(re.findall(
            r"- repository: (preprod_\w+)\s+type: git\s+name: EECC_Internal/(\S+)", text))
        self.assertEqual(declared, expected)
        uses = text.split("uses:\n        repositories:\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(sorted(re.findall(r"- (preprod_\w+)", uses)), sorted(expected))


def bsp_available():
    try:
        import bsp.bsp_manager  # noqa: F401
    except ImportError:
        return False
    return True


@unittest.skipUnless(bsp_available(), "bsp-registry-tools not installed")
class PresetTest(unittest.TestCase):
    """Uses bsp-registry-tools (pinned in azure-pipelines.yml) on the real registry."""

    def overrides(self, preset):
        with redirect_stdout(io.StringIO()):
            return so.preprod_overrides(ROOT, {"BSP_PREPROD": "true", "BSP_NAME": preset})

    def test_preset_gets_only_its_repos(self):
        urls = self.overrides("modular-bsp-rsb4810-wrynose")
        # meta-modular-bsp-demos is declared (disabled) by the Rockchip vendor file
        self.assertEqual(sorted(urls), ["meta-modular-bsp-demos", "meta-modular-bsp-rockchip"])
        for url in urls.values():
            self.assertTrue(url.startswith("https://dev.azure.com/"))

    def test_preset_without_preprod_repos(self):
        self.assertEqual(self.overrides("poky-qemuarm64-scarthgap"), {})

    def test_unknown_preset_fails(self):
        with self.assertRaises(ValueError), self.assertLogs(level="ERROR"):
            self.overrides("no-such-preset")


class SetupOverlayPreprodTest(unittest.TestCase):
    def test_off_or_no_preset(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(so.preprod_overrides(ROOT, {"BSP_NAME": "x"}), {})
            self.assertEqual(so.preprod_overrides(ROOT, {"BSP_PREPROD": "true"}), {})

    def test_main_sets_preprod_and_user_overrides(self):
        urls = {"meta-a": "https://dev.azure.com/O/P/_git/preprod-meta-a"}
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "overlays.yaml")
            done = mock.Mock(returncode=0, stdout="", stderr="")
            with mock.patch.dict(os.environ, {"REPO_OVERRIDES": "meta-a@feat/x"}), \
                    mock.patch.object(so, "preprod_overrides", return_value=urls), \
                    mock.patch.object(so.subprocess, "run", return_value=done) as run, \
                    redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(so.main(["x", "/src", out]), 0)
        set_repo = [c.args[0][-1] for c in run.call_args_list if "set-repo" in c.args[0]]
        self.assertEqual(set_repo, [f"meta-a={urls['meta-a']}", f"meta-a={urls['meta-a']}@feat/x"])
        self.assertIn("Building with pre-production repositories: meta-a", buf.getvalue())

    def test_main_fails_on_resolution_error(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(so, "preprod_overrides", side_effect=ValueError("boom")), \
                    redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(so.main(["x", "/src", os.path.join(d, "o.yaml")]), 1)
        self.assertIn("type=error]Pre-production repositories: boom", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
