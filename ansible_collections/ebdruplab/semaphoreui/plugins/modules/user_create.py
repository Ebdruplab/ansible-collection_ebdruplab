#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: user_create
short_description: Create a new user in Semaphore
version_added: "1.0.0"
description:
  - An existing account keeps its password and settings. Use the update modules to change them.
  - Creates a user with specified attributes in the Semaphore system.
  - Requires admin permissions.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  state:
    description:
      - Reuse one exact match by username and check the email. Multiple matches fail.
      - Set to C(create) for an unconditional POST.
    type: str
    choices: [present, create]
    default: present
    version_added: "5.1.0"
  host:
    description:
      - Hostname or IP of the Semaphore server (including protocol).
    type: str
    required: true
  port:
    description:
      - Port on which the Semaphore API is listening.
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie used for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token used for authentication instead of session cookie.
    type: str
    required: false
    no_log: true
  name:
    description:
      - Full name of the user.
    type: str
    required: true
  username:
    description:
      - Username used to log in.
    type: str
    required: true
  email:
    description:
      - Email address of the user.
    type: str
    required: true
  password:
    description:
      - Password for the user.
    type: str
    required: true
    no_log: true
  alert:
    description:
      - Whether to send alerts to the user.
    type: bool
    default: false
  admin:
    description:
      - Whether the user has admin privileges.
    type: bool
    default: false
  external:
    description:
      - Whether the user is managed externally (e.g. LDAP).
    type: bool
    default: false
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Create a new user
  ebdruplab.semaphoreui.user_create:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    name: "Jane Smith"
    username: "jsmith"
    email: "jane@example.com"
    password: "supersecure123"
    admin: true
    alert: true
"""

RETURN = r"""
user:
  description: The existing or created user profile.
  type: dict
  returned: success
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            state=dict(type="str", choices=["present", "create"], default="present"),
            name=dict(type="str", required=True),
            username=dict(type="str", required=True),
            email=dict(type="str", required=True),
            password=dict(type="str", required=True, no_log=True),
            alert=dict(type="bool", default=False),
            admin=dict(type="bool", default=False),
            external=dict(type="bool", default=False),
        ),
        sensitive=True,
    )
    p = api.params
    user = None
    if p["state"] == "present":
        user = api.lookup("/users", {"username": p["username"]})
        if user is not None and (
            not isinstance(user.get("email"), str) or user["email"].casefold() != p["email"].casefold()
        ):
            api.module.fail_json(
                msg="This username has a different email. Verify the account before updating it."
            )
    changed = user is None
    status = 200
    if changed:
        if api.module.check_mode:
            api.module.exit_json(changed=True, check_mode=True, skipped_execution=True)
        fields = ("name", "username", "email", "password", "alert", "admin", "external")
        user, status, _ = api.call("POST", "/users", body={k: p[k] for k in fields})
        if not isinstance(user, dict) or type(user.get("id")) is not int:
            api.module.fail_json(
                msg="Unexpected user creation response. Check the account before retrying.", status=status
            )
    public = ("id", "created", "name", "username", "email", "alert", "admin", "external", "pro")
    api.module.exit_json(changed=changed, status=status, user={k: user[k] for k in public if k in user})


if __name__ == "__main__":
    main()
