#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 Kristian Ebdrup
# MIT License

DOCUMENTATION = r'''
---
module: project_task_delete
short_description: Delete a task from a Semaphore project
version_added: "1.0.0"
description:
  - Check for the resource first and report no change if it is already absent.
  - Deletes a task (including its output) from the specified Semaphore project.
options:
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  host:
    description:
      - Hostname or IP of the Semaphore server (e.g. http://localhost).
    type: str
    required: true
  port:
    description:
      - Port where Semaphore API is listening (e.g. 3000).
    type: int
    required: true
  session_cookie:
    description:
      - Session cookie for authentication (optional if api_token is used).
    type: str
    required: false
    no_log: true
  api_token:
    description:
      - API token for authentication (optional if session_cookie is used).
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
      - ID of the task to delete.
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
- name: Delete a task from a project
  ebdruplab.semaphoreui.project_task_delete:
    host: http://localhost
    port: 3000
    session_cookie: "{{ login_result.session_cookie }}"
    project_id: 1
    task_id: 8
'''

RETURN = r'''
msg:
  description:
    - A message indicating the result of the deletion operation.
  type: str
  returned: always
status:
  description:
    - HTTP status code returned by the Semaphore API.
  type: int
  returned: always
'''

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            task_id=dict(type="int", required=True),
        ),
        sensitive=True,
    )
    api.delete("/project/{project_id}/tasks/{task_id}", message="Task deleted successfully.")


if __name__ == "__main__":
    main()
