#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ansible.module_utils.basic import AnsibleModule
from ..module_utils.semaphore_api import semaphore_get, get_auth_headers
import json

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

def main():
    module = AnsibleModule(
        argument_spec=dict(
            user_id=dict(type='int'),
            host=dict(type='str', required=True),
            port=dict(type='int', required=True),
            session_cookie=dict(type='str', required=False, no_log=True),
            api_token=dict(type='str', required=False, no_log=True),
            validate_certs=dict(type='bool', default=True),
        ),
        required_one_of=[["session_cookie", "api_token"]],
        supports_check_mode=True,
    )

    host = module.params["host"].rstrip("/")
    port = module.params["port"]
    validate_certs = module.params["validate_certs"]

    user_id = module.params["user_id"]
    url = f"{host}:{port}/api/user" if user_id is None else f"{host}:{port}/api/users/{user_id}"

    headers = get_auth_headers(
        session_cookie=module.params.get("session_cookie"),
        api_token=module.params.get("api_token")
    )
    headers["Content-Type"] = "application/json"

    try:
        response_body, status, _ = semaphore_get(url, headers=headers, validate_certs=validate_certs)

        if status != 200:
            module.fail_json(msg=f"Failed to get user: HTTP {status}", response=response_body)

        user_data = json.loads(response_body)
        module.exit_json(changed=False, user=user_data)

    except Exception as e:
        module.fail_json(msg=str(e))


if __name__ == '__main__':
    main()

