# SPDX-License-Identifier: MIT
"""Regression tests for Semaphore responses that omit zero-valued project fields."""

import unittest

from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils.semaphore_project import plan_project_update


class ProjectUpdateTest(unittest.TestCase):
    def test_existing_project_with_omitted_defaults(self):
        current = {"id": 7, "name": "Example", "type": "server", "alert_chat": "Ansible"}
        desired = {"name": "Example", "alert_chat": "Ansible", "alert": False, "max_parallel_tasks": 0}
        for demo in (True, False):
            with self.subTest(demo=demo):
                before, after, payload = plan_project_update(current, {**desired, "demo": demo, "type": ""}, 7)
                self.assertEqual(before, desired)
                self.assertEqual(before, after)
                self.assertNotIn("demo", payload)
                self.assertEqual(payload["type"], "server")

    def test_partial_update_preserves_settings(self):
        current = {
            "id": 7,
            "name": "Example",
            "alert": True,
            "alert_chat": "Ops",
            "max_parallel_tasks": 3,
            "default_secret_storage_id": 12,
            "created": "ignored",
        }
        before, after, payload = plan_project_update(current, {"max_parallel_tasks": 0}, 7)
        self.assertEqual(before, {"max_parallel_tasks": 3})
        self.assertEqual(after, {"max_parallel_tasks": 0})
        self.assertEqual(payload, {**{k: v for k, v in current.items() if k != "created"}, **after})
        self.assertEqual(current["max_parallel_tasks"], 3)
