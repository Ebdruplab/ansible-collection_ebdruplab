# SPDX-License-Identifier: MIT
"""Probe a login cookie without returning the user's profile or OTP secrets."""

from .semaphore_endpoint import Semaphore


def session_client(**options):
    api = Semaphore(
        dict(session_cookie={"type": "str", "required": True, "no_log": True}, **options),
        authenticated=False,
        sensitive=True,
    )
    if not api.params["session_cookie"].strip():
        api.module.fail_json(msg="Provide the session cookie from login.")
    return api


def session_status(api):
    data, status, _ = api.call("GET", "/user", allow_unauthorized=True)
    if status == 401:
        if data == "TOTP_REQUIRED":
            return "totp_required", status
        if data == "EMAIL_OTP_REQUIRED":
            return "email_otp_required", status
        return "unauthenticated", status
    if status != 200 or not isinstance(data, dict) or not isinstance(data.get("id"), int):
        api.module.fail_json(msg="Unexpected response when checking the session.", status=status)
    return "authenticated", status
