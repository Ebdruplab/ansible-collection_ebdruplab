"""Regression tests for both Semaphore HTTP clients and their response formats."""

import gzip
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from ansible_collections.ebdruplab.semaphoreui.plugins.module_utils import (
    semaphore_api as api,
    semaphore_endpoint as client,
)
from ansible_collections.ebdruplab.semaphoreui.plugins.modules import terraform_backend
from test_endpoints import BASE, Failed, Response, invoke


def compressed(value):
    return Response(gzip.compress(value), {"Content-Encoding": "gzip"})


class TransportTests(unittest.TestCase):
    def test_compressed_read_and_explicit_encoding(self):
        headers = {"Authorization": "Bearer test"}
        data = {"name": "København"}
        response = compressed(json.dumps(data, ensure_ascii=False).encode())
        response.headers["Set-Cookie"] = "session=test"
        with patch("urllib.request.urlopen", return_value=response) as http:
            parsed, _, status, cookie = api.semaphore_get_json(BASE, headers=headers)
        self.assertEqual((parsed, status, cookie), (data, 200, "session=test"))
        self.assertTrue(response.closed)
        self.assertEqual(http.call_args.args[0].get_header("Accept-encoding"), "gzip")
        self.assertEqual(headers, {"Authorization": "Bearer test"})

        plain = Response(b" pong\n")
        with patch("urllib.request.urlopen", return_value=plain) as http:
            result = api.semaphore_get(BASE, headers={"Accept-Encoding": "identity"})
        self.assertEqual(http.call_args.args[0].get_header("Accept-encoding"), "identity")
        self.assertEqual(result, ("pong", 200, None))

    def test_error_contracts_and_closure(self):
        for allow in (True, False):
            with self.subTest(allow=allow):
                headers = {"Content-Encoding": "gzip", "Set-Cookie": "session=test"}
                stream = io.BytesIO(gzip.compress(b"not found\n"))
                error = HTTPError(BASE, 404, "absent", headers, stream)
                with patch("urllib.request.urlopen", side_effect=error):
                    if allow:
                        self.assertEqual(
                            api.semaphore_request_allow_status("GET", BASE),
                            ("not found\n", 404, "session=test"),
                        )
                    else:
                        with self.assertRaisesRegex(ConnectionError, "GET failed with status 404"):
                            api.semaphore_get(BASE)
                self.assertTrue(stream.closed)
        with patch("urllib.request.urlopen", side_effect=URLError("offline")):
            with self.assertRaises(ConnectionError):
                api.semaphore_request_allow_status("GET", BASE)

    def test_compact_writes_preserve_values_and_preencoded_bytes(self):
        body = {"name": "A B", "items": [True, None, "ç"]}
        for request_body in (body, b"already encoded"):
            response = Response(b"", status=204)
            with patch("urllib.request.urlopen", return_value=response) as http:
                api.semaphore_put(BASE, request_body)
            request = http.call_args.args[0]
            self.assertEqual(request.method, "PUT")
            if request_body is body:
                self.assertLess(len(request.data), len(json.dumps(body).encode()))
                self.assertEqual(json.loads(request.data), body)
            else:
                self.assertEqual(request.data, request_body)

    def test_compressed_endpoint_and_unread_html(self):
        data = {"id": 3, "name": "sample"}
        result, calls = invoke("admin_info", {}, [compressed(json.dumps(data).encode())])
        self.assertIn(data, result.values())
        self.assertEqual(calls[0].kwargs["headers"]["Accept-Encoding"], "gzip")
        self.assertFalse(calls[0].kwargs["decompress"])
        html = Response(b"ignored", {"Content-Type": "text/html"})
        with patch.object(html, "read", side_effect=AssertionError("HTML read")):
            with self.assertRaisesRegex(Failed, "returned HTML"):
                invoke("admin_info", {}, [html])
        self.assertTrue(html.closed)
        broken = Response(gzip.compress(b"{}")[:-4], {"Content-Encoding": "gzip"})
        with self.assertRaises(Failed):
            invoke("admin_info", {}, [broken])
        self.assertTrue(broken.closed)

    def test_incomplete_lookups_rejected_before_body_read(self):
        params = dict(project_id=7, resource="inventory", name="deploy")
        for status, values in [(206, []), (200, ["true"]), (200, ["unknown"]), (200, ["false", "true"])]:
            response = Response([], status=status)
            for value in values:
                response.headers["X-Has-Next"] = value
            with self.subTest(status=status, values=values), patch.object(response, "read") as read:
                with self.assertRaisesRegex(Failed, "Expected a complete resource list"):
                    invoke("project_resource_lookup", params, [response])
                read.assert_not_called()
                self.assertTrue(response.closed)

    def test_compressed_unauthorized_challenge(self):
        body = io.BytesIO(gzip.compress(b'{"error":"TOTP_REQUIRED"}'))
        error = HTTPError(BASE, 401, "challenge", {"Content-Encoding": "gzip"}, body)
        result, _ = invoke("login_status", {"session_cookie": "session=test"}, [error])
        self.assertIn("totp_required", result.values())
        self.assertTrue(body.closed)

    def test_validate_server_once_and_validate_all_lookup_rows(self):
        params = dict(project_id=7, inventory_id=3, operation="delete", state_id=2)
        with patch.object(client, "server_url", wraps=client.server_url) as build:
            _, calls = invoke("project_terraform_state", params, [Response({"id": 2}), Response(None)])
        self.assertEqual([c.kwargs["method"] for c in calls], ["GET", "DELETE"])
        self.assertEqual(build.call_count, 1)
        lookup = dict(project_id=7, resource="inventory", name="deploy")
        for invalid in ({"name": 1}, {"name": "other", "project_id": 8}):
            with self.assertRaises(Failed):
                invoke("project_resource_lookup", lookup, [Response([{"id": 2, "name": "deploy"}, invalid])])

    def test_signed_webhook_preserves_json_bytes(self):
        payload = {"name": "job", "nested": [1, 2]}
        params = dict(integration_alias="hook", payload=payload, headers={"X-Hub-Signature-256": "test"})
        _, calls = invoke("integration_trigger", params, [Response(None)])
        self.assertEqual(calls[0].kwargs["data"], json.dumps(payload).encode())

    def test_different_terraform_serial_skips_snapshot_serialization_in_check_mode(self):
        snapshot = dict(version=4, serial=3, lineage="a", outputs={"enabled": True}, resources=[])
        params = dict(
            username="reader", password="abc", alias="test", lock_info={"ID": "owner"},
            operation="update", snapshot=snapshot,
        )
        old = Response(dict(snapshot, serial=2))
        with patch.object(terraform_backend, "json") as codec:
            result, calls = invoke("terraform_backend", params, [old], check=True)
            codec.dumps.assert_not_called()
        self.assertTrue(result["changed"])
        self.assertEqual(len(calls), 1)
        with self.assertRaisesRegex(Failed, "Refusing to overwrite"):
            invoke("terraform_backend", params, [Response(dict(snapshot, outputs={"enabled": 1}))])
