"""Prevent unnecessary writes, retries, and reprocessing of unchanged resource data."""

import json
import unittest
from unittest.mock import Mock, patch

from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils import semaphore_resources
from ansible_collections.ebdruplab.semaphoreui.plugins.modules import project_create, project_template_update

from test_endpoints import Done, Failed, Response, invoke


class ResourceEfficiency(unittest.TestCase):
    def test_project_lookup_is_exact_and_unambiguous(self):
        module = Mock(params={"name": "Target", "validate_certs": True})
        module.fail_json.side_effect = Failed
        rows = [dict(name="target", id=1)]
        with patch.object(project_create, "semaphore_get_json", return_value=(rows, "", 200, None)):
            self.assertIsNone(project_create.find_project_id(module, "/projects/", {}))
            rows.append(dict(name="Target", id=2))
            self.assertEqual(project_create.find_project_id(module, "/projects/", {}), 2)
            rows.extend([dict(name="Other", id=3), dict(name="Target", id=4)])
            with self.assertRaises(Failed):
                project_create.find_project_id(module, "/projects/", {})

    def test_view_subset_keeps_unknown_id_check(self):
        params = dict(project_id=7, positions={"4": 2})
        views = [dict(id=1), dict(id=4, position=2), dict(id=8)]
        result, calls = invoke("project_view_positions", params, [Response(views)])
        self.assertFalse(result["changed"])
        self.assertEqual(len(calls), 1)
        with self.assertRaisesRegex(Failed, "Unknown view ID"):
            invoke("project_view_positions", params, [Response([dict(id=1)])])

    def test_json_comparison_shortcuts(self):
        env = '{"a": 1}'
        current = dict(id=4, project_id=7, name="Test")
        params = dict(project_id=7, environment_id=4, environment={"env": env})
        with patch.object(semaphore_resources, "canonical_json") as normalize:
            result, _ = invoke("project_environment_update", params, [Response(dict(current, env=env))])
            self.assertFalse(result["changed"])
            params = dict(project_id=7, integration_id=4, integration={"name": "Test"})
            current.update(template_id=9, task_params={"environment": env})
            result, _ = invoke("project_integration_update", params, [Response(current)])
            self.assertFalse(result["changed"])
            normalize.assert_not_called()
        self.assertTrue(semaphore_resources.equal_json('{"b":2,"a":1}', '{"a":1,"b":2}'))
        self.assertFalse(semaphore_resources.equal_json('{"a":true}', env))

    def test_schedule_override_merge_and_explicit_clear(self):
        current = dict(
            id=3, project_id=7, name="Test", active=True, type="", template_id=9,
            cron_format="0 * * * *", task_params={"diff": True, "limit": ["db"]},
        )
        for desired, expected in (({"diff": False}, {"diff": False, "limit": ["db"]}), ({}, {})):
            params = dict(project_id=7, schedule_id=3, schedule={"task_params": desired})
            updated = dict(current, task_params=expected)
            result, calls = invoke("project_schedule_update", params, [Response(current), Response(updated)])
            self.assertTrue(result["changed"])
            self.assertEqual(json.loads(calls[-1].kwargs["data"]), updated)

    def test_create_verifies_persisted_flags_without_rewriting(self):
        template = dict(
            name="Test", playbook="run.yml", repository_id=1, inventory_id=2,
            prompt_tags=True, task_params={"tags": "db"},
        )
        current = dict(
            id=3, project_id=7, name="Test", playbook="run.yml", repository_id=1, inventory_id=2,
            type="", arguments="[]", app="ansible",
            task_params=dict(tags=["db"], allow_override_tags=True, limit=["keep"]),
        )
        args = dict(project_id=7, state="create", template=template)
        result, calls = invoke(
            "project_template_create", args, [Response(current, status=201), Response(current)]
        )
        self.assertTrue(result["changed"])
        self.assertEqual(result["template"], current)
        self.assertEqual(result["status"], 200)
        self.assertEqual([call.kwargs["method"] for call in calls], ["POST", "GET"])
        self.assertEqual([op["op"] for op in result["attempts"]], ["create", "get-after-create"])
        self.assertNotIn("limit", json.loads(calls[0].kwargs["data"])["task_params"])

        # A POST response can echo flags that weren't actually persisted.
        stored = dict(current, task_params=dict(current["task_params"], allow_override_tags=False))
        _, calls = invoke(
            "project_template_create", args,
            [Response(current, status=201), Response(stored), Response(b"", status=204)],
        )
        self.assertEqual([call.kwargs["method"] for call in calls], ["POST", "GET", "PUT"])
        self.assertEqual(json.loads(calls[-1].kwargs["data"]), current)

        stored["task_params"]["allow_override_tags"] = 1
        _, calls = invoke(
            "project_template_create", args,
            [Response(current, status=201), Response(stored), Response(b"", status=204)],
        )
        self.assertEqual(calls[-1].kwargs["method"], "PUT")
        self.assertIs(json.loads(calls[-1].kwargs["data"])["task_params"]["allow_override_tags"], True)


