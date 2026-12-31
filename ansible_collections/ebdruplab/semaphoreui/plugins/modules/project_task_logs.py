#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_task_logs
short_description: Retrieve logs for a Semaphore task
version_added: "1.0.0"
description:
  - Retrieves the output logs for a specific task in a Semaphore project.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server, including protocol.
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is accessible.
    type: int
    required: true
  project_id:
    description:
      - ID of the project the task belongs to.
    type: int
    required: true
  task_id:
    description:
      - ID of the task whose logs to retrieve.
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
      - Bearer token for authentication.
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
'''

EXAMPLES = r'''
- name: Get logs for a task
  ebdruplab.semaphoreui.project_task_logs:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    task_id: 42
  register: task_logs

- name: Print log lines
  debug:
    var: task_logs.logs
'''

RETURN = r'''
logs:
  description: List of log entries for the task.
  type: list
  elements: dict
  returned: success
status:
  description: HTTP status code returned from the API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        task_id=dict(type="int", required=True),
    )
    logs = get_json(module, "/project/{project_id}/tasks/{task_id}/output")
    if not isinstance(logs, list):
        module.fail_json(msg="Expected a list of logs from Semaphore.")
    module.exit_json(changed=False, logs=logs, status=200)


if __name__ == "__main__":
    main()
