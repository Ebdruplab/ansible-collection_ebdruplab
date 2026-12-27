#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_task_ansible_hosts
short_description: List Ansible hosts for a task
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List Ansible hosts for a task using C(GET /project/{project_id}/tasks/{task_id}/ansible/hosts)."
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
- name: List Ansible hosts for a task
  ebdruplab.semaphoreui.project_task_ansible_hosts:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    task_id: 1
  register: project_task_ansible_hosts_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
hosts:
  description: "Semaphore hosts."
  type: list
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            task_id=dict(type="int", required=True),
        ),
    )
    api.read("/project/{project_id}/tasks/{task_id}/ansible/hosts", "hosts", list)


if __name__ == "__main__":
    main()
