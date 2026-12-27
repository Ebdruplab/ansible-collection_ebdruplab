#!/usr/bin/python
# SPDX-License-Identifier: MIT

DOCUMENTATION = r"""
---
module: global_role
short_description: Manage instance-wide roles
version_added: "5.0.0"
author: "Ebdruplab contributors (@Ebdruplab)"
description:
  - "List, fetch, create, update or delete records at C(/global-roles)."
  - "Create issues a POST each time. Update reads the item and writes only when supplied fields differ. Delete requires the item identifier."
  - "Requires global role support. Get permission bits from M(ebdruplab.semaphoreui.global_permissions)."
  - "Required parameters by operation are listed below."
  - "For C(get), C(delete) supply O(role_id)."
  - "For C(create) supply O(role)."
  - "For C(update) supply O(role_id), O(role)."
extends_documentation_fragment:
  - ebdruplab.semaphoreui.connection
  - ebdruplab.semaphoreui.connection.auth
options:
  operation:
    description: "Operation to perform."
    type: str
    required: true
    choices: ["list", "get", "create", "update", "delete"]
  role_id:
    description: "ID of the role."
    type: int
  role:
    description: "API fields for create or update. Supported fields include C(slug), C(name), C(permissions)."
    type: dict
"""

EXAMPLES = r"""
- name: Manage instance-wide roles
  ebdruplab.semaphoreui.global_role:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: list
  register: global_role_result

- name: Manage instance-wide roles
  ebdruplab.semaphoreui.global_role:
    host: http://localhost
    port: 3000
    api_token: "{{ semaphore_api_token }}"
    operation: create
    role:
      name: Auditors
      slug: auditors
      permissions: 8
  register: global_role_result
"""

RETURN = r"""
status:
  description: HTTP status code.
  type: int
  returned: after an HTTP request
roles:
  description: "Semaphore roles."
  type: list
  returned: when the API returns this result
role:
  description: "Semaphore role."
  type: dict
  returned: when the API returns this result
"""

from ..module_utils.semaphore_endpoint import Semaphore


def main():
    api = Semaphore(
        dict(
            operation=dict(type="str", required=True, choices=["list", "get", "create", "update", "delete"]),
            role_id=dict(type="int"),
            role=dict(type="dict"),
        ),
        required_if=[
            ["operation", "get", ["role_id"]],
            ["operation", "delete", ["role_id"]],
            ["operation", "create", ["role"]],
            ["operation", "update", ["role_id", "role"]],
        ],
    )
    api.resource(
        "/global-roles",
        "role_id",
        "role",
        "roles",
        fields=["slug", "name", "permissions"],
    )


if __name__ == "__main__":
    main()
