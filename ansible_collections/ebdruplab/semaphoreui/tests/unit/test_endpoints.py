"""Offline route and check-mode tests, including APIs gated by server edition."""

import io
import json
import unittest
from email.message import Message
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

from ansible.module_utils.common.arg_spec import ModuleArgumentSpecValidator
from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils import (
    semaphore_endpoint as client,
)

PROJECT = "/project/7"
BASE = "https://semaphore.example.org:443/prefix/api"
MODULES = "ansible_collections.ebdruplab.semaphoreui.plugins.modules."


class Done(Exception):
    pass


class Failed(Exception):
    pass


class Response(io.BytesIO):
    def __init__(self, value, headers=None, status=200):
        super().__init__(value if isinstance(value, bytes) else json.dumps(value).encode())
        self.headers = Message()
        for key, val in (headers or {}).items():
            self.headers[key] = val
        self.status = status

    def getcode(self):
        return self.status

    def getheader(self, name):
        return self.headers.get(name)


def invoke(name, params, responses=(), check=False):
    """Use Ansible's argument validation and intercept only I/O and process exit."""
    def module(argument_spec, supports_check_mode, **kwargs):
        args = dict(host="https://semaphore.example.org/prefix", port=443, **params)
        if "api_token" in argument_spec and "session_cookie" not in args:
            args["api_token"] = "example-token"
        validated = ModuleArgumentSpecValidator(argument_spec, **kwargs).validate(args)
        if validated.error_messages:
            raise Failed(validated.error_messages)

        def finish(**result):
            raise Done(result)

        def fail(**result):
            raise Failed(result)

        return SimpleNamespace(
            params=validated.validated_parameters,
            check_mode=check and supports_check_mode,
            exit_json=finish,
            fail_json=fail,
        )

    plugin = import_module(MODULES + name)
    with patch.object(client, "AnsibleModule", module), patch.object(client, "open_url", side_effect=responses) as http:
        try:
            plugin.main()
        except Done as done:
            return done.args[0], http.call_args_list
    raise AssertionError("Missing module result")


