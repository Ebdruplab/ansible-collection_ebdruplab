#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_task_confirm
short_description: Confirm a task awaiting approval
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Confirm a task awaiting approval using C(POST /project/{project_id}/tasks/{task_id}/confirm)."
  - "This action runs once per invocation outside check mode."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  task_id:
    description: "ID of the task."
    type: int
    required: true
"""

EXAMPLES = r"""
- name: Confirm a task awaiting approval
  ebdruplab.semaphoreui.project_task_confirm:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    task_id: 1
  register: project_task_confirm_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            task_id=dict(type="int", required=True),
        ),
    )
    api.write("POST", "/project/{project_id}/tasks/{task_id}/confirm")


if __name__ == "__main__":
    main()
