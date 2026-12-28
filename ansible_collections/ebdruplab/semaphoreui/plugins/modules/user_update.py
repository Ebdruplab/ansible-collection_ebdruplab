#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: user_update
short_description: Update a Semaphore user
version_added: "1.0.0"
description:
  - Supply only the fields to change. Omitted profile fields and privileges are preserved.
  - Updates user information including name, username, email, alert flag, and admin privileges.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    type: str
    required: true
    description: Hostname of the Semaphore server (including protocol).
  port:
    type: int
    required: true
    description: Port on which Semaphore API is accessible.
  user_id:
    type: int
    required: true
    description: ID of the user to update.
  name:
    type: str
    description: Full name of the user.
  username:
    type: str
    description: Username for login.
  email:
    type: str
    description: User's email address.
  alert:
    type: bool
    description: Whether the user should receive alerts.
  admin:
    type: bool
    description: Whether the user has admin privileges.
  session_cookie:
    type: str
    required: false
    no_log: true
    description: Session cookie for authentication.
  api_token:
    type: str
    required: false
    no_log: true
    description: API token for authentication.
  validate_certs:
    type: bool
    default: true
    description: Whether to validate TLS certificates.
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Update user details
  ebdruplab.semaphoreui.user_update:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    user_id: 5
    name: "Jane Doe"
    username: "jane"
    email: "jane@example.com"
    alert: true
    admin: false
'''

RETURN = r'''
updated:
  description: Whether the user was successfully updated.
  type: bool
  returned: always
'''

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            user_id=dict(type="int", required=True),
            name=dict(type="str"),
            username=dict(type="str"),
            email=dict(type="str"),
            alert=dict(type="bool"),
            admin=dict(type="bool"),
        ),
        sensitive=True,
    )
    path = "/users/{user_id}"
    fields = ("name", "username", "email", "alert", "admin")
    desired = {k: api.params[k] for k in fields if api.params[k] is not None}
    if not desired:
        api.module.fail_json(msg="Supply at least one profile field to update.")
    current, status, _ = api.fetch(path, dict)
    if current.get("id", api.params["user_id"]) != api.params["user_id"]:
        api.module.fail_json(msg="Unexpected user ID.")
    if all(current.get(k, False if k in ("admin", "alert") else None) == v for k, v in desired.items()):
        api.module.exit_json(changed=False, updated=False, status=status)
    payload = {k: current[k] for k in (*fields, "external", "pro") if k in current}
    payload.update(desired, id=api.params["user_id"])
    if not all(payload.get(k) for k in ("name", "username", "email")):
        api.module.fail_json(
            msg="Incomplete profile. Supply the name, username and email or check read permissions."
        )
    if api.module.check_mode:
        api.module.exit_json(changed=True, updated=False, check_mode=True, skipped_execution=True)
    _, status, _ = api.call("PUT", path, body=payload)
    api.module.exit_json(changed=True, updated=True, status=status)


if __name__ == "__main__":
    main()
