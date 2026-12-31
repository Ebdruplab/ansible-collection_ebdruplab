#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r"""
---
module: user_token_get
short_description: Fetch API tokens for the logged-in Semaphore user
version_added: "1.0.0"
description:
  - Retrieves the list of API tokens for the currently logged-in user.
options:
  host:
    type: str
    required: true
    description: Hostname of the Semaphore server (including protocol).
  port:
    type: int
    required: true
    description: Port of the Semaphore API (e.g. 3000).
  session_cookie:
    type: str
    required: false
    no_log: true
    description: Session cookie from login module.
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
"""

EXAMPLES = r"""
- name: Get user API tokens
  ebdruplab.semaphoreui.user_token_get:
    host: http://localhost
    port: 3000
    api_token: "{{ login_result.api_token }}"
"""

RETURN = r"""
tokens:
  description: List of API tokens
  returned: always
  type: list
  elements: dict
"""

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module()
    tokens = get_json(module, "/user/tokens")
    module.exit_json(changed=False, tokens=tokens)


if __name__ == "__main__":
    main()
