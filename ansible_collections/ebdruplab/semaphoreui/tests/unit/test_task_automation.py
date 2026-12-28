"""Offline checks for task submission, polling and safe retry."""

import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils import (
    semaphore_tasks as tasks,
)
from ansible_collections.ebdruplab.semaphoreui.tests.unit.test_endpoints import (
    BASE,
    Failed,
    Response,
    invoke,
)

WAIT = "project_task_wait"
RUN = "project_template_run"
RETRY = "project_task_retry"
EXISTING = {"project_id": 7, "task_id": 5}
TEMPLATE = {"project_id": 7, "template_id": 42}
URL = BASE + "/project/7/tasks"


def task(state, task_id=5, **extra):
    return Response({**TEMPLATE, "id": task_id, "status": state, **extra})


class TaskAutomationTest(unittest.TestCase):
    def setUp(self):
        self.clock = self.enterContext(patch.object(tasks, "time"))
        self.clock.monotonic.return_value = 10

    def test_wait_reads_only_the_requested_task_even_in_check_mode(self):
        states = ("waiting", "starting", "running", "waiting_confirmation", "confirmed", "success")
        result, calls = invoke(
            WAIT,
            dict(EXISTING, poll_interval=3, session_cookie="semaphore=test"),
            [task(state, environment="private") for state in states],
            check=True,
        )
        self.assertEqual(result, {"task_id": 5, "task_status": "success", "status": 200, "changed": False})
        self.assertEqual(len(calls), len(states))
        self.assertEqual(self.clock.sleep.call_count, len(states) - 1)
        self.clock.sleep.assert_called_with(3)
        for call in calls:
            self.assertEqual(call.args[0], URL + "/5")
            self.assertEqual(call.kwargs["method"], "GET")
            self.assertEqual(call.kwargs["headers"]["Cookie"], "semaphore=test")
            self.assertEqual(call.kwargs["follow_redirects"], "none")
            self.assertTrue(call.kwargs["validate_certs"])

    def test_non_success_terminal_states(self):
        for state in ("stopped", "error"):
            with self.subTest(state=state):
                with self.assertRaises(Failed) as failure:
                    invoke(WAIT, EXISTING, [task(state, secret="private")])
                self.assertEqual(failure.exception.args[0]["task_status"], state)
                self.assertFalse(failure.exception.args[0]["changed"])
                self.assertNotIn("private", str(failure.exception))
                result, _ = invoke(WAIT, dict(EXISTING, fail_on_error=False), [task(state)])
                self.assertEqual(result["task_status"], state)
        self.clock.sleep.assert_not_called()

    def test_timeout_bounds_sleep_without_stopping_or_reposting(self):
        self.clock.monotonic.side_effect = [10, 10, 10.5, 12]
        with self.assertRaises(Failed) as failure:
            invoke(RUN, dict(TEMPLATE, wait_timeout=2, poll_interval=10), [task("waiting"), task("running")])
        self.clock.sleep.assert_called_once_with(1.5)
        result = failure.exception.args[0]
        self.assertTrue(result["changed"])
        self.assertEqual(result["task_id"], 5)
        self.assertEqual(result["task_status"], "running")
        self.assertIn("Timed out", result["msg"])

    def test_unknown_status_or_wrong_task_fails_without_further_reads(self):
        for response in (
            task("unknown"),
            task("success", 8),
            task("success", project_id=8),
            task("success", True),
            Response([]),
            Response({}),
        ):
            with self.subTest(response=response), self.assertRaises(Failed):
                invoke(WAIT, EXISTING, [response])
        self.clock.sleep.assert_not_called()

    def test_submit_once_then_poll_new_id_with_budget(self):
        overrides = {"inventory_id": 10, "params": {"dry_run": True}, "environment": {"release": "private"}}
        result, calls = invoke(
            RUN,
            dict(TEMPLATE, task=overrides, wait_timeout=20),
            [task("waiting"), task("running"), task("success", artifacts="private")],
        )
        self.assertEqual(result, {"changed": True, "task_id": 5, "task_status": "success", "status": 200})
        self.assertEqual([c.kwargs["method"] for c in calls], ["POST", "GET", "GET"])
        self.assertEqual([c.args[0] for c in calls], [URL, URL + "/5", URL + "/5"])
        self.assertEqual(calls[0].kwargs["timeout"], 30)
        self.assertEqual(calls[1].kwargs["timeout"], 20)
        payload = json.loads(calls[0].kwargs["data"])
        self.assertEqual(
            payload, dict(overrides, template_id=42, environment=json.dumps(overrides["environment"]))
        )

    def test_async_submit_returns_only_safe_metadata(self):
        result, calls = invoke(
            RUN,
            dict(TEMPLATE, wait=False),
            [Response({"id": 8, "status": "waiting", "secret": "private"}, status=201)],
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(result, {"changed": True, "task_id": 8, "task_status": "waiting", "status": 201})

    def test_submission_check_mode_does_not_send_or_expose_secrets(self):
        for module, params, responses in (
            (RUN, TEMPLATE, []),
            (RETRY, EXISTING, [task("error", environment='{"x":"private"}')]),
        ):
            with self.subTest(module=module):
                result, calls = invoke(
                    module, dict(params, task={"secret": {"pass": "private"}}), responses, check=True
                )
                self.assertTrue(result["changed"] and result["skipped_execution"])
                self.assertEqual(result["template_id"], 42)
                self.assertNotIn("private", str(result))
                self.assertEqual([c.kwargs["method"] for c in calls], ["GET"] if module == RETRY else [])

    def test_retry_uses_only_retryable_fields_and_polls_the_new_id(self):
        result, calls = invoke(
            RETRY,
            dict(EXISTING, task={"inventory_id": 10, "secret": {"x": "fresh"}}),
            [
                task(
                    "error",
                    environment="{}",
                    inventory_id=8,
                    params={"limit": ["web"]},
                    secret="old",
                    message="private",
                    user_id=4,
                    artifacts="private",
                    runner_id=9,
                    schedule_id=2,
                ),
                task("waiting", 6),
                task("success", 6),
            ],
        )
        self.assertEqual(result["task_id"], 6)
        self.assertTrue(result["changed"])
        self.assertEqual([c.kwargs["method"] for c in calls], ["GET", "POST", "GET"])
        self.assertEqual([c.args[0] for c in calls], [URL + "/5", URL, URL + "/6"])
        self.assertEqual(
            json.loads(calls[1].kwargs["data"]),
            {
                "template_id": 42,
                "inventory_id": 10,
                "environment": "{}",
                "params": {"limit": ["web"]},
                "secret": json.dumps({"x": "fresh"}),
            },
        )

    def test_retry_refuses_nonfailed_tasks_and_invalid_sources(self):
        for response in (
            task("success"),
            task("stopped"),
            task("rejected"),
            task("waiting_confirmation"),
            task("running"),
            task("error", template_id=None),
            task("error", workflow_run_id=7),
            task("error", project_id=4),
            task("error", 9),
        ):
            with self.subTest(response=response), self.assertRaises(Failed):
                invoke(RETRY, EXISTING, [response])

    def test_refuse_lost_or_reused_submission_ids(self):
        for response in (
            Response({}),
            Response({"id": 0}),
            task("running"),
            task("running", 7, template_id=90),
        ):
            with self.subTest(response=response), self.assertRaises(Failed) as failure:
                invoke(RETRY, EXISTING, [task("error"), response])
            self.assertTrue(failure.exception.args[0]["changed"])

    def test_validate_before_launch(self):
        for extra in (
            {"template_id": 0},
            {"project_id": 0},
            {"wait_timeout": -1},
            {"poll_interval": 0},
            {"task": {"id": 2}},
            {"task": {"template_id": 3}},
            {"task": {"workflow_node_id": 1}},
            {"task": {"inventory_id": -1}},
            {"task": {"params": "private"}},
            {"task": {"secret": "private"}},
            {"task": {"environment": "[1]"}},
        ):
            with self.subTest(extra=extra), self.assertRaises(Failed) as failure:
                invoke(RUN, dict(TEMPLATE, **extra))
            self.assertNotIn("private", str(failure.exception))

    def test_http_failure_after_accepted_run_keeps_id_and_hides_secrets(self):
        with self.assertRaises(Failed) as failure:
            invoke(
                RUN,
                TEMPLATE,
                [
                    task("waiting"),
                    HTTPError(URL, 503, "outage", {}, io.BytesIO(b'{"error":"private"}')),
                ],
            )
        result = failure.exception.args[0]
        self.assertEqual(result["status"], 503)
        self.assertTrue(result["changed"])
        self.assertEqual(result["task_id"], 5)
        self.assertNotIn("private", str(result))

    def test_uncertain_submission_is_never_reposted(self):
        with self.assertRaises(Failed) as failure:
            invoke(RUN, TEMPLATE, [TimeoutError("private")])
        self.assertNotIn("private", str(failure.exception))


if __name__ == "__main__":
    unittest.main()
