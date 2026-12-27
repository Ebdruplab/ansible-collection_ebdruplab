#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: login_verify
short_description: Complete a pending Semaphore login challenge
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - Check the login session and submit one code only when a challenge is pending.
  - Keep using the original cookie after verification. An authenticated session needs no change.
  - In check mode, report whether a challenge is pending without sending a code.
  - Use C(no_log=true) for tasks that handle codes.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  session_cookie:
    description: Cookie from M(ebdruplab.semaphoreui.login).
    type: str
    required: true
  operation:
    description:
      - Use V(verify) for a one-time passcode.
      - V(recover) consumes the recovery code and removes the account's TOTP enrollment.
      - Recovery requires server support and a pending TOTP challenge. Enroll again after recovery.
    type: str
    choices: [verify, recover]
    default: verify
  passcode:
    description: Current one-time passcode for V(verify). Quote the value to preserve leading zeros.
    type: str
  recovery_code:
    description: Recovery code for V(recover). Mutually exclusive with O(passcode).
    type: str
"""

EXAMPLES = r"""
- name: Verify the second factor and continue using the login cookie
  ebdruplab.semaphoreui.login_verify:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
    passcode: "{{ semaphore_passcode }}"
  no_log: true

- name: Recover access and remove the lost authenticator
  ebdruplab.semaphoreui.login_verify:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
    operation: recover
    recovery_code: "{{ vault_semaphore_recovery_code }}"
  no_log: true
"""

RETURN = r"""
state:
  description: C(authenticated) on success or the pending challenge in check mode.
  type: str
  returned: success
status:
  description: HTTP status of the verification request or the session probe if no code was sent.
  type: int
  returned: success
"""

from ..module_utils.semaphore_session import session_client, session_status


def main():
    api = session_client(
        operation={"type": "str", "choices": ["verify", "recover"], "default": "verify"},
        passcode={"type": "str", "no_log": True},
        recovery_code={"type": "str", "no_log": True},
    )
    recover = api.params["operation"] == "recover"
    key = "recovery_code" if recover else "passcode"
    other = "passcode" if recover else "recovery_code"
    if not (api.params[key] or "").strip() or api.params[other] is not None:
        api.module.fail_json(msg=f"Provide only {key} for this operation.")

    state, status = session_status(api)
    if state == "unauthenticated":
        api.module.fail_json(msg="The session is invalid or expired. Log in again.", status=status)
    if state == "authenticated":
        api.module.exit_json(changed=False, state=state, status=status)
    if recover and state != "totp_required":
        api.module.fail_json(msg="Recovery requires a pending TOTP challenge.")
    if api.module.check_mode:
        api.module.exit_json(changed=True, state=state, status=status, check_mode=True, skipped_execution=True)

    path = "/auth/recovery" if recover else "/auth/verify"
    _, status, _ = api.call("POST", path, body={key: api.params[key]})
    state, probe_status = session_status(api)
    if state != "authenticated":
        api.module.fail_json(msg="Semaphore did not authenticate the session.", status=probe_status)
    api.module.exit_json(changed=True, state=state, status=status)


if __name__ == "__main__":
    main()
