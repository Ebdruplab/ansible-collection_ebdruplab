"""Read-only project audits using Semaphore response shapes from v2.18 and v2.20."""

import io
import unittest
from urllib.error import HTTPError

from ansible_collections.ebdruplab.semaphoreui.tests.unit.test_endpoints import (
    BASE,
    PROJECT,
    Failed,
    Response,
    invoke,
)

GROUPS = dict.fromkeys(("templates", "inventories", "repositories", "integrations", "schedules", "access_keys"))


class ProjectAuditTests(unittest.TestCase):
    def audit(self, name, responses, paths, **args):
        data, calls = invoke(name, {"project_id": 7, **args}, responses, check=True)
        self.assertFalse(data["changed"])
        self.assertNotIn("sensitive", str(data))
        self.assertEqual([call.args[0] for call in calls], [BASE + PROJECT + "/" + path for path in paths])
        for call in calls:
            self.assertEqual(call.kwargs["method"], "GET")
            self.assertEqual(call.kwargs["follow_redirects"], "none")
            self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer example-token")
        return data

    def health(self, templates):
        records = [
            [{"id": 1, "env": "sensitive"}],
            [{"id": 2, "repository_id": 4, "ssh_key_id": 3, "become_key_id": None, "template_id": 5}],
            [{"id": 3, "secret": "sensitive"}],
            [{"id": 4, "ssh_key_id": 3, "git_url": "sensitive"}],
            templates,
            [{"id": 6}],
            [{"id": 7, "auth_secret_id": 3, "workflow_id": 41, "template_id": None}],
            [{"id": 8, "template_id": 5, "repository_id": 4}],
        ]
        return self.audit(
            "project_health",
            [Response(items) for items in records],
            ["environment", "inventory", "keys", "repositories", "templates", "views", "integrations", "schedules"],
        )

    def test_optional_legacy_and_multiple_variable_groups(self):
        result = self.health([
            {"id": 5, "repository_id": 4, "inventory_id": 2, "view_id": 6, "environment_id": 1},
            {"id": 9, "inventory_id": None, "view_id": 0, "environment_ids": [], "environment_id": 42},
        ])
        self.assertTrue(result["healthy"])
        self.assertEqual(result["counts"]["template"], 2)
        self.assertEqual(result["unresolved"], [])
        result = self.health([{"id": 5, "environment_ids": [1, 21], "build_template_id": 31}])
        self.assertFalse(result["healthy"])
        self.assertEqual(result["unresolved"], [
            {"resource": "template", "resource_id": 5, "field": "build_template_id", "target": "template", "target_id": 31},
            {"resource": "template", "resource_id": 5, "field": "environment_ids", "target": "environment", "target_id": 21},
        ])

    def test_unresolved_in_other_resource_kinds(self):
        responses = [
            [], [{"id": 1, "become_key_id": 2}], [], [{"id": 3, "ssh_key_id": 4}], [], [],
            [{"id": 5, "auth_secret_id": 6}], [{"id": 7, "template_id": 8}],
        ]
        data, _ = invoke("project_health", {"project_id": 7}, [Response(items) for items in responses])
        self.assertCountEqual([issue["target_id"] for issue in data["unresolved"]], [2, 4, 6, 8])
        for template in [{"id": 5, "environment_ids": "sensitive"}, {"id": 5, "inventory_id": False}]:
            with self.assertRaises(Failed):
                self.health([template])

    def test_duplicate_names_are_case_sensitive_and_scoped(self):
        views = [{"id": 9, "title": "sensitive"}, {"id": 8, "title": "sensitive"}, {"id": 4, "title": "Sensitive"}]
        result = self.audit("project_resource_duplicates",
                            [Response(views), Response([{"id": 8, "name": "sensitive"}])],
                            ["views", "templates"], resources=["view", "template", "view"])
        self.assertTrue(result["has_duplicates"])
        self.assertEqual(result["duplicates"], [{"resource": "view", "ids": [8, 9]}])
        result = self.audit("project_resource_duplicates",
                            [Response([{"id": 1, "name": "Web"}, {"id": 2, "name": "Web"}])],
                            ["inventory"], resources=["inventory"], include_names=True)
        self.assertEqual(result["duplicates"][0]["name"], "Web")
        self.assertFalse(self.audit("project_resource_duplicates", [Response(None) for _ in range(6)],
                                    ["environment", "inventory", "keys", "repositories", "templates", "views"])["has_duplicates"])

    def test_opt_in_schedule_and_integration_duplicate_names(self):
        schedules = [
            {"id": 9, "name": "nightly", "active": False, "task_params": "sensitive"},
            {"id": 5, "name": "nightly", "active": True},
            {"id": 4, "name": "Nightly", "active": True},
            {"id": 8, "name": "nightly", "active": True},
        ]
        integrations = [
            {"id": 3, "name": "webhook", "secret": "sensitive"},
            {"id": 7, "name": "nightly"},
            {"id": 2, "name": "webhook"},
            {"id": 1, "name": "nightly"},
        ]
        result = self.audit(
            "project_resource_duplicates",
            [Response(schedules), Response(integrations)],
            ["schedules", "integrations"],
            resources=["schedule", "integration", "schedule"],
            include_names=True,
        )
        self.assertTrue(result["has_duplicates"])
        self.assertEqual(result["duplicates"], [
            {"resource": "schedule", "name": "nightly", "ids": [5, 8, 9]},
            {"resource": "integration", "name": "nightly", "ids": [1, 7]},
            {"resource": "integration", "name": "webhook", "ids": [2, 3]},
        ])

    def test_opt_in_duplicate_scans_hide_names_and_validate_records(self):
        for kind in ("integration", "schedule"):
            rows = [{"id": 4, "name": "sensitive"}, {"id": 2, "name": "sensitive"}]
            result = self.audit("project_resource_duplicates", [Response(rows)], [kind + "s"], resources=[kind])
            self.assertEqual(result["duplicates"], [{"resource": kind, "ids": [2, 4]}])
            for bad in ({"id": 3}, {"id": 3, "name": 8}, {"id": 4, "name": "sensitive"},
                        {"id": 3, "name": "sensitive", "project_id": 9}):
                with self.subTest(kind=kind, bad=bad), self.assertRaises(Failed) as failure:
                    invoke("project_resource_duplicates", {"project_id": 7, "resources": [kind]},
                           [Response([*rows, bad])])
                self.assertNotIn("sensitive", str(failure.exception))

    def test_bounded_usage_scan_handles_extra_reference_groups(self):
        records = [{"id": index} for index in (9, 1, 6, 8)]
        for kind, path in (("environment", "environment"), ("key", "keys"), ("inventory", "inventory"), ("repository", "repositories")):
            with self.subTest(kind=kind):
                result = self.audit("project_resource_unused", [
                    Response(records), Response({**GROUPS, "templates": []}),
                    Response({**GROUPS, "host_configs": [{"name": "sensitive"}]}),
                ], [path, path+"/6/refs", path+"/8/refs"], resource=kind, after_id=1, limit=2)
                self.assertEqual(result["unused_ids"], [6])
                self.assertEqual(result["checked_ids"], [6, 8])
                self.assertTrue(result["has_more"])
                self.assertEqual(result["next_after_id"], 8)
        result = self.audit("project_resource_unused", [Response(records)], ["keys"], resource="key", after_id=9)
        self.assertEqual(result["checked_ids"], [])
        self.assertFalse(result["has_more"])
        self.assertEqual(result["next_after_id"], 9)

    def test_never_classify_an_incomplete_scan_as_unused(self):
        for refs in [{}, None, {"templates": []}, {**GROUPS, "templates": "sensitive"}]:
            with self.assertRaises(Failed):
                invoke("project_resource_unused", {"project_id": 7, "resource": "key"},
                       [Response([{"id": 2}]), Response(refs)])
        for args in ({"limit": 0}, {"limit": 101}, {"after_id": -1}):
            with self.assertRaises(Failed):
                invoke("project_resource_unused", {"project_id": 7, "resource": "key", **args})

    def test_member_roles_and_mapping_are_deduplicated(self):
        members = [
            {"id": 1, "role": "owner", "username": "sensitive"},
            {"id": 2, "roles": ["owner", "reader"], "mapped_roles": [{"role": "Reader", "group": "sensitive"}]},
            {"id": 3, "roles": [], "mapped_roles": [{"role": "owner"}]},
            {"id": 4, "roles": ["reader"]},
        ]
        result = self.audit("project_member_audit", [Response(members)], ["users"], role="Owner")
        self.assertEqual(result["role_counts"], {"reader": 1, "owner": 3})
        self.assertEqual([m["user_id"] for m in result["members"]], [1, 2, 3])
        self.assertEqual(result["members"][2]["mapped_roles"], ["owner"])

    def test_active_schedules_with_same_target_and_trigger(self):
        cron = {"active": True, "template_id": 8, "cron_format": "0 0 * * *", "task_params": "sensitive"}
        once = {"type": "run_at", "active": True, "template_id": 8, "run_at": "2027-01-02T00:00:00Z"}
        schedules = [
            {**cron, "id": 2}, {**cron, "id": 1, "cron_format": "0  0 * * *"},
            {**cron, "id": 3, "template_id": 9}, {**cron, "id": 4, "active": False},
            {**once, "id": 5}, {**once, "id": 6},
        ]
        result = self.audit("project_schedule_conflicts", [Response(schedules)], ["schedules"])
        self.assertTrue(result["has_conflicts"])
        self.assertEqual(result["conflicts"], [
            {"template_id": 8, "trigger_type": "cron", "schedule_ids": [1, 2]},
            {"template_id": 8, "trigger_type": "run_at", "schedule_ids": [5, 6]},
        ])
        result = self.audit("project_schedule_conflicts", [Response(schedules)], ["schedules"], template_id=9)
        self.assertFalse(result["has_conflicts"])

    def test_reject_malformed_or_partial_records_and_redact_errors(self):
        for name, response in (
            ("project_resource_duplicates", Response([{"id": 1, "name": None}])),
            ("project_member_audit", Response([{"id": 1, "mapped_roles": [{"role": 7}]}])),
            ("project_member_audit", Response([{"id": 1, "project_id": 9}])),
            ("project_member_audit", Response([{"id": 1}, {"id": 1}])),
            ("project_member_audit", Response([{"id": True}])),
            ("project_schedule_conflicts", Response([{"id": 1, "active": True, "template_id": 2}])),
            ("project_health", Response([], {"X-Has-Next": "true"})),
            ("project_health", Response([], status=206)),
            ("project_health", Response(b"")),
            ("project_health", Response({"error": "sensitive"})),
            ("project_health", HTTPError(BASE, 403, "denied", {}, io.BytesIO(b'{"error":"sensitive"}'))),
        ):
            with self.subTest(name=name), self.assertRaises(Failed) as exc:
                invoke(name, {"project_id": 7}, [response])
            self.assertNotIn("sensitive", str(exc.exception))
        with self.assertRaises(Failed):
            invoke("project_health", {"project_id": 0})
