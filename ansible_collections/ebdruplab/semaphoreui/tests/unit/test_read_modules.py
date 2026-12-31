"""Exercise authenticated GET modules through Ansible validation and the urllib transport."""

import json
import unittest
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

from ansible.module_utils.common.arg_spec import ModuleArgumentSpecValidator
from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils import semaphore_read

from test_endpoints import BASE, MODULES, PROJECT, Done, Failed, Response


def routes():
    """Module, arguments, API route, result key, expected value, and presence of HTTP status."""
    project = dict(project_id=7)
    integration = dict(project, integration_id=10)
    task = dict(project, task_id=5)
    item = {"id": 3, "name": "Target"}
    rows = [item]
    role = {"role": "owner", "permissions": 127}

    # apps_list and project_inventory_get return JSON text, even when it contains valid JSON.
    yield "apps_list", {}, "/apps", "apps", json.dumps(rows), False
    yield "events", {}, "/events", "events", rows, False
    yield "events", {"last_only": True}, "/events/last", "events", rows, False
    yield "events_last", {}, "/events/last", "events", rows, False
    yield "info", {}, "/info", "version", {"version": "2.0"}, False
    yield "project_list", {}, "/projects", "projects", rows, False
    yield "user_get", {}, "/user", "user", item, False
    yield "user_get", {"user_id": 3}, "/users/3", "user", item, False
    yield "user_list", {}, "/users", "users", rows, False
    yield "user_token_get", {}, "/user/tokens", "tokens", rows, False

    for name, args, path, key, value, status in [
        ("project_backup", project, "/backup", "backup", item, True),
        ("project_environment_get", dict(project, environment_id=3), "/environment/3", "environment", item, True),
        ("project_environment_list", project, "/environment?sort=name&order=desc", "environments", rows, False),
        ("project_events", project, "/events", "events", rows, False),
        ("project_get", project, "", "project", item, False),
        ("project_integration_extraction_value_list", integration, "/integrations/10/values",
         "extracted_values", rows, True),
        ("project_integration_get", integration, "/integrations/10", "integration", item, True),
        ("project_integration_list", project, "/integrations", "integrations", rows, True),
        ("project_integration_matcher_list", integration, "/integrations/10/matchers", "matchers", rows, True),
        ("project_inventory_get", dict(project, inventory_id=3), "/inventory/3", "inventory", json.dumps(item), True),
        ("project_inventory_list", project, "/inventory", "inventories", rows, False),
        ("project_key_get", dict(project, key_id=3), "/keys/3", "key", item, True),
        ("project_key_list", project, "/keys?sort=name&order=asc", "keys", rows, False),
        ("project_repository_get", dict(project, repository_id=3), "/repositories/3", "repository", item, True),
        ("project_repository_list", project, "/repositories", "repositories", rows, False),
        ("project_role", project, "/role", None, role, False),
        ("project_schedule_get", dict(project, schedule_id=3), "/schedules/3", "schedule", item, False),
        ("project_schedule_list", project, "/schedules", "schedules", rows, True),
        ("project_task_get", task, "/tasks/5", "task", item, True),
        ("project_task_list", project, "/tasks", "tasks", rows, True),
        ("project_task_logs", task, "/tasks/5/output", "logs", rows, True),
        ("project_task_output_get", task, "/tasks/5/output", "output", rows, True),
        ("project_task_raw_output", task, "/tasks/5/raw_output", "raw_output", "PLAY\nok: [localhost]", False),
        ("project_tasks_list", project, "/tasks", "tasks", rows, False),
        ("project_template_list", project, "/templates", "templates", rows, True),
        ("project_user_list", project, "/users?sort=name&order=asc", "users", rows, True),
        ("project_view_get", dict(project, view_id=3), "/views/3", "view", item, False),
        ("project_view_list", project, "/views", "views", rows, False),
    ]:
        yield name, args, PROJECT + path, key, value, status


