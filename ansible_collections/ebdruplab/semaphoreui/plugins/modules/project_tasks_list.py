#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License (see LICENSE file or https://opensource.org/licenses/MIT)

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

from ..module_utils.semaphore_read import get_json, read_module


def main():
    module = read_module(project_id=dict(type="int", required=True))
    tasks = get_json(module, "/project/{project_id}/tasks")
    module.exit_json(changed=False, tasks=tasks)


if __name__ == "__main__":
    main()
