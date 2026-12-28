"""Exercise the method, authentication and payload for non-management API routes."""

import io
import json
import unittest
from email.message import Message
from urllib.error import HTTPError

from test_endpoints import BASE, Failed, Response, invoke


def redirect(code, location, cookie):
    headers = Message()
    headers["Location"] = location
    headers["Set-Cookie"] = "unrelated=secret"
    headers["Set-Cookie"] = cookie
    return HTTPError(BASE, code, "redirect", headers, io.BytesIO(b"redirect page"))


class ProtocolTest(unittest.TestCase):
    def test_login_does_not_follow_the_provider_redirect(self):
        for method, status in (("GET", 307), ("POST", 303)):
            login = dict(provider="company name", return_path="/projects/2", method=method)
            location = "https://provider.example.org/authorize?state=xyz"
            response = redirect(status, location, "oauthstate=opaque; Path=/; HttpOnly")
            result, calls = invoke("login_oidc", login, [response])
            self.assertEqual(len(calls), 1)
            self.assertEqual(
                calls[0].args[0], BASE + "/auth/oidc/company%20name/login?return=%2Fprojects%2F2"
            )
            self.assertEqual(calls[0].kwargs["method"], method)
            self.assertEqual(calls[0].kwargs["headers"], {})
            self.assertEqual(calls[0].kwargs["follow_redirects"], "none")
            self.assertEqual(result["location"], location)
            self.assertEqual(result["state_cookie"], "oauthstate=opaque")
            self.assertNotIn("secret", str(result))
        with self.assertRaises(Failed):
            invoke(
                "project_template_get", dict(project_id=7, template_id=9), [redirect(307, location, "a=b")]
            )

    def test_oidc_callback_paths(self):
        params = dict(
            provider="example", operation="redirect", code="id+1", state="xy=", state_cookie="oauthstate=abc"
        )
        for suffix, encoded in [(None, ""), ("teams/my team", "/teams/my%20team")]:
            result, calls = invoke(
                "login_oidc",
                dict(params, redirect_path=suffix),
                [redirect(307, "/projects", "semaphore=ok; HttpOnly")],
            )
            self.assertEqual(
                calls[0].args[0], BASE + "/auth/oidc/example/redirect" + encoded + "?code=id%2B1&state=xy%3D"
            )
            self.assertEqual(calls[0].kwargs["method"], "GET")
            self.assertEqual(calls[0].kwargs["headers"], {"Cookie": "oauthstate=abc"})
            self.assertEqual(result["session_cookie"], "semaphore=ok")
        for bad in [
            dict(redirect_path="../user"),
            dict(state_cookie="oauthstate=x; semaphore=y"),
            dict(method="POST"),
        ]:
            with self.assertRaises(Failed):
                invoke("login_oidc", dict(params, **bad), check=True)
        for args in (params, dict(provider="example")):
            result, calls = invoke("login_oidc", args, check=True)
            self.assertFalse(calls)
            self.assertNotIn("opaque", str(result))
        with self.assertRaises(Failed):
            invoke("login_oidc", {"provider": "example"}, [redirect(307, "file:///test", "oauthstate=abc")])

    def test_agent_methods(self):
        auth = dict(runner_token="private")
        registration = dict(registration_token="temporary", registration={"tags": ["test"]})
        state = {
            "new_jobs": [{"task": "private"}],
            "CurrentJobs": None,
            "access_keys": {"3": "private"},
            "clear_cache": True,
        }
        jobs = [{"ID": 3, "Status": "running"}]
        for op, method, args, data in [
            ("register", "POST", registration, {"token": "new-credential"}),
            ("poll", "GET", auth, state),
            ("report", "PUT", dict(auth, jobs=jobs), {"terminated_jobs": [3]}),
            ("unregister", "DELETE", auth, None),
        ]:
            with self.subTest(op=op):
                params = dict(args, operation=op)
                result, calls = invoke("runner_agent", params, [Response(data)])
                self.assertEqual(len(calls), 1)
                self.assertEqual(calls[0].args[0], BASE + "/internal/runners")
                opts = calls[0].kwargs
                self.assertEqual(opts["method"], method)
                self.assertNotIn("Authorization", opts["headers"])
                self.assertNotIn("private", str(result))
                if op == "register":
                    self.assertNotIn("X-Runner-Token", opts["headers"])
                    self.assertEqual(
                        json.loads(opts["data"]), dict(registration_token="temporary", tags=["test"])
                    )
                    self.assertEqual(result["runner_token"], "new-credential")
                else:
                    self.assertEqual(opts["headers"]["X-Runner-Token"], "private")
                if op == "poll":
                    self.assertTrue(result["clear_cache"])
                    self.assertEqual((result["new_jobs"], result["current_jobs"]), (1, 0))
                if op == "report":
                    self.assertEqual(json.loads(opts["data"]), {"Jobs": jobs})
                    self.assertEqual(result["terminated_jobs"], [3])
                preview, calls = invoke("runner_agent", params, check=True)
                self.assertTrue(preview["skipped_execution"])
                self.assertFalse(calls)
                self.assertNotIn("private", str(preview))
        with self.assertRaises(Failed):
            invoke("runner_agent", dict(operation="report", jobs=[{}], **auth))
        with self.assertRaises(Failed) as failure:
            invoke(
                "runner_agent",
                dict(operation="poll", **auth),
                [HTTPError(BASE, 403, "denied", {}, io.BytesIO(b'{"error":"private"}'))],
            )
        self.assertNotIn("private", str(failure.exception))

    def test_backend(self):
        lock = {"ID": "owner + 1", "Who": "private"}
        params = dict(username="reader", password="abc", alias="test alias", lock_info=lock)
        url = BASE + "/terraform/test%20alias"
        for operation in ("lock", "unlock"):
            args = dict(params, operation=operation)
            result, calls = invoke("terraform_backend", args, [Response(None)])
            self.assertEqual(calls[0].args[0], url)
            self.assertEqual(calls[0].kwargs["method"], operation.upper())
            self.assertEqual(json.loads(calls[0].kwargs["data"]), lock)
            self.assertNotIn("private", str(result))
            _, calls = invoke("terraform_backend", args, check=True)
            self.assertFalse(calls)
        snapshot = dict(version=4, serial=3, lineage="origin", outputs={"sensitive": "private"}, resources=[])
        args = dict(params, operation="update", snapshot=snapshot)
        for old in [Response(dict(snapshot, serial=2)), HTTPError(BASE, 404, "absent", {}, io.BytesIO())]:
            result, calls = invoke("terraform_backend", args, [old, Response(b"", status=204)])
            self.assertEqual([call.kwargs["method"] for call in calls], ["GET", "POST"])
            self.assertEqual(calls[1].args[0], url + "?ID=owner+%2B+1")
            self.assertEqual(json.loads(calls[1].kwargs["data"]), snapshot)
            self.assertEqual(calls[1].kwargs["headers"]["Authorization"], "Basic cmVhZGVyOmFiYw==")
            self.assertNotIn("private", str(result))
        for check in (False, True):
            result, calls = invoke("terraform_backend", args, [Response(snapshot)], check=check)
            self.assertFalse(result["changed"])
            self.assertEqual(len(calls), 1)
        result, calls = invoke("terraform_backend", args, [Response(dict(snapshot, serial=2))], check=True)
        self.assertTrue(result["changed"])
        self.assertEqual(len(calls), 1)
        for old in [
            None,
            dict(snapshot, serial=4),
            dict(snapshot, outputs={}),
            dict(snapshot, lineage="other", serial=1),
        ]:
            with self.assertRaises(Failed):
                invoke("terraform_backend", args, [Response(old)])
        with self.assertRaises(Failed) as failure:
            invoke(
                "terraform_backend",
                dict(params, operation="lock"),
                [HTTPError(BASE, 423, "locked", {}, io.BytesIO(b'{"error":"private"}'))],
            )
        self.assertNotIn("private", str(failure.exception))
