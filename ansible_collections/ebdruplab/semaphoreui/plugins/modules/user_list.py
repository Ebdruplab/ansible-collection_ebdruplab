#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: user_list
short_description: List all users in Semaphore
version_added: "1.0.0"
description:
  - Retrieves a list of all users in the Semaphore instance.
  - Requires admin permissions to access the full list.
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
  session_cookie:
    description:
      - Session cookie used for authentication.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication.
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
- name: List all users
  ebdruplab.semaphoreui.user_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
"""

RETURN = r"""
users:
  description: A list of users in the Semaphore system.
  type: list
  elements: dict
  returned: success
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module()
    users = get_json(module, "/users")
    module.exit_json(changed=False, users=users)


if __name__ == "__main__":
    main()
