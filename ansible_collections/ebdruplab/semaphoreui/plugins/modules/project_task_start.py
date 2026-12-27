#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

from ansible.module_utils.basic import AnsibleModule
from ..module_utils.semaphore_api import semaphore_post, get_auth_headers, exit_check_mode
import json

DOCUMENTATION = r"""
---
module: project_task_start
short_description: Start a task using a Semaphore template
version_added: "1.0.0"
description:
  - Starts a new task/job in Semaphore by triggering a run based on a template.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server (e.g. http://localhost).
    type: str
    required: true
  port:
    description:
      - Port of the Semaphore API (e.g. 3000).
    type: int
    required: true
  project_id:
    description:
      - Project ID that owns the template and task.
    type: int
    required: true
  task:
    description:
      - Dictionary with task options.
      - Specify C(template_id) or, on servers supporting name lookup, C(template_name).
      - Additional numeric overrides such as C(inventory_id) are optional.
      - Optional fields include C(debug), C(override_args), and C(start_version).
    type: dict
    required: true
  session_cookie:
    description:
      - Session cookie for authentication.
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
- name: Start a task using a template
  ebdruplab.semaphoreui.project_task_start:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 123
    task:
      template_id: 1
      debug: true
      override_args: ""
      start_version: ""
"""

RETURN = r"""
task:
  description: The started task object returned by Semaphore.
  type: dict
  returned: success
"""

def main():
    module = AnsibleModule(
        argument_spec=dict(
            host=dict(type='str', required=True),
            port=dict(type='int', required=True),
            project_id=dict(type='int', required=True),
            task=dict(type='dict', required=True),
            session_cookie=dict(type='str', required=False, no_log=True),
            api_token=dict(type='str', required=False, no_log=True),
            validate_certs=dict(type='bool', default=True)
        ),
        required_one_of=[["session_cookie", "api_token"]],
        supports_check_mode=True
    )

    host = module.params["host"].rstrip("/")
    port = module.params["port"]
    validate_certs = module.params["validate_certs"]
    session_cookie = module.params.get("session_cookie")
    api_token = module.params.get("api_token")
    task = module.params["task"]

    project_id = module.params["project_id"]
    if task.get("template_id") is None and not str(task.get("template_name") or "").strip():
        module.fail_json(msg="Supply task.template_id or task.template_name.")
    for field in ("template_id", "inventory_id", "repository_id", "environment_id"):
        if task.get(field) is not None:
            try:
                task[field] = int(task[field])
            except (TypeError, ValueError):
                module.fail_json(msg=f"Invalid numeric task field: {field}")

    url = f"{host}:{port}/api/project/{project_id}/tasks"

    headers = get_auth_headers(session_cookie=session_cookie, api_token=api_token)
    headers["Content-Type"] = "application/json"

    try:
        payload = json.dumps(task).encode("utf-8")
        if module.check_mode:
            exit_check_mode(module, planned={"project_id": project_id, "template_id": task.get("template_id")})

        response_body, status, _ = semaphore_post(
            url,
            body=payload,
            headers=headers,
            validate_certs=validate_certs
        )

        if status not in (200, 201):
            decoded = response_body.decode() if isinstance(response_body, bytes) else str(response_body)
            module.fail_json(msg=f"Failed to start task: HTTP {status} - {decoded}", status=status)

        result = json.loads(response_body.decode()) if isinstance(response_body, bytes) else json.loads(response_body)
        module.exit_json(changed=True, task=result)

    except Exception as e:
        module.fail_json(msg=str(e))


if __name__ == '__main__':
    main()

