"""HTTP, check-mode and secret handling tests for Semaphore account modules."""

import io
import json
import unittest
from base64 import b64decode
from urllib.error import HTTPError

from ansible_collections.ebdruplab.semaphoreui.tests.unit.test_endpoints import (
    BASE,
    Failed,
    Response,
    invoke,
)

COOKIE = {"session_cookie": "semaphore=test-cookie"}
PROFILE = {"id": 4, "email": "user@example.org"}
TOTP = {"user_id": 4, "id": 9, "url": "private-provisioning-url"}
ENROLLED = dict(PROFILE, totp=TOTP)
LDAP = {"username": "alice", "password": "private-password", "provider": "staff"}


def unauthorized(error=None):
    body = json.dumps({"error": error}).encode() if error else b""
    return HTTPError(BASE, 401, "Unauthorized", {}, io.BytesIO(body))


class AuthenticationTest(unittest.TestCase):
    def test_login_preserves_default_and_allows_ldap_provider(self):
        basic = {"username": "alice", "password": "private-password"}
        for extra in [{}, {"method": "password"}, {"method": "ldap", "provider": "staff"}]:
            params = dict(basic, **extra)
            response = Response(b"", {"Set-Cookie": COOKIE["session_cookie"]}, status=204)
            result, calls = invoke("login", params, [response])
            self.assertEqual(result, dict(COOKIE, changed=False))
            self.assertEqual(calls[0].args[0], BASE + "/auth/login")
            self.assertEqual(calls[0].kwargs["method"], "POST")
            self.assertNotIn("Authorization", calls[0].kwargs["headers"])
            self.assertEqual(
                json.loads(calls[0].kwargs["data"]), dict(auth="alice", password=basic["password"], **extra)
            )
        with self.assertRaises(Failed):
            invoke("login", dict(basic, provider="staff"))
        with self.assertRaises(Failed):
            invoke("login", basic, [Response(b"", status=204)])
        with self.assertRaises(Failed) as failure:
            invoke("login", basic, [unauthorized(basic["password"])])
        self.assertNotIn(basic["password"], str(failure.exception))
        result, calls = invoke("login", basic, check=True)
        self.assertFalse(calls)
        self.assertNotIn(basic["password"], str(result))

    def test_password_change_and_administrator_reset(self):
        for extra in [{}, {"current_password": "private-current"}]:
            body = dict(password="private-next", **extra)
            params = dict(body, user_id=4)
            result, calls = invoke("user_password_update", params, check=True)
            self.assertFalse(calls)
            self.assertNotIn("private", str(result))
            result, calls = invoke("user_password_update", params, [Response(b"", status=204)])
            self.assertEqual(result, {"changed": True, "status": 204})
            self.assertEqual(calls[0].args[0], BASE + "/users/4/password")
            self.assertEqual(json.loads(calls[0].kwargs["data"]), body)
            with self.assertRaises(Failed) as failure:
                invoke("user_password_update", params, [unauthorized("private-current")])
            self.assertNotIn("private", str(failure.exception))

    def test_session_states_do_not_expose_profile_or_cookie(self):
        for response, state, status in [
            (Response(ENROLLED), "authenticated", 200),
            (unauthorized("TOTP_REQUIRED"), "totp_required", 401),
            (unauthorized("EMAIL_OTP_REQUIRED"), "email_otp_required", 401),
            (unauthorized(), "unauthenticated", 401),
            (unauthorized("private-error"), "unauthenticated", 401),
        ]:
            with self.subTest(state=state):
                result, calls = invoke("login_status", COOKIE, [response], check=True)
                self.assertEqual(result, {"state": state, "status": status, "changed": False})
                self.assertEqual(calls[0].args[0], BASE + "/user")
                self.assertEqual(calls[0].kwargs["headers"]["Cookie"], COOKIE["session_cookie"])
                self.assertNotIn("Authorization", calls[0].kwargs["headers"])

    def test_verification_and_recovery(self):
        for challenge, operation, path, body in [
            ("TOTP_REQUIRED", "verify", "/auth/verify", {"passcode": "001234"}),
            ("EMAIL_OTP_REQUIRED", "verify", "/auth/verify", {"passcode": "123456"}),
            ("TOTP_REQUIRED", "recover", "/auth/recovery", {"recovery_code": "private-code"}),
        ]:
            with self.subTest(operation=operation, challenge=challenge):
                params = dict(COOKIE, operation=operation, **body)
                result, calls = invoke("login_verify", params, [unauthorized(challenge)], check=True)
                self.assertTrue(result["changed"] and result["skipped_execution"])
                self.assertEqual(len(calls), 1)
                self.assertEqual(calls[0].kwargs["method"], "GET")

                result, calls = invoke(
                    "login_verify",
                    params,
                    [
                        unauthorized(challenge),
                        Response(b"", status=204),
                        Response(ENROLLED),
                    ],
                )
                self.assertEqual(result, {"changed": True, "state": "authenticated", "status": 204})
                self.assertEqual([c.args[0] for c in calls], [BASE + "/user", BASE + path, BASE + "/user"])
                self.assertEqual(calls[1].kwargs["method"], "POST")
                self.assertEqual(json.loads(calls[1].kwargs["data"]), body)
                self.assertEqual(calls[1].kwargs["headers"]["Cookie"], COOKIE["session_cookie"])
                result, calls = invoke("login_verify", params, [Response(ENROLLED)])
                self.assertFalse(result["changed"])
                self.assertEqual(len(calls), 1)

    def test_refuse_invalid_or_inappropriate_codes(self):
        for args in [
            {},
            {"passcode": "  "},
            {"recovery_code": "private-code"},
            {"operation": "recover", "passcode": "012345"},
            {"operation": "recover", "passcode": "012345", "recovery_code": "private-code"},
        ]:
            with self.subTest(args=args), self.assertRaises(Failed):
                invoke("login_verify", dict(COOKIE, **args))
        params = dict(COOKIE, operation="recover", recovery_code="private-code")
        for response in [unauthorized(), unauthorized("EMAIL_OTP_REQUIRED"), Response({})]:
            with self.assertRaises(Failed):
                invoke("login_verify", params, [response])
        for last in [
            [unauthorized("private-code")],
            [Response(b""), unauthorized("TOTP_REQUIRED")],
        ]:
            with self.assertRaises(Failed) as failure:
                invoke("login_verify", params, [unauthorized("TOTP_REQUIRED")] + last)
            self.assertNotIn("private-code", str(failure.exception))

    def test_enrollment_is_idempotent(self):
        params = {"user_id": 4, "operation": "enable"}
        result, calls = invoke("user_totp", params, [Response(PROFILE)], check=True)
        self.assertTrue(result["changed"] and result["skipped_execution"])
        self.assertEqual(len(calls), 1)
        created = dict(TOTP, recovery_code="save-once")
        result, calls = invoke("user_totp", params, [Response(PROFILE), Response(created)])
        self.assertEqual(result, {"changed": True, "status": 200, "totp_id": 9, "recovery_code": "save-once"})
        self.assertEqual(calls[0].args[0], BASE + "/users/4")
        self.assertEqual(calls[1].args[0], BASE + "/users/4/2fas/totp")
        self.assertEqual(calls[1].kwargs["method"], "POST")
        result, calls = invoke("user_totp", params, [Response(dict(PROFILE, totp=created))])
        self.assertEqual(result, {"changed": False, "status": 200, "totp_id": 9})
        self.assertEqual(len(calls), 1)

    def test_qr_is_binary_and_checks_the_enrollment(self):
        params = {"user_id": 4, "operation": "qr", "totp_id": 9}
        png = b"\x89PNG\r\n\x1a\n\xff"
        result, calls = invoke("user_totp", params, [Response(ENROLLED), Response(png)], check=True)
        self.assertFalse(result["changed"])
        self.assertEqual(b64decode(result["qr_png_base64"]), png)
        self.assertEqual(calls[1].args[0], BASE + "/users/4/2fas/totp/9/qr")
        self.assertEqual(calls[1].kwargs["method"], "GET")
        with self.assertRaises(Failed):
            invoke("user_totp", params, [Response(ENROLLED), Response(b"not an image")])
        for operation in ("qr", "disable"):
            with self.assertRaises(Failed):
                invoke("user_totp", dict(params, operation=operation, totp_id=8), [Response(ENROLLED)])
            with self.assertRaises(Failed):
                invoke("user_totp", {"user_id": 4, "operation": operation})

    def test_disable_preview_and_repeat(self):
        params = {"user_id": 4, "operation": "disable", "totp_id": 9}
        result, calls = invoke("user_totp", params, [Response(ENROLLED)], check=True)
        self.assertTrue(result["changed"] and result["skipped_execution"])
        self.assertEqual(len(calls), 1)
        result, calls = invoke("user_totp", params, [Response(ENROLLED), Response(b"", status=204)])
        self.assertTrue(result["changed"])
        self.assertEqual(calls[1].args[0], BASE + "/users/4/2fas/totp/9")
        self.assertEqual(calls[1].kwargs["method"], "DELETE")
        result, calls = invoke("user_totp", params, [Response(PROFILE)])
        self.assertFalse(result["changed"])
        self.assertEqual(len(calls), 1)

    def test_ldap_links_only_the_caller_and_reports_existing_provider(self):
        for kind in ("oidc", "ldap"):
            existing = [{"type": kind, "provider": "staff"}]
            result, calls = invoke("user_ldap_link", LDAP, [Response(ENROLLED), Response(existing)], check=True)
            self.assertEqual(result["changed"], kind != "ldap")
            self.assertTrue(all(c.kwargs["method"] == "GET" for c in calls))
            self.assertNotIn("private", str(result))
            result, calls = invoke(
                "user_ldap_link",
                LDAP,
                [
                    Response(ENROLLED),
                    Response(existing),
                    Response(b"", status=204),
                ],
            )
            self.assertEqual(result, {"changed": kind != "ldap", "status": 204, "user_id": 4})
            self.assertEqual(calls[1].args[0], BASE + "/users/4/identities")
            self.assertEqual(calls[2].args[0], BASE + "/user/identities/ldap")
            self.assertEqual(calls[2].kwargs["method"], "POST")
            self.assertEqual(json.loads(calls[2].kwargs["data"]), LDAP)
        with self.assertRaises(Failed) as failure:
            invoke("user_ldap_link", LDAP, [Response(PROFILE), Response([]), unauthorized(LDAP["password"])])
        self.assertNotIn(LDAP["password"], str(failure.exception))
        with self.assertRaises(Failed):
            invoke("user_ldap_link", dict(LDAP, user_id=9))
        with self.assertRaises(Failed):
            invoke("user_ldap_link", dict(LDAP, password=""))
