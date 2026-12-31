#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: user_get
short_description: Get the current user or a specific user by ID
version_added: "1.0.0"
description:
  - Defaults to the authenticated user. Supply O(user_id) to look up another user.
  - Use C(no_log=true) because a full profile may include authenticator enrollment secrets.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server (including protocol).
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is accessible (e.g., 3000).
    type: int
    required: true
  user_id:
    description: User ID to look up instead of the current profile.
    type: int
    version_added: "5.0.0"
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
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Get the current user profile
  ebdruplab.semaphoreui.user_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
  no_log: true
"""

RETURN = r"""
user:
  description: Details for the requested user.
  type: dict
  returned: success
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(user_id=dict(type="int"))
    path = "/user" if module.params["user_id"] is None else "/users/{user_id}"
    user = get_json(module, path)
    module.exit_json(changed=False, user=user)


if __name__ == "__main__":
    main()
