"""Unit tests for ci/azure/build_stats.py."""

import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import build_stats as bs  # noqa: E402

OK_LOG = """\
NOTE: Executing Tasks
Sstate summary: Wanted 2163 Local 2093 Mirrors 0 Missed 70 Current 1210 (96% match, 97% complete)
NOTE: Tasks Summary: Attempted 5123 tasks of which 4870 didn't need to be rerun and all succeeded.
"""

FAILED_KIRKSTONE_LOG = """\
Sstate summary: Wanted 1508 Local 0 Network 0 Missed 1508 Current 0 (0% match, 0% complete)
NOTE: Tasks Summary: Attempted 300 tasks of which 10 didn't need to be rerun and 2 failed.
"""


def write_log(build_dir, rel, text, age=0):
    path = os.path.join(build_dir, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    t = time.time() - age
    os.utime(path, (t, t))
    return path


class ParseTest(unittest.TestCase):
    def test_successful_build(self):
        self.assertEqual(bs.parse(OK_LOG), {
            "tasks_attempted": 5123, "tasks_run": 253, "tasks_failed": 0,
            "sstate_wanted": 2163, "sstate_local": 2093, "sstate_mirrors": 0,
            "sstate_missed": 70, "sstate_current": 1210,
            "sstate_match": 96, "sstate_complete": 97})

    def test_failed_build_and_old_network_wording(self):
        stats = bs.parse(FAILED_KIRKSTONE_LOG)
        self.assertEqual(stats["tasks_failed"], 2)
        self.assertEqual(stats["tasks_run"], 290)
        self.assertEqual(stats["sstate_missed"], 1508)

    def test_nothing(self):
        self.assertEqual(bs.parse("NOTE: nothing here\n"), {})


class CollectTest(unittest.TestCase):
    def test_newest_log_with_statistics_wins(self):
        with tempfile.TemporaryDirectory() as d:
            write_log(d, "build/tmp/log/cooker/qemuarm64/old.log", FAILED_KIRKSTONE_LOG, age=100)
            write_log(d, "build/tmp-glibc/log/cooker/qemuarm64/new.log", OK_LOG, age=10)
            write_log(d, "build/tmp/log/cooker/qemuarm64/newest.log", "no stats\n")
            self.assertEqual(bs.collect(d)["tasks_attempted"], 5123)

    def test_no_logs(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(bs.collect(d), {})


class MainTest(unittest.TestCase):
    def run_main(self, build_dir, out, env):
        buf = io.StringIO()
        with mock.patch.dict(os.environ, env, clear=True), redirect_stdout(buf):
            rc = bs.main(["x", build_dir, out])
        return rc, buf.getvalue()

    def test_writes_json_and_attaches_it(self):
        with tempfile.TemporaryDirectory() as d:
            write_log(d, "build/tmp/log/cooker/m/1.log", OK_LOG)
            out = os.path.join(d, "stats", "p.json")
            rc, text = self.run_main(d, out, {"PRESET": "modular-bsp-x", "ATTEMPT": "2"})
            self.assertEqual(rc, 0)
            with open(out) as f:
                data = json.load(f)
        self.assertEqual((data["preset"], data["attempt"], data["tasks_run"]), ("modular-bsp-x", 2, 253))
        self.assertIn(f"##vso[task.addattachment type=bspstats;name=modular-bsp-x.json]{out}", text)

    def test_no_statistics_attaches_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            rc, text = self.run_main(d, os.path.join(d, "p.json"), {})
        self.assertEqual(rc, 0)
        self.assertNotIn("addattachment", text)


if __name__ == "__main__":
    unittest.main()
