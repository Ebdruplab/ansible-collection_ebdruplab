"""Keep polling memory and individual request timeouts bounded."""

import gc
import json
import unittest
import weakref
from types import SimpleNamespace
from unittest.mock import patch

from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils import (
    semaphore_endpoint,
    semaphore_tasks,
)
from ansible_collections.ebdruplab.semaphoreui.plugins.modules import project_workflow_run_wait
from ansible_collections.ebdruplab.semaphoreui.tests.unit.test_endpoints import Response, invoke


class TrackedRecord(dict):
    """A decoded JSON object whose lifetime can be checked without retaining it."""


class WaitEfficiency(unittest.TestCase):
    def poll(self, name, clock_module, args, responses):
        records = []

        def track(data):
            record = TrackedRecord(data)
            records.append(weakref.ref(record))
            return record

        def loads(raw):
            return json.loads(raw, object_hook=track)

        def sleep(seconds):
            self.assertEqual(seconds, 2)
            gc.collect()
            self.assertTrue(records)
            self.assertFalse(any(ref() is not None for ref in records))
            # Advance by the sleep and a quarter-second spent in the first read.
            clock.monotonic.return_value += seconds + 0.25

        params = dict(project_id=7, timeout=3, wait_timeout=4, poll_interval=2, **args)
        with patch.object(clock_module, "time") as clock, patch.object(
            semaphore_endpoint, "json", SimpleNamespace(loads=loads)
        ):
            clock.monotonic.return_value = 10
            clock.sleep.side_effect = sleep
            result, calls = invoke(name, params, responses)
            clock.sleep.assert_called_once()
        self.assertEqual([call.kwargs["timeout"] for call in calls[-2:]], [3, 1.75])
        return result

    def test_workflow_drops_run_and_nodes_before_sleep(self):
        result = self.poll(
            "project_workflow_run_wait",
            project_workflow_run_wait,
            dict(workflow_id=3, run_id=9),
            [
                Response({"run": {"id": 9, "status": "running"}, "nodes": [{"artifacts": "x" * 100000}]}),
                Response({"run": {"id": 9, "status": "success"}}),
            ],
        )
        self.assertEqual(result["state"], "success")
        self.assertEqual(result["attempts"], 2)

    def test_retry_drops_source_payload_and_task_details_before_sleep(self):
        result = self.poll(
            "project_task_retry",
            semaphore_tasks,
            dict(task_id=5),
            [
                Response({"id": 5, "template_id": 1, "status": "error", "params": {"data": "x" * 100000}}),
                Response({"id": 6, "status": "waiting", "artifacts": "y" * 100000}),
                Response({"id": 6, "status": "running"}),
                Response({"id": 6, "status": "success"}),
            ],
        )
        self.assertEqual(result, dict(task_id=6, task_status="success", changed=True, status=200))
