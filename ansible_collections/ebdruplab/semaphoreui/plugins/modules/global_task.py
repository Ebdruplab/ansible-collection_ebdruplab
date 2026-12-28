#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: global_task
short_description: List active tasks or stop one across projects
version_added: "5.0.0"
author:
  - "Kristian Ebdrup (@kris9854)"
description:
  - "Administrative access to the queue and running tasks. Semaphore v2.20.26 may return the entire queue for a single task. The module filters it by ID."
  - "Required parameters by operation are listed below."
  - "For C(get), C(stop) supply O(task_id)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "stop"]
  task_id:
    description: "ID of the task."
    type: int
"""

EXAMPLES = r"""
- name: List active tasks or stop one across projects
  ebdruplab.semaphoreui.global_task:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: list
  register: global_task_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
tasks:
  description: "Semaphore tasks."
  type: list
  returned: when the API returns this result
task:
  description: "Active task or null if absent from the returned queue."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", required=True, choices=["list", "get", "stop"]),
            task_id=dict(type="int"),
        ),
        required_if=[
            ["operation", "get", ["task_id"]],
            ["operation", "stop", ["task_id"]],
        ],
    )
    p = api.params
    if p["operation"] == "list":
        api.read("/tasks", "tasks", list)
    elif p["operation"] == "get":
        data, status, _ = api.fetch("/tasks/{task_id}", (dict, list))
        if isinstance(data, list):
            data = next((t for t in data if t.get("task_id") == p["task_id"]), None)
        api.module.exit_json(changed=False, status=status, task=data)
    else:
        task = api.lookup("/tasks", {"task_id": p["task_id"]}, identifier="task_id")
        api.delete("/tasks/{task_id}", present=task is not None)


if __name__ == "__main__":
    main()
