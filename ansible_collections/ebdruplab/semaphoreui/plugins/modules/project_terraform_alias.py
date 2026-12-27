#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: project_terraform_alias
short_description: Manage Terraform backend aliases for an inventory
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "Requires Terraform state support. Create generates a new alias on each invocation."
  - "Use C(no_log=true) on tasks handling sensitive data, including registered results."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete) supply O(alias_id)."
  - "For C(create) supply O(auth_key_id)."
  - "For C(update) supply O(alias_id), O(auth_key_id)."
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
    choices: ["list", "get", "create", "update", "delete"]
  alias_id:
    description: "Server-issued backend alias identifier."
    type: str
  auth_key_id:
    description: "Login and password access key ID for the alias."
    type: int
"""

EXAMPLES = r"""
- name: Manage Terraform backend aliases for an inventory
  ebdruplab.semaphoreui.project_terraform_alias:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    project_id: 1
    inventory_id: 1
    operation: list
  register: project_terraform_alias_result
  no_log: true
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
aliases:
  description: "Semaphore aliases."
  type: list
  returned: when the API returns this result
alias:
  description: "Semaphore alias."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            project_id=dict(type="int", required=True),
            inventory_id=dict(type="int", required=True),
            operation=dict(type="str", required=True, choices=["list", "get", "create", "update", "delete"]),
            alias_id=dict(type="str", no_log=True),
            auth_key_id=dict(type="int"),
        ),
        sensitive=True,
        required_if=[
            ["operation", "get", ["alias_id"]],
            ["operation", "delete", ["alias_id"]],
            ["operation", "create", ["auth_key_id"]],
            ["operation", "update", ["alias_id", "auth_key_id"]],
        ],
    )
    p = api.params
    path = "/project/{project_id}/inventory/{inventory_id}/terraform/aliases"
    item = path + "/{alias_id}"
    op = p["operation"]
    if op == "list":
        api.read(path, "aliases", list)
    elif op == "get":
        api.read(item, "alias", dict)
    elif op == "delete":
        api.write("DELETE", item)
    else:
        body = {key: p[key] for key in ("inventory_id", "project_id", "auth_key_id")}
        if op == "create":
            api.write("POST", path, key="alias", body=body)
        else:
            current, _, _ = api.fetch(item, dict)
            api.write("PUT", item, body=body, changed=current.get("auth_key_id") != p["auth_key_id"])


if __name__ == "__main__":
    main()