def routes():
    """Expected method, relative URL, module, parameters and response shape."""
    p = dict(project_id=7)
    t = dict(p, template_id=9)
    task = dict(p, task_id=5)
    integration = dict(p, integration_id=10)
    inventory = dict(p, inventory_id=2)
    workflow = dict(p, workflow_id=3)
    run = dict(workflow, run_id=6)

    for name, path, args, data in [
        ("login_info", "/auth/login", {}, {}),
        ("admin_info", "/admin/info", {}, {}),
        ("metrics", "/metrics", dict(username="reader", password="abc"), b"process_total 1\n"),
        ("audit_events", "/audit/events?before=55", dict(filters={"before": 55}), {}),
        ("audit_events", "/audit/events/export?format=csv", dict(format="csv"), b"id,kind\n"),
        ("global_permissions", "/global-roles/permissions", {}, []),
        ("user_global_permissions", "/users/4/global-permissions", dict(user_id=4), {}),
        ("user_identity", "/users/4/identities", dict(user_id=4, operation="list"), []),
        ("cluster_info", "/cluster", {}, {}),
        ("cluster_tasks", "/cluster/tasks", dict(operation="get"), {}),
        ("global_task", "/tasks", dict(operation="list"), []),
        ("global_task", "/tasks/5", dict(operation="get", task_id=5), [{"task_id": 5}]),
        ("app", "/apps/ansible", dict(operation="get", app_id="ansible"), {}),
        ("subscription", "/subscription", dict(operation="get"), {"key": "license"}),
        ("runner_tags", "/runner_tags", {}, []),
        ("project_runner_tags", PROJECT + "/runner_tags", p, []),
        ("project_role_list", PROJECT + "/roles/all", p, []),
        ("project_template_get", PROJECT + "/templates/9", t, {}),
        ("project_user_get", PROJECT + "/users/4", dict(p, user_id=4), {}),
        ("project_template_schedules", PROJECT + "/templates/9/schedules", t, []),
        ("project_view_templates", PROJECT + "/views/8/templates", dict(p, view_id=8), []),
        ("project_events_last", PROJECT + "/events/last", p, []),
        ("project_stats", PROJECT + "/stats?start=2026-01-01&user_id=4", dict(p, start="2026-01-01", user_id=4), []),
        ("project_stats", PROJECT + "/templates/9/stats", t, []),
        ("project_task_history", PROJECT + "/tasks/last?count=3&before=11", dict(p, count=3, before=11), []),
        ("project_task_history", PROJECT + "/tasks", dict(p, recent=False), []),
        ("project_task_history", PROJECT + "/templates/9/tasks/last", t, []),
        ("project_task_history", PROJECT + "/templates/9/tasks", dict(t, recent=False), []),
        ("project_task_stages", PROJECT + "/tasks/5/stages", task, []),
        ("project_task_ansible_hosts", PROJECT + "/tasks/5/ansible/hosts", task, []),
        ("project_task_ansible_errors", PROJECT + "/tasks/5/ansible/errors", task, []),
        ("project_repository_branches", PROJECT + "/repositories/2/branches", dict(p, repository_id=2), []),
        ("project_repository_playbooks", PROJECT + "/repositories/2/playbooks?branch=feature%2Fa&dir=a+b",
         dict(p, repository_id=2, branch="feature/a", directory="a b"), []),
        ("project_integration_matcher_get", PROJECT + "/integrations/10/matchers/6", dict(integration, matcher_id=6), {}),
        ("project_integration_extraction_value_get", PROJECT + "/integrations/10/values/6", dict(integration, value_id=6), {}),
        ("project_integration_extraction_get", PROJECT + "/integrations/10/values/6", dict(integration, extractvalue_id=6), {}),
    ]:
        yield "GET", path, name, args, data

    for kind, prefix in [
        ("key", "keys"), ("inventory", "inventory"), ("environment", "environment"),
        ("repository", "repositories"), ("template", "templates"), ("secret_storage", "secret_storages"),
        ("integration", "integrations"), ("matcher", "integrations/10/matchers"),
        ("extraction_value", "integrations/10/values"),
    ]:
        args = integration if prefix.startswith("integrations/") else p
        yield "GET", PROJECT + "/" + prefix + "/2/refs", "project_refs", dict(args, resource=kind, resource_id=2), {}

    for name, path, parent, identifier, payload, value in [
        ("runner", "/runners", {}, "runner_id", "runner", {"name": "runner"}),
        ("project_runner", PROJECT + "/runners", p, "runner_id", "runner", {"name": "runner"}),
        ("role_manage", "/roles", {}, "role_slug", "role", {"name": "team"}),
        ("project_role_manage", PROJECT + "/roles", p, "role_slug", "role", {"name": "team"}),
        ("global_role", "/global-roles", {}, "role_id", "role", {"name": "team"}),
        ("project_workflow", PROJECT + "/workflows", p, "workflow_id", "workflow", {"name": "Release"}),
        ("project_secret_storage", PROJECT + "/secret_storages", p, "storage_id", "storage", {"name": "vault"}),
        ("project_host_config", PROJECT + "/host_configs", p, "host_config_id", "host_config", {"host": "git.example.org"}),
        ("project_template_permission", PROJECT + "/templates/9/perms", t, "perm_id", "permission", {"permissions": 128}),
        ("project_workflow_permission", PROJECT + "/workflows/3/perms", workflow, "perm_id", "permission", {"permissions": 128}),
    ]:
        key = "readers" if identifier == "role_slug" else 8
        item = path + "/" + str(key)
        selected = {**parent, identifier: key}
        new = dict(value, role_slug="guest") if identifier == "perm_id" else value
        yield "GET", path, name, dict(parent, operation="list"), []
        yield "GET", item, name, dict(selected, operation="get"), {}
        yield "POST", path, name, {**parent, "operation": "create", payload: new}, {}
        yield "PUT", item, name, {**selected, "operation": "update", payload: value}, None
        if identifier in ("role_id", "role_slug", "runner_id"):
            yield "POST", item, name, {**selected, "operation": "update", "update_method": "POST", payload: value}, None
        yield "DELETE", item, name, dict(selected, operation="delete"), None
        if identifier == "runner_id":
            yield "POST", item + "/active", name, dict(selected, operation="set_active", active=False), None
            yield "POST", item + "/registration-token", name, dict(selected, operation="rotate_token"), {"registration_token": "new"}
            yield "DELETE", item + "/cache", name, dict(selected, operation="clear_cache"), None

    for args, prefix in [(p, "/integrations"), (integration, "/integrations/10")]:
        aliases = PROJECT + prefix + "/aliases"
        yield "GET", aliases, "project_integration_alias", dict(args, operation="list"), []
        yield "POST", aliases, "project_integration_alias", dict(args, operation="create"), {}
        yield "DELETE", aliases + "/8", "project_integration_alias", dict(args, operation="delete", alias_id=8), None

    for name, path in [("system_options", "/options"), ("user_options", "/user/options")]:
        yield "GET", path, name, dict(operation="get"), {}
        yield "POST", path, name, dict(operation="set", key="lang", value='"en"'), {}

    for op in ("attach", "detach", "set_default"):
        path = PROJECT + "/templates/9/inventory/2/" + op
        yield "POST", path, "project_template_inventory", dict(t, inventory_id=2, operation=op), None

    for method in ("GET", "POST"):
        yield method, "/integrations/sample", "integration_trigger", dict(integration_alias="sample", method=method), None

    for method, path, name, args in [
        ("DELETE", "/cache", "cache_clear", {}),
        ("DELETE", "/cluster/tasks", "cluster_tasks", dict(operation="clear", groups=["queue"])),
        ("DELETE", "/tasks/5", "global_task", dict(operation="stop", task_id=5)),
        ("DELETE", "/users/4/identities/oidc/example", "user_identity", dict(operation="unlink", user_id=4, identity_type="oidc", provider="example")),
        ("POST", "/apps/demo", "app", dict(operation="create", app_id="demo", app={"title": "demo"})),
        ("PUT", "/apps/demo", "app", dict(operation="update", app_id="demo", app={"title": "demo"})),
        ("POST", "/apps/demo/active", "app", dict(operation="set_active", app_id="demo", active=False)),
        ("DELETE", "/apps/demo", "app", dict(operation="delete", app_id="demo")),
        ("POST", "/subscription", "subscription", dict(operation="activate", key="license")),
        ("POST", "/subscription/refresh", "subscription", dict(operation="refresh")),
        ("DELETE", "/subscription", "subscription", dict(operation="delete")),
        ("DELETE", PROJECT + "/cache", "project_cache_clear", p),
        ("DELETE", PROJECT + "/me", "project_leave", p),
        ("POST", PROJECT + "/notifications/test", "project_notification_test", p),
        ("POST", PROJECT + "/tasks/5/confirm", "project_task_confirm", task),
        ("POST", PROJECT + "/tasks/5/reject", "project_task_reject", task),
        ("POST", PROJECT + "/templates/9/stop_all_tasks", "project_template_stop_all_tasks", t),
        ("PUT", PROJECT + "/templates/9/description", "project_template_description_update", dict(t, description="new")),
        ("POST", PROJECT + "/environment/3/sync", "project_environment_sync", dict(p, environment_id=3)),
        ("POST", PROJECT + "/secret_storages/3/sync", "project_secret_storage", dict(p, operation="sync", storage_id=3)),
        ("POST", PROJECT + "/views/positions", "project_view_positions", dict(p, positions={"4": 2})),
        ("POST", PROJECT + "/schedules/validate", "project_schedule_validate", dict(p, cron_format="0 1 * * *")),
        ("PUT", PROJECT + "/schedules/8/active", "project_schedule_active", dict(p, schedule_id=8, active=False)),
    ]:
        yield method, path, name, args, None

    terraform = PROJECT + "/inventory/2/terraform"
    for method, suffix, op, args, data in [
        ("GET", "/aliases", "list", {}, []),
        ("GET", "/aliases/dev", "get", dict(alias_id="dev"), {}),
        ("POST", "/aliases", "create", dict(auth_key_id=5), {}),
        ("PUT", "/aliases/dev", "update", dict(alias_id="dev", auth_key_id=5), None),
        ("DELETE", "/aliases/dev", "delete", dict(alias_id="dev"), None),
        ("GET", "/states", "list", {}, []),
        ("GET", "/states/latest", "latest", {}, {}),
        ("GET", "/states/8", "get", dict(state_id=8), {}),
        ("DELETE", "/states/8", "delete", dict(state_id=8), None),
    ]:
        module = "project_terraform_alias" if suffix.startswith("/aliases") else "project_terraform_state"
        yield method, terraform + suffix, module, dict(inventory, operation=op, **args), data

    revisions = PROJECT + "/workflows/3/revisions"
    yield "GET", revisions, "project_workflow", dict(workflow, operation="revision_list"), []
    yield "GET", revisions + "/2", "project_workflow", dict(workflow, operation="revision_get", revision_id=2), {}
    for method, suffix, op, args, data in [
        ("GET", "", "list", workflow, []),
        ("GET", "/6", "get", run, {}),
        ("POST", "", "start", dict(workflow, environment={"release": "v1"}), {}),
        ("POST", "/6/stop", "stop", run, None),
        ("GET", "/6/artifacts", "artifacts", run, []),
        ("GET", "/6/approvals", "approvals", run, []),
        ("POST", "/6/approvals/8", "resolve", dict(run, node_id=8, decision="approved"), None),
    ]:
        yield method, PROJECT + "/workflows/3/runs" + suffix, "project_workflow_run", dict(args, operation=op), data

    for name, prefix, params, addition, add_op, remove_op, id_key in [
        ("role_mapping", "/role_mappings", {}, dict(p, group="ops", provider="ldap", role="guest"), "create", "delete", "mapping_id"),
        ("user_global_role", "/users/4/global-roles", dict(user_id=4), dict(role_id=3), "assign", "remove", "assignment_id"),
    ]:
        yield "GET", prefix, name, dict(params, operation="list"), []
        yield "POST", prefix, name, dict(params, operation=add_op, **addition), {}
        yield "DELETE", prefix + "/2", name, dict(params, operation=remove_op, **{id_key: 2}), None


