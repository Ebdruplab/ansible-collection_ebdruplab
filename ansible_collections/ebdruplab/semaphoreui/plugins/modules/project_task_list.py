#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_task_list
short_description: List tasks in a Semaphore project
version_added: "1.0.0"
description:
  - Retrieves a list of all tasks related to the given project in chronological order.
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
      - Session authentication cookie.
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
      - ID of the Semaphore project whose tasks to list.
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
- name: List all tasks in a project
  ebdruplab.semaphoreui.project_task_list:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
  register: task_list

- name: Show task IDs
  debug:
    var: task_list.tasks | map(attribute='id') | list
'''

RETURN = r'''
tasks:
  description: List of tasks for the project.
  type: list
  elements: dict
  returned: success
status:
  description: HTTP status code from the Semaphore API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    tasks = get_json(module, "/project/{project_id}/tasks")
    if not isinstance(tasks, list):
        module.fail_json(msg="Expected a list of tasks from Semaphore.")
    module.exit_json(changed=False, tasks=tasks, status=200)


if __name__ == "__main__":
    main()
