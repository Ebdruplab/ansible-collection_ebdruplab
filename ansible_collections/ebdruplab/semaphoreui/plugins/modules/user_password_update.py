#!/usr/bin/python
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: user_password_update
short_description: Update a user's password in Semaphore
version_added: "1.0.0"
description:
  - Updates the password for a specific Semaphore user.
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  user_id:
    description:
      - ID of the user whose password will be updated.
    type: int
    required: true
  password:
    description:
      - New password for the user.
    type: str
    required: true
  current_password:
    description:
      - Existing password when changing the authenticated account's own password.
      - Required for self-service changes on Semaphore v2.20.26. Omit for an administrator resetting another user's password.
    type: str
    version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Update user password
  ebdruplab.semaphoreui.user_password_update:
    host: http://localhost
    port: 3000
    user_id: 2
    session_cookie: "{{ login_result.session_cookie }}"
    password: "{{ vault_new_password }}"
    current_password: "{{ vault_current_password }}"
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code of the update response
  type: int
  returned: after an HTTP request
"""

from ..module_utils.semaphore_api import exit_check_mode
from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        {
            "user_id": {"type": "int", "required": True},
            "password": {"type": "str", "required": True, "no_log": True},
            "current_password": {"type": "str", "no_log": True},
        },
        sensitive=True,
    )
    if api.module.check_mode:
        exit_check_mode(api.module, planned={"user_id": api.params["user_id"]})

    payload = {key: api.params[key] for key in ("password", "current_password") if api.params[key] is not None}
    _, status, _ = api.call("POST", "/users/{user_id}/password", body=payload)
    if status != 204:
        api.module.fail_json(msg="Semaphore did not confirm the password update.", status=status)
    api.module.exit_json(changed=True, status=status)


if __name__ == "__main__":
    main()
