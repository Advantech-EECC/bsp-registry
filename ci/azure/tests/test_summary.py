"""Unit tests for ci/azure/summary.py (run summary rendering)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import summary  # noqa: E402

MATRIX = {
    "poky_qemux86_64_scarthgap": {"BSP_NAME": "poky-qemux86-64-scarthgap"},
    "poky_harden_qemux86_64_scarthgap": {"BSP_NAME": "poky-harden-qemux86-64-scarthgap"},
    "rock_5b_wrynose": {"BSP_NAME": "rock-5b-wrynose"},
    "jetson_x": {"BSP_NAME": "jetson-x"},
}

RECORDS = [
    {"type": "Job", "id": "j1", "name": "Build BSP poky_qemux86_64_scarthgap",
     "result": "succeeded", "attempt": 1,
     "startTime": "2026-11-23T10:00:00.1234567Z", "finishTime": "2026-11-23T12:34:56.9999999Z"},
    {"type": "Task", "id": "t1", "parentId": "j1", "name": "Deploy artifacts", "result": "succeeded"},
    {"type": "Job", "id": "j2", "name": "Build BSP poky_harden_qemux86_64_scarthgap",
     "result": "failed", "attempt": 2,
     "startTime": "2026-11-23T10:00:00Z", "finishTime": "2026-11-23T10:07:30Z"},
    {"type": "Job", "id": "j3", "name": "Build BSP rock_5b_wrynose", "result": "canceled",
     "startTime": "2026-11-23T10:00:00Z", "finishTime": "2026-11-23T10:08:00Z"},
]


class RenderTest(unittest.TestCase):
    def table_rows(self, text):
        return [l for l in text.splitlines() if l.startswith("| `")]

    def test_empty_matrix(self):
        self.assertIn("No presets were selected", summary.render({}, [], False, False, False))

    def test_rows_failures_first_and_suffix_match_is_exact(self):
        text = summary.render(MATRIX, RECORDS, False, False, False)
        rows = self.table_rows(text)
        self.assertEqual(len(rows), 4)
        self.assertIn("poky-harden-qemux86-64-scarthgap", rows[0])
        self.assertIn("Failed", rows[0])
        self.assertIn("failure-logs-poky-harden-qemux86-64-scarthgap-2", rows[0])
        self.assertIn("Canceled", rows[1])
        self.assertIn("Not run", rows[2])
        self.assertIn("poky-qemux86-64-scarthgap", rows[3])
        self.assertIn("Succeeded", rows[3])

    def test_durations(self):
        text = summary.render(MATRIX, RECORDS, False, False, False)
        self.assertIn("2h 34m", text)
        self.assertIn("7m 30s", text)

    def test_deploy_column_only_when_deploying(self):
        self.assertNotIn("| Deploy |", summary.render(MATRIX, RECORDS, False, False, False))
        text = summary.render(MATRIX, RECORDS, False, True, False)
        self.assertIn("| Deploy |", text)

    def test_mode_line(self):
        text = summary.render(MATRIX, RECORDS, True, False, True)
        self.assertIn("Check only", text)
        self.assertIn("pull request", text)

    def test_repo_overrides_line(self):
        self.assertNotIn("Repo overrides", summary.render(MATRIX, RECORDS, False, False, False))
        text = summary.render(MATRIX, RECORDS, False, False, False, ["meta-a@x", "poky@tag:v1"])
        self.assertIn("**Repo overrides:** `meta-a@x`, `poky@tag:v1`", text)

    def test_build_target_line(self):
        self.assertNotIn("Build target", summary.render(MATRIX, RECORDS, False, False, False))
        text = summary.render(MATRIX, RECORDS, False, False, False, (), "linux-imx")
        self.assertIn("**Build target:** `linux-imx`", text)
        # Check-only runs never use the target.
        self.assertNotIn("Build target", summary.render(MATRIX, RECORDS, True, False, False, (), "linux-imx"))

    def test_no_stats_columns_without_stats(self):
        self.assertNotIn("Sstate reuse", summary.render(MATRIX, RECORDS, False, False, False))

    def test_stats_columns_and_totals(self):
        stats = [
            {"preset": "poky-qemux86-64-scarthgap", "attempt": 1, "tasks_attempted": 5123,
             "tasks_run": 253, "tasks_failed": 0, "sstate_wanted": 2163,
             "sstate_missed": 70, "sstate_match": 96},
            {"preset": "poky-harden-qemux86-64-scarthgap", "attempt": 1, "tasks_attempted": 99,
             "tasks_run": 99, "tasks_failed": 0},
            {"preset": "poky-harden-qemux86-64-scarthgap", "attempt": 2, "tasks_attempted": 300,
             "tasks_run": 290, "tasks_failed": 2},
        ]
        text = summary.render(MATRIX, RECORDS, False, False, False, stats=stats)
        self.assertIn("| Tasks run / total | Sstate reuse |", text)
        rows = self.table_rows(text)
        # Job attempt 2 picks the attempt-2 statistics.
        self.assertIn("| 290 / 300 (2 failed) |", rows[0])
        self.assertIn("| 253 / 5,123 | 96% (70 of 2,163 missed) |", rows[3])
        self.assertIn("**BitBake tasks:** 543 run of 5,423", text)

    def test_pick_stats_falls_back_to_latest_attempt(self):
        items = [{"preset": "p", "attempt": 1, "x": 1}, {"preset": "p", "attempt": 2, "x": 2}]
        self.assertEqual(summary.pick_stats(items, "p", 3)["x"], 2)
        self.assertEqual(summary.pick_stats(items, "p", 1)["x"], 1)
        self.assertIsNone(summary.pick_stats(items, "q", 1))

    def test_index_url_line(self):
        self.assertNotIn("Artifact index", summary.render(MATRIX, RECORDS, False, True, False))
        url = "https://acc.blob.core.windows.net/c/index.html"
        text = summary.render(MATRIX, RECORDS, False, True, False, index_url=url)
        self.assertIn(f"**Artifact index:** [{url}]({url})", text)

    def test_clean_url(self):
        self.assertEqual(summary.clean_url(" https://a/b/index.html?sv=1&sig=secret "),
                         "https://a/b/index.html")
        for bad in ("", "$(INDEX_URL)", "ftp://x", None):
            self.assertEqual(summary.clean_url(bad), "")

    def test_counts(self):
        text = summary.render(MATRIX, RECORDS, False, False, False)
        self.assertIn("1 failed, 1 canceled, 1 not run, 1 succeeded", text)


class PipelineDeployConditionTest(unittest.TestCase):
    """The deploy step, the UpdateIndex job and the Summary job's dependency
    on it use one condition; otherwise Summary can depend on a job that the
    run does not have, and Azure rejects the pipeline."""

    def test_conditions_identical(self):
        import re

        path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "azure-pipelines.yml")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        conds = re.findall(r"\$\{\{ if (and\(eq\(parameters\.deploy, true\), "
                           r"eq\(parameters\.checkoutOnly, false\).*?) \}\}:", text)
        self.assertGreaterEqual(len(conds), 4)  # deploy step, UpdateIndex, dependsOn, INDEX_URL
        self.assertEqual(len(set(conds)), 1, set(conds))


if __name__ == "__main__":
    unittest.main()
