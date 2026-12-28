"""Read-only report contracts against the Semaphore 2.20 task and workflow data models."""

import io
import unittest
from datetime import datetime
from unittest.mock import patch
from urllib.error import HTTPError

from ansible_collections.ebdruplab.semaphoreui.plugins.modules import (
    project_task_overdue,
    project_workflow_run_wait,
)
from ansible_collections.ebdruplab.semaphoreui.tests.unit.test_endpoints import (
    BASE,
    PROJECT,
    Failed,
    Response,
    invoke,
)

PROJECT_ARGS = {"project_id": 7}
WORKFLOW_ARGS = {**PROJECT_ARGS, "workflow_id": 3}
RUN_ARGS = {**WORKFLOW_ARGS, "run_id": 9}
PREFIX = BASE + PROJECT
RUN_PATH = PREFIX + "/workflows/3/runs/9"
TASKS = [
    {
        "id": 8,
        "template_id": 3,
        "status": "success",
        "secret": "private",
        "start": "2026-04-04T10:00:00Z",
        "end": "2026-04-04T12:00:08+02:00",
    },
    {
        "id": 7,
        "template_id": 3,
        "status": "error",
        "environment": "private",
        "start": "2026-04-04T10:00:00.500000000Z",
        "end": "2026-04-04T10:00:01.5Z",
    },
    {"id": 6, "template_id": 1, "status": "waiting_confirmation"},
    {"id": 5, "template_id": 1, "status": "stopped", "artifacts": "private"},
]


def run_detail(state, nodes=None):
    run = {**PROJECT_ARGS, "workflow_template_id": 3, "id": 9, "status": state, "environment": "private"}
    return Response({"run": run, "nodes": nodes})


