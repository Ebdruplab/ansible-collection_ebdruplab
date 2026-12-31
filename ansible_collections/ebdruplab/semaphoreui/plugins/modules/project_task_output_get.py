#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_task_output_get
short_description: Get output logs for a Semaphore task
version_added: "1.0.0"
description:
  - Retrieves the output lines of a specific task in a Semaphore project.
options:
  host:
    description:
      - Hostname or IP of the Semaphore server, including protocol.
    type: str
    required: true
  port:
    description:
      - Port number where Semaphore API is accessible.
    type: int
    required: true
  session_cookie:
    description:
      - Authentication session cookie.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication.
    type: str
    required: false
    no_log: true
  project_id:
    description:
      - ID of the project the task belongs to.
    type: int
    required: true
  task_id:
    description:
      - ID of the task whose output to retrieve.
    type: int
    required: true
  validate_certs:
    description:
      - Whether to validate TLS certificates.
    type: bool
    default: true
author:
  - "Kristian Ebdrup (@kris9854)"
'''

EXAMPLES = r'''
- name: Get task output logs
  ebdruplab.semaphoreui.project_task_output_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    task_id: 23
  register: task_output

- name: Display output lines
  debug:
    var: task_output.output
'''

RETURN = r'''
output:
  description: List of output lines for the specified task.
  type: list
  elements: dict
  returned: success
  sample:
    - task_id: 23
      time: "2025-04-24T19:29:26.672Z"
      output: "Started playbook execution"
status:
  description: HTTP response code from the API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        task_id=dict(type="int", required=True),
    )
    output = get_json(module, "/project/{project_id}/tasks/{task_id}/output")
    if not isinstance(output, list):
        module.fail_json(msg="Expected a list of output from Semaphore.")
    module.exit_json(changed=False, output=output, status=200)


if __name__ == "__main__":
    main()
