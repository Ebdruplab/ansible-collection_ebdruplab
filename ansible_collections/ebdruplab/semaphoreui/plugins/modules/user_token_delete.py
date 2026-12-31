#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

DOCUMENTATION = r"""
---
module: user_token_delete
short_description: Delete an API token for the current Semaphore user
version_added: "1.0.0"
description:
  - Check the current account's tokens and skip missing or expired tokens.
  - Deletes a specific API token by ID for the currently authenticated user in Semaphore.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname or IP address of the Semaphore server (e.g., http://localhost).
    type: str
    required: true
  port:
    description:
      - Port number on which the Semaphore API is accessible.
    type: int
    required: true
  api_token_id:
    description:
      - ID of the API token to delete.
    type: str
    required: true
  session_cookie:
    description:
      - Session cookie returned by the login module.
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
      - Whether to validate TLS/SSL certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
"""

EXAMPLES = r"""
- name: Delete a user API token
  ebdruplab.semaphoreui.user_token_delete:
    host: http://localhost
    port: 3000
    api_token: "{{ login_result.api_token }}"
    api_token_id: "42"
"""

RETURN = r"""
deleted:
  description: Whether the token was successfully deleted.
  type: bool
  returned: always
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(dict(api_token_id=dict(type="str", required=True, no_log=True)), sensitive=True)
    token_id = api.params["api_token_id"]
    if not token_id.strip():
        api.module.fail_json(msg="A token ID is required.")
    # Modern servers only list eight characters. Never send a shorter or ambiguous prefix.
    match = None
    for row in api.records("/user/tokens"):
        visible = row.get("id")
        if not isinstance(visible, str) or not visible:
            api.module.fail_json(msg="Expected a token ID in the token list.")
        if visible == token_id or (len(visible) == 8 and token_id.startswith(visible)):
            if match is not None:
                api.module.fail_json(msg="Several tokens share this prefix.")
            match = row
        elif visible.startswith(token_id):
            api.module.fail_json(msg="Supply the entire token ID shown in the token list.")
    api.delete("/user/tokens/{api_token_id}", present=match is not None and not match.get("expired"))


if __name__ == "__main__":
    main()
