#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ansible.module_utils.basic import AnsibleModule
from ..module_utils.semaphore_api import semaphore_get, get_auth_headers
import json

DOCUMENTATION = r"""
---
module: project_tasks_list
short_description: List tasks in a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves all tasks associated with a specific Semaphore project.
options:
  host:
    description:
      - Semaphore server URL including the scheme and excluding the port.
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore server (e.g., 3000).
    type: int
    required: true
  project_id:
    description:
      - ID of the project whose tasks to list.
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie from a previous login.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token to authenticate instead of session cookie.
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
- name: List all tasks for a project
  ebdruplab.semaphoreui.project_tasks_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
"""

RETURN = r"""
tasks:
  description: List of tasks for the given project.
  type: list
  elements: dict
  returned: success
"""

def main():
    module = AnsibleModule(
        argument_spec=dict(
            host=dict(type='str', required=True),
            port=dict(type='int', required=True),
            project_id=dict(type='int', required=True),
            session_cookie=dict(type='str', required=False, no_log=True),
            api_token=dict(type='str', required=False, no_log=True),
            validate_certs=dict(type='bool', default=True),
        ),
        required_one_of=[["session_cookie", "api_token"]],
        supports_check_mode=True,
    )

    host = module.params["host"].rstrip("/")
    port = module.params["port"]
    project_id = module.params["project_id"]
    validate_certs = module.params["validate_certs"]

    url = f"{host}:{port}/api/project/{project_id}/tasks"

    headers = get_auth_headers(
        session_cookie=module.params.get("session_cookie"),
        api_token=module.params.get("api_token")
    )

    try:
        response_body, status, _ = semaphore_get(
            url=url,
            headers=headers,
            validate_certs=validate_certs
        )

        if status != 200:
            module.fail_json(msg=f"Failed to retrieve tasks: HTTP {status}", status=status)

        # Decode response body and parse JSON
        if isinstance(response_body, bytes):
            response_body = response_body.decode()

        tasks = json.loads(response_body)
        module.exit_json(changed=False, tasks=tasks)

    except Exception as e:
        module.fail_json(msg=str(e))


if __name__ == '__main__':
    main()