class TemplateUpdate(unittest.TestCase):
    def setUp(self):
        self.template = dict(name="New", app="ansible", playbook="run.yml")
        self.current = dict(self.template, id=3, project_id=7, type="", name="Old")
        self.module = Mock(
            params=dict(
                host="https://semaphore.example.org", port=443, project_id=7, template_id=3,
                template=self.template, api_token="test", validate_certs=True,
                allow_job_arguments=True, allow_job_surveys=True,
            ),
            check_mode=False,
        )
        self.module.exit_json.side_effect = Done
        self.module.fail_json.side_effect = Failed

    def update(self, statuses, error=False):
        replies = [(json.dumps(self.current), 200, None)] + [("", status, None) for status in statuses]
        with patch.object(project_template_update, "AnsibleModule", return_value=self.module), patch.object(
            project_template_update, "semaphore_request_allow_status", side_effect=replies
        ) as http:
            with self.assertRaises(Failed if error else Done):
                project_template_update.main()
            return http.call_args_list

    def test_invalid_input_never_fetches_template(self):
        self.template["survey_vars"] = ["invalid"]
        self.assertEqual(self.update([], error=True), [])

    def test_check_mode_preserves_nested_settings_without_mutating_inputs(self):
        self.module.check_mode = True
        self.current.update(task_params={"limit": ["keep"]}, vault_password="private")
        self.template.update(
            surveyVars=[dict(name="count", title="Count", type="integer", default=3)],
            vaults=[dict(type="key", vaultKeyId=9)],
            tags="one,two\n  three ",
        )
        self.assertEqual(len(self.update([])), 1)
        result = self.module.exit_json.call_args.kwargs
        self.assertNotIn("private", str(result))
        after = result["after"]
        self.assertEqual(after["task_params"], self.current["task_params"])
        self.assertEqual(after["tags"], "one\ntwo\nthree")
        self.assertEqual(after["survey_vars"][0]["default_value"], "3")
        self.assertEqual(after["vaults"][0]["vault_key_id"], 9)
        self.assertIn("default", self.template["surveyVars"][0])
        self.assertIn("vaultKeyId", self.template["vaults"][0])

    def test_older_servers_still_receive_distinct_fallbacks(self):
        self.current.update(task_params={"limit": ["db"]}, arguments="[]")
        calls = self.update([400, 400, 204])
        self.assertEqual([call.args[0] for call in calls], ["GET", "PUT", "PUT", "PUT"])
        attempts = self.module.exit_json.call_args.kwargs["attempts"]
        self.assertEqual(
            [attempt["op"] for attempt in attempts],
            ["get", "put-merged", "put-fb1-drop-task_params", "put-fb3-drop-arguments"],
        )
        self.assertIn("task_params", attempts[1]["payload"])
        self.assertNotIn("task_params", attempts[2]["payload"])
        self.assertIn("arguments", attempts[2]["payload"])
        self.assertNotIn("arguments", attempts[3]["payload"])

    def test_no_retry_with_unchanged_payload(self):
        self.assertEqual(len(self.update([400], error=True)), 2)

    def test_unchanged_update_never_writes(self):
        self.current.update(self.template)
        self.assertEqual(len(self.update([])), 1)
        self.assertFalse(self.module.exit_json.call_args.kwargs["changed"])