def preflight(method, name, params):
    if name == "global_task" and method == "DELETE":
        return [Response([{"task_id": 5}])]
    if name == "user_identity" and method == "DELETE":
        return [Response([{"type": "oidc", "provider": "example"}])]
    if name == "project_leave":
        return [Response([{"id": 7}])]
    if name == "project_workflow_run" and params.get("operation") == "stop":
        return [Response({"run": {"id": 6, "status": "running"}})]
    if name == "project_view_positions":
        return [Response([{"id": 4, "position": 0}])]
    if name == "project_integration_alias" and method == "DELETE":
        return [Response([{"id": 8}])]
    if name == "project_template_inventory":
        return [Response({"template_id": 9 if params["operation"] == "detach" else None})]
    if name in ("role_mapping", "user_global_role") and method == "DELETE":
        return [Response([{"id": 2}])]
    if params.get("operation") in ("create", "assign") and name not in ("project_integration_alias", "project_terraform_alias"):
        return [Response([])]
    if params.get("operation") == "delete" and name != "subscription":
        return [Response({"id": 8})]
    if params.get("operation") == "update":
        return [Response({})]
    if method == "PUT" or params.get("operation") in ("set_active", "set"):
        return [Response({})]
    return []


class EndpointTest(unittest.TestCase):
    def test_requests(self):
        for method, path, name, params, data in routes():
            with self.subTest(method=method, path=path, name=name):
                prep = preflight(method, name, params)
                result, calls = invoke(name, params, prep + [Response(data)])
                self.assertEqual(len(calls), len(prep) + 1)
                self.assertEqual(calls[-1].args[0], BASE + path)
                options = calls[-1].kwargs
                self.assertEqual(options["method"], method)
                self.assertEqual(options["follow_redirects"], "none")
                self.assertTrue(options["validate_certs"])
                if name in ("integration_trigger", "login_info"):
                    self.assertNotIn("Authorization", options["headers"])
                elif name == "metrics":
                    self.assertTrue(options["headers"]["Authorization"].startswith("Basic "))
                else:
                    self.assertEqual(options["headers"]["Authorization"], "Bearer example-token")
                if method == "GET" or name in ("project_schedule_validate", "integration_trigger"):
                    self.assertFalse(result["changed"])
                else:
                    self.assertTrue(result["changed"])
                self.assertNotIn("license", str(result))

    def test_check_mode(self):
        for method, path, name, params, data in routes():
            with self.subTest(method=method, path=path):
                prep = preflight(method, name, params)
                if (method == "GET" and name != "integration_trigger") or name == "project_schedule_validate":
                    result, _ = invoke(name, params, [Response(data)], check=True)
                    self.assertFalse(result["changed"])
                else:
                    result, calls = invoke(name, params, prep, check=True)
                    self.assertTrue(result["changed"])
                    self.assertTrue(result["skipped_execution"])
                    self.assertTrue(all(call.kwargs["method"] == "GET" for call in calls))
                    self.assertNotIn("license", str(result))

    def test_resource_lookup(self):
        for kind, route in [
            ("inventory", "inventory"), ("environment", "environment"), ("key", "keys"),
            ("repository", "repositories"), ("template", "templates"), ("view", "views"),
        ]:
            with self.subTest(kind=kind):
                params = dict(project_id=7, resource=kind, name="Deploy")
                field = "title" if kind == "view" else "name"
                record = {"id": 11, field: "Deploy", "secret": "private"}
                result, calls = invoke("project_resource_lookup", params, [
                    Response([record, {field: "deploy", "id": 12}])
                ], check=True)
                self.assertEqual(result, dict(found=True, resource_id=11, status=200, changed=False))
                self.assertEqual(calls[0].args[0], BASE + PROJECT + "/" + route)
                self.assertEqual(calls[0].kwargs["method"], "GET")
                self.assertEqual(calls[0].kwargs["headers"]["Authorization"], "Bearer example-token")
                result, _ = invoke("project_resource_lookup", params, [Response([])])
                self.assertEqual(result, dict(changed=False, found=False, status=200))
                for records in ([record, record], [{field: "Deploy"}], [None]):
                    with self.assertRaises(Failed) as failure:
                        invoke("project_resource_lookup", params, [Response(records)])
                    self.assertNotIn("private", str(failure.exception))

    def test_backend_info_returns_only_metadata(self):
        params = dict(alias="test alias", username="reader", password="abc")
        data = {"version": 4, "serial": 0, "outputs": {"key": "private"}, "resources": ["private"]}
        result, calls = invoke("terraform_backend_info", params, [Response(data)], check=True)
        self.assertEqual(result, dict(changed=False, status=200, version=4, serial=0))
        self.assertEqual(calls[0].args[0], BASE + "/terraform/test%20alias")
        self.assertEqual(calls[0].kwargs["headers"]["Authorization"], "Basic cmVhZGVyOmFiYw==")
        self.assertEqual(calls[0].kwargs["method"], "GET")
        self.assertEqual(calls[0].kwargs["follow_redirects"], "none")
        for response in [
            Response({"version": 4}), Response(dict(data, serial=True)), Response(dict(data, serial=-1)),
            HTTPError(BASE, 401, "denied", {}, io.BytesIO(b'{"error":"private"}')),
        ]:
            with self.assertRaises(Failed) as failure:
                invoke("terraform_backend_info", params, [response])
            self.assertNotIn("private", str(failure.exception))
        with self.assertRaises(Failed):
            invoke("terraform_backend_info", dict(params, alias="../sensitive"))

    def test_preserve_workflow_and_skip_duplicate_revision(self):
        params = dict(project_id=7, workflow_id=3, operation="update", workflow={"name": "new"})
        current = {"name": "old", "nodes": [{"id": 5}], "edges": [], "revision": 4, "permissions": 128}
        result, calls = invoke("project_workflow", params, [Response(current), Response(b"", status=204)])
        self.assertTrue(result["changed"])
        self.assertEqual(json.loads(calls[-1].kwargs["data"]), {
            "id": 3, "project_id": 7, "name": "new", "nodes": [{"id": 5}], "edges": [],
        })
        result, calls = invoke("project_workflow", params, [Response(dict(current, name="new"))])
        self.assertFalse(result["changed"])
        self.assertEqual(len(calls), 1)

    def test_request_bodies(self):
        for name, params, body in [
            ("project_workflow_run", dict(project_id=7, operation="start", workflow_id=3, environment={"ref": "main"}), {"environment": {"ref": "main"}}),
            ("project_workflow_run", dict(project_id=7, operation="resolve", workflow_id=3, run_id=6, node_id=8, decision="rejected"), {"status": "rejected"}),
            ("project_secret_storage", dict(operation="sync", project_id=7, storage_id=5), {"id": 5, "project_id": 7}),
            ("cluster_tasks", dict(operation="clear", groups=["queue"]), {"scope": {"queue": True}}),
            ("project_template_stop_all_tasks", dict(project_id=7, template_id=9, force=True), {"force": True}),
        ]:
            with self.subTest(name=name):
                _, calls = invoke(name, params, [Response(None)])
                self.assertEqual(json.loads(calls[-1].kwargs["data"]), body)

    def test_cookie_and_cursor(self):
        params = dict(project_id=7, count=2, session_cookie="session=test")
        result, calls = invoke("project_task_history", params, [
            Response([{"id": 10}, {"id": 7}], {"X-Has-Next": "true"})
        ])
        self.assertEqual(calls[0].kwargs["headers"]["Cookie"], "session=test")
        self.assertTrue(result["has_next"])
        self.assertEqual(result["next_before"], 7)

    def test_unavailable_or_invalid_api(self):
        for response in [Response(b"not-json"), Response(b"{}", {"Content-Type": "text/html"}), Response([])]:
            with self.assertRaises(Failed):
                invoke("project_template_get", dict(project_id=7, template_id=9), [response])
        with self.assertRaises(Failed) as failure:
            invoke("subscription", dict(operation="activate", key="private"), [
                HTTPError(BASE, 403, "denied", {}, io.BytesIO(b'{"error":"private"}'))
            ])
        self.assertNotIn("private", str(failure.exception))
        self.assertIn("403", str(failure.exception))

    def test_invalid_inputs_before_writes(self):
        for name, params in [
            ("project_workflow_run", dict(operation="resolve", project_id=1, workflow_id=1)),
            ("project_runner", dict(project_id=7, operation="update", runner_id=9, runner={"id": 4})),
            ("project_host_config", dict(project_id=7, operation="create", host_config={"project_id": 4})),
            ("project_task_history", dict(project_id=7, recent=False, count=12)),
            ("project_refs", dict(project_id=7, resource="matcher", resource_id=3)),
            ("role_manage", dict(operation="delete", role_slug="../users")),
            ("app", dict(operation="delete", app_id="..")),
            ("cluster_tasks", dict(operation="clear", groups=[])),
        ]:
            with self.subTest(name=name), self.assertRaises(Failed):
                invoke(name, params)


if __name__ == "__main__":
    unittest.main()
