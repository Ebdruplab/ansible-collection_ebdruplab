"""Regression cases for project-scoped create-if-missing operations."""

import io
import json
import unittest
from urllib.error import HTTPError

from test_endpoints import BASE, PROJECT, Failed, Response, invoke


def fixtures():
    yield (
        "inventory",
        "inventory",
        {
            "inventory": {
                "name": "Target",
                "type": "file",
                "repository_id": 8,
                "inventory_file": "hosts",
                "ssh_key_id": 1,
            }
        },
    )
    yield (
        "repository",
        "repositories",
        {
            "repository": {
                "name": "Target",
                "git_url": "https://example.org/repo",
                "git_branch": "main",
                "ssh_key_id": "3",
            }
        },
    )
    yield "view", "views", {"title": "Target"}
    yield (
        "template",
        "templates",
        {
            "template": {
                "name": "Target",
                "repository_id": 3,
                "inventory_id": 2,
                "playbook": "main.yml",
                "prompt_tags": True,
            }
        },
    )
    yield (
        "key",
        "keys",
        {
            "name": "Target",
            "type": "login_password",
            "login_password": {"login": "test", "password": "private"},
        },
    )


class ResourceCreationTest(unittest.TestCase):
    def test_create_and_repeat(self):
        for kind, route, fields in fixtures():
            name = f"project_{kind}_create"
            params = {"project_id": 7, **fields}
            label = "title" if kind == "view" else "name"
            current = {label: "Target", "id": 17, "project_id": 7}
            if kind == "key":
                current.update(type="login_password", login_password={"password": "private"})
            for state in ("present", "create"):
                with self.subTest(kind=kind, state=state):
                    reads = [Response([{label: "target", "id": 12}])] if state == "present" else []
                    replies = [*reads, Response(current, status=201)]
                    if kind == "template":
                        replies.extend(
                            [
                                Response(dict(current, task_params={"limit": "keep"})),
                                Response(b"", status=204),
                            ]
                        )
                    result, calls = invoke(name, dict(params, state=state), replies)
                    self.assertTrue(result["changed"])
                    self.assertEqual(result[kind]["id"], 17)
                    self.assertNotIn("private", str(result))
                    post = calls[len(reads)]
                    self.assertEqual(post.args[0], BASE + PROJECT + "/" + route)
                    self.assertEqual(post.kwargs["method"], "POST")
                    payload = json.loads(post.kwargs["data"])
                    self.assertEqual(payload["project_id"], 7)
                    if kind == "inventory":
                        self.assertEqual(payload["inventory"], "hosts")
                        self.assertNotIn("inventory_file", payload)
                    if kind == "template":
                        self.assertEqual(calls[-1].kwargs["method"], "PUT")
                        flags = json.loads(calls[-1].kwargs["data"])["task_params"]
                        self.assertTrue(flags["allow_override_tags"])
                        self.assertEqual(flags["limit"], "keep")
            for check in (False, True):
                with self.subTest(kind=kind, check=check):
                    result, calls = invoke(name, params, [Response([current])], check=check)
                    self.assertFalse(result["changed"])
                    self.assertEqual(result[kind]["id"], 17)
                    self.assertNotIn("private", str(result))
                    self.assertEqual([call.kwargs["method"] for call in calls], ["GET"])
            with self.assertRaisesRegex(Failed, "Several resources"):
                invoke(name, params, [Response([current, current])])
            for state in ("present", "create"):
                result, calls = invoke(name, dict(params, state=state), [Response([])], check=True)
                self.assertTrue(result["changed"])
                self.assertNotIn("private", str(result))
                self.assertEqual(len(calls), int(state == "present"))

    def test_block_uncertain_lookups(self):
        params = dict(project_id=7, title="Target")
        for reply in [
            Response(b""),
            Response({}),
            Response([{"name": "missing title"}]),
            Response([{"title": "Target", "id": 1, "project_id": 8}]),
            Response([{"title": "Target", "id": True}]),
            Response([], {"X-Has-Next": "true"}),
            Response([], status=206),
            HTTPError(BASE, 403, "denied", {}, io.BytesIO(b'{"error":"private"}')),
        ]:
            with self.assertRaises(Failed) as exc:
                invoke("project_view_create", params, [reply])
            self.assertNotIn("private", str(exc.exception))
        with self.assertRaises(Failed):
            invoke("project_view_create", dict(params, title=" "))
        with self.assertRaises(Failed):
            invoke("project_view_create", dict(params, state="absent"))

    def test_key_name_cannot_change_credential_type(self):
        params = dict(project_id=7, name="Test", type="ssh", ssh=dict(login="test", private_key="private"))
        existing = dict(name="Test", type="login_password", id=17)
        with self.assertRaisesRegex(Failed, "different type"):
            invoke("project_key_create", params, [Response([existing])])
