#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: login_status
short_description: Check whether a Semaphore session needs a second factor
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - Check the session cookie returned by M(ebdruplab.semaphoreui.login).
  - A pending challenge or expired session returns a state and HTTP 401.
  - The module omits the user profile and works in check mode.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  session_cookie:
    description: Login cookie to check.
    type: str
    required: true
"""

EXAMPLES = r"""
- name: Check whether the session requires verification
  ebdruplab.semaphoreui.login_status:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
  register: session

- name: Submit a one-time passcode when prompted
  ebdruplab.semaphoreui.login_verify:
    host: https://semaphore.example.org
    port: 443
    session_cookie: "{{ login_result.session_cookie }}"
    passcode: "{{ semaphore_passcode }}"
  when: session.state in ['totp_required', 'email_otp_required']
  no_log: true
"""

RETURN = r"""
state:
  description: One of C(authenticated), C(totp_required), C(email_otp_required) or C(unauthenticated).
  type: str
  returned: success
status:
  description: HTTP status of the session probe.
  type: int
  returned: success
"""

from ..module_utils.semaphore_session import session_client, session_status


def main():
    api = session_client()
    state, status = session_status(api)
    api.module.exit_json(changed=False, state=state, status=status)


if __name__ == "__main__":
    main()
