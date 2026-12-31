"""Regression tests for bounded project scans and task reporting."""

import unittest
from datetime import datetime
from statistics import mean, median

from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils.semaphore_reports import timestamp
from ansible_collections.ebdruplab.semaphoreui.tests.unit.test_endpoints import Failed, Response, invoke
from ansible_collections.ebdruplab.semaphoreui.tests.unit.test_project_audits import GROUPS


class ProjectScanTests(unittest.TestCase):
    def test_health_orders_findings_by_resource_and_preserves_field_order(self):
        templates = [
            {"id": 8, "repository_id": 25, "view_id": 26, "environment_ids": [27, 24]},
            {"id": 2, "environment_id": 23, "inventory_id": 10},
            {"id": 3, "environment_id": 22, "environment_ids": []},
        ]
        rows = [[], [{"id": 10, "ssh_key_id": 30}], [], [], templates, [], [], []]
        result, calls = invoke("project_health", {"project_id": 7}, [Response(items) for items in rows])
        self.assertEqual(len(calls), 8)
        self.assertEqual([item["target_id"] for item in result["unresolved"]], [23, 25, 26, 27, 24, 30])
        self.assertEqual(result["counts"]["template"], 3)

    def test_resource_scan_uses_only_the_requested_page_for_references(self):
        rows = [{"id": i} for i in range(1000, 0, -1)]
        for cursor, expected, more in [(40, [41, 42], True), (998, [999, 1000], False), (1000, [], False)]:
            with self.subTest(cursor=cursor):
                result, calls = invoke(
                    "project_resource_unused",
                    {"project_id": 7, "resource": "inventory", "limit": 2, "after_id": cursor},
                    [Response(rows)] + [Response(GROUPS) for _ in expected],
                )
                self.assertEqual(len(calls), 1 + len(expected))
                self.assertEqual(result["checked_ids"], expected)
                self.assertEqual(result["has_more"], more)
                self.assertEqual(result["next_after_id"], expected[-1] if expected else cursor)

    def test_resource_scan_validates_rows_outside_requested_page(self):
        for response in [
            Response([{"id": 1}, {"id": 2}, {"id": 2}]),
            Response([{"id": 1}, {"id": 3, "project_id": 8}]),
            Response([{"id": 1}], headers={"X-Has-Next": "unknown"}),
        ]:
            with self.assertRaises(Failed):
                invoke(
                    "project_resource_unused",
                    {"project_id": 7, "resource": "inventory", "limit": 1},
                    [response],
                )

    def test_filtered_members_are_sorted_and_roles_counted_once(self):
        members = [
            {"id": 5, "roles": ["OWNER", "reader"], "mapped_roles": [{"role": "Reader"}]},
            {"id": 1, "role": "owner"},
            {"id": 3, "mapped_roles": [{"role": "reader"}]},
        ]
        result, _ = invoke("project_member_audit", {"project_id": 7, "role": "Reader"}, [Response(members)])
        self.assertEqual([m["user_id"] for m in result["members"]], [3, 5])
        self.assertEqual(result["role_counts"], {"reader": 2, "owner": 1})


class TaskReportTests(unittest.TestCase):
    def test_terminal_submission_skips_poll_and_keeps_last_http_status(self):
        response = Response({"id": 5, "status": "success", "secret": "private"}, status=201)
        result, calls = invoke("project_template_run", {"project_id": 7, "template_id": 3}, [response])
        self.assertEqual([call.kwargs["method"] for call in calls], ["POST"])
        self.assertEqual(result, {"changed": True, "task_id": 5, "task_status": "success", "status": 201})

    def test_terminal_retry_honors_failure_policy_without_repolling(self):
        params = {"project_id": 7, "task_id": 4}
        for state in ("error", "stopped"):
            with self.subTest(state=state):
                old = {"id": 4, "status": "error", "template_id": 2}
                new = {"id": 5, "status": state, "secret": "private"}
                with self.assertRaises(Failed) as failure:
                    invoke("project_task_retry", params, [Response(old), Response(new)])
                error = failure.exception.args[0]
                self.assertTrue(error["changed"])
                self.assertEqual(error["task_id"], 5)
                self.assertEqual(error["task_status"], state)
                self.assertNotIn("private", str(error))
                result, calls = invoke(
                    "project_task_retry", {**params, "fail_on_error": False}, [Response(old), Response(new)]
                )
                self.assertEqual([call.kwargs["method"] for call in calls], ["GET", "POST"])
                self.assertEqual(result["task_status"], state)

    def test_fractional_times_require_digits_and_an_explicit_offset(self):
        start = "2026-01-01T10:00:00."
        for offset in ("+01:00", "-03:30", "Z"):
            with self.subTest(offset=offset):
                expected = datetime.fromisoformat(start + "123456" + ("+00:00" if offset == "Z" else offset))
                self.assertEqual(timestamp(start + "123456789" + offset), expected)
        for fraction in ("123456", "123456junkZ", "Z", "12+invalid"):
            self.assertIsNone(timestamp(start + fraction))


