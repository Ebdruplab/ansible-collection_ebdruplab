#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: cluster_tasks
short_description: Inspect or clear selected cluster task state
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Use C(clear) only for cluster maintenance. It removes the selected task state."
  - "Required parameters by operation are listed below."
  - "For C(clear) supply O(groups)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["get", "clear"]
  groups:
    description: "State groups to clear. This can interrupt active work."
    type: list
    elements: str
    choices: ["queue", "running", "active", "aliases", "claims", "runtime_fields"]
"""

EXAMPLES = r"""
- name: Inspect or clear selected cluster task state
  ebdruplab.semaphoreui.cluster_tasks:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: get
  register: cluster_tasks_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
tasks:
  description: "Semaphore tasks."
  type: dict
  returned: when the API returns this result
cleared:
  description: "Semaphore cleared."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", required=True, choices=["get", "clear"]),
            groups=dict(
                type="list",
                elements="str",
                choices=["queue", "running", "active", "aliases", "claims", "runtime_fields"],
            ),
        ),
        required_if=[
            ["operation", "clear", ["groups"]],
        ],
    )
    if api.params["operation"] == "get":
        api.read("/cluster/tasks", "tasks", dict)
    else:
        if not api.params["groups"]:
            api.module.fail_json(msg="Select at least one group to clear.")
        scope = {name: True for name in api.params["groups"]}
        api.write("DELETE", "/cluster/tasks", body={"scope": scope}, key="cleared")


if __name__ == "__main__":
    main()