def invoke_read(name, params, response, check=False):
    def module(argument_spec, supports_check_mode, **kwargs):
        args = dict(host="https://semaphore.example.org/prefix/", port=443, **params)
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
    with patch.object(semaphore_read, "AnsibleModule", module), patch(
        "urllib.request.urlopen", side_effect=[response]
    ) as http:
        try:
            plugin.main()
        except Done as done:
            http.assert_called_once()
            return done.args[0], http.call_args.args[0]
    raise AssertionError("Missing module result")


class ReadModules(unittest.TestCase):
    def test_routes_and_return_formats(self):
        for name, args, path, key, value, has_status in routes():
            for check, auth in [(False, {"api_token": "example"}), (True, {"session_cookie": "sid=demo"})]:
                with self.subTest(name=name, path=path, check=check):
                    response = Response(value.encode() if isinstance(value, str) else value)
                    result, request = invoke_read(name, {**args, **auth}, response, check)
                    self.assertTrue(response.closed)
                    self.assertEqual(request.get_method(), "GET")
                    self.assertEqual(request.full_url, BASE + path)
                    self.assertEqual(request.get_header("Authorization"), None if check else "Bearer example")
                    self.assertEqual(request.get_header("Cookie"), "sid=demo" if check else None)
                    if key == "raw_output":
                        self.assertEqual(request.get_header("Accept"), "text/plain")
                    expected = {key: value} if key else value
                    if has_status:
                        expected = dict(expected, status=200)
                    self.assertEqual(result, dict(expected, changed=False))

    def test_empty_and_malformed_response_compatibility(self):
        params = dict(project_id=7, api_token="example")
        for name, args, data, key, expected in [
            ("events", {"api_token": "example"}, b"", "events", []),
            ("project_repository_list", params, b"", "repositories", []),
            ("project_schedule_list", params, b"invalid", "schedules", []),
            ("project_integration_get", dict(params, integration_id=2), b"invalid", "integration", {}),
            ("project_integration_matcher_list", dict(params, integration_id=2), b"legacy", "matchers",
             {"raw": "legacy"}),
        ]:
            with self.subTest(name=name):
                result, _ = invoke_read(name, args, Response(data))
                self.assertEqual(result[key], expected)
        for data in (b"invalid", b"", {}, None):
            with self.subTest(data=data), self.assertRaises(Failed):
                invoke_read("project_task_list", params, Response(data))

    def test_ordering_options(self):
        for name, args, path in [
            ("project_environment_list", dict(order="asc"), "/environment?sort=name&order=asc"),
            ("project_repository_list", dict(sort="git_url", order="desc"), "/repositories?sort=git_url&order=desc"),
            ("project_schedule_list", dict(order="asc"), "/schedules?order=asc"),
            ("project_template_list", dict(sort="name & id"), "/templates?sort=name+%26+id"),
            ("project_user_list", dict(sort="role", order="desc"), "/users?sort=role&order=desc"),
        ]:
            with self.subTest(name=name):
                params = dict(project_id=7, api_token="example", **args)
                _, request = invoke_read(name, params, Response([]))
                self.assertEqual(request.full_url, BASE + PROJECT + path)

    def test_unexpected_status_skips_body_and_closes_response(self):
        params = dict(project_id=7, api_token="example")
        for status in (206, 403):
            stream = Response([{"name": "private-project-data"}], status=status)
            response = HTTPError(BASE, status, "Forbidden", {}, stream) if status == 403 else stream
            with self.subTest(status=status), patch.object(stream, "read", side_effect=AssertionError("body read")):
                with self.assertRaises(Failed) as failure:
                    invoke_read("project_template_list", params, response)
                self.assertEqual(failure.exception.args[0]["status"], status)
                self.assertNotIn("private-project-data", str(failure.exception))
                self.assertTrue(stream.closed)

    def test_required_credentials_and_invalid_order(self):
        for name, args in [
            ("info", {}),
            ("project_repository_list", dict(project_id=7, api_token="example", order="invalid")),
            ("project_user_list", dict(project_id=7, api_token="example", sort="invalid")),
        ]:
            with self.subTest(name=name), Response([]) as response:
                with self.assertRaises(Failed):
                    invoke_read(name, args, response)
                self.assertFalse(response.closed)