class ExecutionStatisticsTests(unittest.TestCase):
    def test_revision_statistics_keep_input_order_and_exact_durations(self):
        params = {"project_id": 7, "workflow_id": 3, "revision_id": 1}
        selected = {"revision_id": 1, "start": "2026-03-01T10:00:00Z", "params": "private"}
        durations = [10.1235, 3.1254, 0.456789, 0.500001]
        runs = [
            {**selected, "id": 8, "status": "approval"},
            {**selected, "id": 7, "status": "failed", "end": "2026-03-01T10:00:10.123500Z"},
            {**selected, "id": 6, "status": "stopped", "end": "2026-03-01T10:00:03.125400Z"},
            {**selected, "id": 5, "status": "success", "end": "2026-03-01T10:00:00.456789999Z"},
            {**selected, "id": 4, "status": "failed", "end": "2026-03-01T10:00:00.500001Z"},
            {**selected, "id": 3, "status": "approval", "end": "2026-03-01T10:00:16Z"},
            {"id": 2, "status": "failed", "revision_id": True},
            {"id": 1, "status": "success", "revision_id": 2},
        ]
        result, calls = invoke("project_workflow_statistics", params, [Response(runs)])
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["failed_run_ids"], [7, 4])
        self.assertEqual(result["approval_run_ids"], [8, 3])
        self.assertEqual(result["summary"], {
            "total": 6,
            "status_counts": {"approval": 2, "failed": 2, "stopped": 1, "success": 1},
            "finished": 4,
            "unfinished": 2,
            "timed": 4,
            "success_percent": 25,
            "mean_seconds": round(mean(durations), 3),
            "median_seconds": round(median(durations), 3),
            "max_seconds": round(max(durations), 3),
        })
        self.assertNotIn("private", str(result))

    def test_revision_filter_never_skips_validation_of_other_runs(self):
        params = {"project_id": 7, "workflow_id": 3, "revision_id": 1}
        for invalid in [{"project_id": 8}, {"workflow_template_id": 4}, {"status": "unknown"}, {"id": False}]:
            rows = [
                {"id": 2, "revision_id": 1, "status": "success"},
                {"id": 1, "revision_id": 2, "status": "success", **invalid},
            ]
            with self.subTest(invalid=invalid), self.assertRaises(Failed):
                invoke("project_workflow_statistics", params, [Response(rows)])

    def test_interleaved_templates_have_independent_duration_samples(self):
        base = {"status": "success", "start": "2026-03-01T10:00:00Z"}
        rows = [
            {**base, "id": 7, "template_id": 4, "end": "2026-03-01T10:00:10Z"},
            {**base, "id": 6, "template_id": 2, "end": "2026-03-01T10:00:02.3456Z"},
            {**base, "id": 5, "template_id": 4, "end": "2026-03-01T10:00:01Z"},
            {**base, "id": 4, "template_id": 3, "end": "malformed"},
            {**base, "id": 3, "template_id": 4, "end": "2026-03-01T10:00:03Z"},
            {"id": 2, "status": "error", "template_id": 4},
            {"id": 1, "status": "error", "template_id": False},
        ]
        result, _ = invoke("project_template_statistics", {"project_id": 7}, [Response(rows)])
        self.assertEqual(result["unassigned"], 1)
        self.assertEqual([row["template_id"] for row in result["templates"]], [2, 3, 4])
        single, untimed, group = result["templates"]
        for metric in ("mean_seconds", "median_seconds", "max_seconds"):
            self.assertEqual(single[metric], 2.346)
            self.assertNotIn(metric, untimed)
        self.assertEqual(group["median_seconds"], 3)
        self.assertEqual(group["max_seconds"], 10)
        self.assertEqual(group["success_percent"], 75)
        self.assertEqual(group["timed"], 3)

    def test_task_ids_keep_input_order_and_exclude_stopped(self):
        statuses = ["running", "error", "stopped", "rejected", "error", "starting"]
        rows = [{"id": 10 - index, "status": state} for index, state in enumerate(statuses)]
        result, _ = invoke("project_task_summary", {"project_id": 7}, [Response(rows)])
        self.assertEqual(result["unfinished_task_ids"], [10, 7, 5])
        self.assertEqual(result["error_task_ids"], [9, 6])
        self.assertEqual(result["summary"]["success_percent"], 0)
