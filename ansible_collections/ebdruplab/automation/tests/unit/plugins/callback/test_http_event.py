import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

# Also allow unittest discovery from inside the collection.
with patch.object(sys, "path", [str(Path(__file__).resolve().parents[7]), *sys.path]):
    from ansible_collections.ebdruplab.automation.plugins.callback.http_event import CallbackModule


class FakeStats:
    def __init__(self, summaries):
        self._summaries = summaries
        self.calls = []
        self.processed = {host: True for host in summaries}

    def summarize(self, host):
        self.calls.append(host)
        return self._summaries[host]


class FakeDisplay:
    def __init__(self):
        self.vvv_messages = []
        self.warning_messages = []

    def vvv(self, message):
        self.vvv_messages.append(message)

    def warning(self, message):
        self.warning_messages.append(message)


class HttpEventCallbackTests(unittest.TestCase):
    def _plugin(self, options=None):
        plugin = CallbackModule()
        plugin._display = FakeDisplay()
        option_values = options or {}

        def get_option(name):
            return option_values.get(name)

        plugin.get_option = get_option
        return plugin

    def test_v2_playbook_on_stats_builds_failure_request(self):
        plugin = self._plugin(
            {
                "enabled": True,
                "failure_url": "https://example.invalid/failure",
                "auth_token": "secret-token",
                "auth_header": "X-Auth-Token",
                "auth_scheme": "Token",
                "status_header": "X-Job-Status",
                "host_header": "X-Affected-Hosts",
                "extra_headers": "X-Source=ansible,X-Environment=test",
            }
        )
        stats = FakeStats(
            {
                "db1": {"ok": 2, "changed": 0, "unreachable": 0, "failures": 0},
                "web1": {"ok": 1, "changed": 1, "unreachable": 0, "failures": 1},
            }
        )
        captured = {}

        def fake_send_request(url, headers, body):
            captured["url"] = url
            captured["headers"] = headers
            captured["body"] = body

        plugin._send_request = fake_send_request

        plugin.v2_playbook_on_stats(stats)
        self.assertEqual(stats.calls, ["db1", "web1"])

        self.assertEqual(captured["url"], "https://example.invalid/failure")
        self.assertEqual(captured["headers"]["X-Auth-Token"], "Token secret-token")
        self.assertEqual(captured["headers"]["X-Job-Status"], "failure")
        self.assertEqual(captured["headers"]["X-Affected-Hosts"], "web1")
        self.assertEqual(captured["headers"]["X-Source"], "ansible")
        self.assertEqual(captured["headers"]["X-Environment"], "test")

        payload = json.loads(captured["body"].decode("utf-8"))
        self.assertEqual(payload["status"], "failure")
        self.assertEqual(payload["hosts"], ["web1"])
        self.assertEqual(payload["failed_hosts"], ["web1"])
        self.assertEqual(payload["unreachable_hosts"], [])
        self.assertEqual(payload["ok_hosts"], ["db1", "web1"])
        self.assertEqual(payload["changed_hosts"], ["web1"])

    def test_build_headers_uses_raw_token_and_build_body_can_be_disabled(self):
        plugin = self._plugin(
            {
                "enabled": True,
                "success_url": "https://example.invalid/success",
                "auth_token": "raw-token",
                "auth_header": "X-Auth",
                "auth_scheme": "",
                "status_header": "X-Status",
                "host_header": "X-Hosts",
                "send_body": False,
            }
        )
        stats = FakeStats(
            {
                "web2": {"ok": 1, "changed": 0, "unreachable": 0, "failures": 0},
                "web1": {"ok": 1, "changed": 0, "unreachable": 0, "failures": 0},
            }
        )

        plugin._send_request = Mock()
        plugin.v2_playbook_on_stats(stats)
        self.assertEqual(stats.calls, ["web1", "web2"])
        headers = plugin._send_request.call_args.kwargs["headers"]
        self.assertEqual(headers["X-Auth"], "raw-token")
        self.assertEqual(headers["X-Status"], "success")
        self.assertEqual(headers["X-Hosts"], "web1,web2")
        self.assertIsNone(plugin._send_request.call_args.kwargs["body"])

    def test_failure_takes_precedence_and_preserves_every_host_group(self):
        plugin = self._plugin({
            "enabled": True,
            "failure_url": "https://example.invalid/failure",
            "host_header": "X-Hosts",
        })
        stats = FakeStats({
            "web2": {"failures": 1, "unreachable": 1},
            "db1": {"unreachable": 1},
            "web1": {"failures": 1},
        })
        plugin._send_request = Mock()
        plugin.v2_playbook_on_stats(stats)
        self.assertEqual(stats.calls, ["db1", "web1", "web2"])
        request = plugin._send_request.call_args.kwargs
        self.assertEqual(request["headers"]["X-Hosts"], "web1,web2")
        payload = json.loads(request["body"])
        self.assertEqual(payload["status"], "failure")
        self.assertEqual(payload["hosts"], ["web1", "web2"])
        self.assertEqual(payload["unreachable_hosts"], ["db1", "web2"])
        self.assertEqual(payload["summary"], stats._summaries)

    def test_no_webhook_urls_skips_all_host_summaries(self):
        plugin = self._plugin({"enabled": True, "success_url": " ", "failure_url": ""})
        plugin._send_request = Mock()
        stats = FakeStats({"web1": {"failures": 1}})
        plugin.v2_playbook_on_stats(stats)
        self.assertEqual(stats.calls, [])
        plugin._send_request.assert_not_called()

    def test_missing_failure_url_does_not_fall_back_to_success(self):
        plugin = self._plugin({"enabled": True, "success_url": "https://example.invalid/success"})
        plugin._send_request = Mock()
        stats = FakeStats({"web1": {"failures": 1}})
        plugin.v2_playbook_on_stats(stats)
        self.assertEqual(stats.calls, ["web1"])
        plugin._send_request.assert_not_called()

    def test_webhook_closes_http_error_without_reporting_its_body(self):
        url = "https://example.invalid/success"
        plugin = self._plugin({"enabled": True, "success_url": url})
        stream = io.BytesIO(b"private")
        error = HTTPError(url, 503, "unavailable", {}, stream)
        with patch.object(sys.modules[CallbackModule.__module__], "open_url", side_effect=error):
            plugin.v2_playbook_on_stats(FakeStats({}))

        self.assertTrue(stream.closed)
        self.assertIn("503", plugin._display.warning_messages[0])
        self.assertNotIn("private", plugin._display.warning_messages[0])

    def test_webhook_closes_response_without_buffering_unused_body(self):
        plugin = self._plugin({"enabled": True, "success_url": "https://example.invalid/success"})
        with patch.object(sys.modules[CallbackModule.__module__], "open_url") as open_url:
            plugin.v2_playbook_on_stats(FakeStats({}))

        open_url.return_value.__enter__.return_value.read.assert_not_called()
        open_url.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
