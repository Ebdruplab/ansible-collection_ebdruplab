#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_task_get
short_description: Get a single task in a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves details of a specific task in a project by ID.
options:
  host:
    description:
      - Hostname or IP (including protocol) of the Semaphore server.
    type: str
    required: true
  port:
    description:
      - Port where the Semaphore API is listening (e.g., 3000).
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie from login.
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - Bearer token for authentication.
    type: str
    required: false
    no_log: true
  project_id:
    description:
      - ID of the project that contains the task.
    type: int
    required: true
  task_id:
    description:
      - ID of the task to retrieve.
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
- name: Get details of a specific task
  ebdruplab.semaphoreui.project_task_get:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    task_id: 23
  register: task_info

- name: Display task
  debug:
    var: task_info.task
'''

RETURN = r'''
task:
  description: Task detail object.
  type: dict
  returned: success
status:
  description: HTTP status code from the Semaphore API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(
        project_id=dict(type="int", required=True),
        task_id=dict(type="int", required=True),
    )
    task = get_json(module, "/project/{project_id}/tasks/{task_id}")
    module.exit_json(changed=False, task=task, status=200)


if __name__ == "__main__":
    main()