class ReportTests(unittest.TestCase):
    def test_summary_is_scoped_and_excludes_secrets(self):
        result, calls = invoke("project_task_summary", PROJECT_ARGS, [Response(TASKS)], check=True)
        self.assertEqual(calls[0].args[0], PREFIX + "/tasks/last?count=100")
        self.assertEqual(
            result["summary"],
            {
                "total": 4,
                "finished": 3,
                "unfinished": 1,
                "timed": 2,
                "success_percent": 33.33,
                "mean_seconds": 4.5,
                "median_seconds": 4.5,
                "max_seconds": 8,
                "status_counts": {"success": 1, "error": 1, "waiting_confirmation": 1, "stopped": 1},
            },
        )
        self.assertEqual(result["unfinished_task_ids"], [6])
        self.assertEqual(result["error_task_ids"], [7])
        self.assertNotIn("private", str(result))
        self.assertFalse(result["changed"])
        self.assertEqual(calls[0].kwargs["method"], "GET")

    def test_summary_never_uses_invalid_or_unfinished_times(self):
        records = [
            {"id": 8, "status": "success", "start": "2026-01-02T00:00:00Z", "end": "2026-01-01T00:00:00Z"},
            {"id": 9, "status": "error", "start": "2026-01-02", "end": "invalid"},
            {"id": 10, "status": "running", "start": "2026-01-02T00:00:00Z", "end": "2026-01-03T00:00:00Z"},
        ]
        result, _ = invoke("project_task_summary", PROJECT_ARGS, [Response(records)])
        self.assertEqual(result["summary"]["timed"], 0)
        self.assertNotIn("median_seconds", result["summary"])

    def test_grouped_statistics_are_sorted(self):
        records = [*TASKS, {"id": 4, "status": "stopped", "template_id": 0}]
        result, calls = invoke("project_template_statistics", PROJECT_ARGS, [Response(records)])
        self.assertEqual([x["template_id"] for x in result["templates"]], [1, 3])
        self.assertEqual(result["templates"][1]["success_percent"], 50)
        self.assertEqual(result["unassigned"], 1)
        self.assertEqual(calls[0].args[0], PREFIX + "/tasks/last?count=100")
        self.assertNotIn("private", str(result))

    def test_template_sample_respects_cap(self):
        for name in ("project_task_summary", "project_task_overdue"):
            params = {**PROJECT_ARGS, "count": 1, "template_id": 3}
            if name == "project_task_overdue":
                params["age_seconds"] = 60
            result, calls = invoke(name, params, [Response(TASKS)])
            self.assertEqual(calls[0].args[0], PREFIX + "/templates/3/tasks/last?count=1")
            if name == "project_task_summary":
                self.assertEqual(result["summary"]["total"], 1)
            else:
                self.assertEqual(result["sample_size"], 1)

    def test_empty_history_means_no_success_rate(self):
        for name, args in [
            ("project_task_summary", PROJECT_ARGS),
            ("project_workflow_statistics", WORKFLOW_ARGS),
        ]:
            result, _ = invoke(name, args, [Response(None)])
            self.assertEqual(
                result["summary"],
                {"total": 0, "finished": 0, "unfinished": 0, "status_counts": {}, "timed": 0},
            )

    def test_overdue_includes_queued_tasks(self):
        items = [
            {"id": 5, "status": "waiting", "created": "2026-04-04T10:00:00Z"},
            {"id": 4, "status": "running", "created": "2026-04-04T10:00:01Z"},
            {"id": 3, "status": "rejected", "created": "private"},
            {"id": 2, "status": "running", "created": "2026-04-05T00:00:00Z"},
            {"id": 1, "status": "success"},
        ]
        with patch.object(project_task_overdue, "datetime") as clock:
            clock.now.return_value = datetime.fromisoformat("2026-04-04T10:01:00+00:00")
            result, _ = invoke("project_task_overdue", {**PROJECT_ARGS, "age_seconds": 60}, [Response(items)])
        self.assertEqual(result["overdue"], [{"task_id": 5, "state": "waiting", "age_seconds": 60}])
        self.assertEqual(result["unknown_age_ids"], [3, 2])
        self.assertNotIn("private", str(result))

    def test_revision_statistics(self):
        runs = [
            {"id": 1, "status": "success", "revision_id": 4},
            {"id": 2, "status": "approval", "revision_id": 4, "environment": "private"},
            {"id": 3, "status": "failed", "revision_id": 4},
            {"id": 4, "status": "success", "revision_id": 3},
        ]
        result, calls = invoke(
            "project_workflow_statistics", {**WORKFLOW_ARGS, "revision_id": 4}, [Response(runs)]
        )
        self.assertEqual(calls[0].args[0], PREFIX + "/workflows/3/runs")
        self.assertEqual(result["summary"]["total"], 3)
        self.assertEqual(result["summary"]["success_percent"], 50)
        self.assertEqual(result["approval_run_ids"], [2])
        self.assertEqual(result["failed_run_ids"], [3])
        self.assertNotIn("private", str(result))

    def test_workflow_summary_uses_pinned_details(self):
        nodes = [
            {"node": {"id": 1}, "task": {"id": 41, "status": "error", "secret": "private"}},
            {"node": {"id": 2, "approval_message": "private"}, "approval": {"status": "pending"}},
            {"node": {"id": 3}, "delay": {"status": "waiting"}},
            {"node": {"id": 4}},
        ]
        result, calls = invoke("project_workflow_run_summary", RUN_ARGS, [run_detail("approval", nodes)])
        self.assertEqual(calls[0].args[0], RUN_PATH)
        self.assertEqual(result["pending_approval_node_ids"], [2])
        self.assertEqual(result["failed_task_ids"], [41])
        self.assertEqual(result["nodes"][2]["state"], "waiting")
        self.assertFalse(result["finished"])
        self.assertEqual(result["unrecorded"], 1)
        self.assertNotIn("private", str(result))

    def test_graph_reports_cycles_and_parallel_layers(self):
        graph = {
            "id": 3,
            "nodes": [{"id": i, "template_id": 12, "task_params": "private"} for i in range(1, 7)]
            + [{"id": 7, "kind": "note"}],
            "edges": [
                {"source_node_id": source, "destination_node_id": destination}
                for source, destination in ((1, 3), (2, 3), (1, 3), (4, 5), (5, 4), (5, 6))
            ],
        }
        result, calls = invoke("project_workflow_graph", WORKFLOW_ARGS, [Response(graph)])
        self.assertEqual(calls[0].args[0], PREFIX + "/workflows/3")
        self.assertEqual(result["layers"], [{"node_ids": [1, 2]}, {"node_ids": [3]}])
        self.assertEqual(result["blocked_node_ids"], [4, 5, 6])
        self.assertEqual(result["leaf_node_ids"], [3, 6])
        self.assertEqual(result["template_ids"], [12])
        self.assertTrue(result["has_cycle"])
        self.assertNotIn("private", str(result))
        graph["edges"].append({"source_node_id": 1, "destination_node_id": 99})
        with self.assertRaises(Failed):
            invoke("project_workflow_graph", WORKFLOW_ARGS, [Response(graph)])

    def test_wait_polls_until_terminal(self):
        with patch.object(project_workflow_run_wait, "time") as clock:
            clock.monotonic.return_value = 10
            result, calls = invoke(
                "project_workflow_run_wait",
                RUN_ARGS,
                [run_detail("approval"), run_detail("running"), run_detail("success")],
            )
            self.assertEqual(clock.sleep.call_count, 2)
        self.assertEqual(result["attempts"], 3)
        self.assertTrue(result["finished"])
        self.assertTrue(all(c.args[0] == RUN_PATH and c.kwargs["method"] == "GET" for c in calls))
        self.assertFalse(result["changed"])
        self.assertNotIn("private", str(result))

    def test_wait_timeout_and_single_poll(self):
        with patch.object(project_workflow_run_wait, "time") as clock:
            clock.monotonic.return_value = 0
            for check in (True, False):
                params = {**RUN_ARGS, "return_on_approval": not check}
                result, _ = invoke("project_workflow_run_wait", params, [run_detail("approval")], check=check)
                self.assertFalse(result["finished"])
            clock.sleep.assert_not_called()
            clock.monotonic.side_effect = [0, 0, 1]
            with self.assertRaisesRegex(Failed, "Timed out"):
                invoke("project_workflow_run_wait", {**RUN_ARGS, "wait_timeout": 1}, [run_detail("running")])
            clock.sleep.assert_called_once_with(1)

    def test_wait_failed_or_stopped(self):
        for state in ("failed", "stopped"):
            with self.assertRaises(Failed):
                invoke("project_workflow_run_wait", RUN_ARGS, [run_detail(state)])
            result, _ = invoke(
                "project_workflow_run_wait", {**RUN_ARGS, "fail_on_error": False}, [run_detail(state)]
            )
            self.assertTrue(result["finished"])

    def test_invalid_input_before_network(self):
        for name, args in [
            ("project_workflow_run_wait", {**RUN_ARGS, "wait_timeout": 0}),
            ("project_workflow_run_wait", {**RUN_ARGS, "poll_interval": 0}),
            ("project_workflow_statistics", {**WORKFLOW_ARGS, "revision_id": -1}),
            ("project_task_overdue", {**PROJECT_ARGS, "age_seconds": 0}),
            ("project_task_summary", {**PROJECT_ARGS, "template_id": 0}),
            ("project_template_statistics", {**PROJECT_ARGS, "count": 201}),
            ("project_workflow_graph", {**WORKFLOW_ARGS, "workflow_id": -4}),
        ]:
            with self.subTest(name=name), self.assertRaises(Failed):
                invoke(name, args)

    def test_untrusted_or_cross_project_response_is_rejected(self):
        for response in [
            run_detail("private"),
            run_detail("success", [{"node": {"id": False}}]),
            Response({"run": {"id": 10, "status": "success"}}),
            Response({"run": {"id": 9, "status": "success", "project_id": 1}}),
            HTTPError(BASE, 403, "denied", {}, io.BytesIO(b'{"error":"private"}')),
        ]:
            with self.assertRaises(Failed) as failure:
                invoke("project_workflow_run_summary", RUN_ARGS, [response])
            self.assertNotIn("private", str(failure.exception))
