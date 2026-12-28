"""Repeat runs must check identity and stop before writing unchanged or uncertain state."""

import io
import json
import unittest
from urllib.error import HTTPError

from test_endpoints import BASE, PROJECT, Failed, Response, invoke, routes


def error(status):
    return HTTPError(BASE, status, "test", {}, io.BytesIO(b'{"error":"private"}'))


def methods(calls):
    return [call.kwargs["method"] for call in calls]


class RepeatWrites(unittest.TestCase):
    def test_create_and_update_management_resources(self):
        for _, path, name, params, _ in routes():
            if params.get("operation") != "create" or name in (
                "project_integration_alias",
                "project_terraform_alias",
                "app",
                "role_mapping",
            ):
                continue
            key, value = next((k, v) for k, v in params.items() if isinstance(v, dict))
            row = dict(value, id=8, slug="readers", registration_token="private", secret="private")
            for check in (False, True):
                with self.subTest(name=name, check=check):
                    result, calls = invoke(name, params, [Response([row])], check=check)
                    self.assertFalse(result["changed"])
                    self.assertEqual(methods(calls), ["GET"])
                    self.assertEqual(calls[0].args[0], BASE + path)
                    self.assertNotIn("private", str(result))
                    self.assertIn(key, result)
            with self.assertRaises(Failed):
                invoke(name, params, [Response([row, row])])
            result, calls = invoke(name, dict(params, state="create"), [Response(row)])
            self.assertTrue(result["changed"])
            self.assertEqual(methods(calls), ["POST"])

    def test_post_aliases_keep_put_semantics(self):
        count = 0
        for _, path, name, params, _ in routes():
            if params.get("update_method") != "POST":
                continue
            count += 1
            prev = dict(name="before", registration_token="private", active=True, permissions=17)
            result, calls = invoke(name, params, [Response(prev), Response(b"", status=204)])
            self.assertEqual(methods(calls), ["GET", "POST"])
            self.assertEqual([c.args[0] for c in calls], [BASE + path] * 2)
            payload = json.loads(calls[-1].kwargs["data"])
            self.assertNotIn("registration_token", payload)
            self.assertTrue(result["changed"])
            self.assertEqual(
                payload.get("active", payload.get("permissions")), True if "runner" in name else 17
            )
            for verb in ("PUT", "POST"):
                result, calls = invoke(name, dict(params, update_method=verb), [Response(payload)])
                self.assertFalse(result["changed"])
                self.assertEqual(methods(calls), ["GET"])
        self.assertEqual(count, 5)

    def test_named_creations(self):
        value = dict(name="Target", variable="ref", key="branch", variable_type="environment")
        nested = dict(project_id=7, integration_id=4)
        for name, params, path, key in [
            (
                "project_schedule_create",
                dict(
                    project_id=7,
                    schedule=dict(name="Target", template_id=9, cron_format="0 0 * * *", active=False),
                ),
                "/schedules",
                "schedule",
            ),
            (
                "project_integration_create",
                dict(project_id=7, integration=dict(name="Target", template_id=9)),
                "/integrations",
                "integration",
            ),
            (
                "project_integration_matcher_create",
                dict(
                    nested,
                    matcher=dict(
                        name="Target", match_type="body", method="equals", key="branch", value="main"
                    ),
                ),
                "/integrations/4/matchers",
                "matcher",
            ),
            (
                "project_integration_extraction_create",
                dict(nested, extraction=value),
                "/integrations/4/values",
                "extraction",
            ),
            (
                "project_integration_extraction_value_create",
                dict(nested, value=value),
                "/integrations/4/values",
                "extracted_value",
            ),
        ]:
            with self.subTest(name=name):
                current = {"id": 8, "name": "Target"}
                result, calls = invoke(name, params, [Response(None), Response(current, status=201)])
                self.assertTrue(result["changed"])
                self.assertEqual(result[key]["id"], 8)
                self.assertEqual(methods(calls), ["GET", "POST"])
                self.assertEqual([c.args[0] for c in calls], [BASE + PROJECT + path] * 2)
                for check in (True, False):
                    result, calls = invoke(name, params, [Response([current])], check=check)
                    self.assertFalse(result["changed"])
                    self.assertEqual(methods(calls), ["GET"])
                    self.assertEqual(result[key]["id"], 8)
                result, calls = invoke(name, params, [Response([])], check=True)
                self.assertTrue(result["changed"])
                self.assertEqual(methods(calls), ["GET"])
                result, calls = invoke(name, dict(params, state="create"), [Response(current)])
                self.assertEqual(methods(calls), ["POST"])
                for bad in (
                    Response([current, current]),
                    Response([dict(current, project_id=9)]),
                    Response([], status=206),
                    Response([], {"X-Has-Next": "true"}),
                    Response(b""),
                    Response([{"id": 7}]),
                    error(403),
                ):
                    with self.assertRaises(Failed) as failure:
                        invoke(name, params, [bad])
                    self.assertNotIn("private", str(failure.exception))

    def test_partial_integration_update(self):
        current = dict(
            id=4,
            project_id=7,
            template_id=9,
            name="Test",
            searchable=True,
            auth_method="token",
            auth_header="Custom",
            auth_secret_id=1,
            task_params=dict(debug_level=1, dry_run=True, diff=True),
            unknown="not writable",
        )
        params = dict(
            project_id=7, integration_id=4, integration=dict(auth_method="Token", task_params={"diff": False})
        )
        result, calls = invoke(
            "project_integration_update", params, [Response(current), Response(b"", status=204)]
        )
        self.assertEqual(methods(calls), ["GET", "PUT"])
        payload = json.loads(calls[-1].kwargs["data"])
        expected = dict(current, task_params=dict(current["task_params"], diff=False))
        del expected["unknown"]
        self.assertEqual(payload, expected)
        result, calls = invoke("project_integration_update", params, [Response(payload)])
        self.assertFalse(result["changed"])
        self.assertEqual(methods(calls), ["GET"])
        switch = dict(params, integration=dict(workflow_id=6))
        _, calls = invoke("project_integration_update", switch, [Response(current), Response({})])
        payload = json.loads(calls[-1].kwargs["data"])
        self.assertEqual(payload["workflow_id"], 6)
        self.assertNotIn("template_id", payload)
        self.assertNotIn("task_params", payload)

    def test_equivalent_integration_targets_and_task_parameters(self):
        base = dict(id=4, project_id=7, name="Test")
        for current, desired in (
            (
                dict(base, workflow_id=None, template_id=9, task_params={"environment": '{"b":1,"a":2}'}),
                dict(template_id=9, task_params={"environment": {"a": 2, "b": 1}, "diff": False}),
            ),
            (dict(base, workflow_id=7, template_id=None, task_params={}), dict(workflow_id=7)),
        ):
            params = dict(project_id=7, integration_id=4, integration=desired)
            result, calls = invoke("project_integration_update", params, [Response(current)])
            self.assertFalse(result["changed"])
            self.assertEqual(methods(calls), ["GET"])
        params = dict(project_id=7, integration_id=4, integration=dict(auth_method="None"))
        old = dict(base, template_id=9, auth_method="token", auth_secret_id=2)
        result, calls = invoke(
            "project_integration_update", params, [Response(old), Response(b"", status=204)]
        )
        self.assertTrue(result["changed"])
        self.assertIsNone(json.loads(calls[-1].kwargs["data"])["auth_secret_id"])

    def test_partial_rule_update_and_absent_rule(self):
        for resource, option, id_key, segment in (
            ("matcher", "matcher", "matcher_id", "matchers"),
            ("extraction", "extraction", "extractvalue_id", "values"),
            ("extraction_value", "value", "extractvalue_id", "values"),
        ):
            name = "project_integration_" + resource
            args = {"project_id": 7, "integration_id": 4, id_key: 6}
            item = dict(id=6, name="Target", integration_id=4, key="previous")
            edit = {**args, option: {"key": "branch"}}
            current = dict(item, key="branch")
            result, calls = invoke(name + "_update", edit, [Response(item), Response(b"", status=204)])
            self.assertEqual(json.loads(calls[-1].kwargs["data"]), current)
            self.assertTrue(result["changed"])
            for check in (False, True):
                result, calls = invoke(name + "_update", edit, [Response(current)], check=check)
                self.assertFalse(result["changed"])
                self.assertEqual(methods(calls), ["GET"])
                result, calls = invoke(name + "_delete", args, [Response([])], check=check)
                self.assertFalse(result["changed"])
                self.assertEqual(methods(calls), ["GET"])
            with self.assertRaisesRegex(Failed, "still present"):
                invoke(
                    name + "_delete",
                    args,
                    [Response([current]), Response(b"", status=204), Response([current])],
                )
            result, calls = invoke(
                name + "_delete", args, [Response([current]), Response(b"", status=204), Response([])]
            )
            self.assertTrue(result["changed"])
            self.assertEqual(methods(calls), ["GET", "DELETE", "GET"])
            self.assertEqual(calls[1].args[0], BASE + PROJECT + "/integrations/4/" + segment + "/6")

    def test_item_deletions(self):
        cases = [
            ("project_key_delete", dict(project_id=7, key_id=4)),
            ("project_task_delete", dict(project_id=7, task_id=4)),
            ("project_integration_delete", dict(project_id=7, integration_id=4)),
            ("user_delete", dict(user_id=4)),
        ]
        for method, _, name, params, _ in routes():
            if (
                method == "DELETE"
                and params.get("operation") == "delete"
                and name not in ("role_mapping", "project_integration_alias", "subscription")
            ):
                cases.append((name, params))
        for name, params in cases:
            with self.subTest(name=name):
                for check in (True, False):
                    result, calls = invoke(name, params, [error(404)], check=check)
                    self.assertFalse(result["changed"])
                    self.assertEqual(methods(calls), ["GET"])
                result, calls = invoke(name, params, [Response({"id": 4}), error(404)])
                self.assertFalse(result["changed"])
                self.assertEqual(methods(calls), ["GET", "DELETE"])
                for bad in (error(403), error(500), Response(b""), Response([])):
                    with self.assertRaises(Failed):
                        invoke(name, params, [bad])

    def test_membership_comparison(self):
        user = dict(user_id=4, roles=["reader", "runner"])
        rows = [dict(id=4, roles=["runner", "reader"], mapped_roles=[{"role": "guest"}])]
        for name, params in [
            ("project_user_create", dict(project_id=7, user=user)),
            ("project_user_update", dict(project_id=7, user_id=4, user={"roles": user["roles"]})),
            ("project_user_update", dict(project_id=7, user_id=4, user={"role": "Task Runner"})),
        ]:
            with self.subTest(name=name):
                current = rows if "roles" in params["user"] else [{"id": 4, "role": "task_runner"}]
                result, calls = invoke(name, params, [Response(current)])
                self.assertFalse(result["changed"])
                self.assertEqual(calls[0].args[0], BASE + PROJECT + "/users")
        with self.assertRaisesRegex(Failed, "different roles"):
            invoke(
                "project_user_create", dict(project_id=7, user=user), [Response([dict(id=4, role="owner")])]
            )
        for rows in ([], [dict(id=4, roles=[], mapped_roles=[dict(role="guest")])]):
            result, _ = invoke("project_user_delete", dict(project_id=7, user_id=4), [Response(rows)])
            self.assertFalse(result["changed"])

    def test_user_profile(self):
        profile = dict(
            id=4, username="ops", email="ops@example.org", name="Ops", admin=True, alert=True, pro=True
        )
        args = dict(name="Ops", username="ops", email=profile["email"], password="private")
        result, calls = invoke("user_create", args, [Response([dict(profile, password="private")])])
        self.assertFalse(result["changed"])
        self.assertNotIn("private", str(result))
        with self.assertRaises(Failed):
            invoke("user_create", dict(args, email="other@example.org"), [Response([profile])])
        result, calls = invoke(
            "user_update", dict(user_id=4, alert=False), [Response(profile), Response(b"", status=204)]
        )
        self.assertTrue(result["changed"])
        self.assertEqual(json.loads(calls[1].kwargs["data"]), dict(profile, alert=False))
        result, calls = invoke("user_update", dict(user_id=4, admin=False), [Response(profile)], check=True)
        self.assertTrue(result["changed"])
        self.assertEqual(methods(calls), ["GET"])

    def test_key_and_token_handling(self):
        params = dict(project_id=7, key_id=2, name="Test", type="ssh", override_secret=False)
        result, calls = invoke("project_key_update", params, [Response(dict(name="Test", type="ssh"))])
        self.assertFalse(result["changed"])
        self.assertEqual(methods(calls), ["GET"])
        result, calls = invoke(
            "project_key_update",
            dict(params, name="New"),
            [Response(dict(name="Test", type="ssh")), Response(b"", status=204)],
        )
        self.assertNotIn("ssh", json.loads(calls[-1].kwargs["data"]))
        token = dict(api_token_id="abcdefgh-extended")
        result, calls = invoke("user_token_delete", token, [Response([dict(id="abcdefgh")]), Response(None)])
        self.assertEqual(methods(calls), ["GET", "DELETE"])
        self.assertTrue(result["deleted"])
        result, _ = invoke("user_token_delete", token, [Response([])])
        self.assertFalse(result["deleted"])
        with self.assertRaises(Failed):
            invoke("user_token_delete", token, [Response([dict(id="abcdefgh")] * 2)])

    def test_partial_resources(self):
        for kind, args, current, expected in [
            ("view", dict(title="New"), dict(title="Old", position=7, hidden=True), dict(title="New")),
            (
                "inventory",
                dict(inventory={"inventory_file": "new.ini"}),
                dict(name="Test", type="file", repository_id=9, inventory="old.ini", ssh_key_id=4),
                dict(inventory="new.ini"),
            ),
            (
                "repository",
                dict(repository={"git_branch": "stable"}),
                dict(name="Test", git_branch="main", monorepo=True, ssh_key_id=4, git_url="local"),
                dict(git_branch="stable"),
            ),
        ]:
            with self.subTest(kind=kind):
                params = dict(project_id=7, **{kind + "_id": 9}, **args)
                current.update(id=9, project_id=7)
                name = "project_" + kind + "_update"
                result, calls = invoke(
                    name, params, [Response(dict(current, readonly=True)), Response(b"", status=204)]
                )
                self.assertEqual(methods(calls), ["GET", "PUT"])
                self.assertEqual(json.loads(calls[-1].kwargs["data"]), dict(current, **expected))
                result, calls = invoke(name, params, [Response(dict(current, **expected))])
                self.assertFalse(result["changed"])
                self.assertEqual(methods(calls), ["GET"])

    def test_environment_plans(self):
        current = dict(
            id=1,
            name="Test",
            project_id=7,
            env='{"b":2,"a":1}',
            json="",
            secret_storage_id=12,
            secrets=[dict(name="TOKEN", type="env", id=4)],
        )
        secret = dict(name="TOKEN", type="env", secret="private")
        env = dict(name="Test", env={"a": 1, "b": 2}, extra_variables={}, secrets=[secret])
        params = dict(project_id=7, environment=env)
        for check in (True, False):
            result, calls = invoke(
                "project_environment_create", params, [Response([current]), Response(current)], check=check
            )
            self.assertFalse(result["changed"])
            self.assertEqual(methods(calls), ["GET", "GET"])
            self.assertNotIn("private", str(result))
        result, calls = invoke("project_environment_create", params, [Response([])], check=True)
        self.assertTrue(result["changed"])
        self.assertNotIn("private", str(result))
        self.assertEqual(methods(calls), ["GET"])
        args = dict(params, environment_id=1)
        result, calls = invoke(
            "project_environment_update", args, [Response(current), Response(b"", status=204)]
        )
        body = json.loads(calls[-1].kwargs["data"])
        self.assertEqual(body["secret_storage_id"], 12)
        self.assertEqual(body["secrets"][0], dict(secret, id=4, operation="update"))
        self.assertNotIn("private", str(result))
        with self.assertRaises(Failed):
            invoke(
                "project_environment_create",
                dict(params, environment=dict(env, secrets=[secret, secret])),
                [Response([])],
            )

    def test_completed_actions(self):
        for name, args, response in [
            (
                "project_workflow_run",
                dict(project_id=7, workflow_id=3, run_id=6, operation="stop"),
                {"run": {"id": 6, "status": "success"}},
            ),
            ("global_task", dict(task_id=9, operation="stop"), [{"task_id": 8}]),
            ("project_leave", dict(project_id=7), [{"id": 3}]),
            (
                "user_identity",
                dict(user_id=4, operation="unlink", identity_type="oidc", provider="example"),
                [{"user_id": 4, "type": "oidc", "provider": "other"}],
            ),
            (
                "role_mapping",
                dict(operation="create", provider="ldap", group="ops", project_id=7, role="guest"),
                [dict(id=4, provider="ldap", group="ops", project_id=7, role="guest")],
            ),
            ("user_global_role", dict(user_id=4, operation="assign", role_id=5), [dict(id=3, role_id=5)]),
            ("user_global_role", dict(user_id=4, operation="remove", assignment_id=5), []),
            ("app", dict(operation="create", app_id="example", app={"title": "test"}), [{"id": "example"}]),
        ]:
            with self.subTest(name=name):
                result, calls = invoke(name, args, [Response(response)])
                self.assertFalse(result["changed"])
                self.assertEqual(methods(calls), ["GET"])

    def test_cancel_stopping_task_only_when_forced(self):
        params = dict(project_id=7, task_id=5)
        for status in ("success", "error", "stopped", "stopping"):
            result, calls = invoke("project_task_cancel", params, [Response(dict(id=5, status=status))])
            self.assertFalse(result["changed"])
            self.assertEqual(methods(calls), ["GET"])
        result, calls = invoke(
            "project_task_cancel",
            dict(params, force=True),
            [Response(dict(id=5, status="stopping")), Response(b"", status=204)],
        )
        self.assertEqual(methods(calls), ["GET", "POST"])
        self.assertEqual(calls[-1].args[0], BASE + PROJECT + "/tasks/5/stop")
        self.assertTrue(result["cancelled"])
        result, calls = invoke(
            "project_task_cancel", params, [Response(dict(id=5, status="running"))], check=True
        )
        self.assertTrue(result["changed"])
        self.assertEqual(methods(calls), ["GET"])

    def test_schedule_overrides_and_runner_tag_order(self):
        current = dict(
            id=6,
            project_id=7,
            name="Test",
            template_id=9,
            active=False,
            cron_format="0 0 * * *",
            task_params=dict(dry_run=True, diff=True),
        )
        args = dict(project_id=7, schedule_id=6, schedule=dict(task_params={"diff": True}))
        result, calls = invoke("project_schedule_update", args, [Response(current)])
        self.assertFalse(result["changed"])
        self.assertEqual(methods(calls), ["GET"])
        args = dict(operation="update", runner_id=8, runner=dict(tags=["test", "linux"]))
        result, calls = invoke("runner", args, [Response(dict(id=8, tags=["linux", "test"]))])
        self.assertFalse(result["changed"])
        self.assertEqual(methods(calls), ["GET"])
        with self.assertRaises(Failed):
            invoke("runner", args, [Response(dict(id=9))])

    def test_legacy_extraction_aliases(self):
        value = dict(name="Ref", key="ref", variable="REF", variable_type="env")
        args = dict(project_id=7, integration_id=4, value=value)
        result, calls = invoke(
            "project_integration_extraction_create", args, [Response([]), Response(dict(id=6))]
        )
        self.assertEqual(result["extraction"]["id"], 6)
        self.assertEqual(json.loads(calls[-1].kwargs["data"])["variable_type"], "environment")
        args = dict(project_id=7, integration_id=4, value_id=6)
        result, calls = invoke("project_integration_extraction_delete", args, [Response([])])
        self.assertFalse(result["changed"])
