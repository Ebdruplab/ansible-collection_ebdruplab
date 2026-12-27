#!/usr/bin/python
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: login
short_description: Log into Semaphore UI
version_added: "1.0.0"
description:
  - Logs into the Semaphore UI and returns a session cookie used for authenticated requests.
  - Check the cookie with M(ebdruplab.semaphoreui.login_status) and complete pending challenges with M(ebdruplab.semaphoreui.login_verify).
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
options:
  username:
    description:
      - Username for logging in.
    required: true
    type: str
  password:
    description:
      - Password for the user.
    required: true
    type: str
  method:
    description:
      - Select password or LDAP authentication on servers that support explicit method selection.
      - Omit this option to preserve the server's default login behavior.
    type: str
    choices: [password, ldap]
    version_added: "5.0.0"
  provider:
    description: LDAP provider ID from M(ebdruplab.semaphoreui.login_info). Requires O(method=ldap).
    type: str
    version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Log in to Semaphore
  ebdruplab.semaphoreui.login:
    host: http://localhost
    port: 3000
    username: "{{ semaphore_username }}"
    password: "{{ vault_semaphore_password }}"
  register: login_result
  no_log: true

- name: Check whether the session needs a second factor
  ebdruplab.semaphoreui.login_status:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
  register: session
  when: login_result.session_cookie is defined

- name: Log in with a linked LDAP identity
  ebdruplab.semaphoreui.login:
    host: https://semaphore.example.org
    port: 443
    method: ldap
    provider: corporate
    username: "{{ ldap_username }}"
    password: "{{ vault_ldap_password }}"
  register: directory_login
  no_log: true
"""

RETURN = r"""
session_cookie:
  description: The session cookie used for further authenticated requests.
  returned: success
  type: str
  sample: "semaphore=abc123xyz;"
"""

from ..module_utils.semaphore_api import exit_check_mode
from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        {
            "username": {"type": "str", "required": True},
            "password": {"type": "str", "required": True, "no_log": True},
            "method": {"type": "str", "choices": ["password", "ldap"]},
            "provider": {"type": "str"},
        },
        authenticated=False,
        sensitive=True,
    )
    p = api.params
    if p["provider"] is not None and (p["method"] != "ldap" or not p["provider"].strip()):
        api.module.fail_json(msg="A non-empty provider requires method=ldap.")
    if api.module.check_mode:
        exit_check_mode(api.module)

    payload = {"auth": p["username"], "password": p["password"]}
    payload.update({key: p[key] for key in ("method", "provider") if p[key] is not None})
    _, status, headers = api.call("POST", "/auth/login", body=payload, headers={"Content-Type": "application/json"})
    cookie = headers.get("Set-Cookie")
    if status != 204 or not cookie:
        api.module.fail_json(msg="Semaphore did not return a login session.", status=status)
    api.module.exit_json(changed=False, session_cookie=cookie)


if __name__ == "__main__":
    main()
