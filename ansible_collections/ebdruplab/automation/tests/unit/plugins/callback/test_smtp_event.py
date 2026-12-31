import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

# Also allow unittest discovery from inside the collection.
with patch.object(sys, "path", [str(Path(__file__).resolve().parents[7]), *sys.path]):
    from ansible_collections.ebdruplab.automation.plugins.callback.smtp_event import CallbackModule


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


class FakeSMTP:
    def __init__(self):
        self.message = None
        self.from_addr = None
        self.to_addrs = None
        self.quit_called = False

    def send_message(self, message, from_addr, to_addrs):
        self.message = message
        self.from_addr = from_addr
        self.to_addrs = to_addrs

    def quit(self):
        self.quit_called = True


class SmtpEventCallbackTests(unittest.TestCase):
    def _plugin(self, options=None):
        plugin = CallbackModule()
        plugin._display = FakeDisplay()
        option_values = options or {}

        def get_option(name):
            return option_values.get(name)

        plugin.get_option = get_option
        return plugin

    def test_v2_playbook_on_stats_builds_failure_report_and_dispatches_mail(self):
        plugin = self._plugin(
            {
                "enabled": True,
                "failure": True,
                "sender": "Ansible <ansible@example.com>",
                "to": "ops@example.com",
                "subject_prefix": "[Ansible Ebdruplab]",
                "send_event_dump": True,
            }
        )
        plugin._playbook_name = "site.yml"
        plugin._play_names = ["Deploy app"]
        plugin._target_hosts = {"web1", "db1"}
        plugin._last_task = {
            "name": "Install package",
            "action": "apt",
            "path": "/repo/site.yml",
            "line": 42,
        }
        plugin._events = [
            {
                "event": "failure",
                "host": "web1",
                "play": "Deploy app",
                "task": "Install package",
                "module": "apt",
                "path": "/repo/site.yml",
                "line": 42,
                "item": None,
                "message": "package install failed\nfull traceback",
                "stdout": None,
                "stderr": "apt stderr",
                "exception": None,
                "result": {"msg": "package install failed"},
            }
        ]
        stats = FakeStats(
            {
                "db1": {"ok": 3, "changed": 0, "unreachable": 0, "failures": 0},
                "web1": {"ok": 1, "changed": 1, "unreachable": 0, "failures": 1},
            }
        )
        captured = {}

        def fake_send_mail(sender, subject, body):
            captured["sender"] = sender
            captured["subject"] = subject
            captured["body"] = body

        plugin._send_mail = fake_send_mail

        plugin.v2_playbook_on_stats(stats)
        self.assertEqual(stats.calls, ["db1", "web1"])

        self.assertEqual(captured["sender"], "Ansible <ansible@example.com>")
        self.assertEqual(
            captured["subject"],
            "[Ansible Ebdruplab] FAILURE - Deploy app - site.yml - web1",
        )
        self.assertIn("Result: failure", captured["body"])
        self.assertIn(
            "Failure on web1 at task 'Install package': package install failed",
            captured["body"],
        )
        self.assertIn("Affected hosts: web1", captured["body"])
        self.assertIn("Last task: Install package (apt) in /repo/site.yml:42", captured["body"])
        self.assertIn("Captured event dump", captured["body"])

    def test_unreachable_report_reuses_sorted_recap_and_resets_target_hosts(self):
        plugin = self._plugin({
            "enabled": True,
            "sender": "reports@example.com",
            "to": "ops@example.com",
        })
        plugin._send_mail = Mock()
        plugin.v2_playbook_on_start(SimpleNamespace(_file_name="site.yml"))
        plugin.v2_playbook_on_play_start(SimpleNamespace(name="Check", hosts=["web2", "web1"]))
        result = SimpleNamespace(
            _host=SimpleNamespace(get_name=lambda: "web1"),
            _result={"msg": "timeout\nmore", "stderr": "network\nmore", "stdout": "unused"},
        )
        plugin.v2_runner_on_ok(result)
        plugin.v2_runner_on_failed(result, ignore_errors=True)
        plugin.v2_runner_on_unreachable(result)
        self.assertEqual(len(plugin._events), 1)
        event = plugin._events[0]
        self.assertNotIn("result", event)
        self.assertNotIn("stdout", event)
        self.assertEqual(event["message"], "timeout")
        self.assertEqual(event["stderr"], "network")
        stats = FakeStats({"web2": {"ok": 1}, "web1": {"unreachable": 1}})
        plugin.v2_playbook_on_stats(stats)
        self.assertEqual(stats.calls, ["web1", "web2"])
        mail = plugin._send_mail.call_args.kwargs
        self.assertEqual(mail["subject"], "UNREACHABLE - Check - site.yml - web1")
        self.assertIn("Targets in play: web1, web2\n", mail["body"])
        self.assertIn("Message: timeout\n", mail["body"])
        self.assertNotIn("Captured event dump", mail["body"])

        plugin.v2_playbook_on_start(SimpleNamespace(_file_name="next.yml"))
        self.assertFalse(plugin._events)
        self.assertFalse(plugin._target_hosts)

    def test_first_line_preserves_splitlines_boundaries_and_whitespace(self):
        for separator in ("\r\n", "\n", "\r", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
            with self.subTest(separator=repr(separator)):
                text = "\r\n\n  message  " + separator + "more\r\n"
                self.assertEqual(CallbackModule._first_line(text), "  message  ")
        self.assertEqual(CallbackModule._first_line(""), "")
        self.assertEqual(CallbackModule._first_line("\r\n\r\n"), "")
        self.assertEqual(CallbackModule._first_line("\r\n\u2028more"), "")
        self.assertEqual(CallbackModule._first_line(b"\r\nmessage\r\n"), "message")

    def test_compact_events_discard_blank_and_multiline_traces(self):
        plugin = self._plugin({"enabled": True})
        plugin.v2_playbook_on_start(SimpleNamespace())
        result = SimpleNamespace(
            _host=SimpleNamespace(get_name=lambda: "web1"),
            _result={"msg": "\r\n" * 100000, "stderr": "network\n" + "more\n" * 100000},
        )
        plugin.v2_runner_on_failed(result)
        event = plugin._events[0]
        self.assertNotIn("result", event)
        self.assertLessEqual(len(event["message"]), 1)
        self.assertEqual(event["stderr"], "network")
        report = plugin._what_happened("failure", plugin._events)
        self.assertIn("  Message: \n  Stderr: network\n", report)

    def test_dump_keeps_original_event_fields(self):
        plugin = self._plugin({"enabled": True, "send_event_dump": True})
        plugin.v2_playbook_on_start(SimpleNamespace())
        data = {"msg": "error\ntrace", "exception": "details", "stdout": "output"}
        result = SimpleNamespace(_host=SimpleNamespace(get_name=lambda: "web1"), _result=data)
        plugin.v2_runner_on_failed(result)
        event = plugin._events[0]
        self.assertEqual(event["result"], data)
        self.assertEqual(event["message"], data["msg"])
        self.assertEqual(event["exception"], data["exception"])
        self.assertEqual(event["stdout"], data["stdout"])

    def test_disabled_callback_skips_context_collection(self):
        plugin = self._plugin({"enabled": False})
        plugin.v2_playbook_on_start(SimpleNamespace())
        plugin.v2_playbook_on_play_start(SimpleNamespace(name="ignored", hosts=["web1"]))
        plugin.v2_playbook_on_task_start(SimpleNamespace())
        plugin.v2_runner_on_failed(SimpleNamespace())
        self.assertFalse(plugin._events)
        self.assertFalse(plugin._target_hosts)
        self.assertIsNone(plugin._last_task)

    def test_all_statuses_disabled_skips_capture_and_host_summaries(self):
        plugin = self._plugin({"enabled": True, "failure": False, "success": False, "unreachable": False})
        plugin._send_mail = Mock()
        plugin.v2_playbook_on_start(SimpleNamespace())
        plugin.v2_playbook_on_play_start(SimpleNamespace(name="ignored", hosts=["web1"]))
        plugin.v2_runner_on_failed(SimpleNamespace())
        stats = FakeStats({"web1": {"failures": 1}})
        plugin.v2_playbook_on_stats(stats)
        self.assertFalse(plugin._events)
        self.assertFalse(plugin._target_hosts)
        self.assertEqual(stats.calls, [])
        plugin._send_mail.assert_not_called()

    def test_protected_results_keep_only_context_even_with_event_dump(self):
        for marker in ("task", "_ansible_no_log", "censored"):
            for dump in (True, False):
                with self.subTest(marker=marker, dump=dump):
                    plugin = self._plugin({
                        "enabled": True,
                        "sender": "reports@example.com",
                        "to": "ops@example.com",
                        "send_event_dump": dump,
                    })
                    plugin._send_mail = Mock()
                    plugin.v2_playbook_on_start(SimpleNamespace())
                    data = {field: "protected-value" for field in ("item", "msg", "stderr", "stdout", "exception")}
                    if marker != "task":
                        data[marker] = True
                    result = SimpleNamespace(
                        _host=SimpleNamespace(get_name=lambda: "web1"),
                        _task=SimpleNamespace(name="Deploy", action="copy", no_log=marker == "task"),
                        _result=data,
                    )
                    plugin.v2_runner_item_on_failed(result)
                    event = plugin._events[0]
                    self.assertTrue(event["censored"])
                    self.assertEqual(event["host"], "web1")
                    self.assertEqual(event["task"], "Deploy")
                    self.assertFalse({"item", "message", "stderr", "stdout", "exception", "result"} & event.keys())
                    plugin.v2_playbook_on_stats(FakeStats({"web1": {"failures": 1}}))
                    body = plugin._send_mail.call_args.kwargs["body"]
                    self.assertIn("Result hidden by no_log", body)
                    self.assertEqual("Captured event dump" in body, dump)
                    self.assertNotIn("protected-value", body)

    def test_send_mail_uses_bcc_only_for_envelope_recipients(self):
        plugin = self._plugin(
            {
                "to": "Ops <ops@example.com>",
                "cc": "Platform <platform@example.com>",
                "bcc": "Audit <audit@example.com>",
                "message_id_domain": "example.com",
            }
        )
        fake_smtp = FakeSMTP()
        plugin._connect_smtp = lambda: fake_smtp

        plugin._send_mail(
            sender="Ansible <ansible@example.com>",
            subject="Deployment report",
            body="Everything is fine.",
        )

        self.assertIsNotNone(fake_smtp.message)
        self.assertEqual(fake_smtp.from_addr, "ansible@example.com")
        self.assertEqual(
            fake_smtp.to_addrs,
            ["ops@example.com", "platform@example.com", "audit@example.com"],
        )
        self.assertEqual(fake_smtp.message["To"], "Ops <ops@example.com>")
        self.assertEqual(fake_smtp.message["Cc"], "Platform <platform@example.com>")
        self.assertIsNone(fake_smtp.message["Bcc"])
        self.assertEqual(fake_smtp.message["Subject"], "Deployment report")
        self.assertIn("Everything is fine.", fake_smtp.message.get_content())
        self.assertTrue(fake_smtp.quit_called)


if __name__ == "__main__":
    unittest.main()
