#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_terraform_state
short_description: Read or remove stored Terraform state versions
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Requires Terraform state support. State data may contain unencrypted secrets. A delete permanently removes a state version."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete) supply O(state_id)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  project_id:
    description: "ID of the project."
    type: int
    required: true
  inventory_id:
    description: "ID of the inventory."
    type: int
    required: true
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "latest", "get", "delete"]
  state_id:
    description: "ID of the state."
    type: int
"""

EXAMPLES = r"""
- name: Read or remove stored Terraform state versions
  ebdruplab.semaphoreui.project_terraform_state:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    inventory_id: 1
    operation: list
  register: project_terraform_state_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
states:
  description: "Semaphore states."
  type: list
  returned: when the API returns this result
state:
  description: "Semaphore state."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            inventory_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["list", "latest", "get", "delete"]),
            state_id=dict(type="int"),
        ),
        sensitive=True,
        required_if=[
            ["operation", "get", ["state_id"]],
            ["operation", "delete", ["state_id"]],
        ],
    )
    path = "/project/{project_id}/inventory/{inventory_id}/terraform/states"
    op = api.params["operation"]
    if op == "list":
        api.read(path, "states", list)
    elif op == "latest":
        api.read(path + "/latest", "state", dict)
    elif op == "get":
        api.read(path + "/{state_id}", "state", dict)
    else:
        api.write("DELETE", path + "/{state_id}")


if __name__ == "__main__":
    main()
